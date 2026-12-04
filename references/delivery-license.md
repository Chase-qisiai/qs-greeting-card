# 交付、发布与许可边界

## 何时读本文件

- 决定是否发布、执行 lark-cli 上线、处理许可署名，或判断某个功能该不该实现时读本文件。
- 构建参数与检查清单见 [build-contract.md](build-contract.md)；预设与场合见 [presets.md](presets.md)。

## 双环境交付规则

### 豆包工作中

**每张最终贺卡都必须同时交付可访问发布链接和 HTML 源文件**，这是本 Skill 的全局规则，不因用户本次没提链接而省略：先按本文件流程发布，再用 `present_files` 分别交付 `online_url` 与最终 `.html`。只有验证用的测试卡留在本地、不发布。

1. 先在本地完成构建与检查，确认最终 `.html` 在产物目录中。
2. 发布（规则与 html Skill 一致）：
   - 路径只接受相对当前目录：先 `cd` 到产物目录，`cd` 和 `lark-cli` 写在同一条命令里；不要传绝对路径。
   - 首发：`lark-cli apps +deploy --file-path ./<file>.html`；复发到同一应用时带上次返回的 `--app-id app_xxx`。
   - 判断成败看返回 JSON 的 `ok` 字段，不看 exit code；`error.hint` 一般给出正确改法。
3. 异步状态判断：
   - 发布单受理后命令可能立即返回、不原地等待：发布中返回 `data.release_id` + `data.poll_hint`，同步完成才直接返回 `data.online_url`。
   - 用 `lark-cli apps +release-get --app-id <app_id> --release-id <release_id>` 轮询，到 `status=finished` 再读 `online_url`；间隔 ≥3 秒，整体上限约 5 分钟；超时未完成就停下，报告当前 status 和 release_id。
   - 命令被转到后台、或返回「发布任务已存在」时，先等后台任务结束或用 `+release-get` 查询，**不要重复 `+deploy`**。
4. 交付：`present_files` 分两次交付——先交付 `online_url`，再交付最终 `.html`；回复正文不重复贴链接（含 `doubao.link` / `feishu.link` / 临时 CDN 地址）。发布确认成功后不再用浏览器或脚本访问链接复查。
5. 体积限制：单个 `.html` ≤ 20 MiB；超限先压缩封面/音频再发布。

### 其他 Agent 环境

- 只交付最终 HTML 文件，不发布、不上线、不生成可访问链接。
- 成品是单文件自包含产物，对方拿到后双击即可在浏览器离线打开。

### 测试卡纪律

- 不得为了测试擅自公开测试卡；验证用的卡片只留在本地工作区，验证完清理临时产物。
- 不把未完成、占位或示例内容发布成可访问链接。

## 许可与署名

- 本 Skill 融合自三个源码项目，随成品保留各自许可与署名：PolyForm Noncommercial 1.0.0（christmas-cards / 3d-card-master 源码与美术）、MIT（interactive 示例与 three.js）。字体按 SIL OFL 1.1 保留署名：当前统一默认字体 Ma Shan Zheng（马善政毛笔楷书，Google Fonts OFL 1.1）；上游 vendor 仍保留 Caveat（interactive，拉丁手写）、Long Cang（paper，中文手写）及其 OFL 许可与 NOTICE，未删除。当前未捆绑 CC0（公有领域）素材；若后续使用 CC0 素材，同样保留其许可与署名。原始 LICENSE / NOTICE 文件在 `assets/` 与 `vendor/` 内，交付时不删除、不改写署名。
- **使用范围仅限个人、学习及其他非商业场景**：禁止商业使用、商业产品集成、广告和品牌项目；向用户或成品说明中**不得宣称可商用**。
- 用户换入自己的照片、画作、音乐前，确认用户有权使用；不抓取参考站点的插画、字体或代码。
- 内置背景曲为原创程序化合成短循环；原仓库的翻卡/贴纸 SFX 来源说明随许可保留。

## 明确不实现的服务端功能

以下功能来自原在线贺卡站点，本 Skill 只做静态单文件，**一律不搬、不引导配置**：

- Cloudflare 账号登录、Wrangler 部署、Workers 托管；
- D1 数据库、R2 存储桶及任何服务端存储；
- 发件箱（outbox）、一封信一链接的服务端生成与收件人体系；
- 访问统计（Umami 或其他分析脚本）；
- 服务端定时送达、到期前内容保密等需要后端排期的能力。

本 Skill 静态实现的范围仅限：信封、火漆盖印、拆信动画、贴纸/文字装饰、内页祝福排版，以及可选的内嵌背景音乐与音效。
