#!/usr/bin/env python3
"""
Generate a live-data, terminal-native TUI SVG for GabrielDieterly's GitHub profile.

Pulls real data with zero third-party widget services and zero extra API keys:
- GitHub GraphQL (26-week contribution calendar, totals, avatar)
- GitHub Search API (latest merged public PRs + upstream PR count)
- GitHub Repo API (live stars + latest release for spotlight repo)
- Steam Public XML feed (recently played games, 2-week & total hours, online status)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

THEMES: dict[str, dict[str, Any]] = {
    "everforest": {
        "name": "everforest",
        "bg": "#1e2326",
        "bg_alt": "#272e33",
        "bg_hl": "#2e383c",
        "border": "#414b50",
        "border_active": "#7fbbb3",
        "fg": "#d3c6aa",
        "fg_bright": "#eee4cc",
        "fg_dim": "#859289",
        "fg_faint": "#56635f",
        "green": "#a7c080",
        "yellow": "#dbbc7f",
        "blue": "#7fbbb3",
        "aqua": "#83c092",
        "red": "#e67e80",
        "orange": "#e69875",
        "purple": "#d699b6",
        "pill_fg": "#1e2326",
        "heat": ["#272e33", "#3c4c3e", "#5b7756", "#83a56f", "#dbbc7f"],
        "swatches_1": ["#2e383c", "#e67e80", "#a7c080", "#dbbc7f", "#7fbbb3", "#d699b6", "#83c092", "#d3c6aa"],
        "swatches_2": ["#4f5b58", "#f08d8f", "#b8d191", "#ebd096", "#93cfc7", "#e3adc6", "#97d4a5", "#eee4cc"],
    },
    "catppuccin": {
        "name": "catppuccin-mocha",
        "bg": "#11111b",
        "bg_alt": "#181825",
        "bg_hl": "#242437",
        "border": "#313244",
        "border_active": "#89b4fa",
        "fg": "#cdd6f4",
        "fg_bright": "#eef2ff",
        "fg_dim": "#7f849c",
        "fg_faint": "#585b70",
        "green": "#a6e3a1",
        "yellow": "#f9e2af",
        "blue": "#89b4fa",
        "aqua": "#94e2d5",
        "red": "#f38ba8",
        "orange": "#fab387",
        "purple": "#cba6f7",
        "pill_fg": "#11111b",
        "heat": ["#1e1e2e", "#2b3b52", "#3b5f8c", "#6c9be8", "#94e2d5"],
        "swatches_1": ["#45475a", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#f5c2e7", "#94e2d5", "#bac2de"],
        "swatches_2": ["#585b70", "#f38ba8", "#a6e3a1", "#f9e2af", "#89b4fa", "#cba6f7", "#89dceb", "#cdd6f4"],
    },
    "gruvbox": {
        "name": "gruvbox-hard",
        "bg": "#1d2021",
        "bg_alt": "#282828",
        "bg_hl": "#32302f",
        "border": "#504945",
        "border_active": "#d79921",
        "fg": "#ebdbb2",
        "fg_bright": "#fbf1c7",
        "fg_dim": "#928374",
        "fg_faint": "#665c54",
        "green": "#b8bb26",
        "yellow": "#fabd2f",
        "blue": "#83a598",
        "aqua": "#8ec07c",
        "red": "#fb4934",
        "orange": "#fe8019",
        "purple": "#d3869b",
        "pill_fg": "#1d2021",
        "heat": ["#282828", "#4d4526", "#79740e", "#b8bb26", "#fabd2f"],
        "swatches_1": ["#3c3836", "#cc241d", "#98971a", "#d79921", "#458588", "#b16286", "#689d6a", "#a89984"],
        "swatches_2": ["#665c54", "#fb4934", "#b8bb26", "#fabd2f", "#83a598", "#d3869b", "#8ec07c", "#ebdbb2"],
    },
    "tokyo-night": {
        "name": "tokyo-night",
        "bg": "#1a1b26",
        "bg_alt": "#16161e",
        "bg_hl": "#24283b",
        "border": "#3b4261",
        "border_active": "#7aa2f7",
        "fg": "#c0caf5",
        "fg_bright": "#e4ecff",
        "fg_dim": "#787c99",
        "fg_faint": "#565f89",
        "green": "#9ece6a",
        "yellow": "#e0af68",
        "blue": "#7aa2f7",
        "aqua": "#7dcfff",
        "red": "#f7768e",
        "orange": "#ff9e64",
        "purple": "#bb9af7",
        "pill_fg": "#16161e",
        "heat": ["#24283b", "#29395b", "#3d59a1", "#7aa2f7", "#7dcfff"],
        "swatches_1": ["#414868", "#f7768e", "#9ece6a", "#e0af68", "#7aa2f7", "#bb9af7", "#7dcfff", "#a9b1d6"],
        "swatches_2": ["#565f89", "#f7768e", "#9ece6a", "#e0af68", "#7aa2f7", "#bb9af7", "#7dcfff", "#c0caf5"],
    },
    "catppuccin-latte": {
        "name": "catppuccin-latte",
        "bg": "#eff1f5",
        "bg_alt": "#e6e9ef",
        "bg_hl": "#dce0e8",
        "border": "#bcc0cc",
        "border_active": "#1e66f5",
        "fg": "#4c4f69",
        "fg_bright": "#1e2030",
        "fg_dim": "#6c6f85",
        "fg_faint": "#8c8fa1",
        "green": "#40a02b",
        "yellow": "#df8e1d",
        "blue": "#1e66f5",
        "aqua": "#179299",
        "red": "#d20f39",
        "orange": "#fe640b",
        "purple": "#8839ef",
        "pill_fg": "#eff1f5",
        "heat": ["#dce0e8", "#b9d0f7", "#7ca6f5", "#1e66f5", "#179299"],
        "swatches_1": ["#5c5f77", "#d20f39", "#40a02b", "#df8e1d", "#1e66f5", "#ea76cb", "#179299", "#acb0be"],
        "swatches_2": ["#6c6f85", "#d20f39", "#40a02b", "#df8e1d", "#1e66f5", "#8839ef", "#04a5e5", "#4c4f69"],
    },
    "everforest-light": {
        "name": "everforest-light",
        "bg": "#fdf6e3",
        "bg_alt": "#f4eed8",
        "bg_hl": "#ebe4cb",
        "border": "#ccc5ad",
        "border_active": "#3a94c5",
        "fg": "#5c6a72",
        "fg_bright": "#2d353b",
        "fg_dim": "#829181",
        "fg_faint": "#a6b0a0",
        "green": "#6d8c37",
        "yellow": "#c58f1a",
        "blue": "#3a94c5",
        "aqua": "#35a77c",
        "red": "#d85558",
        "orange": "#e06d3c",
        "purple": "#b95c8c",
        "pill_fg": "#fdf6e3",
        "heat": ["#ebe4cb", "#cfe0b8", "#9dc27e", "#6d8c37", "#c58f1a"],
        "swatches_1": ["#5c6a72", "#d85558", "#6d8c37", "#c58f1a", "#3a94c5", "#b95c8c", "#35a77c", "#939f91"],
        "swatches_2": ["#708089", "#f85552", "#8da101", "#dfa000", "#3a94c5", "#df69ba", "#35a77c", "#2d353b"],
    },
}

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    location
    avatarUrl
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def http_get_text(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> str:
    req_headers = {"User-Agent": "gabe-tui-renderer"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def github_request(url: str, token: str | None, payload: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "gabe-tui-renderer",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_steam(vanity: str) -> dict[str, Any]:
    if not vanity:
        return {"handle": "", "state": "offline", "games": []}
    try:
        xml_text = http_get_text(f"https://steamcommunity.com/id/{vanity}/?xml=1")
        root = ET.fromstring(xml_text)
        handle = (root.findtext("steamID") or vanity).strip()
        state = (root.findtext("onlineState") or "offline").strip().lower()
        games: list[dict[str, Any]] = []
        for g in root.findall("./mostPlayedGames/mostPlayedGame"):
            name = (g.findtext("gameName") or "").strip()
            h2w_raw = (g.findtext("hoursPlayed") or "0").replace(",", "").strip()
            htot_raw = (g.findtext("hoursOnRecord") or "0").replace(",", "").strip()
            try:
                h2w = float(h2w_raw)
            except ValueError:
                h2w = 0.0
            try:
                htot = float(htot_raw)
            except ValueError:
                htot = 0.0
            if name:
                games.append({"name": name, "hours_2w": h2w, "hours_total": htot})
        return {"handle": handle, "state": state, "games": games[:3]}
    except Exception:
        return {"handle": vanity, "state": "offline", "games": []}


def fetch_live_data(cfg: dict[str, Any], token: str | None) -> dict[str, Any]:
    prof = cfg["profile"]
    username = prof["username"]

    gql = github_request(
        "https://api.github.com/graphql",
        token,
        {"query": GRAPHQL_QUERY, "variables": {"login": username}},
    )
    user = gql["data"]["user"]

    prs_url = (
        f"https://api.github.com/search/issues?"
        f"q=author:{username}+type:pr+is:merged+is:public&sort=created&order=desc&per_page=100"
    )
    prs_resp = github_request(prs_url, token)
    items = prs_resp.get("items", [])
    total_merged_prs = prs_resp.get("total_count", len(items))

    repo_counts: dict[str, int] = {}
    for item in items:
        repo = item["repository_url"].split("/")[-1]
        repo_counts[repo] = repo_counts.get(repo, 0) + 1

    recent_prs: list[dict[str, str]] = []
    for item in items[:6]:
        recent_prs.append(
            {
                "number": str(item["number"]),
                "repo": item["repository_url"].split("/")[-1],
                "title": item["title"],
                "date": item["closed_at"][:10] if item.get("closed_at") else "",
            }
        )

    # Live spotlight stats for pinned_repo (e.g., deadlock-mod-manager/deadlock-mod-manager)
    pinned_full = prof.get("pinned_repo", "deadlock-mod-manager/deadlock-mod-manager")
    spotlight: dict[str, Any] = {
        "name": pinned_full.split("/")[-1],
        "stars": 0,
        "release": "",
        "merged_prs": repo_counts.get(pinned_full.split("/")[-1], 0),
    }
    try:
        repo_info = github_request(f"https://api.github.com/repos/{pinned_full}", token)
        spotlight["stars"] = repo_info.get("stargazers_count", 0)
    except Exception:
        pass
    try:
        rel_info = github_request(f"https://api.github.com/repos/{pinned_full}/releases/latest", token)
        spotlight["release"] = rel_info.get("tag_name", "")
    except Exception:
        pass

    steam = fetch_steam(prof.get("steam_vanity", ""))

    return {
        "user": user,
        "total_merged_prs": total_merged_prs,
        "repo_counts": repo_counts,
        "recent_prs": recent_prs,
        "spotlight": spotlight,
        "steam": steam,
    }


def avatar_to_pixels(avatar_source: str, grid_w: int = 32, grid_h: int = 32) -> list[list[str]]:
    tmp_path = None
    src = avatar_source
    if avatar_source.startswith("http"):
        fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
        os.close(fd)
        urllib.request.urlretrieve(avatar_source, tmp_path)
        src = tmp_path

    try:
        im_bin = shutil.which("convert") or shutil.which("magick") or "convert"
        cmd = [
            im_bin,
            src,
            "-gravity",
            "Center",
            "-crop",
            "86%x86%+0-12",
            "+repage",
            "-filter",
            "Lanczos",
            "-resize",
            f"{grid_w}x{grid_h}!",
            "-modulate",
            "102,108,100",
            "txt:-",
        ]
        out = subprocess.check_output(cmd, text=True)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    grid: list[list[str]] = [["#1e2326"] * grid_w for _ in range(grid_h)]
    for line in out.splitlines():
        if line.startswith("#") or ":" not in line:
            continue
        coords, rest = line.split(":", 1)
        x_s, y_s = coords.split(",")
        x, y = int(x_s), int(y_s)
        hex_color = None
        for tok in rest.split():
            if tok.startswith("#") and len(tok) >= 7:
                hex_color = tok[:7]
                break
        if hex_color and 0 <= x < grid_w and 0 <= y < grid_h:
            grid[y][x] = hex_color
    return grid


def fmt_short_date(iso_date: str) -> str:
    if not iso_date:
        return ""
    try:
        dt = datetime.strptime(iso_date[:10], "%Y-%m-%d")
        return dt.strftime("%b %d")
    except ValueError:
        return iso_date[:10]


def fmt_hours(val: float) -> str:
    if val >= 100:
        return f"{int(round(val))}h"
    if val == int(val):
        return f"{int(val)}h"
    return f"{val:.1f}h"


def pane(
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    right_hint: str,
    theme: dict[str, Any],
    active: bool = False,
) -> str:
    stroke = theme["border_active"] if active else theme["border"]
    title_w = len(title) * 7.2 + 16
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{theme["bg"]}" stroke="{stroke}" stroke-width="1.25"/>',
        f'<rect x="{x + 12}" y="{y - 7}" width="{title_w:.1f}" height="14" fill="{theme["bg"]}"/>',
        f'<text x="{x + 20}" y="{y + 4}" class="mono bold" font-size="11.5" fill="{theme["blue"] if active else theme["fg_dim"]}">{esc(title)}</text>',
    ]
    if right_hint:
        hint_w = len(right_hint) * 6.4 + 14
        parts.append(
            f'<rect x="{x + w - 12 - hint_w:.1f}" y="{y - 7}" width="{hint_w:.1f}" height="14" fill="{theme["bg"]}"/>'
        )
        parts.append(
            f'<text x="{x + w - 18}" y="{y + 4}" text-anchor="end" class="mono" font-size="10.5" fill="{theme["fg_faint"]}">{esc(right_hint)}</text>'
        )
    return "\n  ".join(parts)


def render_svg(
    cfg: dict[str, Any],
    data: dict[str, Any],
    pixels: list[list[str]],
    theme: dict[str, Any],
) -> str:
    prof = cfg["profile"]
    user = data["user"]
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"][-26:]
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_wk = max(max(weekly_totals) if weekly_totals else 1, 1)
    sum_26w = sum(weekly_totals)
    sum_52w = cal["totalContributions"]
    total_prs = data["total_merged_prs"]
    total_issues = cc["totalIssueContributions"]
    spotlight = data["spotlight"]
    steam = data["steam"]
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    W, H = 860, 548

    # Avatar pixel mosaic
    av_x, av_y = 32, 74
    cell = 148.8 / len(pixels)
    av_rects = []
    for row_idx, row in enumerate(pixels):
        ry = av_y + row_idx * cell
        for col_idx, col_hex in enumerate(row):
            rx = av_x + col_idx * cell
            av_rects.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell + 0.35:.2f}" height="{cell + 0.35:.2f}" fill="{col_hex}"/>'
            )
    avatar_svg = "\n      ".join(av_rects)

    # btop 26-week bar + area graph
    gx, gy, gw, gh = 524, 72, 302, 76
    bar_step = gw / len(weekly_totals)
    bar_w = max(bar_step - 3.0, 4.0)
    poly_pts = []
    bar_rects = []
    for i, val in enumerate(weekly_totals):
        ratio = val / max_wk
        bh = max(ratio * (gh - 6), 2.0 if val > 0 else 1.0)
        bx = gx + i * bar_step + 1.0
        by = gy + gh - bh
        cx = bx + bar_w / 2.0
        poly_pts.append(f"{cx:.1f},{by:.1f}")
        if val == 0:
            fill = theme["bg_hl"]
        elif ratio >= 0.65:
            fill = theme["yellow"]
        elif ratio >= 0.25:
            fill = theme["green"]
        else:
            fill = theme["blue"]
        bar_rects.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="1.5" fill="{fill}" opacity="{0.92 if val > 0 else 0.55}"/>'
        )
    area_pts = f"{gx:.1f},{gy + gh:.1f} " + " ".join(poly_pts) + f" {gx + gw:.1f},{gy + gh:.1f}"
    line_pts = " ".join(poly_pts)

    # Real 26x7 heatmap
    hx, hy = 524, 166
    h_cell = 9.0
    h_gap = 2.65
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    heat_rects = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            lvl = level_map.get(day["contributionLevel"], 0)
            cx = hx + wi * (h_cell + h_gap)
            cy = hy + di * (h_cell + h_gap)
            heat_rects.append(
                f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{h_cell:.1f}" height="{h_cell:.1f}" rx="2" fill="{theme["heat"][lvl]}"/>'
            )

    # git log --merged (bottom-left)
    log_rows = []
    rail_x = 38
    branch_x = 54
    start_y = 315
    row_h = 28
    if data["recent_prs"]:
        log_rows.append(
            f'<line x1="{rail_x}" y1="{start_y}" x2="{rail_x}" y2="{start_y + row_h * (len(data["recent_prs"]) - 1)}" stroke="{theme["blue"]}" stroke-width="1.6" opacity="0.7"/>'
        )
    for idx, pr in enumerate(data["recent_prs"]):
        ry = start_y + idx * row_h
        is_alt = pr["repo"] != spotlight["name"]
        short_repo = "dmm" if pr["repo"] == "deadlock-mod-manager" else truncate(pr["repo"], 7)
        repo_color = theme["aqua"] if not is_alt else theme["purple"]

        if idx == 0:
            log_rows.append(
                f'<rect x="24" y="{ry - 14}" width="482" height="24" rx="4" fill="{theme["bg_hl"]}"/>'
            )

        if is_alt:
            log_rows.append(
                f'<path d="M{rail_x},{ry - 14} C{rail_x},{ry - 4} {branch_x},{ry - 10} {branch_x},{ry} C{branch_x},{ry + 10} {rail_x},{ry + 4} {rail_x},{ry + 14}" fill="none" stroke="{theme["purple"]}" stroke-width="1.5"/>'
            )
            log_rows.append(
                f'<circle cx="{branch_x}" cy="{ry}" r="3.6" fill="{theme["purple"]}" stroke="{theme["bg"]}" stroke-width="1.4"/>'
            )
        else:
            dot_fill = theme["green"] if idx == 0 else theme["blue"]
            log_rows.append(
                f'<circle cx="{rail_x}" cy="{ry}" r="3.6" fill="{dot_fill}" stroke="{theme["bg"]}" stroke-width="1.4"/>'
            )

        pr_tag = f'#{pr["number"]}'
        title_clean = truncate(pr["title"], 44)
        date_str = fmt_short_date(pr["date"])

        log_rows.append(
            f'<text x="66" y="{ry + 4}" class="mono bold" font-size="11" fill="{theme["yellow"]}">{esc(pr_tag)}</text>'
        )
        log_rows.append(
            f'<text x="112" y="{ry + 4}" class="mono" font-size="10.5" fill="{repo_color}">{esc(short_repo)}</text>'
        )
        log_rows.append(
            f'<text x="156" y="{ry + 4}" class="mono" font-size="10.5" fill="{theme["fg_bright"] if idx == 0 else theme["fg"]}">{esc(title_clean)}</text>'
        )
        log_rows.append(
            f'<text x="498" y="{ry + 4}" text-anchor="end" class="mono" font-size="10" fill="{theme["fg_dim"]}">{esc(date_str)}</text>'
        )

    # PANE 4 (bottom-right): Steam recently played + deadlock-mod-manager spotlight
    steam_state = steam["state"]
    state_dot = theme["green"] if steam_state in ("online", "in-game") else theme["fg_faint"]
    state_label = steam_state.replace("-", " ")

    p4_rows = []
    # Live Steam header line inside Pane 4
    p4_rows.append(f'<circle cx="546" cy="306" r="3.2" fill="{state_dot}"/>')
    p4_rows.append(
        f'<text x="556" y="309.5" class="mono bold" font-size="10.5" fill="{theme["fg"]}">{esc(steam["handle"] or prof["steam_vanity"])}</text>'
    )
    p4_rows.append(
        f'<text x="828" y="309.5" text-anchor="end" class="mono" font-size="10" fill="{theme["fg_dim"]}">{esc(state_label)} · 2w</text>'
    )

    games = steam["games"]
    if games:
        max_2w = max(max(g["hours_2w"] for g in games), 1.0)
        gy_row = 332
        bar_max_w = 282
        for gi, g in enumerate(games[:2]):
            g_name = truncate(g["name"], 22)
            h2w = fmt_hours(g["hours_2w"])
            htot = fmt_hours(g["hours_total"])
            fill_w = max(int((g["hours_2w"] / max_2w) * bar_max_w), 14)
            bar_color = theme["yellow"] if gi == 0 else theme["blue"]

            p4_rows.append(
                f'<text x="544" y="{gy_row}" class="mono bold" font-size="11.5" fill="{theme["fg_bright"] if gi == 0 else theme["fg"]}">{esc(g_name)}</text>'
            )
            p4_rows.append(
                f'<text x="828" y="{gy_row}" text-anchor="end" class="mono" font-size="10">'
                f'<tspan fill="{bar_color}">{esc(h2w)}</tspan>'
                f'<tspan fill="{theme["fg_faint"]}"> · </tspan>'
                f'<tspan fill="{theme["fg_dim"]}">{esc(htot)} total</tspan></text>'
            )
            p4_rows.append(
                f'<rect x="544" y="{gy_row + 7}" width="{bar_max_w}" height="6" rx="3" fill="{theme["bg_hl"]}"/>'
            )
            p4_rows.append(
                f'<rect x="544" y="{gy_row + 7}" width="{fill_w}" height="6" rx="3" fill="{bar_color}"/>'
            )
            gy_row += 38
    else:
        p4_rows.append(
            f'<text x="544" y="346" class="mono" font-size="11" fill="{theme["fg_dim"]}">no recent sessions (last 2w)</text>'
        )

    # Divider into Spotlight section (deadlock-mod-manager ONLY)
    div_y = 420
    p4_rows.append(
        f'<line x1="540" y1="{div_y}" x2="832" y2="{div_y}" stroke="{theme["border"]}" stroke-width="1" stroke-dasharray="3,3"/>'
    )
    p4_rows.append(
        f'<rect x="546" y="{div_y - 6}" width="62" height="12" fill="{theme["bg"]}"/>'
    )
    p4_rows.append(
        f'<text x="550" y="{div_y + 3}" class="mono" font-size="9.5" fill="{theme["fg_faint"]}">spotlight</text>'
    )

    # Spotlight card for deadlock-mod-manager
    rel_part = f" · {spotlight['release']}" if spotlight["release"] else ""
    p4_rows.append(
        f'<rect x="540" y="434" width="292" height="58" rx="5" fill="{theme["bg_hl"]}"/>'
    )
    p4_rows.append(
        f'<text x="552" y="454" class="mono bold" font-size="11.5"><tspan fill="{theme["green"]}">▸ </tspan><tspan fill="{theme["fg_bright"]}">{esc(spotlight["name"])}</tspan></text>'
    )
    p4_rows.append(
        f'<text x="820" y="454" text-anchor="end" class="mono bold" font-size="10.5" fill="{theme["yellow"]}">★ {spotlight["stars"]}</text>'
    )
    p4_rows.append(
        f'<text x="564" y="471" class="mono" font-size="10" fill="{theme["fg"]}">{spotlight["merged_prs"]} merged PRs · TS / Rust{esc(rel_part)}</text>'
    )
    p4_rows.append(
        f'<text x="564" y="484" class="mono" font-size="9.5" fill="{theme["fg_dim"]}">kv parser · compatibility · linux/flatpak</text>'
    )

    # Fastfetch color swatches
    swatch_svg = []
    for i, c in enumerate(theme["swatches_1"]):
        swatch_svg.append(f'<rect x="{i * 19}" y="0" width="16" height="8" rx="1.5" fill="{c}"/>')
    for i, c in enumerate(theme["swatches_2"]):
        swatch_svg.append(f'<rect x="{i * 19}" y="10" width="16" height="8" rx="1.5" fill="{c}"/>')

    grid_n = len(pixels)
    x_handle = prof.get("x_handle", "")
    steam_vanity = prof.get("steam_vanity", "")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Gabe D. live TUI dashboard">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{theme["green"]}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{theme["green"]}" stop-opacity="0.01"/>
    </linearGradient>
    <clipPath id="avatarClip">
      <rect x="{av_x}" y="{av_y}" width="148.8" height="148.8" rx="4"/>
    </clipPath>
    <style>
      .mono {{ font-family: ui-monospace, 'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Menlo, Consolas, monospace; }}
      .bold {{ font-weight: 700; }}
      .cursor {{ animation: blink 1.1s steps(1) infinite; }}
      .live {{ animation: pulse 2.6s ease-in-out infinite; }}
      @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
    </style>
  </defs>

  <!-- Outer Terminal Surface -->
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{H - 1.5}" rx="10" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1.5"/>

  <!-- Top Zellij / Tmux Tab Bar -->
  <path d="M1.5 10a8.5 8.5 0 0 1 8.5-8.5h{W - 20}a8.5 8.5 0 0 1 8.5 8.5v22H1.5V10z" fill="{theme["bg_alt"]}"/>
  <line x1="1.5" y1="32" x2="{W - 1.5}" y2="32" stroke="{theme["border"]}" stroke-width="1"/>

  <rect x="12" y="7" width="114" height="19" rx="3" fill="{theme["green"]}"/>
  <text x="69" y="20" text-anchor="middle" class="mono bold" font-size="11" fill="{theme["pill_fg"]}">❯ {esc(prof["handle"])}@github</text>

  <rect x="134" y="7" width="96" height="19" rx="3" fill="{theme["bg_hl"]}" stroke="{theme["border"]}" stroke-width="0.8"/>
  <text x="182" y="20" text-anchor="middle" class="mono bold" font-size="10.5" fill="{theme["fg_bright"]}">1:dashboard*</text>
  <text x="244" y="20" class="mono" font-size="10.5" fill="{theme["fg_dim"]}">2:dmm</text>
  <text x="294" y="20" class="mono" font-size="10.5" fill="{theme["fg_dim"]}">3:steam</text>

  <text x="{W - 16}" y="20" text-anchor="end" class="mono" font-size="10.5" fill="{theme["fg_dim"]}">{esc(theme["name"])} │ {total_prs} merged · {sum_52w}/yr</text>

  <!-- PANE 1: fastfetch -->
  <g>
    {pane(16, 48, 478, 220, "1 · fastfetch", f"sixel · {grid_n}x{grid_n}", theme, active=True)}

    <rect x="{av_x - 2}" y="{av_y - 2}" width="152.8" height="152.8" rx="5" fill="{theme["bg_alt"]}" stroke="{theme["border"]}" stroke-width="1"/>
    <g clip-path="url(#avatarClip)">
      {avatar_svg}
    </g>
    <text x="{av_x + 74.4:.1f}" y="242" text-anchor="middle" class="mono" font-size="9.5" fill="{theme["fg_faint"]}">avatar.jpg → ansi</text>

    <g transform="translate(200, 84)">
      <text x="0" y="0" class="mono bold" font-size="13.5">
        <tspan fill="{theme["green"]}">{esc(prof["handle"])}</tspan><tspan fill="{theme["fg_dim"]}">@</tspan><tspan fill="{theme["blue"]}">{esc(prof["username"])}</tspan>
      </text>
      <line x1="0" y1="9" x2="274" y2="9" stroke="{theme["border"]}" stroke-width="1"/>

      <text x="0" y="30" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">role</text>
      <text x="64" y="30" class="mono" font-size="11.5" fill="{theme["fg_bright"]}">{esc(prof["role"])}</text>

      <text x="0" y="50" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">stack</text>
      <text x="64" y="50" class="mono" font-size="11.5" fill="{theme["fg"]}">{esc(prof["stack"])}</text>

      <text x="0" y="70" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">oss</text>
      <text x="64" y="70" class="mono" font-size="11.5"><tspan fill="{theme["green"]}">{total_prs} PRs</tspan><tspan fill="{theme["fg_dim"]}"> · {total_issues} issues · {sum_52w} yr</tspan></text>

      <text x="0" y="90" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">pinned</text>
      <text x="64" y="90" class="mono" font-size="11.5" fill="{theme["aqua"]}">{esc(spotlight["name"])}</text>

      <text x="0" y="110" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">x</text>
      <text x="64" y="110" class="mono" font-size="11.5" fill="{theme["blue"]}">@{esc(x_handle)}</text>

      <text x="0" y="130" class="mono bold" font-size="11.5" fill="{theme["yellow"]}">steam</text>
      <text x="64" y="130" class="mono" font-size="11.5" fill="{theme["fg_dim"]}">id/{esc(steam_vanity)}</text>

      <g transform="translate(0, 146)">
        {"".join(swatch_svg)}
      </g>
    </g>
  </g>

  <!-- PANE 2: btop Activity + Real 26-Week Heatmap -->
  <g>
    {pane(508, 48, 336, 220, "2 · activity · 26w", f"peak {max_wk}/wk", theme)}

    <line x1="{gx}" y1="{gy + 4}" x2="{gx + gw}" y2="{gy + 4}" stroke="{theme["border"]}" stroke-width="0.7" stroke-dasharray="2,3"/>
    <line x1="{gx}" y1="{gy + gh / 2:.1f}" x2="{gx + gw}" y2="{gy + gh / 2:.1f}" stroke="{theme["border"]}" stroke-width="0.7" stroke-dasharray="2,3"/>
    <line x1="{gx}" y1="{gy + gh}" x2="{gx + gw}" y2="{gy + gh}" stroke="{theme["border"]}" stroke-width="0.9"/>

    <polygon points="{area_pts}" fill="url(#areaGrad)"/>
    {"".join(bar_rects)}
    <polyline points="{line_pts}" fill="none" stroke="{theme["fg_bright"]}" stroke-width="1.1" opacity="0.55" stroke-linejoin="round"/>

    <text x="{gx}" y="159" class="mono" font-size="9.5" fill="{theme["fg_faint"]}">26w ago</text>
    <text x="{gx + gw / 2:.1f}" y="159" text-anchor="middle" class="mono" font-size="9.5" fill="{theme["fg_dim"]}">{sum_26w} contribs (26w)</text>
    <text x="{gx + gw}" y="159" text-anchor="end" class="mono" font-size="9.5" fill="{theme["fg_faint"]}">now</text>

    {"".join(heat_rects)}

    <text x="{gx}" y="257" class="mono" font-size="9.5" fill="{theme["fg_faint"]}">live graphql calendar</text>
    <text x="{gx + gw - 90}" y="257" text-anchor="end" class="mono" font-size="9" fill="{theme["fg_faint"]}">less</text>
    <rect x="{gx + gw - 84}" y="249" width="8" height="8" rx="1.5" fill="{theme["heat"][0]}"/>
    <rect x="{gx + gw - 74}" y="249" width="8" height="8" rx="1.5" fill="{theme["heat"][1]}"/>
    <rect x="{gx + gw - 64}" y="249" width="8" height="8" rx="1.5" fill="{theme["heat"][2]}"/>
    <rect x="{gx + gw - 54}" y="249" width="8" height="8" rx="1.5" fill="{theme["heat"][3]}"/>
    <rect x="{gx + gw - 44}" y="249" width="8" height="8" rx="1.5" fill="{theme["heat"][4]}"/>
    <text x="{gx + gw}" y="257" text-anchor="end" class="mono" font-size="9" fill="{theme["fg_faint"]}">more</text>
  </g>

  <!-- PANE 3: git log merged -->
  <g>
    {pane(16, 282, 498, 224, "3 · git log --merged", "public prs", theme)}
    {"".join(log_rows)}
    <line x1="24" y1="478" x2="506" y2="478" stroke="{theme["bg_hl"]}" stroke-width="1"/>
    <text x="28" y="495" class="mono" font-size="10.5">
      <tspan fill="{theme["green"]}">:</tspan><tspan fill="{theme["fg_dim"]}">gh pr list --author {esc(prof["username"])} --state merged</tspan>
    </text>
    <rect x="357" y="485" width="7" height="12" rx="1" fill="{theme["yellow"]}" class="cursor"/>
  </g>

  <!-- PANE 4: Steam recently played + deadlock-mod-manager spotlight -->
  <g>
    {pane(528, 282, 316, 224, "4 · steam & spotlight", "live xml", theme)}
    {"".join(p4_rows)}
  </g>

  <!-- Bottom Status Bar -->
  <path d="M1.5 518h{W - 3}v20a8.5 8.5 0 0 1-8.5 8.5H10a8.5 8.5 0 0 1-8.5-8.5v-20z" fill="{theme["bg_alt"]}"/>
  <line x1="1.5" y1="518" x2="{W - 1.5}" y2="518" stroke="{theme["border"]}" stroke-width="1"/>

  <rect x="10" y="523" width="60" height="18" rx="3" fill="{theme["blue"]}"/>
  <text x="40" y="535.5" text-anchor="middle" class="mono bold" font-size="10" fill="{theme["pill_fg"]}">NORMAL</text>

  <text x="80" y="535.5" class="mono" font-size="10.5" fill="{theme["aqua"]}">⎇ main</text>
  <text x="136" y="535.5" class="mono" font-size="10.5" fill="{theme["fg_dim"]}">x.com/{esc(x_handle)} · steam/id/{esc(steam_vanity)}</text>

  <circle cx="678" cy="532" r="3" fill="{theme["green"]}" class="live"/>
  <text x="687" y="535.5" class="mono" font-size="10" fill="{theme["fg_dim"]}">synced {today_str} │ utf-8</text>
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="profile.toml")
    parser.add_argument("--theme", choices=list(THEMES.keys()), default="")
    parser.add_argument("--mode", choices=["dark", "light"], default="dark")
    parser.add_argument("--output", required=True)
    parser.add_argument("--avatar-file", default="")
    args = parser.parse_args()

    cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
    theme_name = args.theme or cfg["theme"][args.mode]

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        try:
            token = subprocess.check_output(["gh", "auth", "token"], text=True).strip()
        except Exception:
            token = None

    data = fetch_live_data(cfg, token)
    avatar_src = args.avatar_file or data["user"]["avatarUrl"]
    grid_n = int(cfg.get("avatar", {}).get("grid", 32))
    pixels = avatar_to_pixels(avatar_src, grid_w=grid_n, grid_h=grid_n)

    svg = render_svg(cfg, data, pixels, THEMES[theme_name])
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(svg, encoding="utf-8")
    print(f"Wrote {out_path} ({len(svg)} bytes, theme={theme_name}, steam_games={len(data['steam']['games'])})")


if __name__ == "__main__":
    main()
