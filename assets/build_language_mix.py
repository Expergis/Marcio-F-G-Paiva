#!/usr/bin/env python3
"""Build assets/language-mix.svg from live GitHub language stats.

Usage:  python3 build_language_mix.py [owner]

Reads every public, non-fork repo of `owner` (default: Expergis) through the
`gh` CLI, sums the language bytes, and renders the black/gold bar used in the
profile README. Non-code languages (build files, shells) are excluded so the
percentages describe source code.
"""

import json
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = sys.argv[1] if len(sys.argv) > 1 else "Expergis"

# build / config / markup files that would otherwise dominate the chart
IGNORED = {
    "Dockerfile", "Batchfile", "Makefile", "CMake", "Shell", "Dune",
    "HTML", "CSS", "TeX", "PowerShell", "Ruby", "Procfile", "Just",
}

# gold ramp: bright -> dark, so the bar keeps the black/gold identity
# GitHub names -> the spelling used in the README
DISPLAY = {"PLSQL": "PL/SQL", "CSharp": "C#", "CPP": "C++", "FSharp": "F#"}

RAMP = ["#d4af37", "#b8962f", "#9a7b26", "#7a611d", "#5a4715", "#3a2d0f"]

W = 860
PAD = 12


def gh(*args):
    exe = shutil.which("gh") or str(Path.home() / ".local/bin/gh")
    out = subprocess.run([exe, *args], capture_output=True, text=True,
                         check=True)
    return out.stdout


def collect(owner):
    repos = json.loads(gh("api", f"users/{owner}/repos?per_page=100"))
    totals = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        if repo["name"] == owner:  # the profile repo itself
            continue
        try:
            langs = json.loads(gh("api", f"repos/{owner}/{repo['name']}/languages"))
        except subprocess.CalledProcessError:
            continue
        for name, count in langs.items():
            if name in IGNORED:
                continue
            totals[name] = totals.get(name, 0) + count
    return totals


def main():
    totals = collect(OWNER)
    if not totals:
        raise SystemExit("no language data returned")

    grand = sum(totals.values())
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    shares = [(n, c / grand * 100.0) for n, c in ranked]

    rows = (len(shares) + 1) // 2
    H = 26 + rows * 22 + 12
    out = [
        f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="Language mix: '
        f'{escape(", ".join(f"{n} {p:.0f}%" for n, p in shares), quote=True)}">',
        f'  <rect width="{W}" height="{H}" fill="#000000"/>',
        f'  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" fill="none" '
        f'stroke="#242424" stroke-width="1"/>',
    ]

    mono = ("ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, "
            "'Liberation Mono', monospace")

    # panel corner marks
    d = 4
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        out.append(f'  <path d="M{cx - d} {cy} H{cx + d} M{cx} {cy - d} '
                   f'V{cy + d}" stroke="#8a6d1f" stroke-width="1"/>')

    bar_x, bar_w, bar_y, bar_h = 18, W - 36, 22, 10
    out.append(f'  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" '
               f'height="{bar_h}" fill="#141414" rx="2"/>')
    cur = bar_x
    for i, (name, pct) in enumerate(shares):
        seg = bar_w * pct / 100.0
        colour = RAMP[min(i, len(RAMP) - 1)]
        out.append(f'  <rect x="{cur:.1f}" y="{bar_y}" '
                   f'width="{max(seg - 2, 1):.1f}" height="{bar_h}" '
                   f'fill="{colour}" rx="1.5"/>')
        cur += seg

    col_w = bar_w / 2.0
    for i, (name, pct) in enumerate(shares):
        colx = bar_x + (i % 2) * col_w
        rowy = bar_y + 32 + (i // 2) * 22
        colour = RAMP[min(i, len(RAMP) - 1)]
        out.append(f'  <circle cx="{colx + 4:.1f}" cy="{rowy - 4:.1f}" '
                   f'r="3.2" fill="{colour}"/>')
        label = DISPLAY.get(name, name)
        out.append(f'  <text x="{colx + 16:.1f}" y="{rowy}" '
                   f'font-family="{mono}" font-size="12" '
                   f'fill="#8b8b8b">{escape(label)}</text>')
        out.append(f'  <text x="{colx + 106:.1f}" y="{rowy}" '
                   f'font-family="{mono}" font-size="12" '
                   f'fill="#e8e8e6">{pct:.0f}%</text>')

    out.append('</svg>')
    path = HERE / "language-mix.svg"
    path.write_text("\n".join(out) + "\n")
    print(f"wrote {path.name} — " +
          ", ".join(f"{n} {p:.1f}%" for n, p in shares))


if __name__ == "__main__":
    main()
