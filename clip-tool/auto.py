"""inbox フォルダに入れた動画を自動で編集し、確認ページを作る。止めるときは Ctrl+C。"""
import argparse
import html
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
INBOX, OUTPUT = HERE / "inbox", HERE / "output"
VIDEOS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


def result_dir(video):
    return OUTPUT / video.stem.strip(" .")


def build_review():
    """完成した動画、投稿文、要確認の点を1ページに並べる。"""
    e, cards = html.escape, []
    for done in sorted(OUTPUT.glob("*/done"), key=lambda p: p.stat().st_mtime, reverse=True):
        folder = done.parent
        cards.append(f"<h2>{e(folder.name)}</h2><div class=grid>")
        items = [(kind, c) for kind, file in (("L", "long.json"), ("", "candidates.json"))
                 if (folder / file).exists()
                 for c in json.loads((folder / file).read_text(encoding="utf-8"))]
        for kind, c in items:
            name = f"{kind}{c['no']:02d}"
            thumb = f"{quote(folder.name)}/{name}_thumb.png"
            picture = f"<img src=\"{thumb}\" alt=サムネイル>" if kind else ""
            if not (folder / f"{name}.mp4").exists():
                continue
            post = (folder / f"{name}_post.txt").read_text(encoding="utf-8-sig")
            caution = f"<p class=warn>要確認: {e(str(c['caution']))}</p>" if c["caution"] else ""
            cards.append(
                f"<article{' class=long' if kind else ''}><video controls preload=metadata "
                f"src=\"{quote(folder.name)}/{name}.mp4\"></video>"
                f"{picture}<h3>{name} {e(c['title'])}</h3>{caution}<p>{e(str(c['reason']))}</p>"
                f"<textarea readonly rows=7>{e(post)}</textarea></article>")
        cards.append("</div>")
    (OUTPUT / "review.html").write_text(
        "<!doctype html><html lang=ja><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width'><title>確認ページ</title><style>"
        "body{font-family:Meiryo,sans-serif;margin:24px;background:#f5f5f5;color:#222}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px}"
        ".long{grid-column:1/-1;max-width:800px}img{width:320px;margin-top:10px}"
        "article{background:#fff;padding:14px;border-radius:8px}video{width:100%}"
        "h3{font-size:16px}p{font-size:14px}.warn{color:#b00020;font-weight:bold}"
        "textarea{width:100%;box-sizing:border-box;font:inherit;font-size:13px}</style>"
        "<h1>投稿前の確認</h1>" + "".join(cards), encoding="utf-8")


def ready(video):
    """コピーやダウンロードの途中で始めないよう、大きさが変わらなくなるのを待つ。"""
    size = video.stat().st_size
    time.sleep(3)
    return size > 0 and video.exists() and video.stat().st_size == size


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--count", type=int, default=3, help="1本の動画から作るショートの最大数")
    p.add_argument("--long", type=int, default=1, help="長尺の最大数。0なら作らない")
    p.add_argument("--once", action="store_true", help="今ある分だけ処理して終わる")
    a, extra = p.parse_known_args()  # 残りは clip.py にそのまま渡す
    INBOX.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    failed = set()
    print(f"待機中: {INBOX} に動画を入れてください（止めるときは Ctrl+C）")
    while True:
        for video in sorted(INBOX.iterdir()):
            if (video.suffix.lower() not in VIDEOS or video in failed
                    or (result_dir(video) / "done").exists() or not ready(video)):
                continue
            print(f"\n=== {video.name}")
            jobs = [["--mode", "long", "--count", str(a.long)]] if a.long else []
            if a.count:
                jobs.append(["--count", str(a.count), "--pick", "all"])
            code = 0
            for job in jobs:
                code = code or subprocess.run([sys.executable, str(HERE / "clip.py"),
                                               str(video), *job, *extra]).returncode
            if code:
                failed.add(video)
                print("この動画は失敗しました。上の内容を直し、起動し直すと再挑戦します。")
                continue
            (result_dir(video) / "done").touch()
            build_review()
            print(f"確認ページ: {OUTPUT / 'review.html'}")
        if a.once:
            sys.exit(1 if failed else 0)
        time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n終了しました。")
