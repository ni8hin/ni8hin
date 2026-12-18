#!/usr/bin/env python3
"""Featured projects: the four most recently updated public repos, as Monsoon tiles.

Each day this picks the owner's newest-pushed public repos (no forks, no archived
repos, not the profile repo), draws one SVG tile per repo, and rewrites the README
block between <!-- PROJECTS:START --> and <!-- PROJECTS:END --> so each tile links
to its repo. Uses only the workflow's default GITHUB_TOKEN.
Usage: render_projects.py --out dist --readme README.md [--count 4] [--sample]
"""
import argparse, json, os, re, textwrap, urllib.request
from datetime import datetime, timezone
from html import escape

OWNER = "ni8hin"
SKIP = {OWNER}  # the profile repo itself
RAW = f"https://raw.githubusercontent.com/{OWNER}/{OWNER}/output"
LANG_COLOURS = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Python": "#3572A5", "HCL": "#844FBA",
                "Go": "#00ADD8", "Shell": "#89e051", "Dockerfile": "#384d54", "Java": "#b07219",
                "TeX": "#3D6117", "HTML": "#e34c26", "CSS": "#563d7c", "Rust": "#dea584"}
SANS = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
STAR = ("M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z")


def latest(count, token):
    req = urllib.request.Request(f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=pushed&per_page=100",
                                 headers={"Authorization": f"Bearer {token}", "User-Agent": "ni8hin-profile-projects",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        repos = json.load(r)
    picked = [x for x in repos if not (x["private"] or x["fork"] or x["archived"] or x["name"] in SKIP)][:count]
    return [{"name": x["name"], "url": x["html_url"], "desc": (x.get("description") or "").strip(),
             "language": x.get("language"), "stars": x["stargazers_count"], "pushed": x["pushed_at"]} for x in picked]


def clip(text, n):
    return text if len(text) <= n else text[: n - 1].rstrip(" -_,.;:") + "…"


def tile(p):
    W, H, mx, my, pad = 200, 104, 3.5, 4, 14
    updated = datetime.strptime(p["pushed"][:10], "%Y-%m-%d").strftime("%b %-d, %Y")
    desc = p["desc"] or f"Updated {updated}"
    lines = textwrap.wrap(desc, 27)
    if len(lines) > 2:
        lines = [lines[0], clip(" ".join(lines[1:]), 27)]
    lang = p["language"] or "Other"
    col = LANG_COLOURS.get(lang, "#7f97a6")
    fy = H - 13
    sw = len(str(p["stars"])) * 6.6 + 4
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 2*mx:g}" height="{H + 2*my}" '
           f'viewBox="{-mx:g} {-my} {W + 2*mx:g} {H + 2*my}" role="img" aria-label="{escape(p["name"])}">'
           f'<title>{escape(p["name"])}: {escape(desc)}</title>',
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="#0c1c2a" stroke="#1d3446"/>',
           f'<rect x="1" y="24" width="2.5" height="{H-48}" rx="1.25" fill="#4fe3d0" fill-opacity=".7"/>',
           f'<text x="{pad}" y="25" font-family="{SANS}" font-size="14.5" font-weight="700" fill="#e4eceb">{escape(clip(p["name"], 21))}</text>']
    for i, l in enumerate(lines):
        out.append(f'<text x="{pad}" y="{45 + i*14}" font-family="{SANS}" font-size="11.2" '
                   f'fill="{"#a9bcc6" if p["desc"] else "#7f97a6"}">{escape(l)}</text>')
    out.append(f'<circle cx="{pad + 4}" cy="{fy - 4}" r="4" fill="{col}"/>')
    out.append(f'<text x="{pad + 12}" y="{fy}" font-family="{SANS}" font-size="11" fill="#a9bcc6">{escape(lang)}</text>')
    out.append(f'<text x="{W - pad}" y="{fy}" text-anchor="end" font-family="{SANS}" font-size="11" fill="#a9bcc6">{p["stars"]}</text>')
    out.append(f'<g transform="translate({W - pad - sw - 11:.1f} {fy - 9.5}) scale(.68)"><path fill="#7f97a6" d="{STAR}"/></g>')
    out.append("</svg>")
    return "".join(out)


def update_readme(path, projects):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    links = "".join(f'<a href="{p["url"]}"><img src="{RAW}/project-{i}.svg?v={stamp}-{p["name"]}" width="207" height="112" '
                    f'alt="{escape(p["name"])}" /></a>' for i, p in enumerate(projects, 1))
    text = open(path).read()
    new, n = re.subn(r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->",
                     lambda _: f"<!-- PROJECTS:START -->{links}<!-- PROJECTS:END -->", text, flags=re.S)
    if n != 1:
        raise SystemExit("README needs exactly one PROJECTS:START/END block")
    if new != text:
        open(path, "w").write(new)
        print("README projects block updated")


def sample():
    return [{"name": "differenti8", "url": "https://github.com/ni8hin/differenti8", "desc": "", "language": "TypeScript", "stars": 0, "pushed": "2026-12-15T00:00:00Z"},
            {"name": "migr8", "url": "https://github.com/ni8hin/migr8", "desc": "Know what changes before your database does. MCP server for safe PostgreSQL/Supabase migrations.", "language": "TypeScript", "stars": 0, "pushed": "2026-12-15T00:00:00Z"},
            {"name": "k8s", "url": "https://github.com/ni8hin/k8s", "desc": "", "language": "Dockerfile", "stars": 0, "pushed": "2023-09-02T00:00:00Z"},
            {"name": "devops-flask-docker-playbook", "url": "https://github.com/ni8hin/devops-flask-docker-playbook", "desc": "", "language": None, "stars": 0, "pushed": "2023-07-04T00:00:00Z"}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--readme")
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    projects = sample() if a.sample else latest(a.count, os.environ["GITHUB_TOKEN"])
    os.makedirs(a.out, exist_ok=True)
    for i, p in enumerate(projects, 1):
        with open(os.path.join(a.out, f"project-{i}.svg"), "w") as f:
            f.write(tile(p))
    if a.readme:
        update_readme(a.readme, projects)
    print("featured:", ", ".join(p["name"] for p in projects))


if __name__ == "__main__":
    main()
