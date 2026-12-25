# 发布流程（RELEASING）

本仓库是**站点与发布数据的文本源**；固件字节只存于 GitHub Releases。一次性修改后必须让 `tools/fetch_assets.py → tools/build_site.py → tools/check_release.py` 本地通过，再由 `deploy-pages` 工作流部署。

## 不需要/不应当提交到 git 的东西

- 任何 `.bin`、`.zip`、`.hex`、`.elf`、`.uf2` 固件/归档文件（`check_release.py` 会检查 `git ls-files`，发现即失败）。
- `.asset-cache/`（Release 资产下载缓存）与 `_site/`（构建输出），两者已在 `.gitignore`。
- 单个文件超过 2 MiB 的二进制/图片资产（校验器同样会拦截）。

## 发布一个新正式版（例如 1.16.7x）

1. **先产出镜像并校验**（在固件工程中完成）：得到应用镜像（如 `Read_Pico.bin`，同一字节复制为 `Pico-update.bin`）以及 `bootloader.bin`、`partitions.bin`、`ota_data_initial.bin` 等整包分段。记录每个文件的字节数与 SHA-256。
2. **创建 GitHub Release 并上传资产**（网页或 API 均可）：
   - tag：`v<版本>`（正式版）或 `v<版本>-beta`（内测版，必须勾选 prerelease）。
   - 文件名与 manifest 引用一致：`firmware.bin`、`bootloader.bin`、`partitions.bin`、`ota_data_initial.bin`；回退镜像用 `Pico-update-<版本>.bin`。
   - 不要修改或覆盖旧版本的 release 资产（它们是各版本归档与校验基线）。
3. **更新 `release.json`**：
   - `assets`：新增 `release_tag`、`asset`、`size`、`sha256` 条目；
   - `stable`（或 `beta`）：`version`、`date`、`manifest_name`、`firmware_asset`、`parts`（路径 + 偏移 + asset）；
   - 正式版同步更新 `stable.feed`：`version`、`minimum_base_version`、`url`（必须是 `https://aleksandrov-eink.github.io/pageisle/downloads/Pico-update-<版本>.bin`）、`size`、`sha256`、`notes`（UTF-8 不超过 383 字节，固件解析器上限 384 字节）；旧正式版若要进回退表，加入 `rollback_downloads` 并在同一 Release 上传 `Pico-update-<版本>.bin`。
4. **更新文本源**：
   - `docs/stable/`（或 `docs/beta/`）三份文档写清本版版本/大小/SHA/变更；
   - `site/index.html`（或 `site/beta/index.html`）顶部元数据表、页脚、下载卡与回退表与 `release.json` 保持一致；
   - 历史宣传块只保留真实历史或删除，不放在当前版本信息里冒充现状。
5. **本地校验**：
   ```bash
   python tools/fetch_assets.py
   python tools/build_site.py --out _site
   python tools/check_release.py
   ```
6. **提交并推送**：push 到 `main` 后 `validate-release` 与 `deploy-pages` 自动运行；Pages 发布源必须是 **GitHub Actions**（Settings → Pages → Build and deployment: GitHub Actions）。等待工作流部署完成，再线上抽查：
   - `https://aleksandrov-eink.github.io/pageisle/` 与 `beta/` 的版本/大小/SHA 显示；
   - `update.json` 与 `beta/update.json` 字节一致；
   - Release 资产可下载且 SHA 与 `release.json` 一致；
   - 旧回退链接、旧归档链接仍 200。
   首次切换时 CDN 可能要等 1–3 分钟。

## 内测版与正式版

- 内测版（`beta` 通道）：Release 标 prerelease，**不进 OTA feed**；只更新 `docs/beta/`、`site/beta/` 与 `release.json.beta`。`beta/update.json` 仍是正式版 feed 的备用镜像，不代表内测通道。
- 正式版（`stable` 通道）：更新 `stable.feed` 后根 `update.json` 与 `beta/update.json` 自动重写为字节一致的正式版 feed。
- 历史回退包与 Metalio 站点等旧 URL 资源放在 `site-assets-*` 归档 Release 中，由 `release.json.legacy_archive` 描述；构建时逐文件还原到原路径并校验 SHA-256。新增这类历史文件时同时更新 `legacy_archive.files`。

## 修订记录与历史清理

- 发布必须满足 `check_release.py` 全部断言；任何一项失败都不能合并/发布。
- 本仓库当前提交历史已整理为只包含文本源、配置与工具；`v1.16.73`、`v1.16.80-beta` 等 tag 仍指向旧提交时请在梳理 tag 后指向本历史的对应提交；**旧版本源码/镜像均以 Release 资产为准**。
- 每次发布完成后在 PR/提交说明里写清楚：构建结果、资产 SHA、`check_release.py` 输出；未做真机验证时不要写“已验证/已修复”。

## 事实源规则（不可违反）

- 版本号、大小、SHA、回退列表、OTA feed、**唯一事实源**是 `release.json`；页面/文档/清单若与它冲突，以它为准并由 CI 拦截。
- 不手改 `_site/`，不把 `_site/` 或任何固件二进制提交进 git。
- 不提交来源不明的二进制；不把内测版写进 OTA feed；不把 `update.json` 指向未经验证的资产。
- 替换/删除已发布资产的旧标签属于破坏性操作：只能新增资产或用新 tag，旧归档必须保留可追溯。
