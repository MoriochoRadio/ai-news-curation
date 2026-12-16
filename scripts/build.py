#!/usr/bin/env python3
"""
AI News Curation — static site builder

data/YYYY-MM-DD.json 파일들을 읽어 정적 HTML을 생성한다.
  - index.html             : 최신 호 전체 + 최근 호 목록
  - archive.html           : 전체 호 목록(월별)
  - issues/YYYY-MM-DD.html : 각 호 개별 페이지(고정 주소)

디자인은 '매일 나오는 작은 잡지의 차례 면'. 노란 표지 띠(날짜·호수·표지 기사)
아래로 섹션별 차례가 이어지고, 점선 리더가 각 출처의 숫자(점수·스타·제출일)로 이어진다.
본문은 빌드 시점에 완성되고, 자바스크립트는 검색·다크모드·번역 위젯에만 쓴다.
스타일은 assets/style.css, 동작은 assets/site.js.
"""
import os
import json
import html
import datetime
import glob
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
ISSUES_DIR = os.path.join(ROOT, "issues")
SITE_TITLE = "The AI Brief"
SITE_TAGLINE = "매일 아침, AI 업계의 흐름을 한눈에"
REPO_URL = "https://github.com/MoriochoRadio/ai-news-curation"
ASSET_VERSION = "2"  # style.css / site.js 를 바꾸면 올린다(브라우저 캐시 무효화)

WEEKDAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]

# 섹션: (제목, 출처, 설명, 비었을 때 문장)
SECTIONS = {
    "trending": ("트렌딩", "HackerNews", "지금 주목받는 AI 이야기",
                 "이날은 기준을 넘은 HackerNews 글이 없었습니다."),
    "papers": ("논문", "arXiv", "새로 나온 연구",
               "이날은 arXiv에서 새로 모인 논문이 없었습니다."),
    "tools": ("오픈소스", "GitHub", "움직이는 프로젝트",
              "이날은 GitHub에서 새로 모인 프로젝트가 없었습니다."),
}
SECTION_ORDER = ["trending", "papers", "tools"]


def load_config():
    """config.yaml 의 topic_labels 를 읽는다."""
    try:
        import yaml
        with open(os.path.join(ROOT, "config.yaml"), "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


CONFIG = load_config()
TOPIC_LABELS = CONFIG.get("topic_labels", {}) or {}


def ko_topic(t, d=None):
    labels = dict(TOPIC_LABELS)
    if d and isinstance(d.get("topic_labels"), dict):
        labels.update(d["topic_labels"])
    return labels.get(t, t)


def load_all_data():
    files = sorted(glob.glob(os.path.join(DATA_DIR, "*.json")), reverse=True)
    issues = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8") as f:
                d = json.load(f)
            if d.get("date"):
                datetime.date.fromisoformat(d["date"])
            issues.append(d)
        except Exception as e:
            print(f"[build] skip {fp}: {e}")
    return [d for d in issues if d.get("date")]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def fmt_num(n):
    try:
        n = int(n or 0)
    except (TypeError, ValueError):
        return ""
    if n >= 1000:
        return f"{n/1000:.1f}k".replace(".0k", "k")
    return str(n)


def date_of(d):
    return datetime.date.fromisoformat(d["date"])


def ko_date(dt, year=True):
    s = f"{dt.month}월 {dt.day}일"
    return f"{dt.year}년 {s}" if year else s


def short_md(s):
    """'2026-12-14' → '12.14' (형식이 다르면 그대로)."""
    try:
        dt = datetime.date.fromisoformat(str(s)[:10])
        return f"{dt.month}.{dt.day:02d}"
    except Exception:
        return str(s or "")


def domain_of(url):
    try:
        host = urlparse(url or "").netloc.lower()
    except Exception:
        return ""
    return host[4:] if host.startswith("www.") else host


def tidy_excerpt(text, limit=260):
    """수집기가 글자 수로 자른 초록을 단어 경계에서 끝내고 말줄임표를 붙인다."""
    t = " ".join(str(text or "").split())
    if not t:
        return ""
    if len(t) > limit:
        t = t[:limit]
    elif len(t) < 240 or t[-1] in ".!?。)\"'":
        return t
    cut = t.rsplit(" ", 1)[0] if " " in t[-40:] else t
    return cut.rstrip(",;:—–- ") + "…"


def counts_of(d):
    c = d.get("counts") or {}
    return {k: int(c.get(k, len(d.get(k, []) or [])) or 0) for k in SECTION_ORDER}


# --------------------------------------------------------------------------
# 차례 항목
# --------------------------------------------------------------------------
def entry(anchor, title_html, href, num, unit, unit_label, body="", meta=""):
    num_html = ""
    if num:
        num_html = (f'<span class="e-num" aria-label="{esc(unit_label)} {esc(num)}">'
                    f'{esc(num)}<small aria-hidden="true">{esc(unit)}</small></span>')
    return f'''
      <li class="entry" id="{esc(anchor)}" data-search-item>
        <div class="e-head"><a class="e-title" href="{esc(href)}" target="_blank" rel="noopener">{title_html}</a><span class="leader" aria-hidden="true"></span>{num_html}</div>
        {body}
        {meta}
      </li>'''


def meta_line(parts):
    parts = [p for p in parts if p]
    if not parts:
        return ""
    return '<p class="e-meta">' + '<span class="sep" aria-hidden="true"> · </span>'.join(parts) + "</p>"


def trending_entry(it, i):
    ko = it.get("summary_ko") or ""
    desc = it.get("desc") or ""
    body = ""
    if ko:
        body = f'<p class="e-sum" lang="ko">{esc(ko)}</p>'
    elif desc:
        body = f'<p class="e-sum">{esc(desc)}</p>'
    dom = domain_of(it.get("url"))
    comments = it.get("comments")
    meta = meta_line([
        f'<span class="dom">{esc(dom)}</span>' if dom else "",
        f"댓글 {esc(fmt_num(comments))}" if comments else "",
        f"{esc(short_md(it.get('date')))} 게시" if it.get("date") else "",
    ])
    pts = fmt_num(it.get("points")) if it.get("points") else ""
    return entry(f"trending-{i}", esc(it.get("title")), it.get("url"),
                 pts, "점", "HackerNews 점수", body, meta)


def paper_entry(it, i):
    desc = tidy_excerpt(it.get("desc"))
    body = f'<p class="e-abs" lang="en">{esc(desc)}</p>' if desc else ""
    meta = meta_line([f'<span class="authors">{esc(it.get("authors"))}</span>' if it.get("authors") else ""])
    num = short_md(it.get("date")) if it.get("date") else ""
    return entry(f"papers-{i}", esc(it.get("title")), it.get("url"),
                 num, "", "arXiv 제출일", body, meta)


def tool_entry(it, i):
    title = str(it.get("title") or "")
    if "/" in title:
        owner, name = title.split("/", 1)
        title_html = f'<span class="owner">{esc(owner)}/</span>{esc(name)}'
    else:
        title_html = esc(title)
    desc = tidy_excerpt(it.get("desc"), 300)
    body = f'<p class="e-sum">{esc(desc)}</p>' if desc else ""
    meta = meta_line([esc(it.get("language")) if it.get("language") else ""])
    stars = fmt_num(it.get("stars")) if it.get("stars") else ""
    return entry(f"tools-{i}", title_html, it.get("url"),
                 stars, "스타", "GitHub 스타", body, meta)


ENTRY_FN = {"trending": trending_entry, "papers": paper_entry, "tools": tool_entry}


def summary_note(d):
    """트렌딩 한국어 요약 상태를 한 줄로 — 요약 0건인 날도 의도된 지면으로 보이게."""
    items = d.get("trending") or []
    if not items:
        return ""
    n = sum(1 for it in items if it.get("summary_ko"))
    if n == 0:
        return '<p class="sec-note">이 호는 한국어 요약 없이 원문 제목 그대로 실었습니다.</p>'
    if n < len(items):
        return f'<p class="sec-note">앞의 {n}건에 한국어 한 줄 요약을 붙였습니다.</p>'
    return '<p class="sec-note">모든 글에 한국어 한 줄 요약을 붙였습니다.</p>'


def render_section(d, key):
    title, source, sub, empty = SECTIONS[key]
    items = d.get(key) or []
    n = len(items)
    rows = "".join(ENTRY_FN[key](it, i + 1) for i, it in enumerate(items))
    note = summary_note(d) if key == "trending" else ""
    body = f'<ol class="entries">{rows}\n    </ol>' if rows else f'<p class="sec-empty">{esc(empty)}</p>'
    return f'''
  <section class="sec" id="{key}" aria-labelledby="{key}-h" data-search-group>
    <header class="sec-head">
      <h2 id="{key}-h">{esc(title)}</h2>
      <p class="sec-count"><span class="tnum">{n}</span>건</p>
      <p class="sec-sub">출처 {esc(source)} · {esc(sub)}</p>
      {note}
    </header>
    {body}
  </section>'''


# --------------------------------------------------------------------------
# 공통 틀
# --------------------------------------------------------------------------
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect width='32' height='32' fill='%23f2c12e'/%3E%3Cpath d='M7 25h18v2H7z' fill='%2317150f'/%3E"
           "%3Ctext x='16' y='21' text-anchor='middle' font-family='Arial,sans-serif' font-weight='700' "
           "font-size='15' fill='%2317150f'%3EAI%3C/text%3E%3C/svg%3E")

THEME_BOOT = """<script>(function(){try{var t=localStorage.getItem('aibrief-theme');if(t!=='dark'&&t!=='light'){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}document.documentElement.setAttribute('data-theme',t);}catch(e){}})();</script>"""

ICON_MOON = '<svg class="ico i-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
ICON_SUN = ('<svg class="ico i-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/>'
            '<path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>')
ICON_SEARCH = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/>'
               '<path d="M15.5 15.5 21 21"/></svg>')


def head(title, root, description):
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}" />
<meta name="theme-color" content="#f2c12e" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(description)}" />
<link rel="icon" href="{FAVICON}" />
{THEME_BOOT}
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&display=swap" />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<link rel="stylesheet" href="{root}assets/style.css?v={ASSET_VERSION}" />
<script src="{root}assets/site.js?v={ASSET_VERSION}" defer></script>
</head>'''


def topbar(root, current):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{root}{href}"{cur}>{label}</a>'
    return f'''
  <div class="cover-top">
    <a class="wordmark" href="{root}index.html">{esc(SITE_TITLE)}</a>
    <nav class="topnav" aria-label="사이트">
      {nav("index.html", "최신 호", "latest")}
      {nav("archive.html", "지난 호", "archive")}
    </nav>
  </div>'''


def tools(placeholder):
    return f'''
    <div class="tools" role="search">
      <label class="search">
        {ICON_SEARCH}
        <span class="sr-only">검색</span>
        <input id="siteSearch" type="search" placeholder="{esc(placeholder)}" autocomplete="off" enterkeyhint="search" />
      </label>
      <button class="tool-btn" id="darkToggle" type="button" aria-pressed="false">{ICON_MOON}{ICON_SUN}<span class="tb-label">어둡게</span></button>
      <div id="gt-mount" class="gt"></div>
    </div>
    <p class="search-status" id="searchStatus" role="status" aria-live="polite"></p>'''


def footer(root, extra=""):
    return f'''
<footer class="colophon">
  <div class="colophon-in">
    <p class="wordmark-sm">{esc(SITE_TITLE)}</p>
    <p>HackerNews · arXiv · GitHub 공개 API에서 키 없이 모아 매일 아침(KST 07시대) 자동 발행합니다. 한국어 한 줄 요약은 무료 모델이 응답한 날에만 붙습니다.</p>
    {extra}
    <p class="colophon-links"><a href="{root}archive.html">지난 호 전체</a><a href="{REPO_URL}" target="_blank" rel="noopener">소스 코드</a></p>
  </div>
</footer>'''


def issue_numbers(issues):
    """발행 순서대로 호수(제N호)를 매긴다. issues 는 최신순."""
    asc = sorted((d["date"] for d in issues))
    return {date: i + 1 for i, date in enumerate(asc)}


def cover_lines(d):
    picks = []
    for key in SECTION_ORDER:
        items = d.get(key) or []
        if items:
            picks.append((key, SECTIONS[key][0], items[0].get("title", "")))
    if not picks:
        return ""
    lis = "".join(
        f'<li><span class="cl-sec">{esc(label)}</span><a href="#{key}-1">{esc(t)}</a></li>'
        for key, label, t in picks
    )
    return f'<ol class="cover-lines" aria-label="표지 기사">{lis}</ol>'


def section_jumps(d):
    c = counts_of(d)
    zero = ' class="is-zero"'
    links = "".join(
        f'<li><a href="#{k}"{"" if c[k] else zero}><span>{esc(SECTIONS[k][0])}</span><b class="tnum">{c[k]}</b></a></li>'
        for k in SECTION_ORDER
    )
    return f'<ul class="jumps" aria-label="섹션 바로가기">{links}</ul>'


def issue_pager(d, issues, root, nums):
    idx = next((i for i, x in enumerate(issues) if x["date"] == d["date"]), None)
    if idx is None:
        return ""
    older = issues[idx + 1] if idx + 1 < len(issues) else None
    newer = issues[idx - 1] if idx > 0 else None
    parts = []
    if older:
        parts.append(f'<a class="pg pg-prev" rel="prev" href="{root}issues/{esc(older["date"])}.html">'
                     f'<span class="pg-k">이전 호</span><span class="pg-d">{esc(ko_date(date_of(older)))} · 제{nums[older["date"]]}호</span></a>')
    else:
        parts.append('<span class="pg pg-none">첫 호입니다</span>')
    if newer:
        parts.append(f'<a class="pg pg-next" rel="next" href="{root}issues/{esc(newer["date"])}.html">'
                     f'<span class="pg-k">다음 호</span><span class="pg-d">{esc(ko_date(date_of(newer)))} · 제{nums[newer["date"]]}호</span></a>')
    else:
        parts.append('<span class="pg pg-none pg-next">가장 최신 호입니다</span>')
    return f'<nav class="pager" aria-label="다른 호">{"".join(parts)}</nav>'


def issue_cover(d, root, nums, current, is_latest):
    dt = date_of(d)
    topics = " · ".join(esc(ko_topic(t, d)) for t in d.get("topics", []))
    status = "최신 호" if is_latest else "지난 호"
    topics_html = f'<p class="cover-topics">살펴본 주제 · {topics}</p>' if topics else ""
    return f'''
<header class="cover">
  <div class="cover-in">
  {topbar(root, current)}
  <div class="cover-body">
    <div class="cover-date">
      <h1><span class="cd-md">{dt.month}월 {dt.day}일</span> <span class="cd-wd">{WEEKDAYS[dt.weekday()]}</span></h1>
      <p class="cover-vol"><span class="tnum">{dt.year}</span>년 · 제<span class="tnum">{nums.get(d["date"], "")}</span>호 · {status}</p>
      <p class="cover-tag">{esc(SITE_TAGLINE)}</p>
    </div>
    <div class="cover-side">
      {cover_lines(d)}
      {section_jumps(d)}
      {topics_html}
    </div>
  </div>
  {tools("이 호에서 찾기 (제목·요약)")}
  </div>
</header>'''


def issue_body(d):
    return "".join(render_section(d, k) for k in SECTION_ORDER)


def no_hits(msg):
    return f'<p class="no-hits" id="noHits" hidden>{esc(msg)}</p>'


def render_issue(d, issues, nums):
    root = "../"
    dt = date_of(d)
    is_latest = bool(issues) and issues[0]["date"] == d["date"]
    c = counts_of(d)
    title = f"{ko_date(dt, False)} {WEEKDAYS[dt.weekday()]} · 제{nums.get(d['date'], '')}호 — {SITE_TITLE}"
    desc = f"{ko_date(dt)} AI 브리프 — 트렌딩 {c['trending']} · 논문 {c['papers']} · 오픈소스 {c['tools']}"
    return f'''{head(title, root, desc)}
<body>
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{issue_cover(d, root, nums, "latest" if is_latest else "", is_latest)}
<main id="contents" class="page">
  {no_hits("이 호에는 검색어와 맞는 항목이 없습니다. 검색어를 지우면 전체 차례로 돌아갑니다.")}
  {issue_body(d)}
  {issue_pager(d, issues, root, nums)}
</main>
{footer(root)}
</body>
</html>
'''


def archive_row(d, root, nums, show_year=False):
    dt = date_of(d)
    c = counts_of(d)
    lead = ""
    for key in SECTION_ORDER:
        items = d.get(key) or []
        if items:
            lead = items[0].get("summary_ko") if key == "trending" and items[0].get("summary_ko") else items[0].get("title", "")
            break
    day = f"{dt.month}.{dt.day:02d}" if show_year else f"{dt.day}일"
    return f'''
      <li class="arc-row" data-search-item="{esc(d["date"])} {dt.month}.{dt.day:02d} {dt.month}/{dt.day} {dt.month}월 {dt.day}일 제{nums.get(d["date"], "")}호">
        <a href="{root}issues/{esc(d["date"])}.html">
          <span class="arc-day"><span class="seen" aria-hidden="true"></span><span class="tnum">{esc(day)}</span> <span class="arc-wd">{WEEKDAYS[dt.weekday()][0]}</span></span>
          <span class="arc-lead">{esc(lead) or "수집된 항목 없음"}</span>
          <span class="arc-count"><span class="sr-only">제{nums.get(d["date"], "")}호, </span>트렌딩 <b class="tnum">{c["trending"]}</b> 논문 <b class="tnum">{c["papers"]}</b> 오픈소스 <b class="tnum">{c["tools"]}</b></span>
        </a>
      </li>'''


def render_index(issues, nums):
    if not issues:
        return f'''{head(f"{SITE_TITLE} — 매일 아침 AI 브리프", "", SITE_TAGLINE)}
<body>
<header class="cover"><div class="cover-in">{topbar("", "latest")}
  <div class="cover-body"><div class="cover-date"><h1>아직 발행된 호가 없습니다</h1><p class="cover-tag">{esc(SITE_TAGLINE)}</p></div></div>
</div></header>
<main id="contents" class="page"></main>
{footer("")}
</body>
</html>
'''
    latest = issues[0]
    dt = date_of(latest)
    c = counts_of(latest)
    recent = "".join(archive_row(d, "", nums, show_year=True) for d in issues[1:9])
    recent_html = f'''
  <section class="sec recent" aria-labelledby="recent-h">
    <header class="sec-head">
      <h2 id="recent-h">최근 호</h2>
      <p class="sec-count"><a class="more" href="archive.html">전체 {len(issues)}호 보기</a></p>
    </header>
    <ol class="arc-list">{recent}
    </ol>
  </section>''' if recent else ""
    permalink = f'<p>이 호의 고정 주소: <a href="issues/{esc(latest["date"])}.html">issues/{esc(latest["date"])}.html</a></p>'
    desc = f"{ko_date(dt)} AI 브리프 — 트렌딩 {c['trending']} · 논문 {c['papers']} · 오픈소스 {c['tools']}"
    return f'''{head(f"{SITE_TITLE} — 매일 아침 AI 브리프", "", desc)}
<body>
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{issue_cover(latest, "", nums, "latest", True)}
<main id="contents" class="page">
  {no_hits("오늘 호에는 검색어와 맞는 항목이 없습니다. 검색어를 지우면 전체 차례로 돌아갑니다.")}
  {issue_body(latest)}
  {issue_pager(latest, issues, "", nums)}
  {recent_html}
</main>
{footer("", permalink)}
</body>
</html>
'''


def render_archive(issues, nums):
    months = {}
    for d in issues:
        dt = date_of(d)
        months.setdefault((dt.year, dt.month), []).append(d)
    blocks = []
    for (y, m), items in months.items():
        rows = "".join(archive_row(d, "", nums) for d in items)
        blocks.append(f'''
  <section class="sec month" id="m-{y}-{m:02d}" aria-labelledby="m-{y}-{m:02d}-h" data-search-group>
    <header class="sec-head">
      <h2 id="m-{y}-{m:02d}-h">{y}년 {m}월</h2>
      <p class="sec-count"><span class="tnum">{len(items)}</span>호</p>
    </header>
    <ol class="arc-list">{rows}
    </ol>
  </section>''')
    month_nav = "".join(
        f'<li><a href="#m-{y}-{m:02d}"><span>{y % 100:02d}.{m:02d}</span><b class="tnum">{len(v)}</b></a></li>'
        for (y, m), v in months.items()
    )
    first = date_of(issues[-1]) if issues else None
    since = f"{ko_date(first)}부터 " if first else ""
    body = "".join(blocks) or '<p class="sec-empty">아직 발행된 호가 없습니다.</p>'
    return f'''{head(f"지난 호 — {SITE_TITLE}", "", f"The AI Brief 지난 호 {len(issues)}개")}
<body>
<a class="skip" href="#contents">본문으로 건너뛰기</a>
<header class="cover cover-arc">
  <div class="cover-in">
  {topbar("", "archive")}
  <div class="cover-body">
    <div class="cover-date">
      <h1>지난 호</h1>
      <p class="cover-vol">{esc(since)}<span class="tnum">{len(issues)}</span>호 발행</p>
      <p class="cover-tag">날짜를 누르면 그날의 차례가 열립니다. 이미 연 호는 날짜 앞 네모가 채워집니다.</p>
    </div>
    <div class="cover-side">
      <ul class="jumps jumps-months" aria-label="월별 바로가기">{month_nav}</ul>
    </div>
  </div>
  {tools("지난 호에서 찾기 (날짜·첫 기사)")}
  </div>
</header>
<main id="contents" class="page">
  {no_hits("검색어와 맞는 호가 없습니다. 검색어를 지우면 전체 목록으로 돌아갑니다.")}
  {body}
</main>
{footer("")}
</body>
</html>
'''


def main():
    issues = load_all_data()
    nums = issue_numbers(issues)
    os.makedirs(ISSUES_DIR, exist_ok=True)

    for d in issues:
        with open(os.path.join(ISSUES_DIR, f"{d['date']}.html"), "w", encoding="utf-8") as f:
            f.write(render_issue(d, issues, nums))

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(issues, nums))
    with open(os.path.join(ROOT, "archive.html"), "w", encoding="utf-8") as f:
        f.write(render_archive(issues, nums))

    print(f"[build] 완료 — 호 {len(issues)}개, index/archive/issues 생성")


if __name__ == "__main__":
    main()
