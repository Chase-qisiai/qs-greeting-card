#!/usr/bin/env python3
"""
离线结构校验：检查构建出的单文件贺卡是否满足自包含约束。

检查项：
  1. 文件体积 ≤ 20 MiB；
  2. 无外部资源引用（http/https///、相对路径脚本/样式/图片/音频/字体）；
  3. 无 fetch / XMLHttpRequest / card.json / file:// / http.server 依赖；
  4. 图片/音频/字体资源均为 data: 内嵌（或内联 CSS/JS）；
  5. 关键祝福文本（称呼/正文/落款）存在于页面。

用法：
  python3 scripts/validate_card.py <card.html> [--to 称呼] [--message 正文] [--from 落款]
      [--max-mb 20]
退出码：0 通过；1 有失败项。
"""
from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

RESOURCE_TAGS = re.compile(
    r"<(script|link|img|audio|video|source|image)\b[^>]*?(?:src|href)=\"([^\"]+)\"",
    re.IGNORECASE,
)
CSS_URL = re.compile(r"url\(\s*['\"]?([^)'\"]+)['\"]?\s*\)", re.IGNORECASE)
REL_SUFFIX = (".js", ".css", ".webp", ".png", ".jpg", ".jpeg", ".gif", ".svg",
              ".woff", ".woff2", ".m4a", ".mp3", ".ogg", ".wav", ".json")
BANNED = ["fetch(", "XMLHttpRequest", "card.json", "http.server", "file://", "ws://"]


def classify(url: str) -> str | None:
    """返回违规说明；合规返回 None。"""
    u = url.strip().strip("'\"")
    if u.startswith("data:") or u.startswith("blob:") or u.startswith("#"):
        return None
    if u.startswith(("http://", "https://", "//")):
        return f"外部网络资源：{u}"
    if u.startswith("file://"):
        return f"file:// 依赖：{u}"
    if u.startswith(REL_SUFFIX) or "/" in u and not u.startswith(("{", "var(", "calc(")):
        return f"相对路径资源未内嵌：{u}"
    return None


def strip_comments(page: str) -> str:
    """去掉 CSS/JS 块注释与 HTML 注释，只扫可执行内容里的禁用依赖。"""
    out = re.sub(r"/\*[\s\S]*?\*/", " ", page)
    out = re.sub(r"<!--[\s\S]*?-->", " ", out)
    return out


def strip_text(page: str) -> str:
    # 内联 JSON 数据块里也存祝福文本（#card-data / #paper-card-data），保留参与检索
    json_blocks = " ".join(
        m.group(1) for m in re.finditer(
            r'<script[^>]*type="application/json"[^>]*>([\s\S]*?)</script>',
            page, flags=re.IGNORECASE))
    no_tags = re.sub(r"<script[\s\S]*?</script>", " ", page, flags=re.IGNORECASE)
    no_tags = re.sub(r"<style[\s\S]*?</style>", " ", no_tags, flags=re.IGNORECASE)
    no_tags = re.sub(r"<[^>]+>", " ", no_tags)
    return html.unescape(no_tags + " " + json_blocks)


def main() -> int:
    parser = argparse.ArgumentParser(description="校验离线单文件贺卡")
    parser.add_argument("card", help="待校验 .html 路径")
    parser.add_argument("--to", default=None, help="期望出现的称呼")
    parser.add_argument("--message", default=None, help="期望出现的正文片段")
    parser.add_argument("--from", dest="from_", default=None, help="期望出现的落款")
    parser.add_argument("--max-mb", type=float, default=20.0)
    args = parser.parse_args()

    path = Path(args.card)
    failures: list[str] = []
    warnings: list[str] = []

    if not path.exists():
        print(f"FAIL 文件不存在：{path}")
        return 1
    page = path.read_text(encoding="utf-8")

    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > args.max_mb:
        failures.append(f"体积 {size_mb:.2f} MiB 超过上限 {args.max_mb} MiB")

    # 外部 / 相对资源引用
    for tag, url in RESOURCE_TAGS.findall(page):
        if tag.lower() == "link" and url.startswith("#"):
            continue
        problem = classify(url)
        if problem:
            failures.append(problem)

    for url in CSS_URL.findall(page):
        problem = classify(url)
        if problem:
            failures.append(problem)

    # 禁用的运行时依赖（注释不计入）
    executable = strip_comments(page)
    for token in BANNED:
        if token in executable:
            failures.append(f"存在禁用依赖标记：{token}")

    # 祝福文本
    visible = strip_text(page)
    for label, value in (("称呼", args.to), ("正文", args.message), ("落款", args.from_)):
        if value and value.strip() and value.strip() not in visible:
            failures.append(f"页面未找到{label}文本：{value.strip()!r}")

    # 必须有内联脚本（交互引擎）或至少有内联样式
    if "<style" not in page and "data:font" not in page:
        warnings.append("页面没有内联样式块")

    print(f"校验文件：{path}")
    print(f"体积：{size_mb:.2f} MiB")
    if warnings:
        for w in warnings:
            print(f"WARN  {w}")
    if failures:
        for f in failures:
            print(f"FAIL  {f}")
        print(f"结果：不通过（{len(failures)} 项失败）")
        return 1
    print("结果：通过（自包含、无外链、无 fetch、祝福文本在位）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
