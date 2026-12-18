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
      contributionCalendar { totalContributions }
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


def render(u, t):
    cc = u["contributionsCollection"]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    stats = [("Contributions", cc["contributionCalendar"]["totalContributions"]),
             ("Commits", cc["totalCommitContributions"]),
             ("Pull requests", cc["totalPullRequestContributions"]),
             ("Stars earned", stars),
             ("Public repos", u["repositories"]["totalCount"])]
    W, H, pad, gap = 640, 150, 20, 10
    sans = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
    mono = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="GitHub activity: {stats[0][1]} contributions in the last year">',
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{t["bg"]}" stroke="{t["border"]}"/>',
           f'<text x="{pad}" y="33" font-family="{mono}" font-size="12" letter-spacing="1.2" fill="{t["accent"]}">LAST 12 MONTHS</text>',
           f'<text x="{W-pad}" y="33" text-anchor="end" font-family="{mono}" font-size="11" fill="{t["muted"]}">'
           f'updated {date.today():%b %d, %Y}</text>']
    tw = (W - 2 * pad - gap * (len(stats) - 1)) / len(stats)
    for i, (label, val) in enumerate(stats):
        x = pad + i * (tw + gap)
        out.append(f'<rect x="{x:.1f}" y="50" width="{tw:.1f}" height="80" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>')
        out.append(f'<text x="{x+tw/2:.1f}" y="92" text-anchor="middle" font-family="{sans}" font-size="30" font-weight="700" fill="{t["text"]}">{fmt(val)}</text>')
        out.append(f'<text x="{x+tw/2:.1f}" y="116" text-anchor="middle" font-family="{sans}" font-size="13" fill="{t["muted"]}">{escape(label)}</text>')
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
