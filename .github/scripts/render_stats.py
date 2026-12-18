#!/usr/bin/env python3
"""Render the Monsoon-themed GitHub stats card (dark + light) for the profile README.

Uses only the standard library and the workflow's default GITHUB_TOKEN.
Usage: render_stats.py --login ni8hin --out dist [--sample]
"""
import argparse, json, os, random, urllib.request
from datetime import date, timedelta
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}
"""

THEMES = {
    "dark": dict(bg="#06101a", panel="#0c1c2a", border="#12283a", text="#e4eceb", muted="#7f97a6",
                 accent="#4fe3d0", amber="#f2c36b",
                 ramp=["#0f2633", "#0f4f55", "#14897f", "#2fc2ad", "#8bd17c"]),
    "light": dict(bg="#f4f9fa", panel="#ffffff", border="#d6e6ea", text="#06101a", muted="#4b6474",
                  accent="#0f9c8b", amber="#b7791f",
                  ramp=["#e3eef1", "#b5e8df", "#6fd3c2", "#22ad99", "#3f8f33"]),
}


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "ni8hin-profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def sample():
    rnd = random.Random(8)
    start = date.today() - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)
    weeks, d = [], start
    while d <= date.today():
        days = []
        for _ in range(7):
            if d > date.today():
                break
            busy = rnd.random()
            n = 0 if busy < .35 else int(rnd.expovariate(.25)) + 1
            days.append({"contributionCount": n, "date": d.isoformat(), "weekday": (d.weekday() + 1) % 7})
            d += timedelta(days=1)
        weeks.append({"contributionDays": days})
    total = sum(x["contributionCount"] for w in weeks for x in w["contributionDays"])
    return {"followers": {"totalCount": 42},
            "repositories": {"totalCount": 18, "nodes": [{"stargazerCount": 2}] * 3},
            "contributionsCollection": {"totalCommitContributions": int(total * .7),
                                        "totalPullRequestContributions": 31, "totalIssueContributions": 12,
                                        "contributionCalendar": {"totalContributions": total, "weeks": weeks}}}


def fmt(n):
    return f"{n/1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def best_streak(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        best = max(best, run)
    return best


def sparkline(weekly, x, y, w, h, t):
    """Smooth area chart of weekly contribution totals."""
    top = max(weekly) or 1
    pts = [(x + i * w / (len(weekly) - 1), y + h - (v / top) * h) for i, v in enumerate(weekly)]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cx = (x0 + x1) / 2
        d += f" C{cx:.1f},{y0:.1f} {cx:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
    area = d + f" L{x+w:.1f},{y+h:.1f} L{x:.1f},{y+h:.1f} Z"
    lx, ly = pts[-1]
    return (f'<defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="stroke" x1="0" x2="1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{t["accent"]}"/></linearGradient></defs>'
            f'<path d="{area}" fill="url(#fill)"/>'
            f'<path d="{d}" fill="none" stroke="url(#stroke)" stroke-width="2" stroke-linejoin="round"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="7" fill="{t["accent"]}" fill-opacity=".2">'
            f'<animate attributeName="r" values="4;9;4" dur="2.4s" repeatCount="indefinite"/>'
            f'<animate attributeName="fill-opacity" values=".35;0;.35" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.5" fill="{t["accent"]}"/>')


def render(u, t):
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]][-52:]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    stats = [("Contributions", fmt(cal["totalContributions"])),
             ("Commits", fmt(cc["totalCommitContributions"])),
             ("Pull requests", fmt(cc["totalPullRequestContributions"])),
             ("Best streak", f"{best_streak(days)}d"),
             ("Stars earned", fmt(stars)),
             ("Public repos", fmt(u["repositories"]["totalCount"]))]
    W, H, pad, gap = 640, 262, 20, 8
    sans = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
    mono = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="GitHub activity: {cal["totalContributions"]} contributions in the last year">',
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<text x="{pad}" y="33" font-family="{mono}" font-size="12" letter-spacing="1.2" fill="{t["accent"]}">LAST 12 MONTHS</text>',
           f'<text x="{W-pad}" y="33" text-anchor="end" font-family="{mono}" font-size="11" fill="{t["muted"]}">'
           f'updated {date.today():%b %d, %Y}</text>']
    tw = (W - 2 * pad - gap * (len(stats) - 1)) / len(stats)
    for i, (label, val) in enumerate(stats):
        x = pad + i * (tw + gap)
        out.append(f'<rect x="{x:.1f}" y="50" width="{tw:.1f}" height="76" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>')
        out.append(f'<text x="{x+tw/2:.1f}" y="90" text-anchor="middle" font-family="{sans}" font-size="27" font-weight="700" fill="{t["text"]}">{escape(val)}</text>')
        out.append(f'<text x="{x+tw/2:.1f}" y="112" text-anchor="middle" font-family="{sans}" font-size="11.5" fill="{t["muted"]}">{escape(label)}</text>')
    out.append(f'<text x="{pad}" y="154" font-family="{mono}" font-size="11" fill="{t["muted"]}">weekly contributions</text>')
    out.append(f'<text x="{W-pad}" y="154" text-anchor="end" font-family="{mono}" font-size="11" fill="{t["muted"]}">'
               f'this week <tspan fill="{t["accent"]}" font-weight="700">{weekly[-1] if weekly else 0}</tspan></text>')
    if len(weekly) > 1:
        out.append(sparkline(weekly, pad, 168, W - 2 * pad, 72, t))
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--login", default="ni8hin")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample", action="store_true", help="render with fake data (local preview)")
    a = ap.parse_args()
    user = sample() if a.sample else fetch(a.login, os.environ["GITHUB_TOKEN"])
    os.makedirs(a.out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(a.out, f"stats-{name}.svg"), "w") as f:
            f.write(render(user, theme))
    print(f"wrote stats-dark.svg and stats-light.svg to {a.out}")


if __name__ == "__main__":
    main()
