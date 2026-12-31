#!/usr/bin/env python3
"""
Sync real telemetry data into data/telemetry.json using only Python stdlib.
- Fetches real public GitHub profile, repository, language, and event activity.
- Optionally imports real local AI usage / MCP JSON logs (e.g. from ccusage).

Usage:
  python scripts/sync_telemetry.py
  python scripts/sync_telemetry.py --ccusage path/to/ccusage.json --mcp-log path/to/mcp.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "site.config.json"
TELEMETRY_PATH = ROOT / "data" / "telemetry.json"


def api_get(url: str, token: str | None = None) -> Any:
    headers = {
        "User-Agent": "hemart-telemetry-sync",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_telemetry(username: str, token: str | None = None) -> dict[str, Any]:
    user = api_get(f"https://api.github.com/users/{username}", token)
    repos = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated", token)
    try:
        events = api_get(f"https://api.github.com/users/{username}/events/public?per_page=100", token)
    except urllib.error.HTTPError:
        events = []

    total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos)
    lang_counts: dict[str, int] = {}
    for r in repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    lang_total = sum(lang_counts.values()) or 1
    languages = [
        {"name": name, "pct": round((cnt / lang_total) * 100)}
        for name, cnt in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:6]
    ]

    recent_commits = 0
    prs_merged = 0
    issues_closed = 0
    daily_map: dict[str, int] = {}
    commit_dates: list[dt.date] = []

    # Pull real commit history across public repositories (up to 15 most recently updated repos)
    for r in repos[:15]:
        repo_name = r.get("name")
        if not repo_name:
            continue
        try:
            commits = api_get(
                f"https://api.github.com/repos/{username}/{repo_name}/commits?per_page=100",
                token,
            )
            if isinstance(commits, list):
                for cm in commits:
                    cdate = (
                        ((cm.get("commit") or {}).get("author") or {}).get("date")
                        or ((cm.get("commit") or {}).get("committer") or {}).get("date")
                        or ""
                    )[:10]
                    if cdate:
                        daily_map[cdate] = daily_map.get(cdate, 0) + 1
                        recent_commits += 1
                        try:
                            commit_dates.append(dt.date.fromisoformat(cdate))
                        except ValueError:
                            pass
        except Exception:
            continue

    # Overlay recent PR/issue events if present
    for ev in events:
        ev_type = ev.get("type")
        payload = ev.get("payload") or {}
        if ev_type == "PullRequestEvent" and payload.get("action") == "closed":
            prs_merged += 1
        elif ev_type == "IssuesEvent" and payload.get("action") == "closed":
            issues_closed += 1

    # Anchor 52-week heatmap to the latest real commit or today (whichever is latest, capped at reasonable real range)
    anchor = max(commit_dates) if commit_dates else dt.datetime.now(dt.timezone.utc).date()
    # Align end date to end of that week + a small buffer so recent commits sit comfortably on the right
    today_utc = dt.datetime.now(dt.timezone.utc).date()
    end_date = today_utc if (today_utc - anchor).days <= 260 else anchor

    total_days = 364  # 52 full weeks
    daily_heatmap = []
    for offset in range(total_days - 1, -1, -1):
        d = (end_date - dt.timedelta(days=offset)).isoformat()
        daily_heatmap.append({"date": d, "count": daily_map.get(d, 0)})

    # Group into 26 bi-weekly or 52 weekly bars (use 26 crisp columns = 2-week buckets or last 26 weeks if dense)
    weekly_activity = []
    for w in range(52):
        chunk = daily_heatmap[w * 7 : w * 7 + 7]
        weekly_activity.append(
            {
                "label": chunk[0]["date"][:7] if chunk else "",
                "date": chunk[0]["date"] if chunk else "",
                "count": sum(item["count"] for item in chunk),
            }
        )

    active_days = sum(1 for v in daily_map.values() if v > 0)

    recent_repos = [
        {
            "name": r.get("name", ""),
            "url": r.get("html_url", ""),
            "language": r.get("language") or "Mixed",
            "updatedAt": str(r.get("pushed_at") or r.get("updated_at") or "")[:10],
            "stars": int(r.get("stargazers_count") or 0),
            "openIssues": int(r.get("open_issues_count") or 0),
        }
        for r in repos[:6]
    ]

    return {
        "username": user.get("login", username),
        "publicRepos": int(user.get("public_repos") or len(repos)),
        "followers": int(user.get("followers") or 0),
        "stars": total_stars,
        "recentCommits": recent_commits,
        "recentEvents": active_days,
        "prsMerged": prs_merged,
        "issuesClosed": issues_closed,
        "languages": languages,
        "weeklyActivity": weekly_activity,
        "dailyHeatmap": daily_heatmap,
        "recentRepos": recent_repos,
    }


def parse_optional_agent_logs(ccusage_path: str | None, mcp_path: str | None, existing: dict[str, Any]) -> dict[str, Any]:
    if not ccusage_path and not mcp_path:
        return existing

    agent = json.loads(json.dumps(existing))
    providers: dict[str, float] = {}
    total_cost = 0.0
    total_tokens = 0
    total_calls = 0
    mcp_calls = 0

    if ccusage_path and Path(ccusage_path).exists():
        raw = json.loads(Path(ccusage_path).read_text(encoding="utf-8"))
        totals = raw.get("totals") or raw
        total_cost = float(totals.get("totalCost") or totals.get("cost") or 0.0)
        total_tokens = int(totals.get("totalTokens") or totals.get("tokens") or 0)
        total_calls = int(totals.get("totalCalls") or totals.get("calls") or 0)
        for entry in raw.get("providers") or raw.get("models") or []:
            pname = str(entry.get("provider") or entry.get("model") or "Other")
            providers[pname] = providers.get(pname, 0.0) + float(entry.get("cost") or 0.0)
        agent["connected"] = True

    if mcp_path and Path(mcp_path).exists():
        raw_mcp = json.loads(Path(mcp_path).read_text(encoding="utf-8"))
        if isinstance(raw_mcp, list):
            mcp_calls = len(raw_mcp)
        elif isinstance(raw_mcp, dict):
            mcp_calls = int(raw_mcp.get("totalCalls") or len(raw_mcp.get("calls") or []))
        agent["connected"] = True

    if agent.get("connected"):
        agent["note"] = "Synced from real local usage logs."
        agent.setdefault("usage", {})
        agent["usage"]["totalCost"] = round(total_cost, 4)
        agent["usage"]["totalTokens"] = total_tokens
        agent["usage"]["totalCalls"] = total_calls
        agent["usage"]["mcpCalls"] = mcp_calls
        if providers:
            agent["usage"]["providers"] = [
                {"name": k, "cost": round(v, 4)}
                for k, v in sorted(providers.items(), key=lambda x: x[1], reverse=True)
            ]
    return agent


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync real GitHub and optional AI usage telemetry.")
    parser.add_argument("--ccusage", help="Path to real ccusage JSON export")
    parser.add_argument("--mcp-log", help="Path to real MCP tool call log JSON")
    args = parser.parse_args()

    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = (config.get("telemetry") or {}).get("githubUsername") or config["author"]["handle"]
    token = os.environ.get("GITHUB_TOKEN")

    current = json.loads(TELEMETRY_PATH.read_text(encoding="utf-8")) if TELEMETRY_PATH.exists() else {}
    existing_agent = current.get("agentTelemetry") or {"connected": False}

    try:
        gh_data = fetch_github_telemetry(username, token)
    except Exception as exc:
        print(f"Warning: could not fetch GitHub API ({exc}); keeping previous snapshot.")
        gh_data = current.get("github") or {"username": username}

    agent_data = parse_optional_agent_logs(args.ccusage, args.mcp_log, existing_agent)

    payload = {
        "generatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "github-api",
        "github": gh_data,
        "agentTelemetry": agent_data,
    }
    TELEMETRY_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Telemetry synced for @{username} -> {TELEMETRY_PATH}")


if __name__ == "__main__":
    main()
