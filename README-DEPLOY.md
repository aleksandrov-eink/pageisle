# 部署说明

部署流程已经统一写在 [RELEASING.md](RELEASING.md)。

要点：

- 站点由 GitHub Actions（`.github/workflows/pages.yml`）构建与发布，**不要手工上传 `_site/`**，也不要把构建产物或固件二进制提交到 git。
- Settings → Pages → Build and deployment 的 Source 必须是 **GitHub Actions**。
- push 到 `main` 会自动执行 `fetch_assets → build_site → check_release → deploy-pages`；本地用同样的三个脚本自测：
  ```bash
  python tools/fetch_assets.py
  python tools/build_site.py
  python tools/check_release.py
  ```
- 固件字节、历史归档和回退镜像都在 GitHub Releases；`release.json` 是版本/大小/SHA/回退表/OTA feed 的唯一事实源。
- 内测版（`beta/`）只做手动刷机，不进入 OTA feed；`update.json` 与 `beta/update.json` 是字节一致的正式版镜像。
