#!/usr/bin/env python3
"""Verify a built kernel .config against the Droidspaces Neo 8 checklist.

Fails (exit 1) if any required/recommended option is not =y, if a forbidden
option is =y/=m, if CONFIG_ARM64_16K_PAGES=y, or (with --require-arm64) if
CONFIG_ARM64 is not =y. Page size is otherwise reported, not assumed:
the build target kernel_aarch64_dist is the 4K-page GKI target, matching the
stock kernel's '-4k' suffix; the 16K target (kernel_aarch64_16k_dist) is NOT
used here.

Usage: verify_config.py <path-to-.config> [--require-arm64] [--makefile PATH]
"""
import re
import sys

REQUIRED = [
    "CONFIG_SYSVIPC",
    "CONFIG_POSIX_MQUEUE",
    "CONFIG_IPC_NS",
    "CONFIG_PID_NS",
    "CONFIG_DEVTMPFS",
    "CONFIG_NETFILTER_XT_MATCH_ADDRTYPE",
]

# NOTE (run 10, 2026-10-26): CONFIG_NETFILTER_XT_TARGET_REJECT is
# deliberately NOT in this list. It is not a real Kconfig option in the
# 6.12 tree: the build silently drops it and no Kconfig stanza or Makefile
# line for it exists in mainline. The doc's "UFW support" intent is the
# REJECT target, which on 6.12 is the protocol-specific pair below (v6 is
# already =y in stock GKI; v4 is enabled by the edit script together with
# its IP_NF_FILTER prerequisite). Requiring the XT_ name would make the
# check unpassable on any real 6.12 build.
RECOMMENDED = [
    "CONFIG_USER_NS",
    "CONFIG_IP6_NF_NAT",
    "CONFIG_IP6_NF_TARGET_MASQUERADE",
    "CONFIG_MACVLAN",
    "CONFIG_IP_NF_TARGET_REJECT",
    "CONFIG_IP6_NF_TARGET_REJECT",
    "CONFIG_NETFILTER_XT_TARGET_LOG",
    "CONFIG_NETFILTER_XT_MATCH_RECENT",
    "CONFIG_IP_SET",
    "CONFIG_IP_SET_HASH_IP",
    "CONFIG_IP_SET_HASH_NET",
    "CONFIG_NETFILTER_XT_SET",
    "CONFIG_TMPFS_POSIX_ACL",
    "CONFIG_TMPFS_XATTR",
]

FORBIDDEN = ["CONFIG_CFS_BANDWIDTH", "CONFIG_CGROUP_PIDS"]


def parse_config(path: str) -> dict:
    cfg = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            m = re.match(r"^# (CONFIG_\w+) is not set$", line)
            if m:
                cfg[m.group(1)] = "n"
                continue
            m = re.match(r"^(CONFIG_\w+)=(.*)$", line)
            if m:
                cfg[m.group(1)] = m.group(2).strip()
    return cfg


def main() -> int:
    args = sys.argv[1:]
    require_arm64 = "--require-arm64" in args
    args = [a for a in args if a != "--require-arm64"]
    makefile = None
    if "--makefile" in args:
        i = args.index("--makefile")
        makefile = args[i + 1]
        del args[i:i + 2]
    cfg = parse_config(args[0])
    failures = []

    def check(name: str, group: str) -> None:
        value = cfg.get(name, "<absent>")
        ok = value == "y"
        print(f"[{group}] {name}={value} {'OK' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"{name}={value} (want y)")

    print("== required ==")
    for name in REQUIRED:
        check(name, "required")
    print("== recommended ==")
    for name in RECOMMENDED:
        check(name, "recommended")
    print("== forbidden (must not be y/m) ==")
    for name in FORBIDDEN:
        value = cfg.get(name, "<absent>")
        ok = value not in ("y", "m")
        print(f"[forbidden] {name}={value} {'OK' if ok else 'FAIL'}")
        if not ok:
            failures.append(f"{name}={value} (must not be enabled)")

    print("== arch / page size ==")
    print(f"CONFIG_ARM64={cfg.get('CONFIG_ARM64', '<absent>')}")
    if require_arm64 and cfg.get("CONFIG_ARM64") != "y":
        failures.append("CONFIG_ARM64 is not y")
    print(f"CONFIG_ARM64_4K_PAGES={cfg.get('CONFIG_ARM64_4K_PAGES', '<absent>')}")
    print(f"CONFIG_ARM64_16K_PAGES={cfg.get('CONFIG_ARM64_16K_PAGES', '<absent>')}")
    if cfg.get("CONFIG_ARM64_16K_PAGES") == "y":
        failures.append("CONFIG_ARM64_16K_PAGES=y (this build must be 4K)")

    if makefile:
        text = open(makefile, encoding="utf-8", errors="replace").read()
        ver = re.search(r"^VERSION\s*=\s*(\d+)", text, re.M)
        pat = re.search(r"^PATCHLEVEL\s*=\s*(\d+)", text, re.M)
        print(f"Makefile kernel version: {ver.group(1) if ver else '?'}."
              f"{pat.group(1) if pat else '?'}")
        if not (ver and pat and ver.group(1) == "6" and pat.group(1) == "12"):
            failures.append("Makefile version is not 6.12")

    if failures:
        print("VERIFY FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("VERIFY PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
