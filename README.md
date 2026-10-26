# droidspaces-neo8-kernel

为真我 Neo 8（RMX8899）构建带 Droidspaces 支持的 GKI 内核。

- 目标机型：Realme Neo 8，RMX8899，骁龙 8 Gen 5，aarch64
- 原厂内核字符串：`6.12.69-android16-6-g242e1a07f878-ab15865446-4k`
  （`android16-6` 说明它属于 GKI 分支 `common-android16-6.12`，虽然系统是
  ColorOS 17 / Android 17；`-4k` 说明是 4K 页大小）
- 构建目标：`//common:kernel_aarch64_dist` —— 这是 4K 页的 GKI 目标，
  与原厂 `-4k` 对应；**不**用 `kernel_aarch64_16k_dist`
- 构建方式：只用 GitHub Actions，不在本机编译

## 构建流程（见 `.github/workflows/build.yml`）

1. `repo init` AOSP 内核 manifest 分支 `common-android16-6.12` 并 sync
2. 打 Droidspaces 的 6.12 kABI 补丁
   `patches/001.GKI-6.12-or-above-fix_sysvipc_kabi.patch`
   （来源：Droidspaces-OSS `Documentation/resources/kernel-patches/GKI/kernel-6.12/`，
   6.12 以下的补丁在 `below-kernel-6.12/`，不要混用。
   不打这个补丁就开 IPC 配置会 bootloop）
3. 原地改 `common/arch/arm64/configs/gki_defconfig`
   （按 Droidspaces 文档直接改文件，不用 fragment），见 `scripts/edit_gki_defconfig.py`
4. 用 kleaf 自己的 config 目标跑一遍，把它生成的标准形式
   `defconfig` 拷回 `gki_defconfig`（两遍构建：第一遍故意让
   savedefconfig 检查失败以拿到 kleaf 生成的文件，第二遍正式编译）。
   这一步必不可少：kleaf 要求 gki_defconfig 与 savedefconfig 的输出
   逐字节一致，手工在文件末尾追加的选项会被重排、默认值选项会被
   丢弃，否则构建在配置阶段就报 `savedefconfig does not match`。
   注意：不要用本机 `make olddefconfig/savedefconfig` 来规范化——
   实测它会静默丢掉依赖工具链的原厂选项（`CONFIG_RUST`、
   `CONFIG_KVM`、`CONFIG_SHADOW_CALL_STACK`、`CONFIG_CFI_CLANG` 等），
   结果就是 `rust_binder.ko` 没被编译、dist 打包失败。必须用 kleaf
   自己的环境生成。
5. Bazel 编译（`--lto=none`，见下），产物上传为 Actions artifact

## 为什么要补两个 ipc 导出符号

第六轮构建（2026-10-26）编译全程跑完、只死在最后的 modpost：

    modpost: "put_ipc_ns" [drivers/android/binder/rust_binder.ko] undefined!
    modpost: "init_ipc_ns" [drivers/android/binder/rust_binder.ko] undefined!

原因：上游里 `ANDROID_BINDER_IPC_RUST` 是 bool（只能编进内核），
`init_ipc_ns` / `put_ipc_ns` 从不需要导出；下游 Android 分支把
Rust Binder 改成模块（`rust_binder.ko`），模块链接就需要这两个
符号，上游在 Alice Ryhl 2026-02 的 “Make Rust Binder build as a
module” 系列里补的正是这两个导出（`ipc: export init_ipc_ns and
put_ipc_ns`）。本构建用 `scripts/add_ipc_ns_exports.py` 在 CI 里
搜遍源码树、找到两个符号各自的定义文件，在文件末尾补上
`EXPORT_SYMBOL_GPL(...)`（已导出就跳过，幂等；定义文件定不下来
就直接报错，不瞎补——实测这个快照的 `common/ipc/namespace.c`
里根本没有 `init_ipc_ns` 这个字符串，写死文件名是错的）。

这不是绕 ABI 检查：只**增加**两个导出，不改任何已有符号的原型，
已有符号的 CRC（vendor 模块加载时核对的东西）不受影响；也不动
`CONFIG_MODVERSIONS`、不改 Droidspaces 补丁、不改配置。
这一步和 Droidspaces 的开关无关——原厂配置编这个 dist 目标同样
会撞上它（开关清单里没有任何一项碰 binder/ipc 导出）。

## 为什么不用 ThinLTO

先试的 `--lto=thin` 在这个 clang/源码快照上会在最后链接
`vmlinux.o` 时被 LLD 毙掉：`LLVM ERROR: Broken module found`，
原因是某个 `__asan_handle_no_return()` 调用在带 debug info 的函数里
没有 `!dbg` 位置，ThinLTO 链接时的模块校验不通过。编译本身跑了
约 44 分钟、只死在 LTO 链接这一步，不是配置或补丁的错。
LTO 只是优化，不是 Droidspaces 需要的功能，改用 `--lto=none`
（GKI 开发构建也用这个设置）可以绕过这一步，且不改配置、
不改补丁、不绕过任何 ABI 检查。

## 开关清单

必须开（缺一不可）：

- `CONFIG_SYSVIPC=y`、`CONFIG_POSIX_MQUEUE=y`、`CONFIG_IPC_NS=y`
- `CONFIG_PID_NS=y`、`CONFIG_DEVTMPFS=y`
- `CONFIG_NETFILTER_XT_MATCH_ADDRTYPE=y`

推荐开：`CONFIG_USER_NS`、`CONFIG_IP6_NF_NAT`、
`CONFIG_IP6_NF_TARGET_MASQUERADE`、`CONFIG_MACVLAN`、
`CONFIG_NETFILTER_XT_TARGET_REJECT`、`CONFIG_NETFILTER_XT_TARGET_LOG`、
`CONFIG_NETFILTER_XT_MATCH_RECENT`、`CONFIG_IP_SET`、
`CONFIG_IP_SET_HASH_IP`、`CONFIG_IP_SET_HASH_NET`、
`CONFIG_NETFILTER_XT_SET`、`CONFIG_TMPFS_POSIX_ACL`、
`CONFIG_TMPFS_XATTR`（均为 `=y`）

> 注意（第十轮实测）：文档里“UFW 支持”那项
> `CONFIG_NETFILTER_XT_TARGET_REJECT` 在 6.12 里不是真实存在的
> Kconfig 选项——构建会静默丢掉它，产物 `.config` 里永远不会有它。
> 真正的 REJECT 目标是按协议分的：`CONFIG_IP_NF_TARGET_REJECT`
>（v4，需先开 `CONFIG_IP_NF_FILTER`）和
> `CONFIG_IP6_NF_TARGET_REJECT`（v6，原厂已开）。本构建开的是
> 这两个真实选项，`verify_config.py` 也是按这两个验收；
> 文档那行仍照写进 defconfig（Kconfig 会忽略未知行），
> 但不作为验收项——否则任何真实 6.12 构建都永远过不了。

绝对不要开（会改 GKI ABI、原厂 vendor 模块拒绝加载、bootloop）：

- `CONFIG_CFS_BANDWIDTH`、`CONFIG_CGROUP_PIDS`
- 也不用禁用 `CONFIG_MODVERSIONS` 或强制加载来绕过 ABI 检查

> 注意（实测发现，刷机前必须再确认一次）：
> AOSP `android16-6.12` 的原厂 `gki_defconfig` 里
> `CONFIG_CFS_BANDWIDTH` 本来就是 `=y`，`CONFIG_CGROUP_PIDS` 本来就不存在。
> 本构建按任务清单把 `CONFIG_CFS_BANDWIDTH` 关掉了，这本身也是
> 一次相对原厂 ABI 的改动——和文档警告的“打开它会改 ABI”是同一个
> 方向相反的风险：如果原厂 vendor 模块是按 `=y` 编译的，关掉它
> 同样可能导致模块拒绝加载。保留原厂 `=y` 只需要改
> `scripts/edit_gki_defconfig.py` 里 FORBIDDEN 一项并重新构建，
> 刷机前由用户单独决定走哪一种，不要默认刷机。

构建后 workflow 会用 `scripts/verify_config.py` 对产物的 `.config`
逐项核对上面三组开关，并核对内核版本 6.12、aarch64、非 16K 页。

## 产物

每个成功构建的 Actions artifact（`droidspaces-neo8-kernel-6.12-aarch64`）包含：

- `raw/Image`：编译出的内核镜像
- `raw/built.config`：编译实际生效的配置（核对用；构建时也存为
  `raw/.config`，但 GitHub artifact 上传会跳过点号开头的文件，
  所以下载到的 artifact 里是这个非隐藏文件名）
- `raw/System.map`（如有）
- `droidspaces-neo8-kernel-6.12-AK3.zip`：AnyKernel3 可刷包，
  只替换 boot 镜像里的内核，不带 dtb/dtbo，不动原厂 ramdisk

## 重要：本仓库只负责构建，不负责刷机

刷机步骤、风险和备份要求见 `FLASHING-NOTES-DRAFT.md`（草稿）。
**在用户单独确认之前，不要刷机。** 刷错机型、刷错版本或 OTA
覆盖都可能导致无法开机，务必先备份原厂 boot.img。
