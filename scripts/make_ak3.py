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

SETS = {
    "kernel.string": "Droidspaces GKI 6.12 for Realme Neo 8 (RMX8899)",
    "do.devicecheck": "0",
    "do.modules": "0",
    "do.cleanup": "1",
    "do.cleanuponabort": "0",
    "block": "auto",
    "is_slot_device": "auto",
    "device.name1": "RMX8899",
}


def main() -> int:
    ak3 = Path(sys.argv[1])
    script = ak3 / "anykernel.sh"
    text = script.read_text(encoding="utf-8", errors="replace")
    for key, value in SETS.items():
        pattern = re.compile(rf"^(#?\s*){re.escape(key)}=.*$", re.M)
        if pattern.search(text):
            text = pattern.sub(f"{key}={value};", text)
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
