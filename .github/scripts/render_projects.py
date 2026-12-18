#!/usr/bin/env python3
"""Render featured projects as one full-width sheet of Monsoon-style tiles.

Live data (stars, forks, language) comes from the GitHub REST API using the
workflow's default GITHUB_TOKEN. Descriptions are curated below.
Usage: render_projects.py --out dist [--sample]
"""
import argparse, json, os, textwrap, urllib.request
from html import escape

OWNER = "ni8hin"
PROJECTS = [  # (repo, display name, short description, language override)
    ("migr8", "migr8", "Safe Postgres migrations via an MCP server", None),
    ("differenti8", "differenti8", "See what behaviour changed before release", None),
    ("Ansible-Playbook-for-Automated-AWS-Infrastructure-Provisioning-and-Termination", "ansible-aws",
     "AWS web stack up and down with Ansible", "Ansible"),
    ("AWS-Infrastructure-Configuration-for-Web-Server-Deployment-with-Packer", "packer-terraform",
     "Golden AMI plus EC2 stack with Terraform", "HCL"),
]
LANG_COLOURS = {"TypeScript": "#3178c6", "HCL": "#844FBA", "Ansible": "#EE0000", "Python": "#3572A5",
                "JavaScript": "#f1e05a", "Shell": "#89e051", "Dockerfile": "#384d54", "Go": "#00ADD8"}
SANS = "system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
REPO_ICON = ("M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z")
STAR = ("M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z")
FORK = ("M5 5.372v.878c0 .414.336.75.75.75h4.5a.75.75 0 0 0 .75-.75v-.878a2.25 2.25 0 1 1 1.5 0v.878a2.25 2.25 0 0 1-2.25 2.25h-1.5v2.128a2.251 2.251 0 1 1-1.5 0V8.5h-1.5A2.25 2.25 0 0 1 3.5 6.25v-.878a2.25 2.25 0 1 1 1.5 0ZM5 3.25a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Zm6.75.75a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm-3 8.75a.75.75 0 1 0-1.5 0 .75.75 0 0 0 1.5 0Z")


def fetch(repo, token):
    req = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{repo}",
                                 headers={"Authorization": f"Bearer {token}", "User-Agent": "ni8hin-profile-projects",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    return {"stars": j["stargazers_count"], "forks": j["forks_count"], "language": j.get("language")}


def tile(p, x, y, W=200, H=104, f=1.0):
    """One project tile as an SVG group at (x, y). f scales the type for the phone layout."""
    pad = 14
    lines = textwrap.wrap(p["desc"], 26 if f == 1 else 24)[:2]
    lang = p["language"] or "-"
    col = LANG_COLOURS.get(lang, "#7f97a6")
    fn, fd, ff = 15 * f, 11.5 * f, 11 * f
    fy = H - 13
    sw = len(str(p["stars"])) * ff * 0.6 + 4
    g = [f'<g transform="translate({x} {y})">',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="12" fill="#0c1c2a" stroke="#1d3446"/>',
         f'<rect x="1" y="24" width="2.5" height="{H-48}" rx="1.25" fill="#4fe3d0" fill-opacity=".7"/>',
         f'<text x="{pad}" y="{10 + fn:.1f}" font-family="{SANS}" font-size="{fn:.1f}" font-weight="700" fill="#e4eceb">{escape(p["name"])}</text>']
    for i, l in enumerate(lines):
        g.append(f'<text x="{pad}" y="{14 + fn + fd * 1.55 + i * fd * 1.3:.1f}" font-family="{SANS}" font-size="{fd:.1f}" fill="#a9bcc6">{escape(l)}</text>')
    g.append(f'<circle cx="{pad + 4}" cy="{fy - ff*0.38:.1f}" r="{ff*0.38:.1f}" fill="{col}"/>')
    g.append(f'<text x="{pad + 4 + ff:.1f}" y="{fy}" font-family="{SANS}" font-size="{ff:.1f}" fill="#a9bcc6">{escape(lang)}</text>')
    g.append(f'<text x="{W - pad}" y="{fy}" text-anchor="end" font-family="{SANS}" font-size="{ff:.1f}" fill="#a9bcc6">{p["stars"]}</text>')
    g.append(f'<g transform="translate({W - pad - sw - ff*0.95:.1f} {fy - ff*0.82:.1f}) scale({ff/16:.3f})"><path fill="#7f97a6" d="{STAR}"/></g>')
    g.append("</g>")
    return "".join(g)


def sheet(projects, cols, f):
    """All tiles in one image that scales to the full README width."""
    W, H, gap = 200, (104 if f == 1 else 118), 13
    rows = -(-len(projects) // cols)
    VW, VH = cols * W + (cols - 1) * gap, rows * H + (rows - 1) * gap
    names = ", ".join(p["name"] for p in projects)
    body = "".join(tile(p, (i % cols) * (W + gap), (i // cols) * (H + gap), W, H, f) for i, p in enumerate(projects))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{VW}" height="{VH}" viewBox="0 0 {VW} {VH}" role="img" '
            f'aria-label="Featured projects: {escape(names)}"><title>Featured projects: {escape(names)}</title>{body}</svg>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN", "")
    projects = []
    for i, (repo, name, desc, lang) in enumerate(PROJECTS, 1):
        live = ({"stars": [0, 0, 2, 0][i - 1], "forks": [0, 0, 1, 0][i - 1], "language": ["TypeScript", "TypeScript", None, "HCL"][i - 1]}
                if a.sample else fetch(repo, token))
        projects.append({"name": name, "desc": desc, "language": lang or live["language"], "stars": live["stars"]})
    with open(os.path.join(a.out, "projects.svg"), "w") as f:
        f.write(sheet(projects, cols=4, f=1.0))
    with open(os.path.join(a.out, "projects-mobile.svg"), "w") as f:
        f.write(sheet(projects, cols=2, f=1.18))
    print(f"wrote projects.svg and projects-mobile.svg to {a.out}")


if __name__ == "__main__":
    main()
