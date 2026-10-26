#!/usr/bin/env python3
"""Export init_ipc_ns / put_ipc_ns for the rust_binder module.

Why this exists (run 6, 2026-10-26): building //common:kernel_aarch64_dist
from common-android16-6.12 compiles rust_binder as a module
(drivers/android/binder/rust_binder.ko), but modpost fails with:

    modpost: "put_ipc_ns" [drivers/android/binder/rust_binder.ko] undefined!
    modpost: "init_ipc_ns" [drivers/android/binder/rust_binder.ko] undefined!

Upstream, ANDROID_BINDER_IPC_RUST is a bool (built-in only), so the
symbols never needed exporting. Downstream Android branches build Rust
Binder as a module, which requires the exports; upstream fixed exactly
this in Alice Ryhl's Feb 2026 series ("ipc: export init_ipc_ns and
put_ipc_ns", part of "Make Rust Binder build as a module"). This script
applies the same minimal change to the android16-6.12 tree.

This is NOT an ABI bypass: it only ADDS two exports. Existing exported
symbols keep their prototypes, so their CRCs (which vendor modules
check) are unchanged. It does not touch MODVERSIONS, the Droidspaces
kABI patch, or the defconfig.

Behaviour:
  - Refuses to run if either symbol's definition is not found in the
    file (so a tree change fails loudly instead of appending blindly).
  - Skips a symbol that already has an EXPORT line (idempotent).
  - Appends the missing EXPORT_SYMBOL_GPL lines at end of file, where
    they are valid file-scope statements after the definitions.
"""

import re
import sys

EXPORTS = ("init_ipc_ns", "put_ipc_ns")


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path/to/ipc/namespace.c>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    # Definitions must exist in this file (otherwise the appended
    # EXPORT lines would not resolve). Match loosely: attributes may
    # sit between the name and '=' (e.g. __ro_after_init), and the
    # signature may wrap lines, so do NOT anchor on '=' or line start.
    # run 7 lesson: the strict '^struct ... init_ipc_ns *=' form did not
    # match the real 6.12.96 namespace.c, failing the build early.
    checks = (
        ("init_ipc_ns", r"struct\s+ipc_namespace\s+init_ipc_ns\b"),
        ("put_ipc_ns", r"put_ipc_ns\s*\(\s*struct\s+ipc_namespace\s*\*"),
    )
    for sym, pat in checks:
        m = re.search(pat, text)
        if not m:
            print(f"ERROR: {sym} definition not found in {path}", file=sys.stderr)
            print(f"lines mentioning {sym} (for diagnosis):", file=sys.stderr)
            shown = 0
            for line in text.splitlines():
                if sym in line and shown < 5:
                    print(f"  {line.strip()[:120]}", file=sys.stderr)
                    shown += 1
            if shown == 0:
                print("  (none)", file=sys.stderr)
            return 1
        print(f"{sym}: definition found: ...{m.group(0)[:80]}...")

    missing = []
    for sym in EXPORTS:
        if re.search(rf"EXPORT_SYMBOL.*\b{re.escape(sym)}\b", text):
            print(f"{sym}: already exported, skipping")
        else:
            missing.append(sym)

    if not missing:
        print("all ipc_ns exports already present; nothing to do")
        return 0

    if not text.endswith("\n"):
        text += "\n"
    text += (
        "\n/* Droidspaces-neo8: export init_ipc_ns / put_ipc_ns so the\n"
        " * rust_binder module links (upstream Rust-Binder-as-module fix;\n"
        " * additive exports only, existing symbol CRCs unchanged). */\n"
    )
    for sym in missing:
        text += f"EXPORT_SYMBOL_GPL({sym});\n"
        print(f"{sym}: appended EXPORT_SYMBOL_GPL")

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
