"""Build top-languages.svg: most used languages across all repos you own (private included).

Only language totals are written to the image and the log; repository names are never printed.
"""
import json
import os
import urllib.request

TOKEN = os.environ["GH_TOKEN"]
IGNORED = {"HTML", "CSS", "SCSS", "Less", "Dockerfile", "Shell", "Makefile", "Batchfile", "PowerShell"}
LIMIT = 8
OUT = "top-languages.svg"

COLORS = {
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Go": "#00ADD8", "Python": "#3fb950",
    "Astro": "#ff5a03", "Java": "#b07219", "C#": "#178600", "C++": "#f34b7d", "C": "#555555",
    "Rust": "#dea584", "PHP": "#4F5D95", "Ruby": "#701516", "Kotlin": "#A97BFF", "Swift": "#F05138",
    "Dart": "#00B4AB", "Vue": "#41b883", "Svelte": "#ff3e00", "MDX": "#fcb32c", "Lua": "#000080",
    "Other": "#8b949e",
}


def get(url):
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def owned_repos():
    page = 1
    while True:
        batch = get(f"https://api.github.com/user/repos?affiliation=owner&per_page=100&page={page}")
        if not batch:
            return
        yield from batch
        page += 1


totals, count = {}, 0
for repo in owned_repos():
    if repo.get("fork"):
        continue
    count += 1
    for lang, size in get(repo["languages_url"]).items():
        if lang not in IGNORED:
            totals[lang] = totals.get(lang, 0) + size

print(f"Repositories analysed: {count}")
total = sum(totals.values())
ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
top = ranked[:LIMIT]
rest = sum(size for _, size in ranked[LIMIT:])
if rest:
    top = ranked[:LIMIT - 1] + [("Other", rest + ranked[LIMIT - 1][1])]
items = [(name, size / total * 100) for name, size in top] if total else []
# fold tiny languages (< 1%) into "Other" to keep the chart clean
small = sum(p for n, p in items if p < 1 or n == "Other")
items = [(n, p) for n, p in items if p >= 1 and n != "Other"]
if small >= 0.05:
    items.append(("Other", small))
for name, pct in items:
    print(f"{name}: {pct:.1f}%")

# ---- render ----
W, PAD = 460, 20
BAR_Y, BAR_H = 10, 10
rows = (len(items) + 1) // 2
H = BAR_Y + BAR_H + 22 + rows * 22 + 8
inner = W - 2 * PAD

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
    '<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:#8b949e;font-size:12px}</style>',
    f'<clipPath id="r"><rect x="{PAD}" y="{BAR_Y}" width="{inner}" height="{BAR_H}" rx="5"/></clipPath>',
    '<g clip-path="url(#r)">',
]
x = PAD
for name, pct in items:
    w = inner * pct / 100
    parts.append(f'<rect x="{x:.2f}" y="{BAR_Y}" width="{w + 0.5:.2f}" height="{BAR_H}" fill="{COLORS.get(name, "#8b949e")}"/>')
    x += w
parts.append("</g>")
for i, (name, pct) in enumerate(items):
    cx = PAD + (i % 2) * (inner / 2)
    cy = BAR_Y + BAR_H + 26 + (i // 2) * 22
    parts.append(f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{COLORS.get(name, "#8b949e")}"/>')
    parts.append(f'<text x="{cx + 16}" y="{cy}">{name} <tspan opacity="0.75">{pct:.1f}%</tspan></text>')
parts.append("</svg>")

with open(OUT, "w") as f:
    f.write("\n".join(parts) + "\n")
