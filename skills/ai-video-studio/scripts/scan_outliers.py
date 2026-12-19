#!/usr/bin/env python3
"""Find outlier videos in a niche before choosing a topic or a title.

Searches YouTube for each query, collects the channels that show up, reads up to
--per-channel recent uploads of each channel, and scores every video by
views / channel median views (the same ratio vidIQ and 1of10 call "outlier").
Needs only yt-dlp, no API key.

Example:
  scan_outliers.py --query "tiếng Việt cổ" --query "nguồn gốc tiếng Việt" --out outliers.json
"""
import argparse
import json
import statistics
import subprocess
import sys

# Tab separated, so a "|" inside a title does not shift the fields.
FMT = "\t".join(["%(view_count)s", "%(duration)s", "%(channel_url)s", "%(channel)s", "%(title)s", "%(id)s"])


def ytdlp(args, timeout):
    try:
        out = subprocess.run(["yt-dlp", "--flat-playlist", "--print", FMT, *args],
                             capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return []
    return [line.split("\t") for line in out.splitlines() if line.count("\t") == 5]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", action="append", required=True, help="search phrase, repeat for more")
    ap.add_argument("--results", type=int, default=20, help="search results per query (default 20)")
    ap.add_argument("--per-channel", type=int, default=150, help="recent uploads read per channel (default 150)")
    ap.add_argument("--min-videos", type=int, default=15, help="skip channels with fewer uploads (default 15)")
    ap.add_argument("--min-ratio", type=float, default=5.0, help="ratio printed as outlier (default 5)")
    ap.add_argument("--top", type=int, default=40, help="rows printed (default 40)")
    ap.add_argument("--timeout", type=int, default=300, help="seconds per yt-dlp call (default 300)")
    ap.add_argument("--out", required=True, help="JSON file with every scored video")
    a = ap.parse_args()

    channels = {}
    for q in a.query:
        for r in ytdlp([f"ytsearch{a.results}:{q}"], a.timeout):
            if r[2].startswith("http"):
                channels.setdefault(r[2], r[3])
    print(f"{len(channels)} channels from {len(a.query)} queries", file=sys.stderr)

    rows = []
    for url, name in channels.items():
        vids = [r for r in ytdlp(["--playlist-end", str(a.per_channel), url + "/videos"], a.timeout)
                if r[0].isdigit()]
        if len(vids) < a.min_videos:
            continue
        med = statistics.median(int(r[0]) for r in vids)
        for r in vids:
            rows.append({"channel": name, "channel_url": url, "median": med, "n": len(vids),
                         "views": int(r[0]), "ratio": int(r[0]) / max(med, 1),
                         "duration": r[1], "title": r[4], "id": r[5]})
        print(f"{name}: {len(vids)} videos, median {med:,.0f}", file=sys.stderr)

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    top = sorted((r for r in rows if r["ratio"] >= a.min_ratio), key=lambda r: -r["ratio"])[:a.top]
    for r in top:
        print(f'{r["ratio"]:7.0f}x {r["views"]:>10,} {r["channel"][:24]:24} {r["title"][:80]} https://youtu.be/{r["id"]}')
    print(f"{len(rows)} videos scored, {len(top)} outliers >= {a.min_ratio}x printed; all in {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
