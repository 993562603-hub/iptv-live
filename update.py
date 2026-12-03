#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch the upstream IPTV M3U, clean it, and write live.m3u (UTF-8)."""

import datetime
import pathlib
import re
import time
import urllib.request

SOURCE_URL = "https://lin.305362.xyz/dmj5f4"
OUTPUT = pathlib.Path(__file__).with_name("live.m3u")
LITE_OUTPUT = pathlib.Path(__file__).with_name("lite.m3u")
LITE_LIMIT = 500
PRIORITY_GROUPS = (
    "央卫综合", "央卫电视", "央卫代理", "地方台", "体育-今天", "体育频道",
    "粤港澳台", "粤港特区", "少儿频道", "电影综艺", "咪咕直播", "4 K-频道", "其他频道",
)
NOTICE_KEYWORDS = ("QQ群", "无法播放", "更新12月", "更新1", "更新2")


def fetch() -> str:
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                SOURCE_URL,
                headers={
                    "User-Agent": "Mozilla/5.0 (compatible; live-m3u-updater/1.0)",
                    "Accept": "text/plain,*/*",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except Exception as exc:  # retry transient network errors
            last = exc
            if attempt < 2:
                time.sleep(5)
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


def select_lite(lines, limit=LITE_LIMIT):
    """Keep a small, high-value subset for players with a channel-count cap."""
    pairs = []
    for i in range(0, len(lines) - 1, 2):
        info, url = lines[i], lines[i + 1]
        if not info.startswith("#EXTINF") or url.startswith("#"):
            continue
        match = re.search(r'group-title="([^"]*)"', info)
        pairs.append((match.group(1) if match else "其他", info, url))

    picked = []
    used = set()
    for wanted in (None,) + PRIORITY_GROUPS:
        for group, info, url in pairs:
            if len(picked) >= limit:
                break
            if wanted is not None and group != wanted:
                continue
            key = (info, url)
            if key in used:
                continue
            used.add(key)
            picked.append((info, url))
        if len(picked) >= limit:
            break
    return picked


def main():
    lines, count, groups = parse(fetch())
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines.insert(1, "# 更新: %s | 频道: %d | 上游: %s" % (stamp, count, SOURCE_URL))
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    lite = select_lite(lines[2:])
    lite_lines = [lines[0], "# 精简版 | 更新: %s | 频道: %d" % (stamp, len(lite))]
    for info, url in lite:
        lite_lines.extend((info, url))
    LITE_OUTPUT.write_text("\n".join(lite_lines) + "\n", encoding="utf-8", newline="\n")
    print("live.m3u: %d 频道 / %d 分组 / %d bytes" % (count, len(groups), OUTPUT.stat().st_size))
    print("lite.m3u: %d 频道 / %d bytes" % (len(lite), LITE_OUTPUT.stat().st_size))


if __name__ == "__main__":
    main()
