# 刷机前说明（草稿，未执行、不代表已验证可用）

> 本文件只是一份刷机前说明草稿。本任务到“交付可下载产物 + 本说明”
> 为止，**不要**在用户单独确认之前执行刷机。

## 适用范围（只认这一台）

- 机型：真我 Neo 8，型号 RMX8899
- 当前系统：ColorOS 17 / Android 17，版本号示例
  `RMX8899_17.0.0.106(CN01C10P02)`
- 当前内核：`6.12.69-android16-6-g242e1a07f878-ab15865446-4k`
- 本包：GKI 6.12、aarch64、4K 页，AnyKernel3 包只换内核，
  不带 dtb/dtbo，不动原厂 ramdisk

型号、系统大版本、内核大版本（6.12）三者有任何一项对不上，
**先停下来核对，不要刷**。这个 AK3 包故意关掉了机型代号强校验
（原厂代号未核实，猜一个代号更危险），所以“能刷进去”不等于
“刷对了机型”。

## 本包的构建事实（刷之前先知道）

- 构建出的内核版本是 `6.12.96-android16-6-maybe-dirty-4k`，
  不是原厂的 `6.12.69`。这是 `common-android16-6.12` 分支
  当前顶端，不是猜错版本——GKI 分支构建本来就是跟分支走。
  刷后内核字符串会变，这是预期的，不要当成刷错。
- 除了 Droidspaces 的 6.12 kABI 补丁，本构建还多打了一个
  上游同款小补丁：给 `init_ipc_ns` / `put_ipc_ns` 补两个
  `EXPORT_SYMBOL_GPL`（Rust Binder 在 6.12 里是按模块编的，
  缺这两个导出会链接失败；只加导出，不改已有符号，不绕 ABI 检查）。
- 文档里“UFW 支持”那项 `CONFIG_NETFILTER_XT_TARGET_REJECT`
  在 6.12 里不是真实存在的选项，构建会静默丢掉；本包开的是
  真正起作用的 `CONFIG_IP_NF_TARGET_REJECT`（v4）与
  `CONFIG_IP6_NF_TARGET_REJECT`（v6，原厂已开），UFW 的
  REJECT 功能由这两个提供。

## 刷之前必须先做

1. 备份原厂 boot.img，并确认备份文件能读出来、大小正常，
   且自己知道怎么用 fastboot 把它刷回去。
   没有可用的原厂 boot 备份，就不要开始。
2. 确认手机电量充足，数据已有备份。
3. 确认当前已解锁 / 已 root 的刷机环境能进 recovery 或 fastboot，
   出问题时有路可退。
4. 记下当前版本号和内核字符串，刷完后逐项对比。

## 一个必须先定下来的点：CONFIG_CFS_BANDWIDTH

原厂 `android16-6.12` 的 `gki_defconfig` 里 `CONFIG_CFS_BANDWIDTH`
本来就是 `=y`，本构建按 Droidspaces 文档的通用清单把它关掉了。
关掉它和打开它一样，都是相对原厂 ABI 的改动，理论上都可能让
原厂 vendor 模块拒绝加载。刷机前必须单独决定：

- 按本构建的清单走（已关掉），接受这个 ABI 改动风险；或者
- 改脚本保留原厂 `=y` 再重新构建一版，ABI 与原厂一致，
  代价是 Droidspaces 文档清单里这一项就不达标（`--cpus` 反而能用）。

在用户亲口定下来之前，不要刷机。

## 风险（实话）

- 刷内核有 bootloop（无限重启 / 卡开机画面）风险。
  这是 GKI + IPC 配置 + kABI 补丁组合本身的风险，文档里明确写了
  补丁不对或多开了 `CONFIG_CFS_BANDWIDTH` / `CONFIG_CGROUP_PIDS`
  就会这样；本构建已按文档避开这两项，但“构建成功”不等于
  “在这台真机上一定能开机”。
- 系统 OTA 更新会把改过的内核覆盖回原厂，Droidspaces 会再次
  报“内核不支持”，需要重新刷（且新版原厂内核未必还匹配本包）。
- 刷机可能影响保修、支付类应用和系统完整性校验，自行承担。

## 刷机步骤（待用户单独确认后才执行，草稿）

1. 把 Actions artifact 里的 `droidspaces-neo8-kernel-6.12-AK3.zip`
   传到手机。
2. 在 recovery 里刷入该 zip（或按当时 recovery 的常规方式）。
   不要同时刷其他内核、模块或 dtb 包。
3. 重启后先看能不能正常开机、进系统，再打开 Droidspaces，
   走 设置 > Requirements > Check Requirements，
   must have 全过才算这一步成了。
4. 如开不了机：进 fastboot/recovery，把备份的原厂 boot.img
   刷回去，恢复到刷机前状态，再报当时的现象（卡在哪一步、
   有没有报错），不要反复刷同一个包。

## 刷完后要回传核对的信息

- 刷后内核字符串、Droidspaces Requirements 截图或逐项结果
- 是否正常开机、有无异常重启、Wi-Fi/基带是否正常
