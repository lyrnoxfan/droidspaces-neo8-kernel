<div align="center">

# Droidspaces Neo 8 Kernel

**为真我 Neo 8（RMX8899）构建的、带 Droidspaces 支持的 GKI 6.12 内核 —— 全程 GitHub Actions 云端构建。**

[![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)](#)
[![Shell](https://img.shields.io/badge/Shell-Bash-4EAA25?logo=gnubash&logoColor=white)](#)
[![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](#)
[![Android](https://img.shields.io/badge/Android-16%2F17-3DDC84?logo=android&logoColor=white)](#)
[![Kernel](https://img.shields.io/badge/Linux%20Kernel-6.12-FCC624?logo=linux&logoColor=black)](#)
[![Arch](https://img.shields.io/badge/Arch-aarch64%20%2F%20arm64-0091BD)](#)

</div>

## 简介

本仓库是一套面向**真我 Neo 8（RMX8899，骁龙 8 Gen 5，aarch64）** 的 GKI 6.12 内核构建工程，用于产出带 **Droidspaces**（Linux 命名空间 / 容器运行环境）所需内核配置的可刷内核包。

它**本身不含内核源码**：通过 GitHub Actions 拉取 AOSP GKI `common-android16-6.12` 源码，打 Droidspaces kABI 补丁、改写 `gki_defconfig`、用 kleaf / Bazel 编译，最后打包成任何设备均可下载的 Actions artifact。

形态是一个 **CI 构建仓库**（GitHub Actions 工作流 + Python 脚本），**不在本机编译**。

## ✨ 功能特性

- **对齐原厂 GKI**：基于 AOSP `common-android16-6.12`（Linux 6.12），构建目标为 4K 页的 `//common:kernel_aarch64_dist`，对应原厂内核串中的 `-4k`。
- **Droidspaces kABI 补丁**：自动应用 `patches/` 中的 6.12 SysV IPC kABI 修复补丁（不打该补丁直接开 IPC 配置会 bootloop）。
- **声明式配置改写**：按 Droidspaces 清单分「必需 / 推荐 / 禁用」三组自动改写 `gki_defconfig`（`scripts/edit_gki_defconfig.py`）。
- **defconfig 规范化校验**：用 kleaf 自身的 config 目标生成标准 `defconfig` 回填，满足 kleaf「savedefconfig 逐字节一致」要求，避免手工改文件被重排 / 丢默认项。
- **Rust Binder 导出修复**：自动为 `init_ipc_ns` / `put_ipc_ns` 补充 `EXPORT_SYMBOL_GPL`，解决 `rust_binder.ko` 作为模块链接时的 undefined 符号（仅新增导出，不改已有符号 CRC）。
- **构建后自检**：`scripts/verify_config.py` 逐项核对产物 `.config` 的必需 / 推荐 / 禁用项，并校验 6.12、aarch64、非 16K 页。
- **可刷产物**：基于 AnyKernel3 打包，只替换内核 `Image`，不带 dtb/dtbo、不动原厂 ramdisk。
- **稳定构建**：使用 `--lto=none` 规避该源码 / clang 快照下 ThinLTO 链接 `vmlinux.o` 的 `Broken module found` 错误。

## 🧱 技术栈 / 架构

| 层 | 说明 |
| --- | --- |
| CI | GitHub Actions（`ubuntu-24.04` 运行器） |
| 内核源码 | AOSP GKI `common-android16-6.12`（Linux 6.12，arm64，4K 页） |
| 构建系统 | kleaf / Bazel（`tools/bazel`），`repo` 工具同步源码 |
| 自动化脚本 | Python 3（改配置、补导出、打包、校验） |
| 产物打包 | AnyKernel3 + `zip` |

## 🚀 快速开始 / 构建

本仓库**只用 GitHub Actions 构建，不在本机编译**。触发方式二选一：

1. **手动触发**：进入仓库 **Actions** → 选择 *Build Droidspaces kernel for Neo 8 (RMX8899)* → **Run workflow**（工作流支持 `workflow_dispatch`）。
2. **推送触发**：向 `main` 推送对 `.github/workflows/build.yml`、`patches/**` 或 `scripts/**` 的改动。

构建完成后，在该次 Run 页面下载 artifact：`droidspaces-neo8-kernel-6.12-aarch64`。

脚本也可在本地单独运行（需传入相应路径）：

```bash
# 改写 gki_defconfig（必需/推荐/禁用三组开关）
python3 scripts/edit_gki_defconfig.py <path-to-gki_defconfig>

# 为 init_ipc_ns / put_ipc_ns 补 EXPORT_SYMBOL_GPL
python3 scripts/add_ipc_ns_exports.py <kernel/common>

# 配置 AnyKernel3 打包参数
python3 scripts/make_ak3.py <ak3-dir>

# 校验产物 .config
python3 scripts/verify_config.py <path-to-.config> --require-arm64 --makefile <Makefile>
```

## 📂 目录结构

```text
.
├── .github/workflows/build.yml   # 构建工作流：同步源码 → 打补丁 → 改配置 → 编译 → 打包 → 上传
├── patches/                      # Droidspaces 6.12 kABI 补丁
├── scripts/
│   ├── edit_gki_defconfig.py     # 改写 gki_defconfig 开关
│   ├── add_ipc_ns_exports.py     # 补 init_ipc_ns / put_ipc_ns 导出
│   ├── make_ak3.py               # 配置 AnyKernel3 打包参数
│   └── verify_config.py          # 校验构建产物 .config
├── FLASHING-NOTES-DRAFT.md       # 刷机前说明（草稿）
├── README.md
└── .gitignore
```

## 📄 许可 / 致谢

- **许可**：本仓库未附带 `LICENSE` 文件，未声明开源许可证。
- **补丁来源**：Droidspaces-OSS 的 GKI 6.12 内核补丁（`Documentation/resources/kernel-patches/GKI/kernel-6.12/`）。
- **IPC 导出修复**：参考上游 Alice Ryhl 的 *"ipc: export init_ipc_ns and put_ipc_ns"*（*"Make Rust Binder build as a module"* 系列）。
- **打包工具**：[AnyKernel3](https://github.com/osm0sis/AnyKernel3) by osm0sis。
- **免责声明**：本仓库**只负责构建，不负责刷机**。刷机存在 bootloop / 无法开机风险，系统 OTA 会覆盖已改内核；刷机前务必核对机型（RMX8899）、系统大版本与内核大版本（6.12），并先备份原厂 `boot.img`。详细步骤与风险见 [`FLASHING-NOTES-DRAFT.md`](FLASHING-NOTES-DRAFT.md)，**在用户单独确认前不要刷机**。
