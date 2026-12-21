#!/usr/bin/env python3
"""Render the latest long-form YouTube videos as Monsoon-style SVG cards.

Writes video-1.svg ... video-N.svg (newest first) with the thumbnail embedded,
so GitHub shows rounded cards with the title and date under each.
Usage: render_videos.py --playlist UULF... --out dist [--count 3] [--sample]
"""
import argparse, base64, os, textwrap, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime
from html import escape

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
UA = {"User-Agent": "ni8hin-profile-videos"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def latest(playlist, count):
    root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist}"))
    items = []
    for e in root.findall("a:entry", NS)[:count]:
        vid = e.find("yt:videoId", NS).text
        items.append({"title": e.find("a:title", NS).text,
                      "date": datetime.fromisoformat(e.find("a:published", NS).text).strftime("%b %-d, %Y"),
                      "thumb": "data:image/jpeg;base64," + base64.b64encode(
                          get(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg")).decode()})
    return items


def card(v):
    W, TH, H, r = 320, 180, 262, 14
    lines = textwrap.wrap(v["title"], 36)[:2]
    if len(textwrap.wrap(v["title"], 36)) > 2:
        lines[1] = lines[1][:33].rstrip() + "…"
    sans = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
    text = "".join(f'<text x="14" y="{206 + i * 19}" font-family="{sans}" font-size="14.5" font-weight="600" '
                   f'fill="#e4eceb">{escape(l)}</text>' for i, l in enumerate(lines))
    gap = 12  # transparent margin on each side, so cards never touch
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W + 2 * gap}" height="{H}" '
            f'viewBox="{-gap} 0 {W + 2 * gap} {H}" role="img" aria-label="{escape(v["title"])}">'
            f'<title>{escape(v["title"])}</title>'
            f'<defs><clipPath id="c"><path d="M{r},0 H{W-r} A{r},{r} 0 0 1 {W},{r} V{TH} H0 V{r} A{r},{r} 0 0 1 {r},0 Z"/></clipPath></defs>'
            f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="{r}" fill="#0c1c2a" stroke="#1d3446"/>'
            f'<image href="{v["thumb"]}" xlink:href="{v["thumb"]}" width="{W}" height="{TH}" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)"/>'
            f'<rect y="{TH}" width="{W}" height="2" fill="#4fe3d0" fill-opacity=".55"/>'
            f'{text}<text x="14" y="{H-16}" font-family="{sans}" font-size="12" fill="#7f97a6">{escape(v["date"])}</text>'
            f'</svg>')


def sample(count):
    titles = ["Monitoring vs Observability: All Green but Still Slow?",
              "if, else and else-if in Java (Make Decisions!) | Java for Beginners #7",
              "AWS ALB vs NLB: Which Load Balancer Do You Actually Need?"]
    out = []
    for i, t in enumerate(titles[:count]):
        ph = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><defs><linearGradient id="g" x1="0" x2="1" y1="0" y2="1">'
              f'<stop offset="0" stop-color="#123a44"/><stop offset="1" stop-color="#0a1a26"/></linearGradient></defs>'
              f'<rect width="320" height="180" fill="url(#g)"/><circle cx="160" cy="80" r="24" fill="#4fe3d0" fill-opacity=".18" stroke="#4fe3d0"/>'
              f'<path d="M152 68l20 12-20 12z" fill="#4fe3d0"/><text x="160" y="140" text-anchor="middle" font-family="sans-serif" '
              f'font-size="11" fill="#7f97a6">thumbnail stand-in</text></svg>')
        out.append({"title": t, "date": ["Dec 18, 2026", "Dec 18, 2026", "Dec 17, 2026"][i],
                     "thumb": "data:image/svg+xml;base64," + base64.b64encode(ph.encode()).decode()})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--playlist", default="UULFxyFLwNkmDEi4dkEWE6VyFA")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--count", type=int, default=3)
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    try:
        vids = sample(a.count) if a.sample else latest(a.playlist, a.count)
    except Exception as e:  # YouTube occasionally refuses CI servers
        kept = all(os.path.exists(os.path.join(a.out, f"video-{i}.svg")) for i in range(1, a.count + 1))
        print(f"::warning::YouTube feed unavailable ({e}); {'keeping previous cards' if kept else 'no previous cards to keep'}")
        if kept:
            return
        raise
    for i, v in enumerate(vids, 1):
        with open(os.path.join(a.out, f"video-{i}.svg"), "w") as f:
            f.write(card(v))
    print(f"wrote {len(vids)} video cards to {a.out}")


if __name__ == "__main__":
    main()
