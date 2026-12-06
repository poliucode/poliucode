#!/usr/bin/env python3
"""Generate minimalist Bento-style Light & Dark GitHub stats SVGs.

Zero external dependencies (Python standard library only).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "poliucode")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT / "assets"

LANG_COLORS_LIGHT = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#EAB308",
    "HTML": "#E34C26",
    "CSS": "#6366F1",
    "Shell": "#10B981",
    "PowerShell": "#0284C7",
    "Batchfile": "#84CC16",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Java": "#B07219",
    "Other": "#A1A1AA",
}

LANG_COLORS_DARK = {
    "Python": "#60A5FA",
    "TypeScript": "#3B82F6",
    "JavaScript": "#FACC15",
    "HTML": "#FB7185",
    "CSS": "#818CF8",
    "Shell": "#34D399",
    "PowerShell": "#38BDF8",
    "Batchfile": "#A3E635",
    "Go": "#22D3EE",
    "Rust": "#FDBA74",
    "Java": "#F59E0B",
    "Other": "#64748B",
}


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": f"{USERNAME}-profile-stats",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics(username: str) -> dict:
    user = api_get(f"https://api.github.com/users/{username}")
    repos = api_get(
        f"https://api.github.com/users/{username}/repos?per_page=100&type=owner"
    )

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in own_repos)
    total_forks = sum(int(r.get("forks_count", 0)) for r in own_repos)

    lang_bytes: dict[str, int] = {}
    for repo in own_repos:
        # Exclude the profile repo itself so SVG/Markdown assets don't skew code stats
        if str(repo.get("name", "")).lower() == username.lower():
            continue
        langs_url = repo.get("languages_url")
        if not langs_url:
            continue
        try:
            repo_langs = api_get(langs_url)
            if isinstance(repo_langs, dict):
                for lang, size in repo_langs.items():
                    lang_bytes[lang] = lang_bytes.get(lang, 0) + int(size)
        except urllib.error.URLError:
            continue

    total_bytes = sum(lang_bytes.values())
    top_languages: list[tuple[str, float]] = []
    if total_bytes > 0:
        sorted_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)
        if len(sorted_langs) <= 4:
            for lang, size in sorted_langs:
                top_languages.append((lang, size * 100.0 / total_bytes))
        else:
            top3 = sorted_langs[:3]
            other_size = sum(size for _, size in sorted_langs[3:])
            for lang, size in top3:
                top_languages.append((lang, size * 100.0 / total_bytes))
            top_languages.append(("Other", other_size * 100.0 / total_bytes))
    else:
        top_languages = [("Python", 50.0), ("TypeScript", 50.0)]

    return {
        "stars": total_stars,
        "forks": total_forks,
        "repos": int(user.get("public_repos", len(repos))),
        "followers": int(user.get("followers", 0)),
        "languages": top_languages,
    }


def fmt_number(value: int) -> str:
    if value >= 1000:
        return f"{value / 1000:.1f}k"
    return str(value)


def escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def render_svg(metrics: dict, dark: bool) -> str:
    if dark:
        card_bg = "#111722"
        card_border = "#242E3E"
        sub_bg = "#17202E"
        sub_border = "#283548"
        divider = "#1E293B"
        label_color = "#64748B"
        text_primary = "#F8FAFC"
        text_secondary = "#CBD5E1"
        text_muted = "#64748B"
        bar_track = "#1E293B"
        star_accent = "#FB7185"
        fork_accent = "#60A5FA"
        repo_accent = "#34D399"
        foll_accent = "#A78BFA"
        lang_palette = LANG_COLORS_DARK
    else:
        card_bg = "#FAFAFC"
        card_border = "#E4E4E7"
        sub_bg = "#FFFFFF"
        sub_border = "#E4E4E7"
        divider = "#ECECF0"
        label_color = "#71717A"
        text_primary = "#18181B"
        text_secondary = "#3F3F46"
        text_muted = "#71717A"
        bar_track = "#E4E4E7"
        star_accent = "#E11D48"
        fork_accent = "#2563EB"
        repo_accent = "#059669"
        foll_accent = "#7C3AED"
        lang_palette = LANG_COLORS_LIGHT

    stat_cards = [
        ("Stars · 获赞", fmt_number(metrics["stars"]), star_accent),
        ("Forks · 复刻", fmt_number(metrics["forks"]), fork_accent),
        ("Repos · 仓库", fmt_number(metrics["repos"]), repo_accent),
        ("Followers", fmt_number(metrics["followers"]), foll_accent),
    ]

    stat_blocks = []
    start_x = 24
    card_w = 98
    gap = 10
    for idx, (label, val, accent) in enumerate(stat_cards):
        x = start_x + idx * (card_w + gap)
        stat_blocks.append(
            f'  <rect x="{x}" y="56" width="{card_w}" height="82" rx="12" fill="{sub_bg}" stroke="{sub_border}" stroke-width="1"/>\n'
            f'  <circle cx="{x + 16}" cy="74" r="3.5" fill="{accent}"/>\n'
            f'  <text x="{x + 14}" y="106" class="sans" font-size="24" font-weight="700" fill="{text_primary}">{escape_xml(val)}</text>\n'
            f'  <text x="{x + 14}" y="126" class="sans" font-size="11" font-weight="500" fill="{text_muted}">{escape_xml(label)}</text>'
        )

    # Language bar segments with crisp 2px gaps
    bar_x = 509
    bar_y = 60
    bar_w = 346.0
    bar_h = 10
    seg_gap = 2.0
    segments = []
    cursor_x = bar_x
    languages = metrics["languages"]
    usable_w = bar_w - seg_gap * max(0, len(languages) - 1)
    for i, (lang, pct) in enumerate(languages):
        color = lang_palette.get(lang, lang_palette["Other"])
        seg_w = (bar_x + bar_w - cursor_x) if i == len(languages) - 1 else max(3.0, usable_w * pct / 100.0)
        segments.append(
            f'    <rect x="{cursor_x:.2f}" y="{bar_y}" width="{seg_w:.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cursor_x += seg_w + seg_gap

    # 2x2 legend grid
    legend_items = []
    col_x = [509, 689]
    row_y = [98, 126]
    for i, (lang, pct) in enumerate(languages[:4]):
        cx = col_x[i % 2]
        cy = row_y[i // 2]
        color = lang_palette.get(lang, lang_palette["Other"])
        legend_items.append(
            f'  <circle cx="{cx + 5}" cy="{cy - 4}" r="4" fill="{color}"/>\n'
            f'  <text x="{cx + 16}" y="{cy}" class="sans" font-size="12" font-weight="500" fill="{text_secondary}">{escape_xml(lang)}</text>\n'
            f'  <text x="{cx + 162}" y="{cy}" text-anchor="end" class="mono" font-size="11.5" fill="{text_muted}">{pct:.1f}%</text>'
        )

    clip_id = "lang-bar-clip-dark" if dark else "lang-bar-clip-light"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="880" height="176" viewBox="0 0 880 176" role="img" aria-label="GitHub Metrics and Top Languages for {escape_xml(USERNAME)}">
  <defs>
    <clipPath id="{clip_id}">
      <rect x="{bar_x}" y="{bar_y}" width="{int(bar_w)}" height="{bar_h}" rx="5"/>
    </clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <!-- Left Bento Tile: GitHub Metrics -->
  <rect x="1" y="1" width="468" height="174" rx="18" fill="{card_bg}" stroke="{card_border}" stroke-width="1"/>
  <text x="24" y="30" class="mono" font-size="11" font-weight="600" letter-spacing="0.06em" fill="{label_color}">GITHUB METRICS · 开源概览</text>
  <line x1="24" y1="43" x2="446" y2="43" stroke="{divider}" stroke-width="1"/>

{chr(10).join(stat_blocks)}

  <text x="24" y="159" class="mono" font-size="10.5" fill="{text_muted}">Original repositories · Auto-synced via GitHub Actions</text>

  <!-- Right Bento Tile: Top Languages -->
  <rect x="485" y="1" width="394" height="174" rx="18" fill="{card_bg}" stroke="{card_border}" stroke-width="1"/>
  <text x="509" y="30" class="mono" font-size="11" font-weight="600" letter-spacing="0.06em" fill="{label_color}">TOP LANGUAGES · 语言分布</text>
  <line x1="509" y1="43" x2="855" y2="43" stroke="{divider}" stroke-width="1"/>

  <rect x="{bar_x}" y="{bar_y}" width="{int(bar_w)}" height="{bar_h}" rx="5" fill="{bar_track}"/>
  <g clip-path="url(#{clip_id})">
{chr(10).join(segments)}
  </g>

{chr(10).join(legend_items)}

  <text x="509" y="159" class="mono" font-size="10.5" fill="{text_muted}">Calculated by code volume across owned repos</text>
</svg>
"""


def main() -> None:
    metrics = fetch_metrics(USERNAME)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "stats-light.svg").write_text(
        render_svg(metrics, dark=False), encoding="utf-8"
    )
    (ASSETS_DIR / "stats-dark.svg").write_text(
        render_svg(metrics, dark=True), encoding="utf-8"
    )
    print("Updated stats-light.svg and stats-dark.svg:", json.dumps(metrics, ensure_ascii=False))


if __name__ == "__main__":
    main()
