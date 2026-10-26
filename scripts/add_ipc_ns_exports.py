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

Where the symbols live (run 7/8 lessons): do NOT assume
ipc/namespace.c. In the synced 6.12.96 tree that file does not even
contain the string "init_ipc_ns". So this script SEARCHES the kernel
tree for each symbol's definition and appends the EXPORT line to the
defining file, instead of guessing a filename. Usage:

    add_ipc_ns_exports.py <kernel/common dir>
    add_ipc_ns_exports.py <path under kernel/common>  (dir is derived)

Behaviour:
  - Finds the defining .c file for each symbol (definition heuristic
    below); if exactly one file defines it and it lacks the EXPORT,
    appends EXPORT_SYMBOL_GPL there. Already exported -> skip.
  - If a symbol has zero or several candidate defining files, prints
    all matches and exits non-zero instead of guessing.
  - Idempotent: re-running is a no-op once both exports exist.
"""

import os
import re
import sys

EXPORTS = ("init_ipc_ns", "put_ipc_ns")

# Definition heuristics. init_ipc_ns is a struct variable; put_ipc_ns
# is a function taking struct ipc_namespace *. The patterns are kept
# loose on purpose (attributes / line wraps broke stricter forms in
# runs 7-8), but they still require a definition-like shape, not a
# mere use such as "&init_ipc_ns" or "put_ipc_ns(ns)".
DEF_PATTERNS = {
    "init_ipc_ns": [
        re.compile(r"struct\s+ipc_namespace\s+init_ipc_ns\b"),
        # Initializer/assignment form, excluding == / != comparisons.
        re.compile(r"init_ipc_ns\s*=(?!=)"),
    ],
    "put_ipc_ns": [
        re.compile(r"put_ipc_ns\s*\(\s*struct\s+ipc_namespace\s*\*"),
        re.compile(r"^\s*void\s+put_ipc_ns\b"),
    ],
}


def find_definitions(common_dir):
    """Return {symbol: set of defining .c files} plus all matches."""
    definitions = {sym: set() for sym in EXPORTS}
    matches = {sym: [] for sym in EXPORTS}
    for root, dirs, files in os.walk(common_dir):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            if not name.endswith(".c"):
                continue
            path = os.path.join(root, name)
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.read().splitlines()
            except OSError:
                continue
            for lineno, line in enumerate(lines, 1):
                for sym in EXPORTS:
                    if sym not in line:
                        continue
                    matches[sym].append((path, lineno, line.strip()[:120]))
                    if any(p.search(line) for p in DEF_PATTERNS[sym]):
                        definitions[sym].add(path)
    return definitions, matches


def main() -> int:
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <kernel/common dir or path under it>",
              file=sys.stderr)
        return 2
    given = sys.argv[1]
    if os.path.isdir(given):
        common_dir = given
    else:
        # Derive common dir from a path like <common>/ipc/namespace.c.
        common_dir = os.path.dirname(os.path.dirname(os.path.abspath(given)))
    if not os.path.isdir(common_dir):
        print(f"ERROR: not a directory: {common_dir}", file=sys.stderr)
        return 2

    definitions, matches = find_definitions(common_dir)
    failed = False
    for sym in EXPORTS:
        defs = sorted(definitions[sym])
        print(f"--- {sym}: {len(matches[sym])} mention(s), "
              f"{len(defs)} defining file(s) ---")
        for path, lineno, line in matches[sym][:10]:
            print(f"  {path}:{lineno}: {line}")
        if len(defs) != 1:
            print(f"ERROR: cannot pin down a single defining file for {sym} "
                  f"(found {len(defs)}); refusing to guess", file=sys.stderr)
            failed = True
            continue
        path = defs[0]
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        if re.search(rf"EXPORT_SYMBOL.*\b{re.escape(sym)}\b", text):
            print(f"{sym}: already exported in {path}, skipping")
            continue
        if not text.endswith("\n"):
            text += "\n"
        text += (
            "\n/* Droidspaces-neo8: export for the rust_binder module\n"
            " * (upstream Rust-Binder-as-module fix; additive exports\n"
            " * only, existing symbol CRCs unchanged). */\n"
            f"EXPORT_SYMBOL_GPL({sym});\n"
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{sym}: appended EXPORT_SYMBOL_GPL to {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
