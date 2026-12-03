# Vendor 源码与署名说明

`vendor/` 原样保留三个上游项目的核心源码、目录结构、许可与署名。构建脚本只在
`scripts/` 内做适配、配置、路由与内嵌打包，不重写上游渲染核心。

## 目录映射

| 子目录 | 上游项目 | 引擎职责 | 许可 |
| --- | --- | --- | --- |
| `interactive/` | interactive-greeting-card-skill | 普通照片/画作折叠、烫金/厚涂、手写内页、局部互动（live movers/glows/taps） | MIT（见 `interactive/LICENSE`，Copyright (c) 2026 Ann Nguyen） |
| `paper/` | 3d-card-master | 纸雕多层浮雕、烫金、翻页、背景音乐；Three.js 纸雕场景 | PolyForm Noncommercial 1.0.0（见 `paper/LICENSE`，Required Notice: christmas-cards © 2026 dongliang） |
| `static/` | christmas-cards | 四款静态美术（winter-moonlight / forest-letter / gift-atelier / snow-town）、信封/火漆/拆信静态体验素材与 SFX | PolyForm Noncommercial 1.0.0（见 `static/LICENSE`，Required Notice: christmas-cards © 2026 dongliang） |

## 保留范围

- `interactive/`：上游 `interactive-greeting-card/` 包（`assets/` 模板、渲染器、Caveat 字体与许可、`references/`、`scripts/make_card.py`）、`examples/` 两套示例配置与配图、根 LICENSE/README。
- `paper/`：上游完整仓库源码（`assets/template/` 纸雕模板、`scripts/`、`tests/`、`references/`）、根 LICENSE/README。模板内 `vendor/three.*.min.js` 为 Three.js MIT 产物，许可见模板内 LICENSE。
- `static/`：四款卡片美术 `public/assets/cards/`、SFX `public/assets/sfx/`、贴纸与通用素材、`src/lib` 卡片配置与 `src/components` 信封/信件/音乐原始实现、根 LICENSE/README。

## 融合边界

- 渲染核心（WebGL 场景、Shader、折页动画、手写排版、粒子/灯光）保持上游代码，不推倒重写。
- 适配改动集中在 `scripts/build_card.py`：引擎路由、文本/封面/音乐注入、相对路径改 data URL、ES 模块 blob 打包、去掉 `fetch('./card.json')` 与 file:// 限制。
- `static/` 上游信封是 Three.js WebGL 场景；单文件静态卡片用 `scripts/static_template.html` 的 CSS/JS 重实现可静态落地的信封开合、火漆破裂、拆信与内页展示，美术与配色取自上游配置。
