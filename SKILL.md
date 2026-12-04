---
name: qs-greeting-card
description: 制作单文件、离线可开的电子贺卡：折叠互动卡、3D 纸雕浮雕卡、静态信封火漆卡，覆盖圣诞、生日、新年、感谢、纪念日与通用祝福。支持从十款预设封面挑选、把用户上传的照片或画作做成封面、按自然语言描述定制封面，可选配背景音乐。当用户要做贺卡、电子卡、祝福卡、生日卡、圣诞卡、新年卡、感谢卡、纪念卡，或想把自己的照片、插画、画作做成带内页祝福的卡片，或询问封面定制、卡片配乐时使用；即使用户没提互动、3D、纸雕或离线单文件，也按本 Skill 执行。
---

# qs-greeting-card

做一张拿到手就能双击打开的贺卡：封面 + 内页祝福 + 可选音乐，全部打包进**一个 HTML 文件**，无 CDN、无服务器依赖、`file://` 离线可开。支持三类引擎：静态卡（信封、火漆、拆信、贴纸/文字装饰）、折叠互动卡（烫金/厚涂反光、手写内页、局部点按互动）、3D 纸雕卡（多层浮雕、翻页、音乐）。

## 开工先定位

- 本 `SKILL.md` 所在目录即 Skill 根目录，脚本、清单、素材都从这里解析。执行构建前先确认根目录真实路径，不要假定当前工作目录就是 Skill 根。
- 本 Skill 只交付静态贺卡，不接账号、数据库、发件箱或定时送达；边界见 [references/delivery-license.md](references/delivery-license.md)。

## 统一字体（固定默认）

- 所有引擎（interactive / paper / static）与所有预设的 Agent 渲染文本，统一使用 **Ma Shan Zheng（马善政毛笔楷书）**：标题、称呼、正文、落款、按钮/提示等全部覆盖；中英文混排优先该字体，缺字才走明确指定的中文系统字体回退。
- 这是固定默认：不再向用户询问字体，CLI 也不新增字体参数。
- 封面图片内已经烘焙进去的文字除外，不重绘。
- 字体文件与真实 OFL 许可由引擎侧放入 `assets/fonts/` 与 `assets/licenses/`，随每个 HTML 内嵌，无 CDN、`file://` 离线可开。

## 工作流

### 1. 收集称呼、正文、落款

从用户原话里提取三样：称呼（`--to`）、正文（`--message`）、落款（`--from`）。

- **缺项最多集中问一轮**：把缺的称呼、正文、落款、是否配乐合并成一条消息一次问完，不搞一问一答。
- 用户可以自己填；只给关键词或心意时，Agent 直接按合理文案补齐，不再单独回一轮确认。
- **保留用户原文**：不擅自润色、改写或替用户改称呼；换行按用户给的保留。用户说“随便 / 你看着办”时称呼和落款留空，不编造名字。
- 问过一轮后不再反复追问；剩下的用合理默认直接做，并在交付时说明你替用户选了什么。

### 2. 确定封面方式

封面有三种来源，按用户意图直接走对应路径；**只在用户不会用、主动问用法或帮助时，才把三种方式介绍一遍**，用户已经说清要什么就直接做。

1. **预设封面**：从十款预设里挑。先读 `assets/presets/manifest.json`，需要给用户展示候选时打开预览拼图（`assets/presets/preview.jpg` 或 `preview.webp`）。预设顺序、场合与默认引擎见 [references/presets.md](references/presets.md)。
2. **用户上传照片或画作**：Agent 先看画面内容、笔触和配色，据此选合适的装饰和互动效果；需要的引擎与脚本默认不同时，显式传 `--engine`。选法见 [references/build-contract.md](references/build-contract.md) 的「引擎与封面选择」。
3. **自然语言定制封面**：
   - 环境具备生图能力：先生成封面候选给用户看，**必须等用户确认封面后，才进入完整卡制作**；未确认前不要构建成品卡。
   - 环境没有生图能力：明确说明当前做不了定制封面，引导用户改用预设或上传一张图片，不要假装生成了封面。

### 3. 选预设与场合

- 预设顺序固定为：`winter-moonlight`、`forest-letter`、`gift-atelier`、`snow-town`、`lantern-light`、`cute-birthday`、`new-year`、`thank-you`、`anniversary`、`general`。
- 前四款是圣诞优先；`lantern-light` 也是圣诞，`cute-birthday` 是生日。场合与默认引擎、内置曲 id 对照见 [references/presets.md](references/presets.md)。
- 选预设以 `assets/presets/manifest.json` 为准：清单里的 `cover`、`audio`、`description` 等字段相对 Skill 根目录解析。清单缺项或路径失效时，停下来核对，不要编造素材路径。

### 4. 音乐（可选）

- 不传音频、不传曲 id 时，按预设场合自动配一首内置背景曲；内置曲是**原创程序化短循环**，不是原仓库曲目，不要说成既有歌曲。
- 用户发来音频文件：用本机 ffmpeg 真实完成裁剪、淡入淡出、音量调整后内嵌；参数与处理方式见 [references/build-contract.md](references/build-contract.md) 的「音频处理」。用户没要求改音乐就直接内嵌，不替用户下载或挑歌；换入音乐前确认用户有权使用。
- 音乐在第一次翻开卡片后淡入循环播放，页面上有音乐控制（播放/静音）按钮。用户明确不要音乐时，显式传 `--no-music`，脚本跳过 BGM/SFX 内嵌并去掉音乐控件。

### 5. 构建

在用户工作区输出成品 HTML，命令契约固定如下（参数顺序可调整，参数名不得改动）：

```bash
python3 <SKILL_ROOT>/scripts/build_card.py \
  --preset <id> --output <card.html> \
  [--to <称呼>] [--message <正文原文>] [--from <落款>] \
  [--cover <图片路径>] [--audio <音频路径>] [--music-id <场合曲id>] \
  [--engine auto|interactive|paper|static] [--no-music] \
  [--audio-start 秒] [--audio-duration 秒] [--fade-in 秒] [--fade-out 秒] [--volume 0到1]
```

- 除 `--output` 落在用户工作区外，封面、音频等素材相对路径都从 Skill 根目录解析。
- 称呼、正文、落款等任意用户文案，用参数数组传给脚本，不要拼进 shell 命令行；正文原文照传，保留换行。
- 完整参数语义、引擎路由、音频参数边界见 [references/build-contract.md](references/build-contract.md)。

### 6. 交付前检查

每次出卡都要过一遍：

1. **生成检查**：构建命令返回成功；若 `scripts/validate_card.py` 存在，用它跑离线结构检查：无外链、无 `fetch`/`XMLHttpRequest` 读本地文件、图片/字体/JS/CSS/音乐/SFX 全部内嵌、关键祝福文本在成品里。
2. **浏览器验证（环境允许时）**：打开成品 HTML，依次看封面、翻开动作、拖拽/翻转、内页文字（含 Ma Shan Zheng 字体命中，未回退到默认无衬线）、音乐控制按钮；再用窄屏宽度复查一遍内页可读性。环境不具备浏览器时，如实说明未能预览，不要声称已验证。
3. 检查发现裂图、外链、祝福文本缺失或音乐控件异常，先修复再交付，不把未验证的卡交出去。

### 7. 交付

- **豆包工作中（全局规则）**：每张最终贺卡都同时交付发布链接和 HTML 源文件——按 [references/delivery-license.md](references/delivery-license.md) 的流程发布，先用 `present_files` 交付 `online_url`，再交付最终 `.html`，回复正文不重复贴链接。测试卡不发布。
- **其他 Agent 环境**：只交付最终 HTML 文件，不发布、不上线。
- **不得为了测试擅自公开测试卡**；测试产物只留在本地工作区，验证完即清理。

## 许可与使用范围

- 成品随包保留实际随附素材与字体的许可与署名：PolyForm Noncommercial 1.0.0（源码与美术）、MIT（interactive 示例与 three.js）、OFL（统一默认 Ma Shan Zheng；上游 vendor 保留 Caveat、Long Cang 及其 OFL 署名）；当前未捆绑 CC0 素材，若后续加入 CC0 内容，同样保留其许可与署名。本 Skill 产物仅限个人、学习及其他非商业场景使用，**不得宣称可商用**，不删除或改写 NOTICE/LICENSE 署名。
- 从原仓库保留的只有静态贺卡体验：信封、火漆、拆信、贴纸/文字装饰、可选音乐。Cloudflare 账号、D1/R2 存储、发件箱、访问统计、服务端定时送达等功能一律不实现、不引导配置。明细见 [references/delivery-license.md](references/delivery-license.md)。

## 参考文件索引（单层直达）

- [references/presets.md](references/presets.md)：十款预设清单、场合、默认引擎、内置曲 id 映射，以及何时读清单和预览拼图。
- [references/build-contract.md](references/build-contract.md)：CLI 参数详解、引擎与封面选择规则、音频 ffmpeg 处理、离线检查与浏览器验证清单。
- [references/delivery-license.md](references/delivery-license.md)：双环境交付与 lark-cli 发布流程、异步状态判断、许可署名边界、禁止移植的服务端功能。
