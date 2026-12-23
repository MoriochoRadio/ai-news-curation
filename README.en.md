# The AI Brief

🇰🇷 [한국어](README.md) · 🇬🇧 English

> One issue a day: AI news you can read in Korean.

[🌐 Live site](https://MoriochoRadio.github.io/ai-news-curation/)

---

## One-Line Summary

From three free, keyless sources (HackerNews, ArXiv, GitHub), it automatically
collects the day's AI-related **trending stories / papers / open source** and
publishes them as a static newsletter. It runs free forever, with no API keys or credits.

## Key Features

- **Fully keyless**: no paid keys (Firecrawl, OpenAI, etc.) required at all.
- **3 sections**: Top stories (HackerNews) · Papers (arXiv) · Open Source (GitHub)
- **Korean first** (the site targets Korean readers): the one-line Korean summary is the headline and the original title sits under it. On days without summaries the original title is the headline.
- **What an issue contains**
  - **Top stories**: stories new that day, ordered by upvotes; stories carried over from earlier issues come after, separately
  - **Earlier coverage**: when a company such as OpenAI or Google appears, its earlier stories are linked with dates
  - **The week before**: five highly upvoted stories from the last 7 days, so a slow day still gives context
  - **Papers and open source**: title and topic only; the abstract opens on tap
- **Finding past issues**: a publishing calendar (shaded by how many new items ran that day), shortcuts by company and topic, and search across every past item ("구글" also finds "Google")
- **Also**: dark mode, Google Translate for the English parts only, `/` to search, an Atom feed (`assets/feed.xml`)
- **Static site**: HTML is complete at build time, so it reads fine with JavaScript off

## View on the Web

- Main: https://MoriochoRadio.github.io/ai-news-curation/
- Archive: https://MoriochoRadio.github.io/ai-news-curation/archive.html
- Sample individual issue: `issues/2026-07-08.html`

## Configuration / Keywords

| Item | Details |
|------|------|
| Topics collected | AI agents, LLM reasoning, multimodal, open-source AI, Rust in AI tooling, AI safety |
| Sources | HackerNews Algolia API · ArXiv API · GitHub Search API |
| Outputs | `data/YYYY-MM-DD.json` → `index.html` / `archive.html` / `issues/*.html` |
| Deployment | GitHub Pages (automatic) |
| Execution | GitHub Actions (scheduled daily at 07:23 KST — Korea Standard Time, allowing for schedule delays) |

## Automation

- GitHub Actions is scheduled daily at **07:23 KST** (22:23 UTC), off the top of the hour and early enough to absorb GitHub's typical multi-hour schedule delays.
- The entire pipeline — collect → build (static HTML) → commit & push → GitHub Pages deploy — is automatic.
- **It only fails when a human needs to act.** A final `health` job turns red (and GitHub emails the owner) only for a rejected key, several days in a row without summaries, a week of zero items from a source, or a failed push. Transient outages heal themselves on retry or the next day and are not reported.
- Manual runs are also possible via `workflow_dispatch` (Actions tab → Run workflow).

## Why It's Built This Way — Technical Choices Q&A

**Q. Why a static site?**
A. The content updates once a day, so there's no reason to render on every request. Completing the HTML at build time means deployment needs nothing but GitHub Pages — no server, no DB — and with no reliance on browser-side JavaScript parsing and rendering, it doesn't break in any environment.

**Q. Why these three sources — HackerNews, ArXiv, GitHub?**
A. All three are public APIs callable without API keys or credits, and they complement each other with distinct perspectives: trending (community reaction), papers (research), and open source (real implementations). Credit-based sources like Firecrawl, used early on, were removed because running out of credits means the service stops.

**Q. Why is the collection script built mostly on the standard library?**
A. The only external dependency is `pyyaml`, and HTTP calls are made directly with `urllib`. Fewer dependencies mean faster installs on the GitHub Actions runner that fires daily, and less that can break years from now. Even without `pyyaml`, it falls back to built-in default settings and keeps working.

**Q. Why are LLM Korean summaries designed as "optional"?**
A. If `OPENROUTER_API_KEY` is present, a one-line summary is added using a free model; if it's absent or the call fails, the issue is published with the original text as-is. This prevents an external paid service from becoming a single point of failure that breaks the "free forever, no downtime" principle. Free models come and go within months, so the model name is not hard-coded: each run picks a live free model from OpenRouter's public model list ; models that kept failing with 429/404 over the last few days are moved to the back, and the final attempts are always reserved for the free router `openrouter/free`.

**Q. Why collect on a GitHub Actions schedule?**
A. It runs on a daily cron with no separate server, and since results are committed to the repository, every issue's data history lives in git. If a collection run yields zero items, the run is deliberately failed, so a source outage surfaces via Actions notifications instead of passing silently.

**Q. Why save collection results as JSON first and build HTML separately?**
A. To separate collection (`curate.py`) from presentation (`build.py`). `data/*.json` serves as the archive of record, so even after a redesign, every past issue can be rebuilt with the new template.

## Running It Locally

```bash
# 1) Clone the repository
git clone https://github.com/MoriochoRadio/ai-news-curation.git
cd ai-news-curation

# 2) Collect (no key needed)
pip install pyyaml
python scripts/curate.py

# 3) Build the static site
python scripts/build.py

# 4) Check locally
python -m http.server 8000
# Open http://localhost:8000 in a browser
```

> 💡 If you set the `OPENROUTER_API_KEY` environment variable,
> a **one-line Korean summary** is automatically added to trending items (optional).
> The pipeline works fine without the key.

## Customizing the Configuration

You can change the collected topics and their Korean labels in `config.yaml`.

```yaml
topics:
  - "AI agents"
  - "LLM reasoning"
topic_labels:
  "AI agents": "AI 에이전트"
  "LLM reasoning": "LLM 추론"
```

## Contributing / Feedback

Suggestions for topics of interest, new keyless sources, and design/UX improvements
are welcome via issues or PRs.

---

*Automated collection · HackerNews · ArXiv · GitHub — published daily, no keys required*
