# qs-greeting-card

一个可以生成**单文件、离线可开电子贺卡**的 Agent Skill。

做出来的贺卡就是**一个 HTML 文件**：封面、内页祝福、字体、脚本、图片、背景音乐全部内嵌在里面。双击就能打开，不需要装依赖、不需要本地服务器、不请求任何 CDN。

## 能做什么

- **折叠互动卡**：烫金／厚涂封面随鼠标反光，点按翻开看手写内页，可拖拽翻转看背面；可加落雪、飘心、萤火、流星等效果，也能让画面里的灯、猫、树枝对点按作反应。
- **3D 纸雕卡**：多层纸雕浮雕、棉纸质感、暖光与烫金，可翻页、可配乐。
- **静态信封卡**：信封、火漆、拆信动作、贴纸与文字装饰。

## 三种选封面方式

1. **从预设里挑**：内置 10 款，圣诞四款排在最前（冬夜月光、森林来信、礼物工坊、雪国小镇），另有灯笼夜、可爱生日、新年、感谢、纪念日、通用祝福。
2. **用你自己的照片或画作**：Agent 看画面后自动挑纸张、烫金、光影和合适的局部互动，不改动原图主体。
3. **用一句话描述**：说出元素、送给谁、什么场合，Agent 先生成一张封面给你确认，确认后再做整张卡。环境不支持生图时会明确说明，并引导改用预设或上传图片。

## 背景音乐

内置六首原创程序化短循环曲，按场合自动匹配（圣诞、生日、新年、感谢、纪念日、通用）。也可以上传自己的音频，Agent 能裁剪、淡入淡出、调音量；不想配乐可以直接关掉。

## 怎么用

把整个文件夹放进 Agent 的 Skill 目录：

```bash
git clone https://github.com/Chase-qisiai/qs-greeting-card.git \
  ~/.doubao/agent_mode/workspace/.user_skills/qs-greeting-card
```

然后直接说需求即可，例如：

> 帮我做一张圣诞贺卡，送给小林，落款阿哲。

> 用我这张照片做封面，内页写「谢谢你今年一直在」。

> 按这个描述生成封面：深夜的书桌、一盏台灯、窗外在下雪。

## 目录结构

```
SKILL.md                  工作流与使用说明
scripts/build_card.py     统一生成入口，路由到对应引擎并内嵌全部资源
scripts/validate_card.py  检查外链、内嵌、文案与体积
assets/presets/           10 款预设封面与素材
assets/audio/             6 首默认背景音乐
assets/licenses/          字体、三方库与项目的许可
references/               构建契约、预设路由、发布与许可说明
vendor/                   三个上游项目的原始核心代码
```

`vendor/` 里是原样保留的上游实现，本项目的改动集中在适配与打包层：

- [interactive-greeting-card-skill](https://github.com/annnguyentt/interactive-greeting-card-skill) — 折叠卡渲染器
- [3d-card-master](https://github.com/dongliang1993/3d-card-master) — 纸雕渲染与烘焙工具
- [christmas-cards](https://github.com/dongliang1993/christmas-cards) — 圣诞美术与信封体验

## 许可

**仅限个人、学习及其他非商业用途。**

上游的 `christmas-cards` 与 `3d-card-master` 采用 PolyForm Noncommercial 1.0.0，随包美术素材同样受该许可约束；字体为 SIL OFL；三方库许可见 `assets/licenses/`。请保留相应的许可文件与署名，不要把它当作可商用素材包。

## 已知限制

- 未在真实手机的 Safari / Chrome 上验证触摸与自动播放策略。
- 纸雕卡依赖 WebGL2，不支持时会退回平面预览，不会白屏。
- 信封为静态 CSS 实现，未移植上游的 Three.js 信封场景。
- 不接账号、数据库、发件箱或定时送达。
