<img src="docs/readme/banner_en.png" width="100%" alt="The AI Brief — one issue a day, AI news in Korean. Solo personal project, an auto-published site built with AI coding tools, Jun – Dec 2026. 85 issues (83 of them since 09-30), 83 of the 85 days from 09-30 to 12-23 published, 867 past items searchable by company, topic and word. On the right, the December 22 issue page">

<div align="center">

[![Daily AI Curation](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml) ![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-daily_schedule-2088FF?logo=githubactions&logoColor=white) ![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-static_site-222222?logo=githubpages&logoColor=white) ![OpenRouter](https://img.shields.io/badge/OpenRouter-free_model_summaries-6467F2)

**Live site → [moriochoradio.github.io/ai-news-curation](https://moriochoradio.github.io/ai-news-curation/)**

[한국어](README.md) | **English**

</div>

> [!IMPORTANT]
> A personal automation project built with an AI coding tool (Claude). The items are collected automatically from HackerNews · arXiv · GitHub, and the Korean sentences are summaries written by an AI model, so they can differ from the source. What I did and what AI did are listed [below](#work-split-with-ai).

## At a glance

<table>
<tr><th width="130" align="left">Intent</th><td>Gather the AI news scattered across HackerNews · arXiv · GitHub once a day, and make it readable as one Korean line each, with no server and no paid key</td></tr>
<tr><th align="left">Period · Team</th><td>Jun – Dec 2026 · solo · personal project (published daily by a scheduled run; checked up to the 2026-12-23 issue)</td></tr>
<tr><th align="left">Stack</th><td>Python 3.11 (standard library + PyYAML) · GitHub Actions · GitHub Pages · OpenRouter free models · HTML · CSS · JavaScript (no framework)</td></tr>
<tr><th align="left">My role</th><td><b>Set the topics and requirements, ran and checked the code made by the AI coding tool (Claude) before merging it · registered the API key and set up GitHub Pages deployment</b></td></tr>
<tr><th align="left">Key results</th><td><b>85 issues</b> published (counted from the current-format per-date files, 2026-06-13 – 12-23; 83 of them since 09-30, when the cause of the publishing gap was fixed)<br>Published on <b>83</b> of the 85 days from 09-30 to 12-23<br><b>867 past items</b> searchable by company · topic · word; 38 automated tests pass</td></tr>
</table>

<p align="center">
<a href="#1-why-i-built-it">Why I built it</a> ·
<a href="#2-what-it-does">What it does</a> ·
<a href="#3-how-i-built-it">How I built it</a> ·
<a href="#4-results-and-limits">Results and limits</a> ·
<a href="#5-review">Review</a> ·
<a href="#code-and-running-it">Code and running it</a>
</p>

## 1. Why I built it

AI news appears separately in a community (HackerNews), in papers (arXiv) and in open source (GitHub), and most of it is in English. At first the project collected it through a credit-based search service, and on days when the credits ran out an empty issue went out (16 of the 23 old-format issues).

| Problem | Today | This project |
|---|---|---|
| **Scattered&nbsp;sources** | News · papers · open source are looked up in three separate places | Gathers the three once a day into one issue, and shows items already carried in earlier issues apart from new ones |
| **English&nbsp;titles** | A title alone often does not tell what happened | Puts a one-line Korean summary in the headline slot for up to 5 top-voted stories, with the original title below it |
| **Automation&nbsp;that&nbsp;stops** | When a credit-based service stops, an empty issue goes out; when one pinned model disappears, summaries stop | Collects from three public APIs that work without a key, and publishes with the original titles even when summarizing fails |

## 2. What it does

Once a day it collects AI-related items from the three sources and saves them as one day's JSON, then builds that day's issue · the past-issues list · the search index · the feed from those files and puts them on GitHub Pages.

<img src="docs/readme/screens_en.png" width="100%" alt="Three phone screens of the deployed site (captured 2026-12-24). 1 A day's issue: Tuesday, December 22, issue no. 84. The headline slot of the top story holds a one-line Korean summary, with the original English title and 190 points · 135 comments below it, followed by earlier OpenAI stories from past issues with their dates. 2 Past issues: 85 issues since June 13, 2026, company and topic shortcuts (Anthropic 45, Google 23, OpenAI 15, evaluation 95, multimodal 93 and more), and the December publishing calendar shaded by the number of new items that day. 3 Search past items: searching the Korean word for Google returns 23 items, and both the Korean word in the summary and Google in the original title are highlighted">

| User | What they can do |
|---|---|
| **Someone skimming the day's news** | Read the top stories as one Korean line each, and follow earlier stories on the same company and the 5 most-voted stories of the previous week. Papers show the title and topic first; the abstract opens on click |
| **Someone looking for a past item** | Find it through the publishing calendar, shortcuts for 8 companies · 10 topics, or full search (searching "구글" also finds Google stories) |
| **A subscriber** | Get the latest 20 issues in an RSS reader through the feed (`assets/feed.xml`, Atom format) |

## 3. How I built it

Collecting (`curate.py`) and page building (`build.py`) are separate. Each day's JSON stays as the source, so when the page template changes, the next build remakes every past issue with it (the screens were redesigned three times in December).

```mermaid
flowchart LR
    S[Topics · key · deploy setup<br/>config.yaml · Secrets · Pages] --> A[Scheduled run<br/>GitHub Actions daily]
    A --> B[Collect<br/>HackerNews · arXiv · GitHub]
    B --> C[One-line Korean summary<br/>OpenRouter free model]
    C --> D[Daily source file<br/>JSON per date]
    D --> E[Static build<br/>issue · past issues · search index · feed]
    E --> F[Commit · push<br/>GitHub Pages deploy]
    F --> H[Health check<br/>fails only when a person must act]
    H -.-> R[Check the result<br/>merge the fixed code]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class S,R mine
    class A,B,C,D,E,F,H plain
```

<p align="center"><sub>Thick red border = parts I decide and check · gray = automated steps built with AI coding tools</sub></p>

### Work split with AI

| | Work |
|---|---|
| **AI&nbsp;coding&nbsp;tools** | Wrote the collector · build script · screens (CSS · JavaScript) · workflow · 38 tests, and worked out and fixed the causes of failures. Of the 3,551 lines of current code (scripts · tests · screens · workflow · config), 3,086 (87%) were last changed in a commit carrying `Co-Authored-By: Claude`; the other 465 come from the 2026-06 – 07 commits that carry no tool marker (git blame, 2026-12-24) |
| **Me** | Set the topics and requirements, ran and checked the AI-made code before merging it under my account, registered the OpenRouter key and set up GitHub Pages deployment |

<img src="docs/readme/recovery_en.png" width="100%" alt="Before the fix (2026-07-09 to 09-29): all 83 scheduled runs ended as success, but the workflow committed without pushing, so 0 issues stayed in the repository. After the fix (2026-09-30 to 12-23), what the workflow does every day: collect · build (fails on the spot if nothing was collected), commit · push (retries up to 3 times on failure), Pages deploy (puts the day's issue on the site), health check (fails only when a person must act). Result: an issue was published on 83 of 85 days, and 82 of the 84 scheduled runs since 10-01 succeeded">

<p align="center"><sub>Run counts come from the GitHub Actions records, and published days from the per-date files in <code>data/</code> (2026-12-24).</sub></p>

<table>
<tr><th width="90" align="left">Situation</th><td>All 83 scheduled runs from 2026-07-09 to 09-29 ended as success, yet not one issue stayed in the repository. The workflow committed without pushing, so the previous day's issue link did not open, and the pinned free summary model had also been removed, so there were 0 summaries.</td></tr>
<tr><th align="left">Action</th><td>A fix made together with Claude (commit <code>012463f</code>) added a push step that retries, and made the summary model get picked from the public list at every run. A <code>health</code> job was added at the end that fails only on a rejected key · 3 runs in a row with 0 summaries · 7 runs in a row with 0 items from a source · a failed push.</td></tr>
<tr><th align="left">Result</th><td>From 09-30 to 12-23, an issue stayed in the repository on <b>83 of 85 days</b>. On 11-16 a push failed because two runs overlapped, <code>health</code> reported it as a failure, and it was fixed the same day.</td></tr>
</table>

## 4. Results and limits

| Item | Result |
|---|---|
| Publishing | **85 issues** (2026-06-13 – 12-23, counted from the current-format per-date files in `data/`), 83 of them since 09-30. Of the 23 old-format markdown issues only 06-13 was migrated to the current format and is included; the other 22 are not counted. Published on **83** of the 85 days from 09-30 to 12-23; the two missing days are days when the scheduled run started after midnight |
| Scheduled&nbsp;runs | 10-01 – 12-23: **82 of 84 succeeded** (GitHub Actions records; the 09-30 morning run is left out because it ran on the code from before the fix). The failures were 1 at the Pages deploy step and 1 push conflict between overlapping runs |
| Korean&nbsp;summaries | Since 09-30, **71** of 83 issues carry at least one. All 26 issues from 11-26 on carry them |
| Past&nbsp;items | **867** in the search index (news 210 · papers 450 · open source 207), each item counted once |
| Tests | **38** collector · build rule tests **pass** (run without network) |

The numbers were recounted on 2026-12-24 from the repository files and run records; the issue count and the index grow every day.

> [!WARNING]
> **Limits** — Korean summaries go only on the top 5 HackerNews stories, and the free model's sentences are published without human review, so they can differ from the source. The issues of 2026-07-09 – 09-29 were never saved and do not exist. The schedule is 07:23 (KST), but the actual start was 3.9 hours late at the median (the 84 runs of 10-01 – 12-23), and only the first 3 of the 6 configured topics are used in the search. The number of readers was not measured.

## 5. Review

In six months the automated publishing broke quietly in three ways — credits ran out and empty issues went out (June – July), the push was missing and no issue stayed (July – September), and summaries stopped twice (when the pinned free model was removed, and in October – November when a cap on attempts kept the last free model from being called). In all three **the run was marked as success while the expected output (content · the saved issue · summaries) was missing**, and each time a check that counts the result itself was added (fail on 0 items · alert on 0 in a row · alert on a failed push).

**If I did it again**, I would make "did that day's issue file appear in the repository", not "did the run succeed", the success condition from the start.

## Code and running it

| Location | Contents |
|---|---|
| [`scripts/curate.py`](scripts/curate.py) | Collecting (HackerNews · arXiv · GitHub), Korean summaries, saving one day's JSON, deciding what to alert on |
| [`scripts/build.py`](scripts/build.py) | All daily JSON files → latest issue · past issues · per-issue pages · search index · feed |
| [`assets/`](assets/) | Styles (`style.css`), search · dark mode · translation (`site.js`), the generated search index and feed |
| [`tests/`](tests/) | 38 tests of the collector · build rules |
| [`.github/workflows/daily.yml`](.github/workflows/daily.yml) | Schedule · collect · build · push · Pages deploy · health check |
| [`data/`](data/) · [`issues/`](issues/) | Source JSON per date · permanent page per issue |

```bash
pip install pyyaml
python -m unittest discover -s tests   # 38 tests (no network)
python scripts/build.py                # rebuilds the whole site from data/*.json
python -m http.server 8000             # open http://localhost:8000
```

It needs Python 3.11 (the workflow's version; the commands above were checked on 3.12) and PyYAML; if Windows raises an output encoding error, set `PYTHONUTF8=1`. Collecting (`scripts/curate.py`) runs in GitHub Actions, and Korean summaries need `OPENROUTER_API_KEY`.

## More

| Document | Contents |
|---|---|
| [Full&nbsp;project&nbsp;notes](docs/프로젝트_기록.md) | The entire previous README (features · automation notes · technical choices Q&A · changing the settings, in Korean) |
| [Technical&nbsp;choices&nbsp;Q&A](docs/프로젝트_기록.md#왜-이렇게-만들었나--기술-선택-qa) | Why a static site · three sources · the standard library · summaries as an option (in Korean) |
| [Workflow](.github/workflows/daily.yml) · [Run&nbsp;records](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml) | The daily steps and each day's run result |
| [Latest&nbsp;issue](https://moriochoradio.github.io/ai-news-curation/) · [Past&nbsp;issues](https://moriochoradio.github.io/ai-news-curation/archive.html) · [Feed](https://moriochoradio.github.io/ai-news-curation/assets/feed.xml) | The deployed site |
| [Old-format&nbsp;issues](daily/) | 23 markdown issues from 2026-06-13 – 07-05 (when a credit-based search service did the collecting) |
| [ai-daily-trends](https://github.com/MoriochoRadio/ai-daily-trends) | Another collecting site started on the same day (GitHub Trending · Hacker News · Reddit and more) |

<sub>Sources: HackerNews (Algolia search API) · arXiv API · GitHub Search API · Summaries: OpenRouter free models · Font: Pretendard · code under the [MIT License](LICENSE) · [third-party terms](THIRD_PARTY_NOTICES.md)<br>The Korean sentences are summaries written by an AI model and can differ from the source; point and comment counts are as of collection time.</sub>
