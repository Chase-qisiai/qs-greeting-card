#!/usr/bin/env python3
"""
qs-greeting-card 统一构建入口（拼图式融合，不重写上游渲染核心）。

引擎职责：
  interactive — 普通照片/画作折叠、烫金/厚涂、手写内页、局部互动（上游 interactive-greeting-card-skill）
  paper       — 纸雕多层浮雕、烫金、翻页、背景音乐（上游 3d-card-master 模板）
  static      — 四款圣诞静态美术 + CSS 信封/火漆/拆信体验（上游 christmas-cards 美术与素材）

输出：严格一个自包含 .html，图片/字体/JS/CSS/音乐/SFX 全部内嵌为 data URL，
无 CDN、无服务器、无 fetch/card.json、无 file:// 跨域依赖，双击离线可开。

CLI 契约（固定，不得改坏）：
  python3 scripts/build_card.py --preset <id> --output <card.html>
      [--to <称呼>] [--message <正文原文>] [--from <落款>]
      [--cover <图片路径>] [--audio <音频路径>] [--music-id <场合曲id>]
      [--engine auto|interactive|paper|static]
      [--audio-start 秒] [--audio-duration 秒] [--fade-in 秒]
      [--fade-out 秒] [--volume 0到1]
"""
from __future__ import annotations

import argparse
import base64
import html as html_mod
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor"
INT = VENDOR / "interactive"
PAPER = VENDOR / "paper" / "assets" / "template"
STATIC = VENDOR / "static"
ASSETS = ROOT / "assets"

AUDIO_DIR = ASSETS / "audio"
SFX_DIR = ASSETS / "sfx"
MANIFEST_DEFAULT = ASSETS / "presets" / "manifest.json"

# 统一渲染字体：三引擎所有 Agent 文本（标题/称呼/正文/落款/按钮/提示）首选。
# 缺字再走明确的中文系统回退；不把 Caveat / Long Cang / Hannotate 作为首选。
FONT_DIR = ASSETS / "fonts"
FONT_FILE = FONT_DIR / "MaShanZheng.woff2"
FONT_FAMILY = "Ma Shan Zheng"
FONT_STACK = (
    '"Ma Shan Zheng", "PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", '
    '"Kaiti SC", "STKaiti", "Songti SC", cursive'
)
FONT_STACK_UI = (
    '"Ma Shan Zheng", -apple-system, BlinkMacSystemFont, "PingFang SC", '
    '"Microsoft YaHei", "Segoe UI", Roboto, sans-serif'
)

# 场合 → 内置原创曲文件名（assets/audio/）
AUDIO_BY_OCCASION = {
    "christmas": "christmas.m4a",
    "birthday": "birthday.m4a",
    "thank-you": "thank-you.m4a",
    "anniversary": "anniversary.m4a",
    "new-year": "new-year.m4a",
    "general": "general.m4a",
}

# 四款静态美术配色（取自上游 christmas-cards src/lib/templates.ts）
THEME_ACCENT = {
    "winter-moonlight": "#b8954f",
    "forest-letter": "#5b7561",
    "gift-atelier": "#8b3232",
    "snow-town": "#32445c",
}

DEFAULT_MESSAGES = {
    "christmas": "愿这个冬天温暖平安，\n新的一年所愿皆得。",
    "birthday": "愿你新的一岁，\n被温柔与惊喜包围。",
    "new-year": "新年好，愿岁岁欢愉，\n万事胜意。",
    "thank-you": "谢谢你出现在我的生活里，\n所有的心意我都收到了。",
    "anniversary": "纪念一起走过的时光，\n往后也继续同行。",
    "general": "祝你今天顺心，\n日日有小欢喜。",
}


class BuildError(Exception):
    """构建失败：参数、素材或引擎不可用。"""


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------

def resolve_path(p: str | os.PathLike) -> Path:
    """相对路径一律相对 Skill 根目录解析。"""
    path = Path(p)
    return path if path.is_absolute() else ROOT / path


def read_bytes(path: Path) -> bytes:
    if not path.exists():
        raise BuildError(f"素材不存在：{path}")
    return path.read_bytes()


def mime_for(path: Path, data: bytes | None = None) -> str:
    suffix = path.suffix.lower()
    table = {
        ".webp": "image/webp",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".ogg": "audio/ogg",
        ".wav": "audio/wav",
        ".woff2": "font/woff2",
        ".woff": "font/woff",
    }
    if suffix in table:
        return table[suffix]
    if data and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def data_url_from_bytes(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def data_url(path: Path) -> str:
    data = read_bytes(path)
    return data_url_from_bytes(data, mime_for(path, data))


def font_face_css() -> str:
    """统一字体的 @font-face（data URL 内嵌，离线可开）。"""
    if not FONT_FILE.exists():
        raise BuildError(f"缺少统一字体：{FONT_FILE}")
    return (
        f"@font-face {{ font-family: '{FONT_FAMILY}'; font-style: normal; "
        f"font-weight: 400; font-display: block; "
        f"src: url({data_url(FONT_FILE)}) format('woff2'); }}"
    )


def font_override_css(with_face: bool = True) -> str:
    """DOM 文本统一首选字体的覆盖层。canvas 文本需在各引擎 JS 补丁里改栈。"""
    face = font_face_css() if with_face else ""
    return (
        "<style>\n"
        f"{face}\n"
        f":root {{ --qs-hand: {FONT_STACK}; --qs-ui: {FONT_STACK_UI}; }}\n"
        f"* {{ font-family: {FONT_STACK} !important; }}\n"
        "</style>"
    )


def prepare_image(path: Path, max_side: int = 1316, quality: int = 80) -> str:
    """封面图等比缩到长边上限并转 WebP，避免高清 PNG 撑爆单文件体积。"""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return data_url(path)
    im = Image.open(path)
    im.load()
    try:
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    w, h = im.size
    k = min(1.0, max_side / max(w, h))
    if k < 1:
        im = im.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    if im.mode not in ("RGB", "RGBA", "LA", "L", "P"):
        im = im.convert("RGBA")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=quality, method=6)
    return data_url_from_bytes(buf.getvalue(), "image/webp")


def is_cjk(text: str) -> bool:
    return bool(re.search(r"[一-鿿　-〿＀-￯]", text or ""))


def js_dump(obj) -> str:
    """把对象安全地序列化进 <script> 内联块。"""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


# ---------------------------------------------------------------------------
# manifest / 预设 / 路由
# ---------------------------------------------------------------------------

def load_manifest(manifest_path: Path) -> list[dict]:
    if not manifest_path.exists():
        return []
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "presets" in raw:
        raw = raw["presets"]
    if not isinstance(raw, list):
        raise BuildError("manifest.json 必须是数组或含 presets 数组")
    return raw


def find_preset(preset_id: str, manifest: list[dict]) -> dict:
    for entry in manifest:
        if entry.get("id") == preset_id:
            return dict(entry)
    return {"id": preset_id, "occasion": "general", "engine": "auto"}


def route_engine(preset: dict, requested: str) -> str:
    if requested and requested != "auto":
        return requested
    engine = preset.get("engine")
    if engine and engine != "auto":
        return engine
    occ = (preset.get("occasion") or "").lower()
    if "christmas" in occ or "圣诞" in occ:
        return "static"
    if "new-year" in occ or "新年" in occ or "winter" in occ:
        return "paper"
    return "interactive"


def resolve_cover(preset: dict, cover_arg: str | None, engine: str) -> Path:
    if cover_arg:
        path = resolve_path(cover_arg)
        if not path.exists():
            raise BuildError(f"封面不存在：{path}")
        return path
    if preset.get("cover"):
        path = resolve_path(preset["cover"])
        if path.exists():
            return path
    if engine == "paper":
        return PAPER / "art" / "cover.webp"
    if engine == "static":
        theme = preset.get("theme") or preset["id"]
        for candidate in (
            ASSETS / "presets" / theme / "cover.webp",
            STATIC / "public" / "assets" / "cards" / theme / "cover.webp",
        ):
            if candidate.exists():
                return candidate
        raise BuildError(f"static 主题 {theme} 缺少封面，请用 --cover 指定")
    raise BuildError("该预设没有内置封面，请用 --cover 指定图片")


# ---------------------------------------------------------------------------
# 文本组合
# ---------------------------------------------------------------------------

def compose_text(preset: dict, to: str | None, message: str | None, from_: str | None) -> dict:
    occasion = preset.get("occasion") or "general"
    body = (message or "").strip() or DEFAULT_MESSAGES.get(occasion, DEFAULT_MESSAGES["general"])
    greeting = (to or "").strip()
    raw_from = (from_ or "").replace("\\n", "\n")
    signature = [line.strip() for line in raw_from.splitlines() if line.strip()]
    return {"greeting": greeting, "message": body, "signature": signature}


def normalize_interactive_signature(lines) -> list[str] | None:
    """适配上游 gx()：上游按 [n, s] 解构两行并不条件绘制第二行，
    单行落款会让第二行变成 undefined，空落款会让第一行变成 undefined。
    这里在构建层补空第二行 / 空落款整体省略，不改动用户原文；双行原样保留。
    省略 --from 与显式空落款都不落款，不回退 preset 示例署名。
    """
    if not lines:
        return None
    if isinstance(lines, str):
        lines = [lines]
    out = [str(x).strip() for x in lines if str(x).strip()]
    if not out:
        return None
    out = out[:2]
    while len(out) < 2:
        out.append("")
    return out


# ---------------------------------------------------------------------------
# 音频：ffmpeg 真实裁剪 / 淡入淡出 / 音量；无修改要求时直接内嵌原文件
# ---------------------------------------------------------------------------

def ffprobe_duration(path: Path) -> float | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, check=True,
        )
        return float(out.stdout.strip())
    except (subprocess.CalledProcessError, ValueError):
        return None


def prepare_audio(path: Path, start, duration, fade_in, fade_out, volume) -> str:
    needs_ffmpeg = any(v is not None for v in (start, duration, fade_in, fade_out)) or (
        volume is not None and abs(volume - 1.0) > 1e-9
    )
    if not needs_ffmpeg:
        return data_url(path)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise BuildError("需要裁剪/淡入淡出/调音，但本机找不到 ffmpeg")

    filters: list[str] = []
    if volume is not None:
        filters.append(f"volume={max(0.0, min(1.0, volume))}")
    if fade_in:
        filters.append(f"afade=t=in:st=0:d={fade_in}")
    if fade_out:
        total = duration or ffprobe_duration(path)
        if total is None:
            raise BuildError("无法探测音频时长，不能计算淡出起点；请提供 --audio-duration")
        out_start = max(0.0, total - fade_out)
        filters.append(f"afade=t=out:st={out_start:.3f}:d={fade_out}")

    with tempfile.TemporaryDirectory(prefix="qs-card-") as tmp:
        out_file = Path(tmp) / "music.m4a"
        cmd = [ffmpeg, "-y"]
        if start is not None:
            cmd += ["-ss", str(start)]
        cmd += ["-i", str(path)]
        if duration is not None:
            cmd += ["-t", str(duration)]
        if filters:
            cmd += ["-af", ",".join(filters)]
        cmd += ["-c:a", "aac", "-b:a", "128k", str(out_file)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise BuildError(f"ffmpeg 处理音频失败：{proc.stderr.strip()[-500:]}")
        return data_url(out_file)


def resolve_music(preset: dict, music_id: str | None, audio_arg: str | None, no_music: bool,
                  start, duration, fade_in, fade_out, volume) -> str | None:
    if no_music:
        return None

    audio_path: Path | None = None
    if audio_arg:
        audio_path = resolve_path(audio_arg)
    elif music_id:
        for ext in (".m4a", ".mp3", ".ogg", ".wav"):
            candidate = AUDIO_DIR / f"{music_id}{ext}"
            if candidate.exists():
                audio_path = candidate
                break
    elif preset.get("audio"):
        candidate = resolve_path(preset["audio"])
        if candidate.exists():
            audio_path = candidate
    else:
        occ = preset.get("occasion") or "general"
        filename = AUDIO_BY_OCCASION.get(occ)
        if filename:
            candidate = AUDIO_DIR / filename
            if candidate.exists():
                audio_path = candidate

    if audio_path is None:
        return None
    if not audio_path.exists():
        raise BuildError(f"音频不存在：{audio_path}")
    return prepare_audio(audio_path, start, duration, fade_in, fade_out, volume)


def sfx_data_url(name: str) -> str | None:
    candidate = SFX_DIR / f"{name}.m4a"
    if candidate.exists():
        return data_url(candidate)
    return None


# ---------------------------------------------------------------------------
# 共享：背景音乐控制块（interactive / static 复用）
# ---------------------------------------------------------------------------

def music_dock_block(music_url: str | None, volume: float | None) -> str:
    if not music_url:
        return ""
    vol = volume if volume is not None else 0.8
    return f"""
<style>
.qs-music-dock{{position:fixed;right:14px;bottom:14px;z-index:60}}
.qs-music-btn{{width:42px;height:42px;border-radius:50%;border:1px solid rgba(0,0,0,.18);
background:rgba(255,255,255,.86);color:#3a2f28;cursor:pointer;display:flex;align-items:center;justify-content:center;
box-shadow:0 2px 10px rgba(0,0,0,.18);backdrop-filter:blur(6px)}}
.qs-music-btn[aria-pressed="true"]{{color:#9a8a7d}}
</style>
<div class="qs-music-dock">
  <audio id="qs-bgm" loop preload="none"></audio>
  <button type="button" class="qs-music-btn" id="qs-music-toggle" aria-label="背景音乐开关" aria-pressed="false" title="背景音乐">
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M11 4.7a.7.7 0 0 0-1.2-.5L6.4 7.6A1.4 1.4 0 0 1 5.4 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.4a1.4 1.4 0 0 1 1 .4l3.4 3.4a.7.7 0 0 0 1.2-.5z"/>
      <path d="M16 9a5 5 0 0 1 0 6"/><path d="M19.4 18.4a9 9 0 0 0 0-12.8"/>
    </svg>
  </button>
</div>
<script>
(function () {{
  var audio = document.getElementById('qs-bgm');
  var btn = document.getElementById('qs-music-toggle');
  if (!audio || !btn) return;
  audio.src = {js_dump(music_url)};
  var vol = {float(vol)};
  var started = false, muted = false;
  function ramp() {{
    var t0 = performance.now();
    (function step() {{
      var t = Math.min(1, (performance.now() - t0) / 1200);
      audio.volume = vol * t;
      if (t < 1 && !audio.paused) requestAnimationFrame(step);
    }})();
  }}
  function play() {{ audio.volume = 0; audio.play().then(ramp).catch(function () {{}}); }}
  document.addEventListener('pointerdown', function () {{
    if (!started && !muted) {{ started = true; play(); }}
  }});
  btn.addEventListener('click', function (e) {{
    e.stopPropagation();
    muted = !muted;
    if (muted) {{ audio.pause(); }} else {{ started = true; play(); }}
    btn.setAttribute('aria-pressed', String(muted));
  }});
}})();
</script>"""


# ---------------------------------------------------------------------------
# 引擎一：interactive（上游 make_card.py 能力复用，仅注入封面/文本/音乐）
# ---------------------------------------------------------------------------

def load_make_card_module():
    spec = importlib.util.spec_from_file_location(
        "qs_upstream_make_card", INT / "scripts" / "make_card.py")
    if spec is None or spec.loader is None:
        raise BuildError("找不到上游 interactive 构建脚本")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def patch_interactive_fonts(src: str) -> str:
    """适配层：把 interactive 渲染器里的手写 / 系统字体栈换成统一字体栈；
    只改字体字符串，不改渲染核心逻辑。注入 JS 字符串字面量必须走 js_dump
    转义，否则栈内双引号会提前闭合字符串、造成 SyntaxError。"""
    src = src.replace(
        "tf=\"'Caveat', 'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive\"",
        f"tf={js_dump(FONT_STACK)}")
    src = src.replace(
        "Tu=\"-apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif\"",
        f"Tu={js_dump(FONT_STACK_UI)}")
    src = src.replace("'Caveat'", f"'{FONT_FAMILY}'").replace('"Caveat"', f'"{FONT_FAMILY}"')
    return src


def build_interactive(preset: dict, cover: Path, music_url: str | None,
                     text: dict, volume: float | None, lang: str | None) -> str:
    mk = load_make_card_module()

    base: dict = {}
    if preset.get("config"):
        cfg_path = resolve_path(preset["config"])
        if cfg_path.exists():
            base = json.loads(cfg_path.read_text(encoding="utf-8"))

    data_url, _size = mk.picture(str(cover), mk.MAX_SIDE)
    greeting = text["greeting"]
    body = text["message"]
    if greeting:
        body = f"{greeting},\n{body}"
    card = {
        "title": preset.get("name") or base.get("name") or preset["id"],
        "description": preset.get("description") or base.get("description")
        or "An interactive greeting card.",
        "lang": lang or base.get("lang", "en"),
        "name": base.get("name") or preset.get("name") or preset["id"],
        "image": data_url,
        "alt": base.get("alt") or preset.get("description") or "",
        "finish": base.get("finish", "paint"),
        "foil": base.get("foil"),
        "paper": base.get("paper"),
        "shape": base.get("shape", "portrait"),
        "message": body,
        "signature": normalize_interactive_signature(text["signature"]),
        "back": base.get("back"),
        "effects": base.get("effects"),
        "live": base.get("live"),
        "relief": base.get("relief"),
    }
    card = {k: v for k, v in card.items() if v is not None}

    template = (INT / "assets" / "template.html").read_text(encoding="utf-8")
    renderer = patch_interactive_fonts(
        (INT / "assets" / "greeting-card.js").read_text(encoding="utf-8"))
    template = template.replace("'Caveat', cursive", FONT_STACK)

    title = card["title"]
    description = card["description"]
    turn = True
    hint = "Tap the card to open it · drag it to turn it over" if turn else "Tap the card to open it"
    label = ("A greeting card in 3D. Tap it, or press O, to open it and read inside"
             "; drag it sideways, or press T, to turn it over.")

    data = {"page": base.get("page") or {}, "cards": [card]}
    page = (
        template.replace("__LANG__", html_mod.escape(card["lang"]))
        .replace("__TITLE__", html_mod.escape(title))
        .replace("__DESCRIPTION__", html_mod.escape(description))
        .replace("__HINT__", html_mod.escape(hint))
        .replace("__CANVAS_LABEL__", html_mod.escape(label))
        .replace("/*__FONTS__*/", font_face_css())
        .replace("__CARD_DATA__", mk.json_safe(json.dumps(data, ensure_ascii=False)))
        .replace("__RENDERER__", mk.script_safe(renderer))
    )
    page = page.replace("</head>", font_override_css(with_face=False) + "\n</head>")
    page = page.replace("</body>", music_dock_block(music_url, volume) + "\n</body>")
    return page


# ---------------------------------------------------------------------------
# 引擎二：paper（3d-card-master 模板；ES 模块 blob 打包，相对资源改 data URL）
# ---------------------------------------------------------------------------

PAPER_MODULES = [
    ("three.core.min", "vendor/three.core.min.js"),
    ("three.module.min", "vendor/three.module.min.js"),
    ("layout", "layout.js"),
    ("bend", "bend.js"),
    ("motion", "motion.js"),
    ("surfaces", "surfaces.js"),
    ("lampGate", "lampGate.js"),
    ("particles", "particles.js"),
    ("slotText", "slotText.js"),
    ("live", "live.js"),
    ("music", "music.js"),
    ("scene", "scene.js"),
    ("app", "app.js"),
]


def _blob_key(spec: str) -> str:
    name = os.path.basename(spec.lstrip("./"))
    if name.endswith(".js"):
        name = name[:-3]
    return name


def rewrite_paper_imports(src: str) -> str:
    """把相对 ESM 说明符改写成占位符，运行时再替换成 blob URL。"""
    src = re.sub(
        r'from\s*["\']\./([^"\']+)["\']',
        lambda m: f'from "BLOB://{_blob_key(m.group(1))}"', src)
    src = re.sub(
        r'import\(\s*["\']\./([^"\']+)["\']\s*\)',
        lambda m: f'import("BLOB://{_blob_key(m.group(1))}")', src)
    return src


def patch_paper_source(key: str, src: str) -> str:
    if key == "app":
        # 去掉 fetch('./card.json')，改读内联 JSON
        src = re.sub(
            r"const response = await fetch\('\./card\.json', \{ cache: 'no-store' \}\);"
            r"\s*if \(!response\.ok\) throw new Error\(`card\.json: HTTP \$\{response\.status\}`\);"
            r"\s*const card = await response\.json\(\);",
            "const card = JSON.parse(document.getElementById('paper-card-data').textContent);",
            src)
        # 去掉 file:// 协议守卫，离线直接启动
        src = re.sub(
            r"if \(location\.protocol !== 'file:'\) \{\s*"
            r"load\(\)\.catch\(\(error\) => \{\s*"
            r"statusLine\.textContent = `无法读取贺卡，请检查本地服务和配置。\$\{error\.message\}`;\s*"
            r"\}\);\s*\}",
            "load().catch((error) => { statusLine.textContent = `无法读取贺卡：${error.message}`; });",
            src)
        src = src.replace("card.json：", "卡片配置：")
    elif key == "music":
        # 允许内嵌 data: 音乐（上游只认 ./music/ 本地路径）
        src = re.sub(
            r"function isLocalMusic\(src\) \{\s*"
            r"return typeof src === [\"']string[\"'] && LOCAL_MUSIC\.test\(src\) && "
            r"!src\.includes\([\"']\.\.[\"']\);\s*\}",
            "function isLocalMusic(src) {\n"
            "  return typeof src === \"string\" && !src.includes(\"..\") && "
            "(src.startsWith(\"data:\") || LOCAL_MUSIC.test(src));\n}",
            src)
    elif key == "scene":
        # loadJSON 改读内联 JSON 注册表，不再 fetch
        src = re.sub(
            r"async function loadJSON\(src\) \{\s*"
            r"const res = await fetch\(src\);\s*"
            r"if \(!res\.ok\) throw new Error\(`Failed to load \$\{src\}: \$\{res\.status\}`\);\s*"
            r"return res\.json\(\);\s*\}",
            "async function loadJSON(src) {\n"
            "  if (__paperJson && Object.prototype.hasOwnProperty.call(__paperJson, src)) return __paperJson[src];\n"
            "  throw new Error(`Missing bundled JSON: ${src}`);\n}",
            src)
        # 图片路径改走 data URL 注册表
        src = src.replace(
            "img.src = src;",
            "img.src = (__paperArt && __paperArt[src]) || src;")
    elif key == "slotText":
        # 适配层：canvas 槽位字体栈统一为 Ma Shan Zheng，不再首选 Long Cang / Caveat
        src = re.sub(r"const SLOT_HAND =\s*[^;]+;",
                      f"const SLOT_HAND = {js_dump(FONT_STACK)};", src)
        src = re.sub(r"const SLOT_SERIF = [^;]+;",
                      f"const SLOT_SERIF = {js_dump(FONT_STACK)};", src)
        src = src.replace(
            'if (mode === "hand-zh") return `"Long Cang", ${SLOT_HAND}`;',
            "return SLOT_HAND;")
        src = src.replace("'500 64px \"Caveat\"'",
                          f"'500 64px \"{FONT_FAMILY}\"'")
        src = src.replace("'500 64px \"Long Cang\"'",
                          f"'500 64px \"{FONT_FAMILY}\"'")
        src = src.replace(
            "// Slight ink weight so Long Cang's fine hairlines read crisply at card size.",
            "// Ink weight tuned for the bundled brush font.")
    elif key == "surfaces":
        # 背面对话气泡的 Georgia 衬线也纳入统一字体栈
        src = re.sub(
            r'ctx\.font = "italic 24px Georgia, serif";',
            f'ctx.font = "italic 24px " + {js_dump(FONT_STACK)};', src)
    return src


def _collect_paper_art(layout: dict, manifest: dict, art: dict) -> None:
    def add(rel: str) -> None:
        if not rel:
            return
        norm = rel[2:] if rel.startswith("./") else rel
        if norm.startswith("art/"):
            norm = norm[4:]
        file = PAPER / "art" / norm
        if file.exists():
            art[f"./art/{norm}"] = data_url(file)

    add(layout.get("base", ""))
    add(layout.get("cover", ""))
    for item in layout.get("items", []) or []:
        add(item.get("src", ""))
    for motif in layout.get("motifs", []) or []:
        add(motif.get("src", ""))
    for entry in manifest.get("entries", []) or []:
        for field in ("normal", "surface", "src"):
            if entry.get(field):
                add(f"baked/{entry[field]}")


def inline_paper_fonts() -> str:
    """paper 引擎字体：不再内嵌上游 Long Cang / Caveat 子集，统一用 Ma Shan Zheng。"""
    return font_face_css()


def build_paper(preset: dict, cover: Path, music_url: str | None,
                text: dict, volume: float | None) -> str:
    # 1. 模块源码：改写 import → blob 占位符 + 适配补丁
    src_map: dict[str, str] = {}
    for key, rel in PAPER_MODULES:
        source = (PAPER / rel).read_text(encoding="utf-8")
        source = rewrite_paper_imports(source)
        source = patch_paper_source(key, source)
        src_map[key] = source

    # 2. 素材注册表（layout / baked manifest / webp 全部 data URL）
    layout = json.loads((PAPER / "art" / "layout.json").read_text(encoding="utf-8"))
    baked = json.loads((PAPER / "art" / "baked" / "manifest.json").read_text(encoding="utf-8"))
    art: dict[str, str] = {}
    _collect_paper_art(layout, baked, art)
    cover_url = prepare_image(cover)
    art["./art/cover.webp"] = cover_url
    if layout.get("base"):
        art["./art/" + os.path.basename(layout["base"])] = cover_url

    json_registry = {
        "./art/layout.json": layout,
        "./art/baked/manifest.json": baked,
    }

    card = {
        "title": preset.get("name") or preset["id"],
        "greeting": text["greeting"],
        "message": text["message"],
        "signature": "\n".join(text["signature"]),
        "music": music_url or "",
        "font": "hand-zh" if is_cjk(text["message"]) else "hand-en",
        "credit": True,
    }

    # 3. 骨架：沿用上游 index.html 的 DOM/CSS，去掉外链与 file:// 提示
    skeleton = (PAPER / "index.html").read_text(encoding="utf-8")
    skeleton = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\s*', "", skeleton)
    skeleton = skeleton.replace('<link rel="stylesheet" href="./vendor/fonts/fonts.css">',
                                f"<style>{inline_paper_fonts()}</style>")
    paper_css = (PAPER / "paper.css").read_text(encoding="utf-8")
    paper_css = re.sub(r"--ui:\s*[^;]+;", f"--ui: {FONT_STACK_UI};", paper_css)
    paper_css = re.sub(r"--hand:\s*[^;]+;", f"--hand: {FONT_STACK};", paper_css)
    skeleton = skeleton.replace('<link rel="stylesheet" href="./paper.css">',
                                f"<style>{paper_css}</style>")
    skeleton = skeleton.replace("</head>", font_override_css(with_face=False) + "\n</head>")
    skeleton = re.sub(r'<img class="proof" src="[^"]+"', f'<img class="proof" src="{cover_url}"', skeleton)
    skeleton = skeleton.replace(
        '<p id="status" role="status" class="notice">本地预览：在本目录运行 python3 -m http.server 8000 --bind 127.0.0.1，再打开 http://127.0.0.1:8000/。</p>',
        '<p id="status" role="status" class="notice"></p>')
    skeleton = skeleton.replace("<title>纸上来信</title>", f"<title>{html_mod.escape(card['title'])}</title>")

    modules_b64 = {
        key: base64.b64encode(src.encode("utf-8")).decode("ascii")
        for key, src in src_map.items()
    }

    bootstrap = f"""
<script id="paper-card-data" type="application/json">{js_dump(card)}</script>
<script>
const __paperArt = {js_dump(art)};
const __paperJson = {js_dump(json_registry)};
const __paperSrc = {js_dump(modules_b64)};
const __paperUrls = {{}};
for (const [k, b64] of Object.entries(__paperSrc)) {{
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  let source = new TextDecoder().decode(bytes);
  source = source.replace(/BLOB:\\/\\/([\\w.-]+)/g, (_, dep) => __paperUrls[dep] || "about:blank");
  __paperUrls[k] = URL.createObjectURL(new Blob([source], {{ type: "text/javascript" }}));
}}
window.addEventListener('DOMContentLoaded', async () => {{
  try {{ await import(__paperUrls['app']); }}
  catch (error) {{ console.error(error); }}
}});
</script>"""
    skeleton = skeleton.replace('<script type="module" src="./app.js"></script>', bootstrap)
    return skeleton


# ---------------------------------------------------------------------------
# 引擎三：static（christmas-cards 四款美术；CSS 信封 / 火漆 / 拆信静态体验）
# ---------------------------------------------------------------------------

def build_static(preset: dict, cover: Path, music_url: str | None,
                 text: dict, volume: float | None, no_music: bool) -> str:
    theme = preset.get("theme") or preset["id"]
    accent = THEME_ACCENT.get(theme, "#8b3232")
    tpl_path = ROOT / "scripts" / "static_template.html"
    if not tpl_path.exists():
        raise BuildError("缺少 static 模板 scripts/static_template.html")
    tpl = tpl_path.read_text(encoding="utf-8")
    tpl = tpl.replace(
        '"Caveat", "Long Cang", "Kaiti SC", "STKaiti", "Songti SC", cursive, serif',
        FONT_STACK)
    tpl = tpl.replace("</head>", font_override_css() + "\n</head>")

    sfx_open = None if no_music else sfx_data_url("card-open")
    sfx_close = None if no_music else sfx_data_url("card-close")
    sfx_rub = None if no_music else sfx_data_url("rub-b")

    greeting = text["greeting"]
    message_html = html_mod.escape(text["message"]).replace("\n", "<br>")
    signature_html = "".join(
        f"<div class='sig-line'>{html_mod.escape(line)}</div>" for line in text["signature"])

    replacements = {
        "__TITLE__": html_mod.escape(preset.get("name") or theme),
        "__ACCENT__": accent,
        "__COVER__": prepare_image(cover),
        "__GREETING__": html_mod.escape(greeting),
        "__MESSAGE__": message_html,
        "__SIGNATURE__": signature_html,
        "__MUSIC__": music_url or "",
        "__SFX_OPEN__": sfx_open or "",
        "__SFX_CLOSE__": sfx_close or "",
        "__SFX_RUB__": sfx_rub or "",
        "__VOLUME__": str(volume if volume is not None else 0.8),
        "__DESCRIPTION__": html_mod.escape(preset.get("description") or ""),
        "__SOURCE__": html_mod.escape(preset.get("source") or ""),
    }
    for key, value in replacements.items():
        tpl = tpl.replace(key, value)
    return tpl


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="构建离线单文件贺卡")
    parser.add_argument("--preset", required=True, help="预设 id（manifest 中的条目）")
    parser.add_argument("--output", required=True, help="输出 .html 路径")
    parser.add_argument("--to", help="称呼")
    parser.add_argument("--message", help="正文原文")
    parser.add_argument("--from", dest="from_", help="落款")
    parser.add_argument("--cover", help="封面图片路径")
    parser.add_argument("--audio", help="上传的音频路径")
    parser.add_argument("--music-id", help="场合曲 id（对应 assets/audio/）")
    parser.add_argument("--engine", choices=["auto", "interactive", "paper", "static"],
                        default="auto")
    parser.add_argument("--audio-start", type=float, default=None)
    parser.add_argument("--audio-duration", type=float, default=None)
    parser.add_argument("--fade-in", type=float, default=None)
    parser.add_argument("--fade-out", type=float, default=None)
    parser.add_argument("--volume", type=float, default=None)
    parser.add_argument("--no-music", action="store_true", help="跳过背景音乐与 SFX 内嵌/控制")
    parser.add_argument("--manifest", default=str(MANIFEST_DEFAULT), help="manifest.json 路径")
    parser.add_argument("--theme", help="static 主题覆盖")
    parser.add_argument("--lang", default=None)
    args = parser.parse_args()

    manifest = load_manifest(resolve_path(args.manifest))
    preset = find_preset(args.preset, manifest)
    if args.theme:
        preset["theme"] = args.theme

    engine = route_engine(preset, args.engine)
    cover = resolve_cover(preset, args.cover, engine)
    text = compose_text(preset, args.to, args.message, args.from_)
    music_url = resolve_music(
        preset, args.music_id, args.audio, args.no_music,
        args.audio_start, args.audio_duration, args.fade_in, args.fade_out, args.volume)

    if engine == "interactive":
        page = build_interactive(preset, cover, music_url, text, args.volume, args.lang)
    elif engine == "paper":
        page = build_paper(preset, cover, music_url, text, args.volume)
    elif engine == "static":
        page = build_static(preset, cover, music_url, text, args.volume, args.no_music)
    else:
        raise BuildError(f"未知引擎：{engine}")

    out = resolve_path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")

    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"[build_card] engine={engine} preset={args.preset}")
    print(f"[build_card] output={out}")
    print(f"[build_card] size={size_mb:.2f} MiB music={'on' if music_url else 'off'}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BuildError as err:
        print(f"[build_card] ERROR: {err}", file=sys.stderr)
        sys.exit(2)
