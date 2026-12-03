# 预设清单与场合映射

## 何时读本文件

- 需要给用户挑封面、判断场合对应哪款预设、或确认默认引擎/内置曲 id 时，先读本文件，再去读 `assets/presets/manifest.json` 核对真实路径与描述。
- 清单是运行时事实来源：本文件表格与 `manifest.json` 不一致时，以 `manifest.json` 为准，并在交付说明里指出差异。

## 清单与预览拼图

- 清单：`assets/presets/manifest.json`，数组顺序即下表顺序。每项至少含：`id`、中文 `name`、`occasion`、`cover`（封面图，相对 Skill 根目录）、`audio`（场合曲，相对路径）、`source`、`description`。
- 预览拼图：`assets/presets/preview.jpg`（或 `preview.webp`，以清单目录实际文件为准）。需要让用户在多款之间挑时，先读拼图再按编号报名称；不要只凭文字描述让用户盲选。
- `occasion` 取值：`christmas` / `birthday` / `new-year` / `thank-you` / `anniversary` / `general`。

## 十款预设（固定顺序）

| # | id | 场合 | 默认引擎 | 内置曲 id | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `winter-moonlight` | christmas | static | `christmas` | 圣诞优先；冬夜月光静态纸雕封面 |
| 2 | `forest-letter` | christmas | static | `christmas` | 圣诞优先；林间来信 |
| 3 | `gift-atelier` | christmas | static | `christmas` | 圣诞优先；礼物工坊 |
| 4 | `snow-town` | christmas | static | `christmas` | 圣诞优先；雪中小镇 |
| 5 | `lantern-light` | christmas | interactive | `christmas` | 手绘灯笼猫，可点按发光/摆动的互动示例 |
| 6 | `cute-birthday` | birthday | interactive | `birthday` | 烫金字 + 水彩花束，生日互动示例 |
| 7 | `new-year` | new-year | paper | `new-year` | 新年纸雕浮雕翻页卡 |
| 8 | `thank-you` | thank-you | interactive（`auto` 按场合落此） | `thank-you` | 感谢祝福；脚本 `auto` 不读封面画面，需要 static/paper 时由 Agent 显式传 `--engine` |
| 9 | `anniversary` | anniversary | interactive（`auto` 按场合落此） | `anniversary` | 纪念日；默认 interactive，需要其他效果时显式传 `--engine` |
| 10 | `general` | general | interactive（`auto` 按场合落此） | `general` | 通用祝福；默认 interactive，需要其他效果时显式传 `--engine` |

### 脚本 auto 路由口径

`--engine auto`（或清单 `engine: auto`）时，脚本 `route_engine` **只按场合分支，不读取封面画面**：

- 场合含 `christmas` / 圣诞 → `static`；
- 场合含 `new-year` / 新年 / `winter` → `paper`；
- 其余（`birthday`、`thank-you`、`anniversary`、`general` 等）→ `interactive`。

优先级：显式 `--engine`（非 auto）> 清单 `engine`（非 auto）> 场合分支。Agent 上传图片后按画面判断引擎属于另一层：判断结果与脚本默认不同时，**显式传 `--engine <interactive|paper|static>`**，不要假定脚本能自己看图选引擎。

## 选款规则

- 圣诞场合优先推前四款静态美术；用户明确想要互动或纸雕效果时，再考虑 `lantern-light`、`new-year` 等对应引擎款。
- 生日 → `cute-birthday`；新年 → `new-year`；感谢 → `thank-you`；纪念日 → `anniversary`；说不清场合或通用祝福 → `general`。
- 用户上传了自己的照片/画作时，不强制套预设封面：用 `--cover` 传入图片；装饰由 Agent 按画面搭配，需要的引擎与脚本默认不同时显式传 `--engine`（见 [build-contract.md](build-contract.md)）。
- 自然语言定制封面：有生图能力先出候选并等用户确认；无生图能力时，从本表推荐一款最接近描述的预设，或请用户上传图片。

## 内置曲 id 映射

未指定 `--music-id` 时，构建脚本按预设 `occasion` 自动选曲；映射与 `occasion` 一一对应：

| occasion | music-id |
| --- | --- |
| christmas | `christmas` |
| birthday | `birthday` |
| new-year | `new-year` |
| thank-you | `thank-you` |
| anniversary | `anniversary` |
| general | `general` |

内置背景曲为原创程序化合成短循环，不是三个源码仓库的原曲；向用户介绍时不要称其为既有歌曲或仓库原声。翻卡/贴纸等音效（SFX）随引擎内嵌，来源署名保留在 `assets/` 许可说明中。
