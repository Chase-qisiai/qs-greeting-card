# 素材与许可说明（NOTICE）

本目录是 `qs-greeting-card` 技能随附的预设封面、互动配置、背景音频与音效素材。
**仅限个人、学习及其他非商业用途；不授予任何商业使用、商业产品集成、广告或品牌项目授权。**
署名（attribution）本身不等于允许商用。各原始仓库的许可条款以 `licenses/` 下留存的原始许可证文本为准。

## 一、预设封面与美术来源

| 预设 | 场合 | 美术来源 | 许可 / 署名 |
| --- | --- | --- | --- |
| winter-moonlight 冬月夜 | christmas | christmas-cards 纸雕分层美术 | PolyForm Noncommercial License 1.0.0，© 2026 dongliang；见 `licenses/LICENSE-polyform-christmas-cards.txt` |
| forest-letter 林间来信 | christmas | christmas-cards 纸雕分层美术 | 同上 |
| gift-atelier 礼物工坊 | christmas | christmas-cards 纸雕分层美术 | 同上 |
| snow-town 雪落小镇 | christmas | christmas-cards 纸雕分层美术 | 同上 |
| lantern-light 暖灯猫影 | christmas（互动示例） | interactive-greeting-card-skill 示例 | MIT License，© 2026 Ann Nguyen；见 `licenses/LICENSE-mit-interactive.txt` |
| cute-birthday 你真可爱 | birthday（互动示例） | interactive-greeting-card-skill 示例 | 同上 |
| new-year 新年好 | new-year | 本技能 AI 程序化生成封面 | 本技能生成，随附素材同样按非商业用途使用 |
| thank-you 谢谢你 | thank-you | 本技能 AI 程序化生成封面 | 同上 |
| anniversary 周年纪念 | anniversary | 本技能 AI 程序化生成封面 | 同上 |
| general 通用祝福 | general | 本技能 AI 程序化生成封面 | 同上 |

- christmas-cards 与 3d-card-master 的源码/素材采用 **PolyForm Noncommercial License 1.0.0**：
  原始 Required Notice 为 “christmas-cards © 2026 dongliang”，已随许可证保留。
  任何副本或衍生作品都必须保留该许可与 Required Notice；禁止商用。
- interactive-greeting-card-skill 采用 **MIT License**（© 2026 Ann Nguyen），
  保留版权声明与许可声明即可。

## 二、背景音频（assets/audio/）

- `christmas.m4a` `birthday.m4a` `new-year.m4a` `thank-you.m4a` `anniversary.m4a` `general.m4a`
  均为本技能**原创程序化合成**：使用 Python 标准库在本地合成 16-bit PCM WAV，再经 ffmpeg 转码为 AAC/M4A。
- 这些旋律、和弦进行与配器序列均为本技能新写，**不是**从上述任何原始仓库的录音中提取、翻录或改编，
  不得声称为三仓库原曲。可离线内嵌，循环结尾回到主音并带短淡入淡出，接缝尽量平滑；响度经过归一化与软限幅。

## 三、纸张 / 翻卡 / 摩擦 / 滑动音效（assets/sfx/）

- `card-close.m4a` `card-open.m4a` `rub-a.m4a` `rub-b.m4a` `swipe-a.m4a` `swipe-b.m4a`
  `swipe-c.m4a` `swipe-d.m4a` 来自 christmas-cards 的 `public/assets/sfx/`，
  随 PolyForm Noncommercial License 1.0.0（© 2026 dongliang）保留，供渲染引擎在翻卡、摩擦、滑动时调用。
- 这些音效不是本技能重新录制，使用时同样受非商业条款约束。

## 四、字体与第三方许可（licenses/）

- **Ma Shan Zheng**（马善政毛笔楷书；本技能 interactive / paper / static 所有渲染文本的统一首选字体，标题、称呼、正文、落款、按钮与提示均使用）：
  Copyright 2018 The Ma Shan Zheng Project Authors (https://github.com/googlefonts/mashanzheng)，
  SIL Open Font License 1.1；全量 woff2 在 `fonts/MaShanZheng.woff2`（未子集化，7017 字形 / 7015 cmap 与上游 TTF 一致），
  完整许可文本见 `licenses/OFL-MaShanZheng.txt`。
- **Caveat**（Latin 手写体）：© 2014 The Caveat Project Authors，SIL Open Font License 1.1；
  仅作为上游 vendor 源码留存，构建产物不再内嵌；许可见 `licenses/OFL-Caveat.txt`。
- **Long Cang**（中文手写体）：SIL Open Font License 1.1；
  仅作为上游 vendor 源码留存，构建产物不再内嵌；署名见 `licenses/OFL-NOTICE.txt`。
- **three.js**：MIT License，© 2010–2026 three.js authors；见 `licenses/LICENSE-threejs.txt`。
- 原始许可证文本：
  - `licenses/LICENSE-polyform-christmas-cards.txt` — PolyForm Noncommercial 1.0.0
  - `licenses/LICENSE-polyform-3d-card-master.txt` — PolyForm Noncommercial 1.0.0
  - `licenses/LICENSE-mit-interactive.txt` — MIT License

## 五、CC0 说明

本技能当前**未捆绑**任何 CC0（公有领域）素材；如后续加入 CC0 内容，会在此单独标注来源与 CC0 标识。

## 六、保留义务

- 复制、修改或再分发上述受许可素材时，必须保留对应的版权声明、许可声明与 Required Notice。
- 不得移除 `licenses/` 下的原始许可证文本。
- 本说明属于必要法律署名文件，不是额外的使用手册。
