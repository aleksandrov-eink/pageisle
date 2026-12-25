# 页屿 PageIsle

页屿 PageIsle 是面向 **RDP-G01-W 墨水屏阅读器（ESP32-S3 · 16 MB flash · 684×1216）** 的定制固件项目，基于上游 **kiikoread 0.3.3-rc99** 做应用层定制（并移植了部分 rc100–rc103 功能）。

- 刷机站（正式版）：<https://aleksandrov-eink.github.io/pageisle/>
- 内测通道（仅网页手动刷机）：<https://aleksandrov-eink.github.io/pageisle/beta/>
- 全部版本与资产：<https://github.com/aleksandrov-eink/pageisle/releases>
- 完整变更记录：[docs/stable/改版日志与刷机指南.md](docs/stable/改版日志与刷机指南.md)、[docs/stable/变更清单-从原始版到最终版.md](docs/stable/变更清单-从原始版到最终版.md)

## 当前版本

| 通道 | 版本 | 日期 | 应用镜像 | SHA-256（前 12 位） | 发布 |
|---|---|---|---|---|---|
| 正式版 | **1.16.73** | 2026-12-18 | 4,087,408 B | `5e816ad219b9` | [v1.16.73](https://github.com/aleksandrov-eink/pageisle/releases/tag/v1.16.73) |
| 内测版 | **1.16.80** | 2026-12-25 | 4,172,432 B | `b5f714815666` | [v1.16.80-beta](https://github.com/aleksandrov-eink/pageisle/releases/tag/v1.16.80-beta) |

**唯一事实源是 [release.json](release.json)**：版本号、镜像大小、SHA-256、各分区偏移、回退列表、OTA feed 与历史资产索引都以它为准。页面中展示的版本/校验值若与它不一致，以 `release.json` 与 `tools/check_release.py` 的校验结果为准。

## 这个仓库里有什么

```
release.json          版本、哈希、回退表、feed 与历史资产的唯一事实源
site/                 站点原始 HTML/CSS/图片/内置 esp-web-tools（不含固件字节）
docs/stable/          正式版文档（使用说明、改版日志、变更清单）
docs/beta/            内测版文档
tools/fetch_assets.py 从 GitHub Releases 下载固件等资产并校验 size + sha256
tools/build_site.py   由 site/ docs/ release.json + 资产缓存生成 _site/
tools/check_release.py 校验 release.json、构建结果、链接与仓库卫生
.github/workflows/    validate-release（push/PR）与 deploy-pages（main → Actions Pages）
RELEASING.md          发布流程与硬性约束
THIRD_PARTY_NOTICES.md 第三方组件与数据来源
```

**固件二进制、历史固件、源码归档不保存在提交历史里**，而是作为 GitHub Release Assets 保存：

- `v1.16.73`、`v1.16.72`、`v1.16.70`、`v1.16.13`、`v1.16.7`、`v1.15.77`：各版本镜像/整包分段。
- `v1.16.80-beta`：当前内测版整包分段（仅内测）。
- `site-assets-20261225`：刷机站历史资源归档（旧回退镜像、1.15.77 交接包/源码包、Metalio 站点固件等）；Pages 构建时会把其中文件还原到站点原来的 URL 路径，保证旧下载与旧 OTA 链接继续可用。
- `pico-dict-1.16.77`：词典 TF 卡数据包（预发布，不是固件版本）。

## 构建与本地校验

站点不是手工上传的：每次 push 到 `main`，`deploy-pages` 工作流会执行
`fetch_assets → build_site → check_release → upload-pages-artifact → deploy-pages`，
Pages 的发布源设置为 **GitHub Actions**（不再从分支目录发布）。

本地需要 Python 3.10+：

```bash
python tools/fetch_assets.py    # 首次会把 Release 资产下载到 .asset-cache/
python tools/build_site.py      # 生成 _site/（未跟踪）
python tools/check_release.py   # 版本/哈希/feed/链接/git 卫生检查
```

Windows 下可使用 `C:\dshb\pyenv-idf\Scripts\python.exe -X utf8`；`.asset-cache/` 与 `_site/` 已加入 `.gitignore`。

## 在线 OTA 与内测通道

- **OTA 只推正式版**：站点根 `update.json` 与 `beta/update.json` 是字节相同的镜像（都由 `release.json` 的 `stable.feed` 生成），指向 `downloads/Pico-update-<正式版>.bin`。
- 1.16.73 及以后固件内置页屿更新源；1.16.72 及更早固件内置的是上游清单，不会发现页屿版本，需要网页一键刷机或 TF 卡升级到 1.16.73+。
- 内测版（当前 1.16.80）**不进入 OTA feed**，只能通过内测页面手动刷机；验证通过后随下一次正式版发布进入站点与 OTA。
- 回退表与 `downloads/Pico-update-*.bin` 由 `release.json` 的 `rollback_downloads` 与构建脚本生成。

## 版本历史（摘要）

- 1.16.80（内测）：繁体界面缺字/黑框修复（TTF 缺字逐字回退内置字形）、词典生词本与字幕例句扩充。
- 1.16.73：在线 OTA 改用页屿更新源（`update.json` / `beta/update.json`、`downloads/` 白名单）。
- 1.16.72：深色模式静置 10 分钟整屏 GC16 防褪色、设置界面切换压黑清残影。
- 1.16.70：阅读设置三页签、题头与脚注、首页与全屏阅读、审计修复收尾。
- 1.16.13：标点禁则、英文连字符断词、全刷默认 8 页、坚果云同步修复、闹钟待办可靠化。
- 1.15.77：蓝牙翻页器兼容性补丁。

更早版本与逐项改动见 [docs/stable/改版日志与刷机指南.md](docs/stable/改版日志与刷机指南.md)。

## 回退

`release.json` 的 `rollback_downloads` 列出站点回退表的 5 个镜像（1.16.72、1.16.70、1.16.13、1.16.7、1.15.77），构建时从 Release 资产复制到 `downloads/`。回退只重刷应用镜像，分区表、bootloader 与 OTA 元数据布局未改。

## 许可与边界

- 本仓库的站点、构建脚本与文档：原创部分按 **MIT** 发布（见 [LICENSE](LICENSE)）；文档按 **CC BY 4.0**，除非另有说明。`LICENSES/` 内附第三方许可原文。
- **固件镜像不是从零编写的独立实现**：它基于上游 **kiikoread 0.3.3-rc99**（Apache-2.0）做应用层定制并移植上游部分功能，同时使用 ESP-IDF（Apache-2.0）、ESP Web Tools/esptool-js（Apache-2.0）、Lucide（ISC）、Noto/思源与霞鹜文楷等字体（OFL-1.1）以及 ECDICT 词典数据（MIT，其内含 CC-CEDICT 等第三方来源，按原许可见 THIRD_PARTY_NOTICES.md）。**不声称对整个固件拥有排他性版权**；第三方作品的许可义务独立适用。
- 发布只做过构建/字节校验/线上校验；除真机用户反馈外，不把「本地验证通过」当作真机已验证。刷机有风险，请自行确认设备型号与镜像校验值。
