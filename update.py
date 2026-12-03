#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch the upstream IPTV M3U, clean it, and write live.m3u (UTF-8)."""

import datetime
import pathlib
import re
import time
import urllib.request

SOURCE_URL = "https://lin.305362.xyz/dmj5f4"
MIRROR_URL = "https://tv.305362.xyz/tv/live.php?token=Sximw1"
OUTPUT = pathlib.Path(__file__).with_name("live.m3u")
NOTICE_KEYWORDS = ("QQ群", "无法播放", "更新12月", "更新1", "更新2")
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def fetch() -> str:
    last = None
    for url in (SOURCE_URL, MIRROR_URL):
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": UA, "Accept": "text/plain,*/*"},
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    text = resp.read().decode("utf-8", errors="replace")
                if "#EXTM3U" in text[:200]:
                    return text
                raise RuntimeError("返回内容不是 M3U")
            except Exception as exc:
                last = exc
                if attempt == 0:
                    time.sleep(3)
    raise RuntimeError("无法获取上游订阅: %s" % last)


def parse(text: str):
    out = []
    seen = set()
    counts = {}
    pending = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTM3U"):
            out.append(
                '#EXTM3U x-tvg-url="https://epg.catvod.com/epg.xml" '
                'catchup="append" '
                'catchup-source="?catchup=OVERWRITE&start=yyyyMMddHHmmss&end=yyyyMMddHHmmss"'
            )
            continue
        if line.startswith("#EXTINF"):
            pending = line
            continue
        if line.startswith("#"):
            out.append(line)
            continue
        if pending:
            title_match = re.search(r",([^,]*)$", pending)
            title = title_match.group(1).strip() if title_match else ""
            if any(k in title for k in NOTICE_KEYWORDS) and "频道" not in title:
                pending = None
                continue
            key = (pending, line)
            if key in seen:
                pending = None
                continue
            seen.add(key)
            group_match = re.search(r'group-title="([^"]*)"', pending)
            group = group_match.group(1) if group_match else "其他"
            counts[group] = counts.get(group, 0) + 1
            out.append(pending)
            out.append(line)
            pending = None

    return out, len(seen), counts


def main():
    lines, count, groups = parse(fetch())
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines.insert(1, "# 更新: %s | 频道: %d | 上游: %s" % (stamp, count, SOURCE_URL))
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("live.m3u: %d 频道 / %d 分组 / %d bytes" % (count, len(groups), OUTPUT.stat().st_size))


if __name__ == "__main__":
    main()
