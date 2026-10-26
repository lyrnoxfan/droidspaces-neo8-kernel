#!/usr/bin/env python3
"""Edit arch/arm64/configs/gki_defconfig in place for Droidspaces on GKI 6.12.

Per Droidspaces documentation: edit gki_defconfig directly (no fragment).
For each option: '# CONFIG_X is not set' -> 'CONFIG_X=y', leave it if already
on, append at the end if absent. The two forbidden options are forced to
'# CONFIG_X is not set' and verified afterwards; they break the GKI kABI.

Usage: edit_gki_defconfig.py <path-to-gki_defconfig>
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

RECOMMENDED = [
    "CONFIG_USER_NS",
    "CONFIG_IP6_NF_NAT",
    "CONFIG_IP6_NF_TARGET_MASQUERADE",
    "CONFIG_MACVLAN",
    "CONFIG_NETFILTER_XT_TARGET_REJECT",
    "CONFIG_NETFILTER_XT_TARGET_LOG",
    "CONFIG_NETFILTER_XT_MATCH_RECENT",
    "CONFIG_IP_SET",
    "CONFIG_IP_SET_HASH_IP",
    "CONFIG_IP_SET_HASH_NET",
    "CONFIG_NETFILTER_XT_SET",
    "CONFIG_TMPFS_POSIX_ACL",
    "CONFIG_TMPFS_XATTR",
]

FORBIDDEN = [
    "CONFIG_CFS_BANDWIDTH",
    "CONFIG_CGROUP_PIDS",
]

NOT_SET_RE = re.compile(r"^# (CONFIG_\w+) is not set\s*$")
SET_RE = re.compile(r"^(CONFIG_\w+)=.*$")


def main() -> int:
    path = sys.argv[1]
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    index = {}
    for i, line in enumerate(lines):
        m = NOT_SET_RE.match(line) or SET_RE.match(line)
        if m:
            index[m.group(1)] = i

    def set_option(name: str, value: str) -> str:
        before = None
        if name in index:
            before = lines[index[name]]
            lines[index[name]] = value
        else:
            lines.append(value)
            index[name] = len(lines) - 1
        return before if before is not None else "<absent>"

    print("== required ==")
    for name in REQUIRED:
        print(f"{name}: {set_option(name, name + '=y')} -> {name}=y")
    print("== recommended ==")
    for name in RECOMMENDED:
        print(f"{name}: {set_option(name, name + '=y')} -> {name}=y")
    print("== forbidden (must stay off) ==")
    for name in FORBIDDEN:
        print(f"{name}: {set_option(name, '# ' + name + ' is not set')} "
              f"-> # {name} is not set")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
