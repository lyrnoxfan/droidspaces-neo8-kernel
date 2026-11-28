#!/usr/bin/env python3
"""Prepare a cloned AnyKernel3 directory for the Neo 8 GKI kernel.

Only the kernel Image is replaced; no dtb/dtbo is bundled, so the stock
device tree and ramdisk are preserved by AnyKernel3's normal boot-image
repack flow. Codename device-check is deliberately disabled
(do.devicecheck=0): the stock codename for RMX8899 was not verified, and a
wrong name list would either block a correct flash or, worse, be guessed.
The flashing notes therefore restrict this zip to RMX8899 only.

Usage: make_ak3.py <ak3-dir>
"""
import re
import sys
from pathlib import Path

# Keys are the *exact* identifiers used in AnyKernel3's anykernel.sh.
# The config entries inside properties() are lowercase dotted names
# (kernel.string, do.*, device.name1 ...), but the boot shell variables
# further down are UPPERCASE (BLOCK, IS_SLOT_DEVICE). Using lowercase
# "block"/"is_slot_device" silently misses the real `BLOCK=` /
# `IS_SLOT_DEVICE=` assignments, leaving the stock example values
# (BLOCK=/dev/block/platform/omap/... and IS_SLOT_DEVICE=0), which do not
# exist on RMX8899 and break flashing. ak3-core.sh honors the literal
# values "auto" for both.
SETS = {
    "kernel.string": "Droidspaces GKI 6.12 for Realme Neo 8 (RMX8899)",
    "do.devicecheck": "0",
    "do.modules": "0",
    "do.cleanup": "1",
    "do.cleanuponabort": "0",
    "BLOCK": "auto",
    "IS_SLOT_DEVICE": "auto",
    "device.name1": "RMX8899",
}


def main() -> int:
    ak3 = Path(sys.argv[1])
    script = ak3 / "anykernel.sh"
    text = script.read_text(encoding="utf-8", errors="replace")
    for key, value in SETS.items():
        # Match only a real (uncommented) assignment to this identifier.
        # No leading '#' in the pattern: the commented example blocks in
        # stock anykernel.sh (#BLOCK=init_boot;, #IS_SLOT_DEVICE=1; ...)
        # must stay untouched. Replace just the first occurrence so a
        # stray duplicate cannot be rewritten.
        pattern = re.compile(rf"^([ \t]*){re.escape(key)}=.*$", re.M)
        if pattern.search(text):
            text = pattern.sub(f"{key}={value};", text, count=1)
        else:
            print(f"NOTE: {key} line not found in anykernel.sh, not added")
    script.write_text(text, encoding="utf-8")
    print("--- relevant anykernel.sh lines ---")
    for line in text.splitlines():
        if any(line.startswith(k + "=") for k in SETS):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
