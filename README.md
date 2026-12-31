# hemart-tn.github.io

Personal developer blog, AI skills library, project showcase, and live GitHub telemetry dashboard for **Hema Tata Nugraha (`@hemart-tn`)**.

Built with zero Node.js dependencies using a pure Python 3 static site generator (`build.py`) so every article outputs clean, fast, SEO- and AdSense-ready HTML.

---

## Quick Start (Local Preview)

Double-click **`preview.bat`**, or run in PowerShell:

```powershell
python scripts/sync_telemetry.py
python build.py
python -m http.server 8000 -d dist
```

Then open `http://localhost:8000`.

---

## Common Customizations

### 1. Toggle Which Pages Appear
Edit **`site.config.json`** under `"pages"`. Set `"enabled": true` or `false` for any page (`blog`, `skills`, `projects`, `tools`, `telemetry`, `about`, `contact`), or toggle `"showOnHome"` to control homepage sections.

### 2. Publish a New Blog Post
Create a new `.md` file inside **`posts/`**, for example `posts/2027-01-05-my-new-guide.md`:

```markdown
---
title: My Practical AI Workflow
slug: my-practical-ai-workflow
date: 2027-01-05
category: AI Workflows
tags: [AI Skills, Gemini, Automation]
description: Short SEO description under 155 characters.
featured: true
---

Write your article in Markdown here...
```

Push to GitHub (or edit directly in GitHub's web editor) and GitHub Actions automatically rebuilds and deploys the site!

### 3. Add or Edit Your AI Skills & Prompts
Edit **`data/skills.json`** to add your own AI workflows, tools, and copy-ready prompts.

### 4. Activate Google AdSense (When Approved)
In **`site.config.json`**, update `"monetization"`:

```json
"monetization": {
  "adsenseEnabled": true,
  "adsenseClientId": "ca-pub-XXXXXXXXXXXXXXXX",
  "adsTxtLine": "google.com, pub-XXXXXXXXXXXXXXXX, DIRECT, f08c47fec0942fa0",
  "slots": {
    "blogTop": "1234567890",
    "articleInline": "2345678901",
    "articleBottom": "3456789012"
  }
}
```

Re-run `python build.py` (or push to `main`). The build automatically adds the AdSense `<script>`, clean ad containers, and `/ads.txt`.

### 5. Swap Hero Background Artwork (Optional)
Drop an image or `.webm` loop into `assets/img/` and set `"heroBackgroundImage": "assets/img/hero.webp"` (or `"heroBackgroundVideo"`) inside `site.config.json`.
