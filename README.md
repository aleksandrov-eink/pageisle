# 页屿 PageIsle · 固件 / 刷机站 / 源码 / 指南

这是页屿 PageIsle（RDP-G01-W · ESP32-S3 · 16 MB flash）的**唯一仓库**，同时承担：

- **刷机站**：本仓库根目录就是 GitHub Pages 站点，浏览器打开
  <https://aleksandrov-eink.github.io/pageisle/> 可直接用 Web Serial 刷机（Chrome / Edge 89+）。
- **正式版下载**：TF 卡升级镜像、完整交接包、全部源码与中文指南都在 `downloads/`。
- **版本与校验**：以本仓库 `firmware/SHA256SUMS.txt` 与本文件记录的 sha256 为准。

## 当前正式版

- **页屿系统 1.16.73**（2026-12-18），上游 kiikoread 0.3.3-rc99 应用层定制
- 应用镜像：`4,087,408` 字节，ota_0 余量 `106,896` 字节（约 2.55%）
- sha256：`5e816ad219b99e485a756fcdfd1b8fdcfa5216ad028a9220ced38d5a5f81882e`
- 固件文件：`firmware/Pico-update.bin`（TF 卡升级）；`firmware/firmware.bin` 等为 USB 整包分段
- 升级指南：`downloads/改版日志与刷机指南.md`；功能与设置：`downloads/使用说明.txt`

## 本轮更新（1.16.72 → 1.16.73）

- **在线 OTA 改用页屿更新源**：联网 OTA 改为检查页屿 `update.json`（主）与 `beta/update.json`（备用），
  固件下载地址限定为页屿 `downloads/` 目录下的单个 `Pico-update-<版本>.bin`，保留 HTTPS 与全文件 SHA-256 校验。
  1.16.73 及以后固件可在线发现并安装页屿新版本；1.16.72 及更早固件内置的是上游清单，仍需网页 / TF 卡升级。
- 站点新增 `update.json` 与 `beta/update.json`（当前均指向 1.16.73）；分区表 / bootloader / OTA 布局未改，
  书、设置与阅读记录保留。

## 仓库目录

```
index.html                刷机站首页（纯静态，esp-web-tools 已内置）
firmware/                 固件与 ESP Web Tools manifest、SHA256SUMS
downloads/                源码包、完整交接包、TF 卡镜像、中文指南、历史归档
docs/                     使用说明、刷机指南、变更清单（站点内副本）
assets/ promo 图           站点宣传图
web-flasher/              内置的 esp-web-tools 静态资源（不依赖 CDN）
beta/                     隐藏内测通道（5 次点击标志可见）
```

## TF 卡本地升级（推荐）

1. 把 `downloads/Pico-update-1.16.73.bin` 复制到 TF 卡根目录（FAT32）。
2. 设备开机后在「设置 → 升级和恢复」里选择本地升级/从 TF 卡升级（不同版本菜单名略有差异）。
3. 升级只写应用镜像分区，书、设置与阅读记录保留；若设备提示“与当前版本相同”而拒绝（上游应用版本号仍为
   0.3.3-rc99，属固件既有同版本检查），请改用首页的浏览器一键刷机或完整交接包里的全量镜像。

## 源码构建

- 工具链：**ESP-IDF v6.1**，目标 `esp32s3`。
- 解压 `downloads/PageIsle-1.15.77-source.zip`，在工程根目录执行：
  ```
  idf.py set-target esp32s3
  idf.py build
  ```
- 产物：`build/Read_Pico.bin`（应用镜像）、`build/bootloader/bootloader.bin`、`build/partition_table/partitions.bin`。
- 分区表、引导程序与 OTA 元数据布局与上游 kiikoread 官方一致，未改动。

## 版本历史与说明

- 1.16.73：在线 OTA 改用页屿更新源（update.json / beta/update.json、downloads 白名单），1.16.71/1.16.72 深色防褪色与设置切页清残影延续（正式版）。
- 1.16.72：深色模式静置 10 分钟整屏 GC16 防褪色、设置界面切换压黑清残影（正式版）。
- 1.16.70：阅读设置三页签、题头与脚注、首页与全屏阅读、审计修复（正式版）。
- 1.16.13：标点禁则、英文连字符断词、全刷默认 8 页、坚果云同步修复、闹钟待办可靠化。
- 1.16.12：标点禁则与英文断词、全刷按页数、待办/闹钟保存失败修复（关机闹钟仍响）。
- 1.16.11：USB 传书后缺字、阅读退出后底栏残字、首页强刷开关不生效。
- 1.16.10：坚果云同步加固 9 条、阅读线粗细 1–4 px。
- 1.15.77：蓝牙翻页器兼容性补丁（Legacy 配对失败后 LE Secure Connections 重试、无名 BLE 设备可见、配对提示与日志）。
- 1.15.72：竖排阅读设置重启/深睡唤醒后丢失修复。
- 1.15.71：蓝牙翻页器连接修复（BLE HID 配对/连接、明文回退、状态显示、`blept:` 日志）。
- 1.15.70：文字残影低闪微调（每页纯白像素补推 + 翻页表黑→白补白相；+44ms/页；无新增整屏闪）。
- 1.15.69：蓝牙 BLE 翻页器修复（P0）、水波·高清残影优化、横屏图文并排（P2）。
- 1.15.53：封面诊断/放宽解码 + 页面内存策略 Phase1。
- 更早版本与逐项改动见 `downloads/改版日志与刷机指南.md` 与 `downloads/变更清单-从原始版到最终版.md`。

## 回滚

- `downloads/` 保留站点回退表里的 5 个 TF 卡升级镜像：`Pico-update-1.16.72.bin`、`Pico-update-1.16.70.bin`、
  `Pico-update-1.16.13.bin`、`Pico-update-1.16.7.bin`、`Pico-update-1.15.77.bin`；完整交接包与源码包
  保留 `PageIsle-1.15.77-handover.zip` / `PageIsle-1.15.77-source.zip` 历史归档。
- 回滚只需重刷应用镜像，分区表/bootloader/OTA 布局未变；若 TF 同版本检查拒绝，请用浏览器一键刷机
  或完整交接包里的全量镜像。

## 许可与致谢

- 固件基于 **kiikoread 0.3.3-rc99**（并移植了上游 rc100–rc103 的部分功能）做应用层定制，
  按其原有许可发布；仓库内保留上游许可与第三方声明（`THIRD_PARTY_NOTICES.md`）。
- 刷机能力来自 [esp-web-tools](https://github.com/esphome/esp-web-tools) 与 esptool-js
  （© Espressif Systems，Apache-2.0），已内置在本仓库。
- 图标来自 Lucide（ISC）。
- 每次发布只做过编译/validate/静态分析；没有真机测试记录被当作已验证结论。

> 本仓库的固件为个人定制版本，刷机有风险；请确认设备型号并优先使用 TF 卡升级或浏览器一键刷机。所有校验值都是本仓库构建产物。
