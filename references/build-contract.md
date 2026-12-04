# 构建命令契约与检查清单

## 何时读本文件

- 准备执行构建、判断用哪个引擎、处理上传音频、或排查构建/离线检查报错时读本文件。
- 选预设和场合映射见 [presets.md](presets.md)；发布与许可边界见 [delivery-license.md](delivery-license.md)。

## 固定构建命令

```bash
python3 <SKILL_ROOT>/scripts/build_card.py \
  --preset <id> --output <card.html> \
  [--to <称呼>] [--message <正文原文>] [--from <落款>] \
  [--cover <图片路径>] [--audio <音频路径>] [--music-id <场合曲id>] \
  [--engine auto|interactive|paper|static] [--no-music] \
  [--audio-start 秒] [--audio-duration 秒] [--fade-in 秒] [--fade-out 秒] [--volume 0到1]
```

- `<SKILL_ROOT>` 是本 `SKILL.md` 所在目录；脚本固定为 `scripts/build_card.py`。
- `--output` 写到用户工作区；`--cover`、`--audio` 等素材路径若为相对路径，从 Skill 根目录解析。
- 称呼、正文、落款等用户文案一律走参数数组传给脚本（如 `subprocess.run([...])`），不要把文案拼进 shell 命令行，避免引号、换行和特殊字符出错。
- `--message` 传正文原文，换行用 `\n`，不做润色；`--to` 是称呼，`--from` 是落款。

## 参数表

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `--preset <id>` | 是 | 预设 id，取值见 [presets.md](presets.md) 表格 |
| `--output <card.html>` | 是 | 成品 HTML 输出路径，落在用户工作区 |
| `--to <称呼>` | 否 | 内页称呼；留空则不印称呼，不编造名字 |
| `--message <正文原文>` | 否 | 内页正文，保留原文与换行；留空用预设默认文案 |
| `--from <落款>` | 否 | 落款；留空不印落款 |
| `--cover <图片路径>` | 否 | 用户上传的照片/画作封面；传入后由 Agent 按画面选装饰，引擎需要偏离默认时显式传 `--engine` |
| `--audio <音频路径>` | 否 | 用户上传的背景音乐文件；与 `--music-id` 二选一，上传音频优先 |
| `--music-id <场合曲id>` | 否 | 内置曲 id：`christmas` / `birthday` / `new-year` / `thank-you` / `anniversary` / `general`；不传则按场合自动选 |
| `--engine auto\|interactive\|paper\|static` | 否 | 默认 `auto`。脚本 `auto` 只按场合分支（christmas→static、new-year→paper、其余→interactive），不读取封面画面；按画面选引擎是 Agent 侧判断，结果落到具体引擎时显式传参 |
| `--no-music` | 否 | 显式传入时跳过背景音乐与 SFX 内嵌、去掉音乐控件；默认未指定则按场合自动配内置曲 |
| `--audio-start 秒` | 否 | 上传音频裁剪起点（秒），ffmpeg 真实裁剪 |
| `--audio-duration 秒` | 否 | 裁剪后时长（秒） |
| `--fade-in 秒` | 否 | 淡入时长（秒） |
| `--fade-out 秒` | 否 | 淡出时长（秒） |
| `--volume 0到1` | 否 | 输出音量，0 到 1 之间 |

## 引擎与封面选择

`--engine` 取值与适用画面：

| 引擎 | 体验 | 适用 |
| --- | --- | --- |
| `static` | 静态美术封面 + 信封、火漆、拆信、贴纸/文字装饰；无 WebGL 依赖 | 圣诞四款静态预设；平面装饰场景 |
| `interactive` | 折叠卡：封面随视角晃动，烫金/厚涂反光，手写内页，可翻面，局部点按互动（发光、摆动、飘雪、爱心、星火等） | 用户上传照片/画作；`lantern-light`、`cute-birthday` 类 |
| `paper` | 3D 纸雕：多层浮雕、翻页弯曲、烫金与光影，翻开后音乐淡入 | `new-year` 类纸雕场合；需要分层立体感时 |
| `auto` | 脚本默认路由：只按场合分支，christmas→`static`、new-year→`paper`、其余→`interactive`，不读封面画面 | 不确定场合对应哪款时使用；需要按画面/素材类型选效果时，按下述 Agent 判断顺序落到具体引擎显式传参 |

上传封面后，**Agent 侧**的判断顺序（判断结果与默认不同时显式传 `--engine`）：

1. **看笔触质感**：油画/水粉/丙烯/厚涂水彩 → `interactive` 厚涂；插画/线稿/字标/平涂设计 → `interactive` 烫金；普通照片 → `interactive` 印刷面。
2. **看场合与氛围**：浪漫、有角色或可点按元素 → `interactive`；要多层纸雕浮雕感 → `paper`；静态装饰画、无互动需求 → `static`。
3. **看画面元素加效果**：冬景/圣诞可配飘雪；爱情/纪念日/婚礼可配爱心；夜景可配星火/萤火；烫金面可配闪光。一两个效果即可，堆多了显乱。
4. 用户没指定引擎且画面难以判断时，保持脚本默认 `auto`（即按场合落到上述引擎），不要强行选 3D；WebGL 不可用时 interactive/paper 仍应降级显示封面与内页祝福。

## 统一字体

- 固定默认字体 **Ma Shan Zheng（马善政毛笔楷书）**，interactive / paper / static 三引擎、所有预设一致；覆盖标题、称呼、正文、落款、按钮/提示等 Agent 渲染文本。中英文混排优先该字体；缺字时才回退到明确指定的中文系统字体。
- 不向用户提供字体选择，CLI 也没有字体参数；封面图片内烘焙的文字不重绘。
- 字体与 OFL 许可由引擎侧落 `assets/fonts/`、`assets/licenses/`，成品内联为 data URL，不联网拉字体。

## 音频处理

- 用户上传音频后，按参数用本机 ffmpeg **真实**完成裁剪、淡入淡出和音量调整，再内嵌进 HTML；不得用占位音轨或假实现。没有修改要求时也直接内嵌原音频。
- 音频格式以脚本支持为准（通常 mp3 / m4a / ogg / wav）；体积偏大时先压缩再内嵌，单文件尽量控制在 20 MiB 以内。
- 内置背景曲是原创程序化短循环，离线内嵌，不联网拉取；翻卡/贴纸等 SFX 随引擎一并内嵌。
- 音乐在第一次翻开卡片后淡入循环，页面保留播放/静音控制。用户未上传音频、未指定 `--music-id` 时，按场合自动加入内置曲；用户明确不要音乐时，显式传 `--no-music`，脚本会跳过 BGM/SFX 内嵌并去掉音乐控件；不替用户下载或挑歌。

## 离线结构检查

成品必须是一个完全内嵌的 HTML：图片、字体、JS、CSS、音乐、SFX 全部内联；无 CDN、无服务器、无 `fetch` / `XMLHttpRequest` 读本地文件、无 `file://` 跨域依赖，双击离线可开。

- 若 `scripts/validate_card.py` 存在，生成后运行它检查：外链资源、本地数据读取、资源内嵌完整性、关键祝福文本是否在成品中。
- 没有校验脚本时，自行对成品 HTML 做静态检查：搜索 `http://`、`https://`、`fetch(`、`XMLHttpRequest`、外链 `<script src>` / `<link href>` / `url(http`，确认仅剩内嵌资源；确认 `--to` / `--message` / `--from` 文本出现在页面内。
- 字体内嵌检查：`@font-face` 与 woff2/woff 全部内联（data URL）；成品中无 `fonts.googleapis.com`、`fonts.gstatic.com` 等字体 CDN 请求；默认字体家族指向 Ma Shan Zheng。
- 脚本报错时按返回的 `error.hint` 修正参数或素材；不要改 `scripts/`、`vendor/`、`assets/` 去迁就报错，需要调整实现时先反馈。

## 浏览器验证清单（环境允许时）

生成并通过结构检查后，在浏览器打开成品，逐项确认：

1. **封面**：封面图完整显示，方向正确，无裂图；窄屏宽度下封面不变形。
2. **翻开**：静态卡走信封/火漆/拆信流程；互动卡点按封面翻开；纸雕卡翻开动作正常。
3. **拖拽/翻转**：interactive/paper 引擎下可拖拽侧转、翻面，视角动作顺滑。
4. **内页**：称呼、正文、落款清晰可读，换行正确，长文本自适应不被截断。
5. **音乐控制**：翻开后音乐淡入，播放/静音按钮可用；上传音频的裁剪、淡入淡出、音量符合参数。
6. **字体命中**：抽查标题、称呼、正文、落款、按钮/提示的 computed `font-family` 命中 Ma Shan Zheng；`document.fonts` 中该字体已加载；渲染未回退到默认无衬线，仅缺字字符显示系统回退字形。
7. **窄屏**：缩到手机宽度复查封面、内页和控件排布。

环境不具备浏览器时，如实说明未能预览；不要把未验证的效果描述成已确认。

## 脚本与清单读取时机

- **构建前**：一般不需要读 `scripts/build_card.py` 源码，按本文件契约传参即可。
- **选预设/配乐前**：读 `assets/presets/manifest.json`；需要展示候选时打开预览拼图。
- **报错排查**：先看脚本返回的错误提示；需要理解参数解析或内嵌逻辑时，再读对应脚本。
- **改实现**：`scripts/`、`vendor/`、`assets/` 不属于本 Skill 文档维护范围，不擅自修改。
- 高级内部覆盖参数（日常制卡不用；仅排查或替换清单/主题时使用）：`--manifest <manifest.json 路径>`、`--theme <static 主题>`、`--lang <语言>`。
