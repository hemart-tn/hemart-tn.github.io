/* ==========================================================================
   hemart.dev — Client-Side Interactivity & Live GitHub/Telemetry Hydration
   Zero external libraries. Progressive enhancement over static HTML.
   ========================================================================== */

(function () {
  "use strict";

  const SITE_ROOT = document.documentElement.dataset.root || "";
  const GH_USER = document.documentElement.dataset.githubUser || "hemart-tn";

  /* ------------------------------------------------------------------------
     1. Collapsible Left Sidebar & Mobile Drawer
     ------------------------------------------------------------------------ */
  const pullBtn = document.querySelector("[data-sidebar-toggle]");
  const mobileBtn = document.querySelector("[data-mobile-nav-toggle]");
  const SIDE_KEY = "hemart_sidebar_collapsed";

  if (localStorage.getItem(SIDE_KEY) === "1" && window.innerWidth > 860) {
    document.body.classList.add("sidebar-collapsed");
  }

  if (pullBtn) {
    pullBtn.addEventListener("click", () => {
      const collapsed = document.body.classList.toggle("sidebar-collapsed");
      localStorage.setItem(SIDE_KEY, collapsed ? "1" : "0");
      pullBtn.setAttribute("aria-expanded", String(!collapsed));
    });
  }

  if (mobileBtn) {
    mobileBtn.addEventListener("click", () => {
      const open = document.body.classList.toggle("mobile-nav-open");
      mobileBtn.setAttribute("aria-expanded", String(open));
      mobileBtn.textContent = open ? "Close" : "Menu";
    });
    document.addEventListener("click", (e) => {
      if (!document.body.classList.contains("mobile-nav-open")) return;
      const side = document.querySelector(".side");
      if (side && !side.contains(e.target) && !mobileBtn.contains(e.target)) {
        document.body.classList.remove("mobile-nav-open");
        mobileBtn.setAttribute("aria-expanded", "false");
        mobileBtn.textContent = "Menu";
      }
    });
  }

  /* ------------------------------------------------------------------------
     2. Subtle Hero Ember & Atmospheric Particle Canvas
     ------------------------------------------------------------------------ */
  const canvas = document.getElementById("hero-embers");
  if (canvas && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const ctx = canvas.getContext("2d");
    let w = 0;
    let h = 0;
    const particles = [];

    function resize() {
      const rect = canvas.parentElement.getBoundingClientRect();
      w = canvas.width = Math.max(300, Math.floor(rect.width));
      h = canvas.height = Math.max(300, Math.floor(rect.height));
    }

    function seedParticles() {
      particles.length = 0;
      const count = Math.min(46, Math.max(18, Math.floor(w / 32)));
      for (let i = 0; i < count; i++) {
        const isCrimson = Math.random() < 0.45;
        particles.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: 0.9 + Math.random() * 1.9,
          vx: (Math.random() - 0.5) * 0.25,
          vy: -(0.18 + Math.random() * 0.42),
          alpha: 0.18 + Math.random() * 0.52,
          color: isCrimson ? "229, 72, 77" : Math.random() < 0.55 ? "216, 176, 101" : "58, 166, 201",
        });
      }
    }

    resize();
    seedParticles();
    window.addEventListener("resize", () => {
      resize();
      seedParticles();
    });

    function tick() {
      ctx.clearRect(0, 0, w, h);
      for (const p of particles) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.y < -10) {
          p.y = h + 10;
          p.x = Math.random() * w;
        }
        if (p.x < -10) p.x = w + 10;
        if (p.x > w + 10) p.x = -10;

        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${p.color}, ${p.alpha})`;
        ctx.shadowBlur = 10;
        ctx.shadowColor = `rgba(${p.color}, 0.65)`;
        ctx.fill();
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  /* ------------------------------------------------------------------------
     3. Expandable AI Prompt Drawers & Copy-to-Clipboard Buttons
     ------------------------------------------------------------------------ */
  document.addEventListener("click", async (e) => {
    const toggle = e.target.closest("[data-prompt-toggle]");
    if (toggle) {
      const targetId = toggle.getAttribute("aria-controls");
      const drawer = targetId ? document.getElementById(targetId) : null;
      if (drawer) {
        const willOpen = drawer.hasAttribute("hidden");
        drawer.toggleAttribute("hidden", !willOpen);
        toggle.setAttribute("aria-expanded", String(willOpen));
        toggle.textContent = willOpen ? "Hide AI prompt" : "View AI prompt";
      }
      return;
    }

    const copyBtn = e.target.closest("[data-copy-target]");
    if (copyBtn) {
      const selector = copyBtn.getAttribute("data-copy-target");
      const source = selector ? document.querySelector(selector) : copyBtn.closest("pre")?.querySelector("code");
      if (!source) return;
      try {
        await navigator.clipboard.writeText(source.textContent || "");
        const prev = copyBtn.textContent;
        copyBtn.textContent = "Copied";
        copyBtn.classList.add("is-copied");
        setTimeout(() => {
          copyBtn.textContent = prev;
          copyBtn.classList.remove("is-copied");
        }, 1600);
      } catch {
        copyBtn.textContent = "Copy failed";
      }
    }
  });

  // Add copy buttons automatically to article <pre><code> blocks
  document.querySelectorAll(".prose pre").forEach((pre, idx) => {
    if (pre.querySelector(".code-header")) return;
    const code = pre.querySelector("code");
    if (!code) return;
    const langClass = Array.from(code.classList).find((c) => c.startsWith("language-"));
    const lang = langClass ? langClass.replace("language-", "") : "code";
    const id = `code-block-${idx}`;
    code.id = id;
    const header = document.createElement("div");
    header.className = "code-header";
    header.innerHTML = `<span>${escapeHtml(lang)}</span><button type="button" class="copy-btn" data-copy-target="#${id}">Copy</button>`;
    pre.insertBefore(header, code);
  });

  /* ------------------------------------------------------------------------
     4. Category & Live Search Filtering (Skills & Writing pages)
     ------------------------------------------------------------------------ */
  document.querySelectorAll("[data-filter-root]").forEach((root) => {
    const items = Array.from(root.querySelectorAll("[data-filter-item]"));
    const pills = Array.from(root.querySelectorAll("[data-filter-cat]"));
    const searchInput = root.querySelector("[data-filter-search]");
    const emptyNote = root.querySelector("[data-filter-empty]");
    let activeCat = "all";

    function applyFilter() {
      const q = (searchInput?.value || "").trim().toLowerCase();
      let visibleCount = 0;
      for (const el of items) {
        const cat = (el.dataset.category || "").toLowerCase();
        const hay = (el.dataset.search || el.textContent || "").toLowerCase();
        const catOk = activeCat === "all" || cat === activeCat;
        const textOk = !q || hay.includes(q);
        const show = catOk && textOk;
        el.hidden = !show;
        if (show) visibleCount++;
      }
      if (emptyNote) emptyNote.hidden = visibleCount > 0;
    }

    pills.forEach((btn) => {
      btn.addEventListener("click", () => {
        activeCat = (btn.dataset.filterCat || "all").toLowerCase();
        pills.forEach((p) => p.classList.toggle("is-active", p === btn));
        applyFilter();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilter);
    }
  });

  /* ------------------------------------------------------------------------
     5. Floating Tooltip Helper for Heatmap & Bar Charts
     ------------------------------------------------------------------------ */
  let tooltipEl = null;
  function ensureTooltip() {
    if (!tooltipEl) {
      tooltipEl = document.createElement("div");
      tooltipEl.className = "chart-tooltip";
      document.body.appendChild(tooltipEl);
    }
    return tooltipEl;
  }

  document.addEventListener("mouseover", (e) => {
    const target = e.target.closest("[data-tip]");
    if (!target) return;
    const tip = ensureTooltip();
    tip.textContent = target.getAttribute("data-tip") || "";
    tip.classList.add("is-visible");
  });

  document.addEventListener("mousemove", (e) => {
    if (!tooltipEl || !tooltipEl.classList.contains("is-visible")) return;
    const x = Math.min(window.innerWidth - 220, e.clientX + 14);
    const y = Math.max(12, e.clientY - 38);
    tooltipEl.style.left = `${x}px`;
    tooltipEl.style.top = `${y}px`;
  });

  document.addEventListener("mouseout", (e) => {
    if (e.target.closest("[data-tip]") && tooltipEl) {
      tooltipEl.classList.remove("is-visible");
    }
  });

  /* ------------------------------------------------------------------------
     6. Live GitHub & Telemetry Hydration (Real API Data + Cached Fallback)
     ------------------------------------------------------------------------ */
  const telemetryRoots = document.querySelectorAll("[data-telemetry-root]");
  const projectCards = document.querySelectorAll("[data-gh-repo]");

  if (telemetryRoots.length > 0 || projectCards.length > 0 || document.querySelector("[data-gh-metric]")) {
    hydrateLiveData();
  }

  async function hydrateLiveData() {
    const snapshot = await loadLocalTelemetry();
    if (snapshot) {
      renderTelemetry(snapshot, "snapshot");
    }

    if (document.documentElement.dataset.liveGithub !== "true") return;

    const live = await fetchGitHubCached(GH_USER);
    if (!live) return;

    const merged = mergeGitHubIntoSnapshot(snapshot, live);
    renderTelemetry(merged, "live");
    updateProjectCardStats(live.repos || []);
  }

  async function loadLocalTelemetry() {
    try {
      const res = await fetch(`${SITE_ROOT}data/telemetry.json`, { cache: "no-cache" });
      if (!res.ok) return null;
      return await res.json();
    } catch {
      return null;
    }
  }

  async function fetchGitHubCached(username) {
    const cacheKey = `hemart_gh_v1_${username}`;
    try {
      const raw = localStorage.getItem(cacheKey);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Date.now() - parsed.ts < 15 * 60 * 1000) {
          return parsed.data;
        }
      }
    } catch {
      /* ignore storage errors */
    }

    try {
      const [userRes, reposRes, eventsRes] = await Promise.all([
        fetch(`https://api.github.com/users/${encodeURIComponent(username)}`),
        fetch(`https://api.github.com/users/${encodeURIComponent(username)}/repos?per_page=100&sort=updated`),
        fetch(`https://api.github.com/users/${encodeURIComponent(username)}/events/public?per_page=100`),
      ]);
      if (!userRes.ok || !reposRes.ok) return null;
      const user = await userRes.json();
      const repos = await reposRes.json();
      const events = eventsRes.ok ? await eventsRes.json() : [];
      const data = { user, repos, events, fetchedAt: new Date().toISOString() };
      try {
        localStorage.setItem(cacheKey, JSON.stringify({ ts: Date.now(), data }));
      } catch {
        /* ignore quota errors */
      }
      return data;
    } catch {
      return null;
    }
  }

  function mergeGitHubIntoSnapshot(base, live) {
    const copy = base ? JSON.parse(JSON.stringify(base)) : { github: {}, agentTelemetry: { connected: false } };
    const repos = Array.isArray(live.repos) ? live.repos : [];
    const events = Array.isArray(live.events) ? live.events : [];

    const totalStars = repos.reduce((acc, r) => acc + (r.stargazers_count || 0), 0);
    const langCounts = {};
    for (const r of repos) {
      if (r.language) {
        langCounts[r.language] = (langCounts[r.language] || 0) + 1;
      }
    }
    const langTotal = Object.values(langCounts).reduce((a, b) => a + b, 0) || 1;
    const languages = Object.entries(langCounts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)
      .map(([name, count]) => ({ name, pct: Math.round((count / langTotal) * 100) }));

    // Count real commits, PRs, issues, daily counts from public events
    let recentCommits = 0;
    let prsEvents = 0;
    let issueEvents = 0;
    const dailyMap = {};

    for (const ev of events) {
      const day = (ev.created_at || "").slice(0, 10);
      let weight = 1;
      if (ev.type === "PushEvent") {
        const c = (ev.payload && Array.isArray(ev.payload.commits)) ? ev.payload.commits.length : 1;
        recentCommits += c;
        weight = c;
      } else if (ev.type === "PullRequestEvent") {
        prsEvents += 1;
      } else if (ev.type === "IssuesEvent") {
        issueEvents += 1;
      }
      if (day) dailyMap[day] = (dailyMap[day] || 0) + weight;
    }

    // Merge daily counts: keep build-time commit history snapshot and overlay any newer live public events
    const mergedDailyMap = {};
    for (const d of (copy.github?.dailyHeatmap || [])) {
      mergedDailyMap[d.date] = Math.max(mergedDailyMap[d.date] || 0, d.count || 0);
    }
    for (const [day, cnt] of Object.entries(dailyMap)) {
      mergedDailyMap[day] = Math.max(mergedDailyMap[day] || 0, cnt);
    }

    const dailyHeatmap = (copy.github?.dailyHeatmap && copy.github.dailyHeatmap.length)
      ? copy.github.dailyHeatmap.map((d) => ({ date: d.date, count: mergedDailyMap[d.date] || 0 }))
      : (() => {
          const arr = [];
          const today = new Date();
          for (let i = 167; i >= 0; i--) {
            const dt = new Date(today);
            dt.setDate(today.getDate() - i);
            const iso = dt.toISOString().slice(0, 10);
            arr.push({ date: iso, count: mergedDailyMap[iso] || 0 });
          }
          return arr;
        })();

    const weeklyActivity = [];
    const weeksCount = Math.floor(dailyHeatmap.length / 7);
    for (let w = 0; w < weeksCount; w++) {
      const slice = dailyHeatmap.slice(w * 7, w * 7 + 7);
      const sum = slice.reduce((a, x) => a + x.count, 0);
      weeklyActivity.push({
        label: slice[0]?.date.slice(0, 7) || "",
        date: slice[0]?.date || "",
        count: sum,
      });
    }

    const totalHeatmapCommits = dailyHeatmap.reduce((a, x) => a + x.count, 0);
    copy.generatedAt = live.fetchedAt;
    copy.github = {
      ...copy.github,
      username: live.user?.login || GH_USER,
      publicRepos: live.user?.public_repos ?? repos.length,
      followers: live.user?.followers ?? 0,
      stars: totalStars,
      recentCommits: Math.max(recentCommits, totalHeatmapCommits, copy.github?.recentCommits || 0),
      prsMerged: Math.max(prsEvents, copy.github?.prsMerged || 0),
      issuesClosed: Math.max(issueEvents, copy.github?.issuesClosed || 0),
      recentEvents: Math.max(events.length, copy.github?.recentEvents || 0),
      languages: languages.length ? languages : (copy.github?.languages || []),
      weeklyActivity,
      dailyHeatmap,
      recentRepos: repos.slice(0, 6).map((r) => ({
        name: r.name,
        url: r.html_url,
        language: r.language || "Mixed",
        updatedAt: (r.pushed_at || r.updated_at || "").slice(0, 10),
        stars: r.stargazers_count || 0,
        openIssues: r.open_issues_count || 0,
      })),
    };
    return copy;
  }

  function updateProjectCardStats(repos) {
    const byName = new Map(repos.map((r) => [r.name.toLowerCase(), r]));
    projectCards.forEach((card) => {
      const key = (card.dataset.ghRepo || "").toLowerCase();
      const repo = byName.get(key);
      if (!repo) return;
      const starsEl = card.querySelector("[data-repo-stars]");
      const issuesEl = card.querySelector("[data-repo-issues]");
      const updatedEl = card.querySelector("[data-repo-updated]");
      if (starsEl) starsEl.textContent = String(repo.stargazers_count || 0);
      if (issuesEl) issuesEl.textContent = `${repo.open_issues_count || 0} issues`;
      if (updatedEl && repo.pushed_at) updatedEl.textContent = `updated ${repo.pushed_at.slice(0, 10)}`;
    });
  }

  function renderTelemetry(data, mode) {
    const gh = data.github || {};
    const ag = data.agentTelemetry || {};

    // Update any hero/inline metric tags
    setMetric("publicRepos", gh.publicRepos);
    setMetric("stars", gh.stars);
    setMetric("followers", gh.followers);
    setMetric("recentCommits", gh.recentCommits);
    setMetric("recentEvents", gh.recentEvents ?? gh.recentCommits);
    setMetric("prsMerged", gh.prsMerged);
    setMetric("issuesClosed", gh.issuesClosed);

    const statusEl = document.querySelector("[data-telemetry-status]");
    if (statusEl) {
      const dot = statusEl.querySelector(".live-dot");
      const text = statusEl.querySelector("[data-status-text]");
      if (dot) dot.classList.toggle("is-active", mode === "live");
      if (text) {
        const ts = data.generatedAt ? data.generatedAt.slice(0, 16).replace("T", " ") + " UTC" : "local";
        text.textContent = mode === "live"
          ? `GitHub API live · synced ${ts}`
          : `GitHub snapshot · ${ts}`;
      }
    }

    // Render language bars
    document.querySelectorAll("[data-lang-bars]").forEach((box) => {
      const langs = gh.languages || [];
      if (!langs.length) return;
      box.innerHTML = langs.map((l) => `
        <div class="hbar-row">
          <span class="hbar-name">${escapeHtml(l.name)}</span>
          <div class="hbar-track"><div class="hbar-fill" style="width:${Math.max(4, Math.min(100, l.pct))}%"></div></div>
          <span class="hbar-val">${l.pct}%</span>
        </div>
      `).join("");
    });

    // Render weekly activity bar chart
    document.querySelectorAll("[data-weekly-chart]").forEach((chart) => {
      const weeks = gh.weeklyActivity || [];
      if (!weeks.length) return;
      const total = weeks.reduce((a, w) => a + (w.count || 0), 0);
      const maxVal = Math.max(1, ...weeks.map((w) => w.count));
      if (total === 0) {
        chart.style.height = "72px";
      } else {
        chart.style.height = "";
      }
      chart.innerHTML = weeks.map((w) => {
        const pct = w.count > 0 ? Math.max(10, Math.round((w.count / maxVal) * 100)) : 4;
        const lbl = w.date || w.label;
        const unit = w.count === 1 ? "commit" : "commits";
        return `<div class="bar-col" data-tip="Week of ${escapeHtml(lbl)}: ${w.count} ${unit}">
          <div class="bar-fill" style="height:${pct}%;opacity:${w.count > 0 ? 1 : 0.22}"></div>
        </div>`;
      }).join("");
      const axis = chart.nextElementSibling;
      if (axis && axis.classList.contains("bar-axis") && weeks.length >= 2) {
        axis.innerHTML = `<span>${escapeHtml(weeks[0].label)}</span><span>${escapeHtml(weeks[Math.floor(weeks.length / 2)].label)}</span><span>${escapeHtml(weeks[weeks.length - 1].label)}</span>`;
      }
    });

    // Render crimson heatmap
    document.querySelectorAll("[data-activity-heatmap]").forEach((grid) => {
      const days = gh.dailyHeatmap || [];
      if (!days.length) return;
      const maxDay = Math.max(1, ...days.map((d) => d.count));
      grid.innerHTML = days.map((d) => {
        let lvl = 0;
        if (d.count > 0) {
          const ratio = d.count / maxDay;
          lvl = ratio > 0.75 ? 4 : ratio > 0.5 ? 3 : ratio > 0.25 ? 2 : 1;
        }
        const unit = d.count === 1 ? "commit" : "commits";
        return `<div class="hm-cell" data-level="${lvl}" data-tip="${escapeHtml(d.date)}: ${d.count} ${unit}"></div>`;
      }).join("");
    });

    // Render recent repo work board (always real GitHub repos!)
    document.querySelectorAll("[data-recent-repos-board]").forEach((board) => {
      const recent = gh.recentRepos || [];
      if (!recent.length) return;
      board.innerHTML = recent.map((r) => {
        const starWord = r.stars === 1 ? "star" : "stars";
        const issueWord = r.openIssues === 1 ? "open issue" : "open issues";
        return `
        <div class="board-row">
          <div class="board-name">
            <a href="${escapeHtml(r.url)}" target="_blank" rel="noopener" style="color:var(--white);text-decoration:none">${escapeHtml(r.name)}</a>
          </div>
          <div class="board-task">
            <span class="badge badge-mist">${escapeHtml(r.language)}</span>
            <span>${r.stars} ${starWord} · ${r.openIssues} ${issueWord}</span>
          </div>
          <div class="board-time">pushed ${escapeHtml(r.updatedAt)}</div>
        </div>`;
      }).join("");
    });

    // Render optional real AI agent telemetry if synced via sync_telemetry.py
    document.querySelectorAll("[data-agent-telemetry]").forEach((panel) => {
      if (!ag.connected) return;
      const running = ag.running || {};
      const usage = ag.usage || {};
      const providers = usage.providers || [];
      const maxCost = Math.max(1, ...providers.map((p) => p.cost || 0));

      panel.innerHTML = `
        <div class="kpi-strip">
          <div class="kpi-item"><span class="kpi-num">${running.agents || 0}</span><span class="kpi-label">Active agents</span></div>
          <div class="kpi-item"><span class="kpi-num">${running.sessions || 0}</span><span class="kpi-label">Sessions</span></div>
          <div class="kpi-item"><span class="kpi-num">${running.subagents || 0}</span><span class="kpi-label">Subagents</span></div>
          <div class="kpi-item"><span class="kpi-num is-red">$${Number(usage.totalCost || 0).toFixed(2)}</span><span class="kpi-label">Tracked spend</span></div>
          <div class="kpi-item"><span class="kpi-num is-mist">${formatCompact(usage.totalTokens || 0)}</span><span class="kpi-label">Tokens</span></div>
          <div class="kpi-item"><span class="kpi-num is-gold">${formatCompact(usage.mcpCalls || 0)}</span><span class="kpi-label">MCP calls</span></div>
        </div>
        ${providers.length ? `
          <div class="chart-panel">
            <h3 class="chart-title">Model provider breakdown</h3>
            <div class="hbars">
              ${providers.map((p) => `
                <div class="hbar-row">
                  <span class="hbar-name">${escapeHtml(p.name)}</span>
                  <div class="hbar-track"><div class="hbar-fill is-red" style="width:${Math.max(4, Math.round(((p.cost || 0) / maxCost) * 100))}%"></div></div>
                  <span class="hbar-val">$${Number(p.cost || 0).toFixed(2)}</span>
                </div>
              `).join("")}
            </div>
          </div>
        ` : ""}
      `;
    });
  }

  function setMetric(name, value) {
    if (value === undefined || value === null) return;
    document.querySelectorAll(`[data-gh-metric="${name}"]`).forEach((el) => {
      el.textContent = formatCompact(value);
    });
  }

  function formatCompact(n) {
    const num = Number(n);
    if (!Number.isFinite(num)) return String(n);
    if (num >= 1e9) return (num / 1e9).toFixed(1) + "B";
    if (num >= 1e6) return (num / 1e6).toFixed(1) + "M";
    if (num >= 1e3) return (num / 1e3).toFixed(1) + "K";
    return String(num);
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
})();
