#!/usr/bin/env python3
"""Regenerate assets/stats-summary.svg from public GitHub API data (zero dependencies)."""

import collections
import datetime
import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "lakkshyajhaaa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.path.join("assets", "stats-summary.svg")

COLORS = {
    "C++": "#3b82f6",
    "TypeScript": "#3178c6",
    "Python": "#e07b39",
    "JavaScript": "#facc15",
    "HTML": "#f97316",
    "CSS": "#a855f7",
    "Shell": "#10b981",
}
FALLBACK_COLORS = ["#38bdf8", "#fb7185", "#34d399", "#c084fc"]
FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI","Helvetica Neue",Arial,sans-serif'


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "stats-updater"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    user = fetch_json(f"https://api.github.com/users/{USERNAME}")
    repos = []
    page = 1
    while True:
        batch = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    public_repos = [r for r in repos if not r.get("private")]
    total = len(public_repos)
    forks = sum(1 for r in public_repos if r.get("fork"))
    originals = total - forks

    created = user.get("created_at", "2024-07-07T00:00:00Z")
    since = datetime.datetime.strptime(created[:10], "%Y-%m-%d").strftime("%b %Y")

    counts = collections.Counter(r["language"] for r in public_repos if r.get("language"))
    top_langs = counts.most_common(4)
    lang_total = sum(counts.values()) or 1

    bar_w = 544
    x = 28
    rects = []
    legend = []
    lx = 28
    for i, (lang, cnt) in enumerate(top_langs):
        color = COLORS.get(lang, FALLBACK_COLORS[i % len(FALLBACK_COLORS)])
        w = round(bar_w * cnt / sum(c for _, c in top_langs))
        if i == len(top_langs) - 1:
            w = (28 + bar_w) - x
        rects.append(f'<rect x="{x}" y="148" width="{max(w, 0)}" height="10" fill="{color}"/>')
        x += w
        label = f"{lang} · {cnt} repos" if i == 0 else f"{lang} · {cnt}"
        legend.append(
            f'<circle cx="{lx + 5}" cy="-4" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="0">{label}</text>'
        )
        lx += 132 if len(label) < 15 else 148

    top_sum = sum(c for _, c in top_langs)
    subtitle = (
        f"Top languages across {top_sum} of {lang_total} code repos"
        if top_sum < lang_total
        else f"Primary language across {lang_total} code repos"
    )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 220" width="100%" role="img" aria-label="Verified Repository Summary &amp; Primary Languages">
  <defs>
    <linearGradient id="top" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#316299"/>
      <stop offset="52%" stop-color="#3b6998"/>
      <stop offset="100%" stop-color="#b0541e"/>
    </linearGradient>
    <clipPath id="bar"><rect x="28" y="148" width="544" height="10" rx="5"/></clipPath>
    <style>.f{{font-family:{FONT};}}</style>
  </defs>
  <rect width="600" height="220" rx="12" fill="#141414" stroke="rgba(255,255,255,0.10)" stroke-width="1"/>
  <rect x="0" y="0" width="600" height="4" rx="2" fill="url(#top)"/>

  <text x="28" y="34" class="f" fill="#ffffff" font-size="15" font-weight="700">Repository Snapshot</text>
  <text x="572" y="34" text-anchor="end" class="f" fill="#9ca3af" font-size="11.5">Public · Since {since}</text>

  <g transform="translate(28, 76)" class="f">
    <text x="0" y="0" fill="#ffffff" font-size="28" font-weight="800">{total}</text>
    <text x="0" y="20" fill="#9ca3af" font-size="11.5">Public repos</text>

    <text x="140" y="0" fill="#ffffff" font-size="28" font-weight="800">{originals}</text>
    <text x="140" y="20" fill="#9ca3af" font-size="11.5">Original builds</text>

    <text x="280" y="0" fill="#ffffff" font-size="28" font-weight="800">{forks}</text>
    <text x="280" y="20" fill="#9ca3af" font-size="11.5">Team / course forks</text>

    <text x="420" y="0" fill="#ffffff" font-size="28" font-weight="800">6</text>
    <text x="420" y="20" fill="#9ca3af" font-size="11.5">Domains curated</text>
  </g>

  <text x="28" y="136" class="f" fill="#cbd5e1" font-size="12" font-weight="600">{subtitle}</text>

  <g clip-path="url(#bar)">
    {"".join(rects)}
  </g>

  <g transform="translate(0, 186)" class="f" font-size="11.5" fill="#d1d5db">
    {"".join(legend)}
  </g>
</svg>
'''
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Updated {OUT_PATH}: {total} public repos ({originals} originals, {forks} forks), top={top_langs}")


if __name__ == "__main__":
    main()
