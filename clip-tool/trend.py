"""登録者数のわりに伸びている日本語ショートを探す。使い方は README.md。"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://youtube.googleapis.com/youtube/v3/"


def get(name, **params):
    req = urllib.request.Request(API + name + "?" + urllib.parse.urlencode(params),
                                 headers={"X-Goog-Api-Key": os.environ["YOUTUBE_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTubeへの問い合わせに失敗 ({e.code}): "
                 + e.read().decode("utf-8", "replace")[:500])


def seconds(text):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", text or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def items_by_id(name, part, ids):
    found, ids = {}, list(ids)
    for i in range(0, len(ids), 50):
        for x in get(name, part=part, id=",".join(ids[i:i + 50]), maxResults=50).get("items", []):
            found[x["id"]] = x
    return found


def research(words, days, min_views):
    now = datetime.now(timezone.utc)
    after = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    genre = {}
    for word in words:
        r = get("search", part="id", type="video", q=word, order="viewCount", maxResults=50,
                videoDuration="short", regionCode="JP", relevanceLanguage="ja",
                publishedAfter=after)
        for x in r.get("items", []):
            genre.setdefault(x["id"]["videoId"], word)
    videos = items_by_id("videos", "snippet,statistics,contentDetails", genre)
    channels = items_by_id("channels", "statistics",
                           {v["snippet"]["channelId"] for v in videos.values()})
    rows = []
    for vid, v in videos.items():
        sn, length = v["snippet"], seconds(v["contentDetails"].get("duration"))
        views = int(v["statistics"].get("viewCount", 0))
        # ひらがな・カタカナの無い題名は、海外の動画とみなして外す
        if not 0 < length <= 180 or views < min_views or not re.search("[ぁ-んァ-ヶ]", sn["title"]):
            continue
        subs = channels.get(sn["channelId"], {}).get("statistics", {}).get("subscriberCount")
        rows.append({"ジャンル": genre[vid], "題名": sn["title"], "再生数": views,
                     "登録者": int(subs) if subs else "", "登録者比":
                     round(views / int(subs), 1) if subs and int(subs) else "",
                     "秒": length, "公開日": sn["publishedAt"][:10],
                     "チャンネル": sn["channelTitle"], "URL": f"https://youtu.be/{vid}"})
    return sorted(rows, key=lambda r: r["登録者比"] or 0, reverse=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("words", nargs="+", help="調べるジャンルや言葉")
    p.add_argument("--days", type=int, default=30)
    p.add_argument("--min-views", type=int, default=50000)
    p.add_argument("--out", type=Path,
                   default=Path(__file__).resolve().parent / "output" / "trend.csv")
    a = p.parse_args()
    if not os.environ.get("YOUTUBE_API_KEY"):
        sys.exit("環境変数 YOUTUBE_API_KEY がありません。")
    rows = research(a.words, a.days, a.min_views)
    if not rows:
        sys.exit("条件に合う動画がありませんでした。")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        # Excelで数式として実行されないようにする
        w.writerows({k: "'" + v if isinstance(v, str) and v.startswith(tuple("=+-@")) else v
                     for k, v in r.items()} for r in rows)
    for word in a.words:
        g = [r for r in rows if r["ジャンル"] == word]
        small = [r for r in g if r["登録者"] != "" and r["登録者"] < 10000]
        print(f"\n■ {word}: 該当 {len(g)}本 / うち登録者1万人未満 {len(small)}本")
        for r in g[:5]:
            print(f"  {r['再生数']:,}回 登録者比{r['登録者比'] or '-'}倍 {r['秒']}秒 {r['題名'][:40]}")
    print(f"\n一覧: {a.out}")


if __name__ == "__main__":
    main()
