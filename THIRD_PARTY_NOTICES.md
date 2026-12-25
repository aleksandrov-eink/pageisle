# 第三方组件与数据来源（THIRD PARTY NOTICES）

本仓库与页屿 PageIsle 固件镜像使用了以下第三方项目/数据。各项目版权归原作者所有，许可原文见各项目仓库与 `LICENSES/` 目录；固件镜像继承上游 **kiikoread** 项目（Apache-2.0）及其第三方依赖的许可要求。

## 固件与运行时

| 组件 | 用途 | 许可 | 来源 |
|---|---|---|---|
| kiikoread（上游固件 0.3.3-rc99 及其派生） | 页屿固件的基础 | Apache-2.0（上游附带声明） | 上游项目 |
| ESP-IDF v6.1 / ESP32-S3 工具链 | 固件构建与 SDK | Apache-2.0 | <https://github.com/espressif/esp-idf> |
| FreeRTOS / littlefs / FatFs / 其它 ESP-IDF 组件 | 运行时 | 各自原许可（随 ESP-IDF） | ESP-IDF |
| stb_truetype（stb 库） | 字体光栅化 | MIT / Public Domain | <https://github.com/nothings/stb> |
| Noto Sans SC（思源黑体）子集、ui-hanzi 字形位图、霞鹜文楷（LXGW WenKai / GB Screen） | 内置及可选界面字体 | SIL Open Font License 1.1 | Google Noto、<https://github.com/lxgw/LxgwWenKai> |

## 刷机站与工具

| 组件 | 用途 | 许可 | 来源 |
|---|---|---|---|
| ESP Web Tools (`site/web-flasher/install-button.js` 等) | 浏览器一键刷机 | Apache-2.0 | <https://github.com/esphome/esp-web-tools> |
| esptool-js / Web Serial 相关 | 串口烧录 | Apache-2.0 / MIT（随 esp-web-tools 打包） | esp-web-tools |
| Lucide Icons | 站点图标 | ISC | <https://lucide.dev> |
| 字体/图片为站点设计素材（未随仓库附带字体文件） | 站点排版 | 见项目页 | — |

## 词典数据

| 数据 | 用途 | 许可/声明 | 来源 |
|---|---|---|---|
| ECDICT | 英汉词典词条、音标、释义、exchange 等 | MIT（数据内含 CC-CEDICT 等第三方，需按原声明署名） | <https://github.com/skywind3000/ECDICT> |
| OpenSubtitles（OPUS 镜像） | 词典例句（英中字幕句对） | 原始字幕版权归各作者；OPUS 分发受 OpenSubtitles 使用条款约束，仅记录来源与筛选方式 | <https://opus.nlpl.eu/OpenSubtitles-v2018.html> |
| Tatoeba | 备用例句来源 | CC BY 2.0 FR（逐句归属作者） | <https://tatoeba.org> |

> 词典 TF 卡数据包（`pico-dict-*.zip`）为预发布数据资产，随 Release 提供；如对外再分发请保留本文件及上述许可声明。站点构建与本地脚本中的数据不改变其原许可。

## 许可边界

- 本仓库中原创的站点页面、构建/校验脚本与文档按 MIT（见 [LICENSE](LICENSE)）；文档按 CC BY 4.0。
- **固件镜像**不是从零编写的独立实现：它基于上游 kiikoread 0.3.3-rc99 做应用层定制并移植部分上游功能；上游与第三方许可独立适用。不声称对整个固件拥有排他性版权。
- 如发现遗漏或归属错误，请通过仓库 Issue 联系，我们会及时更正。
