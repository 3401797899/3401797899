#!/usr/bin/env python3
"""Sync latest posts from codebai.cn RSS feed into README.md."""

from __future__ import annotations

import email.utils
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

RSS_URL = "https://www.codebai.cn/index.xml"
README_PATH = pathlib.Path(__file__).resolve().parents[2] / "README.md"
MAX_POSTS = 5
START_MARKER = "<!-- BLOG-POST-LIST:START -->"
END_MARKER = "<!-- BLOG-POST-LIST:END -->"


def fetch_posts(url: str, limit: int = MAX_POSTS) -> list[tuple[str, str, str]]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "codebai-profile-updater/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    posts: list[tuple[str, str, str]] = []
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_raw = (item.findtext("pubDate") or "").strip()
        if not title or not link:
            continue

        date_str = ""
        if pub_raw:
            try:
                dt = email.utils.parsedate_to_datetime(pub_raw)
                date_str = dt.strftime("%Y-%m-%d")
            except Exception:
                date_str = pub_raw[:10]

        posts.append((date_str, title, link))
    return posts


def format_posts(posts: list[tuple[str, str, str]]) -> str:
    lines = []
    for date_str, title, link in posts:
        safe_title = title.replace("[", r"\[").replace("]", r"\]")
        if date_str:
            lines.append(f"- `{date_str}` · [{safe_title}]({link})")
        else:
            lines.append(f"- [{safe_title}]({link})")
    return "\n".join(lines)


def update_readme(readme_path: pathlib.Path, block: str) -> bool:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"({re.escape(START_MARKER)})(.*?)({re.escape(END_MARKER)})",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise RuntimeError(f"Markers {START_MARKER} / {END_MARKER} not found in {readme_path}")

    updated = pattern.sub(rf"\1\n{block}\n\3", content, count=1)
    if updated == content:
        return False

    readme_path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    posts = fetch_posts(RSS_URL, MAX_POSTS)
    if not posts:
        print("No posts fetched from RSS feed.", file=sys.stderr)
        return 1

    changed = update_readme(README_PATH, format_posts(posts))
    print(f"Synced {len(posts)} posts (changed={changed}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
