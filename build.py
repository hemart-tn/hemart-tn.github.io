#!/usr/bin/env python3
"""
Zero-dependency static site generator for hemart-tn.github.io.
Uses only Python 3.9+ standard library.

Usage:
  python build.py
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
POSTS_DIR = ROOT / "posts"
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
CONFIG_PATH = ROOT / "site.config.json"

# Minimal crisp line SVG icons (gold-stroked in CSS)
ICONS: dict[str, str] = {
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/></svg>',
    "writing": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
    "skills": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 2.6 6.4L21 12l-6.4 2.6L12 21l-2.6-6.4L3 12l6.4-2.6Z"/></svg>',
    "projects": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="m9 9-3 3 3 3"/><path d="m15 9 3 3-3 3"/></svg>',
    "tools": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L4 17l3 3 5.3-5.3a4 4 0 0 0 5.4-5.4l-2.4 2.4-2-2Z"/></svg>',
    "telemetry": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg>',
    "profile": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 20a8 8 0 0 1 16 0"/></svg>',
    "contact": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>',
    "chip": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="7" y="7" width="10" height="10" rx="1.5"/><path d="M9 1v4m6-4v4M9 19v4m6-4v4M1 9h4m-4 6h4m14-6h4m-4 6h4"/></svg>',
    "flame": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c2 3.5 6 5.5 6 10a6 6 0 1 1-12 0c0-2.5 1.3-4.6 3-6 .2 1.8 1.2 3 2.5 3.5-.3-2.5.1-5 1.5-7.5Z"/></svg>',
    "drop": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.7 6.2 10.5a7 7 0 1 0 11.6 0Z"/></svg>',
    "bot": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="8" width="16" height="11" rx="2"/><path d="M12 4v4"/><circle cx="9" cy="13.5" r="1"/><circle cx="15" cy="13.5" r="1"/></svg>',
    "signal": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 18h14"/><path d="M7 14h2v4H7zm4-5h2v9h-2zm4-4h2v13h-2z"/></svg>',
    "network": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M10.7 7.2 6.3 16.8M13.3 7.2l4.4 9.6M7.5 19h9"/></svg>',
    "spark": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 2 6 6 2-6 2-2 6-2-6-6-2 6-2Z"/></svg>',
    "pulse": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h4l3-7 4 14 3-7h4"/></svg>',
    "doc": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m8 9-4 3 4 3m8-6 4 3-4 3m-5 2 2-10"/></svg>',
    "star": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9Z"/></svg>',
    "issue": '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="1.5"/></svg>',
    "chevron": '<svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>',
}


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    return re.sub(r"[\s_-]+", "-", s) or "section"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    if not raw.startswith("---"):
        return {}, raw
    parts = re.split(r"^---\s*$", raw, maxsplit=2, flags=re.MULTILINE)
    if len(parts) < 3:
        return {}, raw
    meta_raw, body = parts[1].strip(), parts[2].strip()
    meta: dict[str, Any] = {}
    for line in meta_raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            items = [v.strip().strip("'\"") for v in val[1:-1].split(",") if v.strip()]
            meta[key] = items
        elif val.lower() in ("true", "false"):
            meta[key] = val.lower() == "true"
        else:
            meta[key] = val.strip("'\"")
    return meta, body


def render_inline(text: str) -> str:
    # Extract inline code spans first so inner markdown isn't processed
    code_slots: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        idx = len(code_slots)
        code_slots.append(f"<code>{esc(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = esc(text)

    # Links [label](url)
    def make_link(match: re.Match[str]) -> str:
        label, url = match.group(1), match.group(2).strip()
        if url.lower().startswith("javascript:"):
            return label
        ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
        return f'<a href="{esc(url)}"{ext}>{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", make_link, text)
    # Bold & italic
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    for idx, snippet in enumerate(code_slots):
        text = text.replace(f"\x00CODE{idx}\x00", snippet)
    return text


def render_markdown(md: str) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used_ids: set[str] = set()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            cls = f' class="language-{esc(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{esc(chr(10).join(code_lines))}</code></pre>")
            continue

        # Headings
        hm = re.match(r"^(#{2,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = slugify(raw_title)
            base_id = hid
            suffix = 2
            while hid in used_ids:
                hid = f"{base_id}-{suffix}"
                suffix += 1
            used_ids.add(hid)
            if lvl in (2, 3):
                toc.append((lvl, hid, raw_title))
            out.append(f'<h{lvl} id="{hid}">{render_inline(raw_title)}</h{lvl}>')
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{render_inline(' '.join(quote_lines))}</p></blockquote>")
            continue

        # Markdown table
        if "|" in stripped and i + 1 < n and re.match(r"^\|?[\s:|-]+\|?$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{render_inline(c)}</th>" for c in header_cells)
            trs = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in r) + "</tr>"
                for r in rows
            )
            out.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>")
            continue

        # Unordered list
        if re.match(r"^[-*+]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^[-*+]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*+]\s+", "", lines[i].strip()))
                i += 1
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ul>{lis}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            lis = "".join(f"<li>{render_inline(item)}</li>" for item in items)
            out.append(f"<ol>{lis}</ol>")
            continue

        # Paragraph
        para: list[str] = []
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("```", "#", ">"))
            and not re.match(r"^([-*+]|\d+\.)\s+", lines[i].strip())
        ):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{render_inline(' '.join(para))}</p>")

    return "\n".join(out), toc


def load_posts() -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    if not POSTS_DIR.exists():
        return posts
    for path in sorted(POSTS_DIR.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        title = meta.get("title") or path.stem.replace("-", " ").title()
        slug = meta.get("slug") or slugify(path.stem)
        date_str = str(meta.get("date") or dt.date.today().isoformat())
        updated_str = str(meta.get("updated") or date_str)
        body_html, toc = render_markdown(body)
        words = len(re.findall(r"\b\w+\b", body))
        read_mins = max(1, math.ceil(words / 220))
        posts.append(
            {
                "title": title,
                "slug": slug,
                "date": date_str,
                "updated": updated_str,
                "category": str(meta.get("category") or "Notes"),
                "tags": meta.get("tags") if isinstance(meta.get("tags"), list) else [],
                "description": str(meta.get("description") or title),
                "featured": bool(meta.get("featured", False)),
                "read_mins": read_mins,
                "word_count": words,
                "html": body_html,
                "toc": toc,
                "url": f"/blog/{slug}/",
                "source": path.name,
            }
        )
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def format_date(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso[:10])
        return d.strftime("%b %d, %Y")
    except ValueError:
        return iso


def ad_slot_html(config: dict[str, Any], slot_key: str) -> str:
    mon = config.get("monetization", {})
    if not mon.get("adsenseEnabled") or not mon.get("adsenseClientId"):
        return ""
    slot_id = (mon.get("slots") or {}).get(slot_key, "").strip()
    if not slot_id:
        return ""
    client = esc(mon["adsenseClientId"])
    return f"""
    <aside class="ad-slot" aria-label="Advertisement">
      <span class="ad-slot-label">Sponsored</span>
      <ins class="adsbygoogle"
           style="display:block"
           data-ad-client="{client}"
           data-ad-slot="{esc(slot_id)}"
           data-ad-format="auto"
           data-full-width-responsive="true"></ins>
      <script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
    </aside>"""


def page_enabled(config: dict[str, Any], key: str) -> bool:
    return bool((config.get("pages") or {}).get(key, {}).get("enabled", False))


def nav_items(config: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """Return list of (key, label, href, icon_name) for enabled pages."""
    items = [("home", "Overview", "", "home")]
    order = [
        ("blog", "blog/"),
        ("skills", "skills/"),
        ("projects", "projects/"),
        ("tools", "projects/#tools"),
        ("telemetry", "telemetry/"),
        ("about", "about/"),
        ("contact", "contact/"),
    ]
    pages = config.get("pages") or {}
    for key, href in order:
        cfg = pages.get(key) or {}
        if cfg.get("enabled", False):
            # If projects page is disabled, link tools to homepage anchor
            actual_href = "#tools" if key == "tools" and not page_enabled(config, "projects") else href
            items.append((key, cfg.get("label", key.title()), actual_href, cfg.get("navIcon", key)))
    return items


def render_shell(
    config: dict[str, Any],
    *,
    title: str,
    description: str,
    active_key: str,
    root_rel: str,
    canonical_path: str,
    content_html: str,
    hero_html: str = "",
    og_type: str = "website",
    extra_head: str = "",
) -> str:
    site = config["site"]
    author = config["author"]
    mon = config.get("monetization", {})
    tel = config.get("telemetry", {})
    site_url = site["url"].rstrip("/")
    canonical_url = f"{site_url}{canonical_path}"

    adsense_script = ""
    if mon.get("adsenseEnabled") and mon.get("adsenseClientId"):
        cid = esc(mon["adsenseClientId"])
        adsense_script = (
            f'\n  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={cid}" '
            'crossorigin="anonymous"></script>'
        )

    nav_links_html = []
    for key, label, href, icon_key in nav_items(config):
        full_href = f"{root_rel}{href}" if not href.startswith("#") else f"{root_rel}{href}"
        if key == "home":
            full_href = root_rel or "./"
        active_cls = " is-active" if key == active_key else ""
        aria = ' aria-current="page"' if key == active_key else ""
        svg = ICONS.get(icon_key, ICONS["spark"])
        nav_links_html.append(
            f'<a class="side-link{active_cls}" href="{esc(full_href)}"{aria}>'
            f'<span class="nav-diamond">{svg}</span><span>{esc(label)}</span></a>'
        )

    live_gh_attr = "true" if tel.get("liveClientRefresh", True) else "false"
    year = dt.date.today().year

    support_link = ""
    if mon.get("showSupportLink") and mon.get("supportUrl"):
        support_link = (
            f'<a href="{esc(mon["supportUrl"])}" target="_blank" rel="noopener">'
            f'{esc(mon.get("supportLabel", "Support"))}</a>'
        )

    return f"""<!DOCTYPE html>
<html lang="{esc(site.get('language', 'en'))}" data-root="{esc(root_rel)}" data-github-user="{esc(tel.get('githubUsername', author['handle']))}" data-live-github="{live_gh_attr}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <meta name="author" content="{esc(author['name'])}" />
  <meta name="theme-color" content="#060b13" />
  <link rel="canonical" href="{esc(canonical_url)}" />
  <link rel="alternate" type="application/rss+xml" title="{esc(site['title'])} RSS" href="{esc(site_url)}/feed.xml" />

  <meta property="og:type" content="{esc(og_type)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical_url)}" />
  <meta property="og:site_name" content="{esc(site['name'])}" />
  <meta name="twitter:card" content="summary" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />

  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,400;0,500;0,600;0,700;1,400&family=Grenze+Gotisch:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="{esc(root_rel)}assets/css/style.css" />{adsense_script}{extra_head}
</head>
<body>
  <div class="fog-layer" aria-hidden="true"></div>

  <header class="mobile-bar">
    <a class="brand" href="{esc(root_rel or './')}" style="margin-bottom:0;font-size:26px">{esc(site['name'])}<span class="brand-dot">.</span></a>
    <button type="button" class="mobile-menu-btn" data-mobile-nav-toggle aria-expanded="false">Menu</button>
  </header>

  <button type="button" class="sidebar-pull" data-sidebar-toggle aria-label="Toggle sidebar navigation" aria-expanded="true" title="Toggle navigation">
    <span class="sidebar-pull-cord" aria-hidden="true"></span>
    <span class="sidebar-pull-diamond">{ICONS['chevron']}</span>
  </button>

  <div class="shell">
    <aside class="side" aria-label="Site navigation">
      <a class="brand" href="{esc(root_rel or './')}">{esc(site['name'])}<span class="brand-dot">.</span></a>
      <nav class="side-nav">
        {''.join(nav_links_html)}
      </nav>
      <div class="side-foot">
        <span>{esc(author['handle'])} · {esc(author['location'])}</span>
        <div class="side-foot-links">
          <a href="{esc(author['github'])}" target="_blank" rel="noopener">GitHub</a>
          <a href="{esc(root_rel)}feed.xml">RSS</a>
          <a href="{esc(root_rel)}llms.txt">llms.txt</a>
        </div>
      </div>
    </aside>

    <div class="main-wrap">
      {hero_html}
      <main class="page-wrap">
        {content_html}
      </main>
      <footer class="site-footer">
        <div class="footer-top">
          <div class="footer-sig">Built by <a href="{esc(author['github'])}" target="_blank" rel="noopener">{esc(author['shortName'])}</a></div>
          <div class="footer-links">
            <a href="{esc(author['github'])}" target="_blank" rel="noopener">GitHub</a>
            <a href="{esc(author['linkedin'])}" target="_blank" rel="noopener">LinkedIn</a>
            {support_link}
            <a href="{esc(root_rel)}privacy-policy/">Privacy Policy</a>
            <a href="{esc(root_rel)}disclaimer/">Disclaimer</a>
            <a href="{esc(root_rel)}feed.xml">RSS</a>
          </div>
        </div>
        <p class="footer-note">
          &copy; {year} {esc(site['copyrightHolder'])}. {esc(author['role'])} from {esc(author['location'])}.
          Public GitHub metrics update automatically from GitHub API; AI usage panels connect to real local logs only (never synthetic demo numbers).
          Machine index available at <a href="{esc(root_rel)}llms.txt">/llms.txt</a>.
        </p>
      </footer>
    </div>
  </div>

  <script defer src="{esc(root_rel)}assets/js/main.js"></script>
</body>
</html>
"""


def section_charm(icon_key: str) -> str:
    return f'<span class="section-charm" aria-hidden="true">{ICONS.get(icon_key, ICONS["spark"])}</span>'


def render_hero(config: dict[str, Any], posts: list[dict[str, Any]], skills: list[dict[str, Any]], telemetry: dict[str, Any]) -> str:
    site = config["site"]
    author = config["author"]
    gh = telemetry.get("github", {})
    repo_count = gh.get("publicRepos", 9)

    media_html = ""
    if site.get("heroBackgroundVideo"):
        media_html = f'<video autoplay muted loop playsinline src="{esc(site["heroBackgroundVideo"])}"></video>'
    elif site.get("heroBackgroundImage"):
        media_html = f'<img src="{esc(site["heroBackgroundImage"])}" alt="" />'
    else:
        # Original dark gothic-monolith & neural-IoT geometric SVG artwork
        media_html = """
        <svg class="hero-monolith-svg" viewBox="0 0 900 720" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
          <defs>
            <radialGradient id="auraTeal" cx="58%" cy="44%" r="48%">
              <stop offset="0%" stop-color="#3aa6c9" stop-opacity="0.34"/>
              <stop offset="55%" stop-color="#113447" stop-opacity="0.16"/>
              <stop offset="100%" stop-color="#060b13" stop-opacity="0"/>
            </radialGradient>
            <radialGradient id="auraRed" cx="58%" cy="62%" r="36%">
              <stop offset="0%" stop-color="#e5484d" stop-opacity="0.24"/>
              <stop offset="100%" stop-color="#060b13" stop-opacity="0"/>
            </radialGradient>
            <linearGradient id="pillarGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#182a3b" stop-opacity="0.88"/>
              <stop offset="60%" stop-color="#0c1520" stop-opacity="0.92"/>
              <stop offset="100%" stop-color="#060b13" stop-opacity="0.2"/>
            </linearGradient>
            <linearGradient id="goldGlow" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#f2cf7c"/>
              <stop offset="55%" stop-color="#c4932f"/>
              <stop offset="100%" stop-color="#7c5617"/>
            </linearGradient>
          </defs>
          <rect width="900" height="720" fill="url(#auraTeal)"/>
          <rect width="900" height="720" fill="url(#auraRed)"/>
          <!-- Monolith throne columns -->
          <polygon points="390,35 670,35 715,690 345,690" fill="url(#pillarGrad)" stroke="#1e3144" stroke-width="1.5"/>
          <polygon points="445,70 615,70 648,670 412,670" fill="#09121d" fill-opacity="0.86" stroke="#c4932f" stroke-opacity="0.38" stroke-width="1.2"/>
          <!-- Outer arcane geometry + IoT circuit traces -->
          <g stroke="#c4932f" stroke-opacity="0.45" stroke-width="1.2">
            <line x1="530" y1="50" x2="530" y2="660"/>
            <path d="M445 140 L530 225 L615 140"/>
            <path d="M430 290 L530 190 L630 290"/>
            <polygon points="530,210 605,285 530,360 455,285" fill="#0b1521" fill-opacity="0.85" stroke="url(#goldGlow)" stroke-width="2"/>
            <polygon points="530,235 580,285 530,335 480,285" fill="#230d14" fill-opacity="0.7" stroke="#e5484d" stroke-width="1.5"/>
            <circle cx="530" cy="285" r="14" fill="#e5484d" fill-opacity="0.85"/>
            <circle cx="530" cy="285" r="28" stroke="#d8b065" stroke-opacity="0.65" stroke-dasharray="4 5"/>
          </g>
          <!-- Subtle cyan PCB / neural lines radiating from monolith -->
          <g stroke="#3aa6c9" stroke-opacity="0.42" stroke-width="1.3">
            <path d="M365 210 H430 L455 235"/>
            <path d="M320 355 H420 L455 320"/>
            <path d="M695 210 H630 L605 235"/>
            <path d="M740 355 H640 L605 320"/>
            <path d="M390 480 H465 L495 450"/>
            <path d="M670 480 H595 L565 450"/>
            <circle cx="365" cy="210" r="4" fill="#3aa6c9"/>
            <circle cx="320" cy="355" r="4" fill="#3aa6c9"/>
            <circle cx="695" cy="210" r="4" fill="#3aa6c9"/>
            <circle cx="740" cy="355" r="4" fill="#3aa6c9"/>
            <circle cx="390" cy="480" r="3.5" fill="#d8b065"/>
            <circle cx="670" cy="480" r="3.5" fill="#d8b065"/>
          </g>
          <!-- Subtle floating rune diamonds -->
          <g fill="#d8b065" fill-opacity="0.65">
            <rect x="465" y="105" width="9" height="9" transform="rotate(45 465 105)"/>
            <rect x="592" y="105" width="9" height="9" transform="rotate(45 592 105)"/>
            <rect x="422" y="405" width="8" height="8" transform="rotate(45 422 405)" fill="#e5484d"/>
            <rect x="635" y="405" width="8" height="8" transform="rotate(45 635 405)" fill="#e5484d"/>
          </g>
          <!-- Dark silhouetted console pedestal -->
          <path d="M300 690 C360 560, 420 515, 530 515 C640 515, 700 560, 760 690 Z" fill="#060c14" stroke="#1c2f42" stroke-width="1.2"/>
          <path d="M430 615 Q530 580 630 615" stroke="#e5484d" stroke-opacity="0.45" stroke-width="1.5"/>
        </svg>
        """

    ribbon_items = []
    if page_enabled(config, "blog"):
        ribbon_items.append(("Writing", "articles & notes", "#writing"))
    if page_enabled(config, "skills"):
        ribbon_items.append(("AI Skills", "prompts & playbooks", "#skills"))
    if page_enabled(config, "projects"):
        ribbon_items.append(("ESP32 & IoT", "hardware builds", "#projects"))
    if page_enabled(config, "tools"):
        ribbon_items.append(("Tools", "utilities & feeds", "#tools"))
    if page_enabled(config, "telemetry"):
        ribbon_items.append(("Telemetry", "live GitHub stats", "#telemetry"))
    if page_enabled(config, "about"):
        ribbon_items.append(("Profile", author["shortName"], "about/"))

    ribbon_html = "".join(
        f"""<a class="ribbon-node" href="{esc(href)}">
          <span class="ribbon-diamond" aria-hidden="true"></span>
          <span class="ribbon-text">
            <span class="ribbon-name">{esc(name)}</span>
            <span class="ribbon-sub">{esc(sub)}</span>
          </span>
        </a>"""
        for name, sub, href in ribbon_items
    )

    primary_cta = '<a class="btn-primary" href="blog/">Read latest articles</a>' if page_enabled(config, "blog") else ""
    secondary_cta = '<a class="btn-ghost" href="skills/">Browse AI skills</a>' if page_enabled(config, "skills") else ""

    return f"""
    <section class="hero">
      <div class="hero-backdrop">
        {media_html}
        <canvas id="hero-embers" class="hero-canvas" aria-hidden="true"></canvas>
        <div class="hero-vignette"></div>
      </div>

      <div class="hero-copy">
        <p class="hero-eyebrow">{esc(author['role'])} · {esc(author['location'])}</p>
        <h1 class="hero-title">AI skills, IoT builds &amp; field notes</h1>
        <p class="hero-subtitle">{esc(site['tagline'])}</p>

        <div class="hero-kpis">
          <div class="hero-kpi">
            <span class="hero-kpi-val">{ICONS['writing']}<span>{len(posts)}</span></span>
            <span class="hero-kpi-label">articles published</span>
          </div>
          <div class="hero-kpi">
            <span class="hero-kpi-val">{ICONS['skills']}<span>{len(skills)}</span></span>
            <span class="hero-kpi-label">reusable AI skills</span>
          </div>
          <div class="hero-kpi">
            <span class="hero-kpi-val">{ICONS['projects']}<span data-gh-metric="publicRepos">{repo_count}</span></span>
            <span class="hero-kpi-label">public GitHub repos</span>
          </div>
        </div>

        <div class="hero-actions">
          {primary_cta}
          {secondary_cta}
        </div>
      </div>

      <div class="hero-ribbon">
        <div class="braid-horizontal" aria-hidden="true"></div>
        <div class="ribbon-nodes">
          {ribbon_html}
        </div>
      </div>
    </section>"""


def render_skill_card(skill: dict[str, Any], prefix: str) -> str:
    drawer_id = f"{prefix}-prompt-{esc(skill['id'])}"
    code_id = f"{prefix}-code-{esc(skill['id'])}"
    tools_html = "".join(f'<span class="badge">{esc(t)}</span>' for t in skill.get("tools", []))
    search_blob = " ".join([
        skill.get("name", ""),
        skill.get("category", ""),
        skill.get("summary", ""),
        " ".join(skill.get("tools", [])),
    ])
    return f"""
    <article class="entry" data-filter-item data-category="{esc(skill.get('category', ''))}" data-search="{esc(search_blob)}">
      <div class="entry-head">
        <span class="entry-icon">{ICONS['skills']}</span>
        <h3 class="entry-title">{esc(skill['name'])}</h3>
      </div>
      <div class="entry-meta">
        <span class="badge badge-gold">{esc(skill.get('category', 'Skill'))}</span>
        <span class="badge badge-red">{esc(skill.get('status', 'Active'))}</span>
      </div>
      <p class="entry-desc">{esc(skill['summary'])}</p>
      <p class="skill-best"><strong>Best for:</strong> {esc(skill.get('bestFor', ''))}</p>
      <div class="skill-tools">{tools_html}</div>
      <button type="button" class="prompt-toggle" data-prompt-toggle aria-expanded="false" aria-controls="{drawer_id}">View AI prompt</button>
      <div id="{drawer_id}" class="prompt-drawer" hidden>
        <div class="prompt-drawer-bar">
          <span>{esc(skill.get('promptTitle', 'Reusable Prompt'))}</span>
          <button type="button" class="copy-btn" data-copy-target="#{code_id}">Copy prompt</button>
        </div>
        <pre class="prompt-code" id="{code_id}">{esc(skill.get('samplePrompt', ''))}</pre>
      </div>
    </article>"""


def render_project_card(proj: dict[str, Any]) -> str:
    icon_svg = ICONS.get(proj.get("icon", "chip"), ICONS["chip"])
    repo_attr = f' data-gh-repo="{esc(proj["repo"])}"' if proj.get("repo") else ""
    web_link = f'<a href="{esc(proj["websiteUrl"])}" target="_blank" rel="noopener">Website</a>' if proj.get("websiteUrl") else ""
    code_link = f'<a href="{esc(proj["codeUrl"])}" target="_blank" rel="noopener">Code</a>' if proj.get("codeUrl") else ""
    return f"""
    <article class="entry"{repo_attr}>
      <div class="entry-head">
        <span class="entry-icon">{icon_svg}</span>
        <h3 class="entry-title"><a href="{esc(proj.get('codeUrl') or '#')}" target="_blank" rel="noopener">{esc(proj['name'])}</a></h3>
      </div>
      <p class="entry-desc">{esc(proj['description'])}</p>
      <div class="entry-stats">
        <span>{ICONS['star']}<em style="font-style:normal" data-repo-stars>0</em></span>
        <span>{ICONS['issue']}<em style="font-style:normal" data-repo-issues>0 issues</em></span>
      </div>
      <div class="entry-meta">
        <span class="lang-dot">{esc(proj.get('language', 'Mixed'))}</span>
        {web_link}
        {code_link}
      </div>
    </article>"""


def render_post_row(post: dict[str, Any], root_rel: str) -> str:
    href = f"{root_rel}blog/{post['slug']}/"
    tags = " ".join(f'<span class="badge">{esc(t)}</span>' for t in post.get("tags", [])[:3])
    search_blob = " ".join([post["title"], post["category"], post["description"], " ".join(post.get("tags", []))])
    return f"""
    <article class="post-row" data-filter-item data-category="{esc(post['category'])}" data-search="{esc(search_blob)}">
      <time class="post-date" datetime="{esc(post['date'])}">{esc(format_date(post['date']))}</time>
      <div>
        <h3 class="post-title"><a href="{esc(href)}">{esc(post['title'])}</a></h3>
        <p class="post-excerpt">{esc(post['description'])}</p>
        <div class="post-meta-line">
          <span class="badge badge-gold">{esc(post['category'])}</span>
          <span>{post['read_mins']} min read</span>
          {tags}
        </div>
      </div>
    </article>"""


def render_telemetry_block(telemetry: dict[str, Any], full_page: bool = False) -> str:
    gh = telemetry.get("github", {})
    ag = telemetry.get("agentTelemetry", {})
    langs = gh.get("languages") or []
    lang_bars = "".join(
        f"""<div class="hbar-row">
          <span class="hbar-name">{esc(l['name'])}</span>
          <div class="hbar-track"><div class="hbar-fill" style="width:{max(4, min(100, int(l['pct'])))}%"></div></div>
          <span class="hbar-val">{int(l['pct'])}%</span>
        </div>"""
        for l in langs
    )

    agent_section = ""
    if full_page:
        agent_section = f"""
        <section class="section" id="agents">
          <div class="section-head">
            {section_charm('skills')}
            <h2 class="section-title">AI agents &amp; usage feed</h2>
          </div>
          <p class="section-lead">
            Tracks real local agent sessions, token spend, and MCP tool calls when synced from your own logs—never placeholder numbers.
          </p>
          <div data-agent-telemetry>
            <div class="standby-box">
              <p style="margin:0 0 10px;color:var(--white)"><strong>Status:</strong> Standby — waiting for local usage feed.</p>
              <p style="margin:0 0 12px">{esc(ag.get('note', ''))}</p>
              <details class="disclosure">
                <summary>How to connect real ccusage or MCP logs</summary>
                <pre style="margin-top:12px;background:var(--raise);border:1px solid var(--line-strong);border-radius:6px;padding:14px;overflow-x:auto"><code style="font-family:var(--font-mono);font-size:13px;color:#dce7f0">python scripts/sync_telemetry.py --ccusage ccusage.json --mcp-log mcp-calls.json
python build.py</code></pre>
              </details>
            </div>
          </div>
        </section>

        <section class="section" id="board">
          <div class="section-head">
            {section_charm('projects')}
            <h2 class="section-title">Recently active repositories</h2>
          </div>
          <p class="section-lead">Pulled directly from GitHub push timestamps for <strong>@{esc(gh.get('username', 'hemart-tn'))}</strong>.</p>
          <div class="board-list" data-recent-repos-board>
            <div class="standby-box">Loading recent repository timestamps from GitHub API...</div>
          </div>
        </section>"""

    return f"""
    <div data-telemetry-root>
      <div class="sticky-filters">
        <div class="live-status" data-telemetry-status>
          <span class="live-dot"></span>
          <span data-status-text>GitHub snapshot · syncing live...</span>
        </div>
        <a href="https://github.com/{esc(gh.get('username', 'hemart-tn'))}" target="_blank" rel="noopener" style="font-size:15px">github.com/{esc(gh.get('username', 'hemart-tn'))} &rarr;</a>
      </div>

      <div class="kpi-strip">
        <div class="kpi-item"><span class="kpi-num" data-gh-metric="publicRepos">{gh.get('publicRepos', 0)}</span><span class="kpi-label">Public repos</span></div>
        <div class="kpi-item"><span class="kpi-num is-gold" data-gh-metric="stars">{gh.get('stars', 0)}</span><span class="kpi-label">Total stars</span></div>
        <div class="kpi-item"><span class="kpi-num" data-gh-metric="followers">{gh.get('followers', 0)}</span><span class="kpi-label">Followers</span></div>
        <div class="kpi-item"><span class="kpi-num is-mist" data-gh-metric="recentCommits">{gh.get('recentCommits', 0)}</span><span class="kpi-label">Tracked commits</span></div>
        <div class="kpi-item"><span class="kpi-num" data-gh-metric="recentEvents">{gh.get('recentEvents', 0)}</span><span class="kpi-label">Active days</span></div>
      </div>

      <div class="grid-2" style="margin-top:10px">
        <div class="chart-panel">
          <h3 class="chart-title">GitHub commits by week (past 12 months)</h3>
          <div class="bar-chart" data-weekly-chart>
            <div class="bar-col"><div class="bar-fill" style="height:20%;opacity:0.35"></div></div>
            <div class="bar-col"><div class="bar-fill" style="height:32%;opacity:0.35"></div></div>
            <div class="bar-col"><div class="bar-fill" style="height:26%;opacity:0.35"></div></div>
            <div class="bar-col"><div class="bar-fill" style="height:44%;opacity:0.35"></div></div>
          </div>
          <div class="bar-axis"><span>16 weeks ago</span><span>8 weeks ago</span><span>Now</span></div>
        </div>

        <div class="chart-panel">
          <h3 class="chart-title">Languages in public repos</h3>
          <div class="hbars" data-lang-bars>
            {lang_bars}
          </div>
        </div>
      </div>

      <div class="chart-panel" style="margin-top:34px">
        <h3 class="chart-title">Recent daily activity heatmap</h3>
        <div class="heatmap-wrap">
          <div class="heatmap-grid" data-activity-heatmap></div>
        </div>
        <div class="heatmap-legend">
          <span>Hover any square to inspect exact date and GitHub event count.</span>
          <span class="heatmap-scale">Less
            <span class="hm-cell" data-level="0"></span>
            <span class="hm-cell" data-level="1"></span>
            <span class="hm-cell" data-level="2"></span>
            <span class="hm-cell" data-level="3"></span>
            <span class="hm-cell" data-level="4"></span>
            More
          </span>
        </div>
      </div>
      {agent_section}
    </div>"""


def build_home(
    config: dict[str, Any],
    posts: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    projects_data: dict[str, Any],
    telemetry: dict[str, Any],
) -> str:
    pages = config.get("pages") or {}
    sections: list[str] = []

    if page_enabled(config, "blog") and pages["blog"].get("showOnHome", True):
        limit = int(pages["blog"].get("homeLimit", 4))
        rows = "".join(render_post_row(p, "") for p in posts[:limit])
        sections.append(f"""
        <section class="section" id="writing">
          <div class="section-head">
            {section_charm('writing')}
            <h2 class="section-title">Latest writing</h2>
            <a class="section-more" href="blog/">All articles ({len(posts)}) &rarr;</a>
          </div>
          <p class="section-lead">Practical write-ups on AI workflows, ESP32 debugging, and lightweight web engineering.</p>
          <div class="post-list">{rows}</div>
        </section>""")

    if page_enabled(config, "skills") and pages["skills"].get("showOnHome", True):
        limit = int(pages["skills"].get("homeLimit", 6))
        cards = "".join(render_skill_card(s, "home") for s in skills[:limit])
        sections.append(f"""
        <section class="section" id="skills">
          <div class="section-head">
            {section_charm('skills')}
            <h2 class="section-title">AI skills I reuse</h2>
            <a class="section-more" href="skills/">Open full library &rarr;</a>
          </div>
          <p class="section-lead">Repeatable workflows and copy-ready prompts I rely on for frontend architecture, firmware debugging, and technical writing.</p>
          <div class="grid-2">{cards}</div>
        </section>""")

    if page_enabled(config, "projects") and pages["projects"].get("showOnHome", True):
        open_cards = "".join(render_project_card(p) for p in projects_data.get("openSource", []))
        archived = projects_data.get("archived", [])
        archived_html = ""
        if archived:
            arch_cards = "".join(render_project_card(p) for p in archived)
            archived_html = f"""
            <details class="disclosure">
              <summary>{len(archived)} older starter repos I've archived</summary>
              <div class="grid-3" style="margin-top:14px">{arch_cards}</div>
            </details>"""
        sections.append(f"""
        <section class="section" id="projects">
          <div class="section-head">
            {section_charm('projects')}
            <h2 class="section-title">Projects</h2>
            <a class="section-more" href="projects/">All projects &rarr;</a>
          </div>
          <p class="section-subhead">Open source</p>
          <div class="grid-3">{open_cards}</div>
          {archived_html}
        </section>""")

    if page_enabled(config, "tools") and pages["tools"].get("showOnHome", True):
        tools_cards = []
        for t in projects_data.get("tools", []):
            url = t["url"]
            ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
            href = url.lstrip("/") if not url.startswith("http") else url
            tools_cards.append(f"""
            <article class="entry">
              <div class="entry-head">
                <span class="entry-icon">{ICONS.get(t.get('icon', 'tools'), ICONS['tools'])}</span>
                <h3 class="entry-title"><a href="{esc(href)}"{ext}>{esc(t['name'])}</a></h3>
              </div>
              <p class="entry-desc">{esc(t['description'])}</p>
              <div class="entry-meta">
                <span class="badge badge-mist">{esc(t.get('tag', 'Tool'))}</span>
                <a href="{esc(href)}"{ext}>Open &rarr;</a>
              </div>
            </article>""")
        sections.append(f"""
        <section class="section" id="tools">
          <div class="section-head">
            {section_charm('tools')}
            <h2 class="section-title">Tools</h2>
          </div>
          <p class="section-lead">Separate utilities, live dashboards, and feeds maintained alongside this blog.</p>
          <div class="grid-2">{''.join(tools_cards)}</div>
        </section>""")

    if page_enabled(config, "telemetry") and pages["telemetry"].get("showOnHome", True):
        sections.append(f"""
        <section class="section" id="telemetry">
          <div class="section-head">
            {section_charm('telemetry')}
            <h2 class="section-title">GitHub telemetry</h2>
            <a class="section-more" href="telemetry/">Full command deck &rarr;</a>
          </div>
          <p class="section-lead">Real public metrics from GitHub—updated automatically at build time and refreshed in the browser.</p>
          {render_telemetry_block(telemetry, full_page=False)}
        </section>""")

    hero = render_hero(config, posts, skills, telemetry)
    author = config["author"]
    site = config["site"]
    person_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Person",
            "name": author["name"],
            "alternateName": author["handle"],
            "url": site["url"],
            "jobTitle": author["role"],
            "sameAs": [u for u in [author.get("github"), author.get("linkedin"), author.get("instagram"), author.get("facebook")] if u],
        },
        ensure_ascii=False,
    )
    extra_head = f'\n  <script type="application/ld+json">{person_ld}</script>'
    return render_shell(
        config,
        title=site["title"],
        description=site["tagline"],
        active_key="home",
        root_rel="",
        canonical_path="/",
        hero_html=hero,
        content_html="\n".join(sections),
        extra_head=extra_head,
    )


def build_blog_index(config: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    cats = sorted({p["category"] for p in posts})
    pills = ['<button type="button" class="pill-btn is-active" data-filter-cat="all">All</button>'] + [
        f'<button type="button" class="pill-btn" data-filter-cat="{esc(c)}">{esc(c)}</button>'
        for c in cats
    ]
    rows = "".join(render_post_row(p, "../") for p in posts)
    ad_top = ad_slot_html(config, "blogTop")
    content = f"""
    <section class="section" data-filter-root>
      <div class="section-head">
        {section_charm('writing')}
        <h1 class="page-title">Writing</h1>
      </div>
      <p class="section-lead">Original engineering notes on AI skills, prompt workflows, ESP32 hardware troubleshooting, and building fast static websites.</p>
      {ad_top}
      <div class="filter-bar">
        <div class="pill-group" role="group" aria-label="Filter by category">{''.join(pills)}</div>
        <input type="search" class="search-input" data-filter-search placeholder="Search articles, topics, or tags..." aria-label="Search articles" />
      </div>
      <div class="post-list">{rows}</div>
      <p class="standby-box" data-filter-empty hidden>No matching articles found. Try clearing your search or selecting "All".</p>
    </section>"""
    return render_shell(
        config,
        title=f"Writing — {config['site']['name']}",
        description="Technical articles on AI workflows, ESP32 IoT systems, and frontend web development.",
        active_key="blog",
        root_rel="../",
        canonical_path="/blog/",
        content_html=content,
    )


def build_post_page(config: dict[str, Any], posts: list[dict[str, Any]], idx: int) -> str:
    post = posts[idx]
    prev_post = posts[idx + 1] if idx + 1 < len(posts) else None
    next_post = posts[idx - 1] if idx - 1 >= 0 else None
    site = config["site"]
    author = config["author"]

    toc_html = ""
    if post["toc"]:
        toc_items = "".join(
            f'<li class="toc-h{lvl}"><a href="#{esc(hid)}">{esc(text)}</a></li>'
            for lvl, hid, text in post["toc"]
        )
        toc_html = f"""
        <aside class="toc-aside" aria-label="Table of contents">
          <p class="toc-title">On this page</p>
          <ul class="toc-list">{toc_items}</ul>
        </aside>"""

    tags_html = "".join(f'<span class="badge">{esc(t)}</span>' for t in post.get("tags", []))
    ad_inline = ad_slot_html(config, "articleInline")
    ad_bottom = ad_slot_html(config, "articleBottom")

    # Insert inline ad slot after first <h2> if AdSense is enabled
    article_body = post["html"]
    if ad_inline and "<h2 " in article_body:
        parts = article_body.split("<h2 ", 1)
        article_body = parts[0] + ad_inline + "\n<h2 " + parts[1]

    nav_prev = (
        f'<a href="../{esc(prev_post["slug"])}/"><span class="article-nav-label">&larr; Older</span><span class="article-nav-title">{esc(prev_post["title"])}</span></a>'
        if prev_post
        else "<div></div>"
    )
    nav_next = (
        f'<a href="../{esc(next_post["slug"])}/" style="text-align:right"><span class="article-nav-label">Newer &rarr;</span><span class="article-nav-title">{esc(next_post["title"])}</span></a>'
        if next_post
        else "<div></div>"
    )

    ld_json = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": post["title"],
            "description": post["description"],
            "datePublished": post["date"],
            "dateModified": post["updated"],
            "wordCount": post["word_count"],
            "author": {"@type": "Person", "name": author["name"], "url": site["url"]},
            "mainEntityOfPage": {"@type": "WebPage", "@id": f"{site['url'].rstrip('/')}{post['url']}"},
        },
        ensure_ascii=False,
    )

    content = f"""
    <article class="section">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="../../">Home</a><span>/</span>
        <a href="../">Writing</a><span>/</span>
        <span>{esc(post['category'])}</span>
      </nav>

      <header class="article-header">
        {section_charm('writing')}
        <h1 class="page-title">{esc(post['title'])}</h1>
        <p class="section-lead" style="margin-bottom:0">{esc(post['description'])}</p>
        <div class="article-meta">
          <span>By <strong style="color:var(--white)">{esc(author['shortName'])}</strong></span>
          <time datetime="{esc(post['date'])}">{esc(format_date(post['date']))}</time>
          <span>{post['read_mins']} min read</span>
          <span class="badge badge-gold">{esc(post['category'])}</span>
          {tags_html}
        </div>
      </header>

      <div class="article-layout">
        <div class="prose">
          {article_body}
          {ad_bottom}
          <div class="author-strip">
            <div>
              <strong style="color:var(--white);font-size:19px">{esc(author['name'])}</strong>
              <p style="margin:4px 0 0;font-size:15.5px;color:var(--dim);max-width:54ch">{esc(author['role'])} from {esc(author['location'])}. Writing practical guides on AI workflows, ESP32 IoT systems, and web development.</p>
            </div>
            <a class="btn-ghost" href="../../about/">View profile</a>
          </div>
          <nav class="article-nav" aria-label="Article navigation">
            {nav_prev}
            {nav_next}
          </nav>
        </div>
        {toc_html}
      </div>
    </article>"""

    return render_shell(
        config,
        title=f"{post['title']} — {site['name']}",
        description=post["description"],
        active_key="blog",
        root_rel="../../",
        canonical_path=post["url"],
        content_html=content,
        og_type="article",
        extra_head=f'\n  <script type="application/ld+json">{ld_json}</script>',
    )


def build_skills_page(config: dict[str, Any], skills: list[dict[str, Any]]) -> str:
    cats = sorted({s.get("category", "Skill") for s in skills})
    pills = ['<button type="button" class="pill-btn is-active" data-filter-cat="all">All</button>'] + [
        f'<button type="button" class="pill-btn" data-filter-cat="{esc(c)}">{esc(c)}</button>'
        for c in cats
    ]
    cards = "".join(render_skill_card(s, "lib") for s in skills)
    content = f"""
    <section class="section" data-filter-root>
      <div class="section-head">
        {section_charm('skills')}
        <h1 class="page-title">AI Skills &amp; Workflows</h1>
      </div>
      <p class="section-lead">
        Instead of improvising prompts from scratch, I keep repeatable Markdown skills for debugging, frontend architecture, Python automation, and writing. Open any card below to inspect or copy the starter prompt.
      </p>
      <div class="filter-bar">
        <div class="pill-group" role="group" aria-label="Filter skills">{''.join(pills)}</div>
        <input type="search" class="search-input" data-filter-search placeholder="Filter skills or tools (e.g. ESP32, Gemini, Python)..." aria-label="Search AI skills" />
      </div>
      <div class="grid-2">{cards}</div>
      <p class="standby-box" data-filter-empty hidden>No skills matched your search.</p>
    </section>"""
    return render_shell(
        config,
        title=f"AI Skills — {config['site']['name']}",
        description="Reusable AI skills, coding playbooks, and prompt templates for frontend, Python, and ESP32 IoT development.",
        active_key="skills",
        root_rel="../",
        canonical_path="/skills/",
        content_html=content,
    )


def build_projects_page(config: dict[str, Any], projects_data: dict[str, Any]) -> str:
    open_cards = "".join(render_project_card(p) for p in projects_data.get("openSource", []))
    archived = projects_data.get("archived", [])
    closed = projects_data.get("closedSource", [])
    tools = projects_data.get("tools", [])

    arch_html = ""
    if archived:
        arch_html = f"""
        <details class="disclosure">
          <summary>{len(archived)} older starter repos I've archived</summary>
          <div class="grid-3" style="margin-top:14px">{''.join(render_project_card(p) for p in archived)}</div>
        </details>"""

    closed_html = ""
    if closed:
        items = "".join(
            f"""<article class="entry">
              <div class="entry-head">
                <span class="entry-icon">{ICONS['skills']}</span>
                <h3 class="entry-title">{esc(c['name'])}</h3>
              </div>
              <p class="entry-desc">{esc(c['description'])}</p>
              <div class="entry-meta"><span class="badge badge-gold">{esc(c.get('tag', 'Private'))}</span></div>
            </article>"""
            for c in closed
        )
        closed_html = f'<p class="section-subhead">Private / internal</p><div class="grid-2">{items}</div>'

    tools_html = ""
    if tools:
        t_items = []
        for t in tools:
            url = t["url"]
            ext = ' target="_blank" rel="noopener"' if url.startswith("http") else ""
            href = ("../" + url.lstrip("/")) if not url.startswith("http") else url
            t_items.append(
                f"""<article class="entry">
                  <div class="entry-head">
                    <span class="entry-icon">{ICONS.get(t.get('icon', 'tools'), ICONS['tools'])}</span>
                    <h3 class="entry-title"><a href="{esc(href)}"{ext}>{esc(t['name'])}</a></h3>
                  </div>
                  <p class="entry-desc">{esc(t['description'])}</p>
                  <div class="entry-meta">
                    <span class="badge badge-mist">{esc(t.get('tag', 'Tool'))}</span>
                    <a href="{esc(href)}"{ext}>Open &rarr;</a>
                  </div>
                </article>"""
            )
        tools_html = f"""
        <section class="section" id="tools">
          <div class="section-head">
            {section_charm('tools')}
            <h2 class="section-title">Tools</h2>
          </div>
          <p class="section-lead">Auxiliary utilities, feeds, and companion pages kept separate from software repositories.</p>
          <div class="grid-2">{''.join(t_items)}</div>
        </section>"""

    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('projects')}
        <h1 class="page-title">Projects</h1>
      </div>
      <p class="section-lead">Embedded ESP32/ESP8266 IoT systems, dashboards, robotics experiments, and web software published on GitHub.</p>
      <p class="section-subhead">Open source</p>
      <div class="grid-3">{open_cards}</div>
      {arch_html}
      {closed_html}
    </section>
    {tools_html}"""

    return render_shell(
        config,
        title=f"Projects & Tools — {config['site']['name']}",
        description="Open source ESP32 IoT dashboards, embedded systems, and web projects by Hema.",
        active_key="projects",
        root_rel="../",
        canonical_path="/projects/",
        content_html=content,
    )


def build_telemetry_page(config: dict[str, Any], telemetry: dict[str, Any]) -> str:
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('telemetry')}
        <h1 class="page-title">Telemetry</h1>
      </div>
      <p class="section-lead">
        Live developer activity dashboard inspired by transparent agent telemetry. GitHub metrics sync directly from real API data; local AI usage panels stay strictly real and never fabricate synthetic cost figures.
      </p>
      {render_telemetry_block(telemetry, full_page=True)}
    </section>"""
    return render_shell(
        config,
        title=f"Telemetry — {config['site']['name']}",
        description="Live GitHub metrics, language breakdown, activity heatmap, and AI usage telemetry for hemart-tn.",
        active_key="telemetry",
        root_rel="../",
        canonical_path="/telemetry/",
        content_html=content,
    )


def build_about_page(config: dict[str, Any]) -> str:
    a = config["author"]
    stack = "".join(f'<span class="badge badge-gold">{esc(s)}</span>' for s in a.get("stack", []))
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('profile')}
        <h1 class="page-title">About {esc(a['shortName'])}</h1>
      </div>
      <p class="section-lead">{esc(a['role'])} based in {esc(a['location'])}.</p>
      <div class="prose">
        <p>{esc(a['bio'])}</p>
        <h2>What I work on</h2>
        <ul>
          <li><strong>Web &amp; Frontend Interfaces:</strong> Clean, fast HTML5, CSS, and JavaScript dashboards that run smoothly on both browsers and local embedded controllers.</li>
          <li><strong>IoT &amp; Embedded Hardware:</strong> ESP32 and ESP8266 projects combining AP/STA Wi-Fi modes, MQTT messaging, ultrasonic sensors, and real-time control loops.</li>
          <li><strong>AI Skills &amp; Workflows:</strong> Turning everyday prompts across Google Gemini and ChatGPT into structured, reusable technical skills.</li>
        </ul>
        <h2>Core stack &amp; tools</h2>
        <div class="stack-list">{stack}</div>
        <h2>Why this blog exists</h2>
        <p>
          Writing down real fixes forces clearer engineering. Every article here comes from real builds, bugs, and repeatable AI workflows I test myself—so other builders can solve the same problems faster.
        </p>
      </div>
      <div class="hero-actions" style="margin-top:28px">
        <a class="btn-primary" href="{esc(a['github'])}" target="_blank" rel="noopener">GitHub Profile</a>
        <a class="btn-ghost" href="../contact/">Get in touch</a>
      </div>
    </section>"""
    return render_shell(
        config,
        title=f"Profile — {a['name']}",
        description=f"About {a['name']} ({a['handle']}), {a['role']} from {a['location']}.",
        active_key="about",
        root_rel="../",
        canonical_path="/about/",
        content_html=content,
    )


def build_contact_page(config: dict[str, Any]) -> str:
    a = config["author"]
    channels = [
        ("Email", a.get("email", ""), f"mailto:{a['email']}" if a.get("email") else "", "Best for collaborations, technical questions, or sponsorship inquiries."),
        ("GitHub", f"@{a.get('handle', '')}", a.get("github", ""), "Open issues, inspect repositories, or follow code updates."),
        ("LinkedIn", a.get("name", ""), a.get("linkedin", ""), "Professional background and direct messages."),
        ("Instagram", "@hema.vrx", a.get("instagram", ""), "Casual updates and personal posts."),
        ("Facebook", "hema.nugraha.5", a.get("facebook", ""), "Connect on Facebook."),
        ("Discord", "Direct profile", a.get("discord", ""), "Chat about web dev, ESP32 builds, or AI workflows."),
        ("WhatsApp", "wa.me/6285117239129", a.get("whatsapp", ""), "Quick direct message via WhatsApp."),
        ("WeChat", "Connect on WeChat", a.get("wechat", ""), "Direct WeChat profile link."),
        ("PayPal", "paypal.me/hemabank", a.get("paypal", ""), "Optional tip jar if a guide or project saved you time."),
    ]
    cards = "".join(
        f"""<article class="entry">
          <div class="entry-head">
            <span class="entry-icon">{ICONS['contact']}</span>
            <h2 class="entry-title" style="font-size:24px"><a href="{esc(url)}" target="_blank" rel="noopener">{esc(title)}</a></h2>
          </div>
          <p class="entry-desc">{esc(desc)}</p>
          <div class="entry-meta"><a href="{esc(url)}" target="_blank" rel="noopener">{esc(handle)} &rarr;</a></div>
        </article>"""
        for title, handle, url, desc in channels
        if url
    )
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('contact')}
        <h1 class="page-title">Contact</h1>
      </div>
      <p class="section-lead">Have a question about an article, want to collaborate on a web/IoT build, or found an error in a tutorial? Reach out through any channel below.</p>
      <div class="contact-grid">{cards}</div>
    </section>"""
    return render_shell(
        config,
        title=f"Contact — {config['site']['name']}",
        description=f"Contact {a['name']} for collaborations, technical questions, or feedback.",
        active_key="contact",
        root_rel="../",
        canonical_path="/contact/",
        content_html=content,
    )


def build_privacy_page(config: dict[str, Any]) -> str:
    site = config["site"]
    author = config["author"]
    today = dt.date.today().strftime("%B %d, %Y")
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('doc')}
        <h1 class="page-title">Privacy Policy</h1>
      </div>
      <p class="section-lead">Last updated: {today}</p>
      <div class="prose">
        <p>This Privacy Policy explains how <strong>{esc(site['title'])}</strong> ({esc(site['url'])}) handles visitor information.</p>

        <h2>1. Hosting &amp; Server Logs</h2>
        <p>This website is hosted as a static site on GitHub Pages. When you visit pages, standard technical request logs (such as IP address, browser user agent, and requested URL) may be processed by GitHub for security and delivery reliability in accordance with the GitHub Privacy Statement.</p>

        <h2>2. Cookies, Local Storage &amp; Advertising (Google AdSense)</h2>
        <p>We use browser <code>localStorage</code> strictly for interface preferences (such as sidebar state) and temporary client-side caching of public GitHub API responses.</p>
        <p>Where advertising is enabled via <strong>Google AdSense</strong>, third-party vendors, including Google, use cookies to serve ads based on a user's prior visits to this website or other websites. Google's use of advertising cookies enables it and its partners to serve ads based on your visit to this site and/or other sites on the Internet.</p>
        <p>You may opt out of personalized advertising by visiting <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener">Google Ads Settings</a>, or opt out of third-party vendor cookies for personalized advertising at <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener">aboutads.info</a>.</p>

        <h2>3. External Links</h2>
        <p>Articles and project listings link to external platforms such as GitHub, documentation sites, and tools. We do not control the privacy practices of external websites.</p>

        <h2>4. Contact</h2>
        <p>If you have any questions about this Privacy Policy, email <a href="mailto:{esc(author['email'])}">{esc(author['email'])}</a>.</p>
      </div>
    </section>"""
    return render_shell(
        config,
        title=f"Privacy Policy — {site['name']}",
        description=f"Privacy Policy for {site['title']}.",
        active_key="",
        root_rel="../",
        canonical_path="/privacy-policy/",
        content_html=content,
    )


def build_disclaimer_page(config: dict[str, Any]) -> str:
    site = config["site"]
    author = config["author"]
    today = dt.date.today().strftime("%B %d, %Y")
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('doc')}
        <h1 class="page-title">Disclaimer</h1>
      </div>
      <p class="section-lead">Last updated: {today}</p>
      <div class="prose">
        <p>All articles, code snippets, AI prompt templates, and electronics tutorials published on <strong>{esc(site['title'])}</strong> are provided for educational and informational purposes only.</p>

        <h2>1. Software &amp; AI Workflows</h2>
        <p>AI models, APIs, and software libraries change frequently. Always review and test generated code, scripts, and automation prompts in a safe environment before running them in production.</p>

        <h2>2. Electronics &amp; IoT Hardware Safety</h2>
        <p>ESP32, ESP8266, and embedded hardware projects involve electrical wiring and power supplies. Double-check pinouts, voltage limits, and current protection before powering circuits. You assume full responsibility when replicating hardware builds.</p>

        <h2>3. Advertising &amp; Affiliate Disclosure</h2>
        <p>This site may display advertisements (such as Google AdSense) or link to developer tools and services. Any sponsored content or affiliate recommendation will be clearly disclosed and reflects genuine personal usage.</p>

        <h2>4. Questions</h2>
        <p>For corrections or takedown requests, contact <a href="mailto:{esc(author['email'])}">{esc(author['email'])}</a>.</p>
      </div>
    </section>"""
    return render_shell(
        config,
        title=f"Disclaimer — {site['name']}",
        description=f"Content, hardware safety, and advertising disclaimer for {site['title']}.",
        active_key="",
        root_rel="../",
        canonical_path="/disclaimer/",
        content_html=content,
    )


def build_404_page(config: dict[str, Any]) -> str:
    content = f"""
    <section class="section">
      <div class="section-head">
        {section_charm('telemetry')}
        <h1 class="page-title">404 — Page not found</h1>
      </div>
      <p class="section-lead">The page you requested does not exist or may have been disabled in site settings.</p>
      <div class="hero-actions">
        <a class="btn-primary" href="./">Return to home</a>
        <a class="btn-ghost" href="blog/">Browse articles</a>
      </div>
    </section>"""
    return render_shell(
        config,
        title=f"404 — {config['site']['name']}",
        description="Page not found.",
        active_key="",
        root_rel="",
        canonical_path="/404.html",
        content_html=content,
    )


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_feeds_and_seo(
    config: dict[str, Any],
    posts: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    projects_data: dict[str, Any],
) -> None:
    site = config["site"]
    site_url = site["url"].rstrip("/")
    today = dt.date.today().isoformat()

    # Sitemap URLs
    urls = [f"{site_url}/"]
    if page_enabled(config, "blog"):
        urls.append(f"{site_url}/blog/")
        for p in posts:
            urls.append(f"{site_url}{p['url']}")
    if page_enabled(config, "skills"):
        urls.append(f"{site_url}/skills/")
    if page_enabled(config, "projects"):
        urls.append(f"{site_url}/projects/")
    if page_enabled(config, "telemetry"):
        urls.append(f"{site_url}/telemetry/")
    if page_enabled(config, "about"):
        urls.append(f"{site_url}/about/")
    if page_enabled(config, "contact"):
        urls.append(f"{site_url}/contact/")
    urls.extend([f"{site_url}/privacy-policy/", f"{site_url}/disclaimer/"])

    sitemap_entries = "\n".join(
        f"  <url><loc>{esc(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls
    )
    write_text(
        DIST / "sitemap.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_entries}\n</urlset>\n',
    )

    # robots.txt
    write_text(
        DIST / "robots.txt",
        f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n",
    )

    # RSS 2.0 feed.xml
    rss_items = []
    for p in posts[:20]:
        try:
            pub_dt = dt.datetime.strptime(p["date"][:10], "%Y-%m-%d").strftime("%a, %d %b %Y 00:00:00 +0000")
        except ValueError:
            pub_dt = dt.datetime.utcnow().strftime("%a, %d %b %Y 00:00:00 +0000")
        link = f"{site_url}{p['url']}"
        rss_items.append(
            f"    <item>\n"
            f"      <title>{esc(p['title'])}</title>\n"
            f"      <link>{esc(link)}</link>\n"
            f"      <guid>{esc(link)}</guid>\n"
            f"      <pubDate>{pub_dt}</pubDate>\n"
            f"      <description>{esc(p['description'])}</description>\n"
            f"    </item>"
        )
    write_text(
        DIST / "feed.xml",
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<rss version="2.0">\n  <channel>\n'
        f'    <title>{esc(site["title"])}</title>\n'
        f'    <link>{esc(site_url)}/</link>\n'
        f'    <description>{esc(site["tagline"])}</description>\n'
        f'    <language>{esc(site.get("language", "en"))}</language>\n'
        + "\n".join(rss_items)
        + "\n  </channel>\n</rss>\n",
    )

    # llms.txt
    llms_lines = [
        f"# {site['title']}",
        "",
        f"> {site['tagline']}",
        "",
        "## Main Pages",
        f"- Home: {site_url}/",
    ]
    if page_enabled(config, "blog"):
        llms_lines.append(f"- Writing: {site_url}/blog/")
    if page_enabled(config, "skills"):
        llms_lines.append(f"- AI Skills: {site_url}/skills/")
    if page_enabled(config, "projects"):
        llms_lines.append(f"- Projects & Tools: {site_url}/projects/")
    if page_enabled(config, "telemetry"):
        llms_lines.append(f"- Telemetry: {site_url}/telemetry/")
    if page_enabled(config, "about"):
        llms_lines.append(f"- Profile: {site_url}/about/")

    llms_lines.append("")
    llms_lines.append("## Articles")
    for p in posts:
        llms_lines.append(f"- [{p['title']}]({site_url}{p['url']}): {p['description']}")

    llms_lines.append("")
    llms_lines.append("## AI Skills")
    for s in skills:
        llms_lines.append(f"- {s['name']} ({s.get('category', '')}): {s['summary']}")

    llms_lines.append("")
    llms_lines.append("## Open Source Projects")
    for pr in projects_data.get("openSource", []):
        llms_lines.append(f"- {pr['name']} ({pr.get('language', '')}): {pr['description']} — {pr.get('codeUrl', '')}")

    write_text(DIST / "llms.txt", "\n".join(llms_lines) + "\n")

    # Optional ads.txt (auto-generated when AdSense is configured)
    mon = config.get("monetization", {})
    ads_line = (mon.get("adsTxtLine") or "").strip()
    if not ads_line and mon.get("adsenseClientId"):
        pub = mon["adsenseClientId"].replace("ca-", "")
        ads_line = f"google.com, {pub}, DIRECT, f08c47fec0942fa0"
    if ads_line:
        write_text(DIST / "ads.txt", ads_line + "\n")

    # Optional custom domain CNAME for GitHub Pages
    custom_domain = (site.get("customDomain") or "").strip()
    if custom_domain:
        write_text(DIST / "CNAME", custom_domain + "\n")

    # Optional Google Search Console HTML verification file
    gsc_file = (site.get("googleVerificationFile") or "").strip()
    if gsc_file:
        write_text(DIST / gsc_file, f"google-site-verification: {gsc_file}\n")

    # Prevent GitHub Pages Jekyll processing
    write_text(DIST / ".nojekyll", "")


def build() -> None:
    config = load_json(CONFIG_PATH)
    skills = load_json(DATA_DIR / "skills.json").get("skills", [])
    projects_data = load_json(DATA_DIR / "projects.json")
    telemetry = load_json(DATA_DIR / "telemetry.json")
    posts = load_posts()

    if DIST.exists():
        shutil.rmtree(DIST, ignore_errors=True)
    DIST.mkdir(parents=True, exist_ok=True)

    # Copy static assets and JSON data snapshots
    shutil.copytree(ASSETS_DIR, DIST / "assets", dirs_exist_ok=True)
    shutil.copytree(DATA_DIR, DIST / "data", dirs_exist_ok=True)

    # Build homepage
    write_text(DIST / "index.html", build_home(config, posts, skills, projects_data, telemetry))

    # Build enabled pages
    if page_enabled(config, "blog"):
        write_text(DIST / "blog" / "index.html", build_blog_index(config, posts))
        for idx, post in enumerate(posts):
            write_text(DIST / "blog" / post["slug"] / "index.html", build_post_page(config, posts, idx))

    if page_enabled(config, "skills"):
        write_text(DIST / "skills" / "index.html", build_skills_page(config, skills))

    if page_enabled(config, "projects"):
        write_text(DIST / "projects" / "index.html", build_projects_page(config, projects_data))

    if page_enabled(config, "telemetry"):
        write_text(DIST / "telemetry" / "index.html", build_telemetry_page(config, telemetry))

    if page_enabled(config, "about"):
        write_text(DIST / "about" / "index.html", build_about_page(config))

    if page_enabled(config, "contact"):
        write_text(DIST / "contact" / "index.html", build_contact_page(config))

    # Always build legal/AdSense pages & 404
    write_text(DIST / "privacy-policy" / "index.html", build_privacy_page(config))
    write_text(DIST / "disclaimer" / "index.html", build_disclaimer_page(config))
    write_text(DIST / "404.html", build_404_page(config))

    # Build SEO & feed artifacts
    build_feeds_and_seo(config, posts, skills, projects_data)

    print(f"Built site into {DIST} ({len(posts)} posts, {len(skills)} skills).")


if __name__ == "__main__":
    build()
