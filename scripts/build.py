#!/usr/bin/env python3
"""
AI News Curation — static site builder

data/YYYY-MM-DD.json 파일들을 읽어 정적 HTML을 생성한다.
  - index.html             : 최신 호 전체 + 최근 호 목록
  - archive.html           : 전체 호 목록(월별)
  - issues/YYYY-MM-DD.html : 각 호 개별 페이지(고정 주소)

화면은 읽기 앱처럼: 왼쪽에 이 호의 전체 차례(넓은 화면), 가운데 본문 한 단.
위쪽 날짜 띠로 앞뒤 날의 호를 바로 오가고, 지난 호는 발행 달력과 월별 목록으로 찾는다.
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
ASSET_VERSION = "3"  # style.css / site.js 를 바꾸면 올린다(브라우저 캐시 무효화)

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
# 아이콘 (Lucide, 24 격자 · 선 1.5)
# --------------------------------------------------------------------------
def icon(paths, cls="ico"):
    body = "".join(f'<path d="{p}"/>' if not p.startswith("<") else p for p in paths)
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{body}</svg>'


I_SEARCH = icon(['<circle cx="11" cy="11" r="7.5"/>', "m21 21-4.3-4.3"])
I_MOON = icon(["M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"], "ico i-moon")
I_SUN = icon(['<circle cx="12" cy="12" r="4"/>', "M12 2v2", "M12 20v2", "m4.93 4.93 1.41 1.41",
              "m17.66 17.66 1.41 1.41", "M2 12h2", "M20 12h2", "m6.34 17.66-1.41 1.41",
              "m19.07 4.93-1.41 1.41"], "ico i-sun")
I_LEFT = icon(["m15 18-6-6 6-6"])
I_RIGHT = icon(["m9 18 6-6-6-6"])
I_UP = icon(["m5 12 7-7 7 7", "M12 19V5"], "ico ico-sm")
I_COMMENT = icon(["M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"], "ico ico-sm")
I_STAR = icon(["M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756"
               "a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1"
               "-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139"
               "a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0"
               " 1.597-1.16z"], "ico ico-sm")

WD1 = "월화수목금토일"

# GitHub 언어 색(github-linguist). 모르는 언어는 회색 점.
LANG_COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "Rust": "#dea584",
    "Go": "#00ADD8", "Shell": "#89e051", "HTML": "#e34c26", "C++": "#f34b7d", "C": "#555555",
    "Jupyter Notebook": "#DA5B0B", "Java": "#b07219", "Swift": "#F05138", "Kotlin": "#A97BFF",
    "Ruby": "#701516", "Dart": "#00B4AB", "Vue": "#41b883", "Svelte": "#ff3e00", "CSS": "#663399",
    "MDX": "#fcb32c", "Zig": "#ec915c", "Lua": "#000080", "PHP": "#4F5D95", "C#": "#178600",
    "Elixir": "#6e4a7e", "Nix": "#7e7eff", "Dockerfile": "#384d54", "Makefile": "#427819",
}


# --------------------------------------------------------------------------
# 항목
# --------------------------------------------------------------------------
def meta_row(parts, cls="item-meta"):
    parts = [p for p in parts if p]
    if not parts:
        return ""
    return f'<p class="{cls}">' + "".join(f"<span>{p}</span>" for p in parts) + "</p>"


def item(anchor, title_html, href, body="", meta="", title_lang="en"):
    return f'''
      <li class="item" id="{esc(anchor)}" data-search-item>
        <h3 class="item-title" lang="{title_lang}"><a href="{esc(href)}" target="_blank" rel="noopener">{title_html}<span class="sr-only"> (새 창)</span></a></h3>
        {body}
        {meta}
      </li>'''


def has_hangul(s):
    return any("가" <= ch <= "힣" for ch in str(s or ""))


def ko_summary(it):
    """모델이 JSON·영어 추론문을 그대로 돌려준 날의 요약은 싣지 않는다(데이터는 그대로 둠)."""
    s = str(it.get("summary_ko") or "").strip()
    if not s or s[0] in "{[" or not has_hangul(s):
        return ""
    return s


def trending_item(it, i):
    ko = ko_summary(it)
    desc = it.get("desc") or ""
    if ko:
        body = f'<p class="item-ko" lang="ko">{esc(ko)}</p>'
    elif desc:
        body = f'<p class="item-desc" lang="{"ko" if has_hangul(desc) else "en"}">{esc(desc)}</p>'
    else:
        body = ""
    dom = domain_of(it.get("url"))
    pts, com = it.get("points"), it.get("comments")
    meta = meta_row([
        f'<span class="dom" translate="no">{esc(dom)}</span>' if dom else "",
        f'{I_UP}<span class="tnum">{esc(fmt_num(pts))}</span><span class="sr-only">점</span>' if pts else "",
        f'{I_COMMENT}<span class="sr-only">댓글 </span><span class="tnum">{esc(fmt_num(com))}</span>' if com else "",
        f'<span class="tnum">{esc(short_md(it.get("date")))}</span> 게시' if it.get("date") else "",
    ])
    lang = "ko" if has_hangul(it.get("title")) else "en"
    return item(f"trending-{i}", esc(it.get("title")), it.get("url"), body, meta, lang)


def paper_item(it, i):
    desc = tidy_excerpt(it.get("desc"))
    lang = "ko" if has_hangul(desc) else "en"
    authors = f'<p class="item-authors" lang="en">{esc(it.get("authors"))}</p>' if it.get("authors") else ""
    body = authors + (f'<p class="item-abs" lang="{lang}">{esc(desc)}</p>' if desc else "")
    meta = meta_row([f'제출 <span class="tnum">{esc(short_md(it.get("date")))}</span>' if it.get("date") else ""])
    tl = "ko" if has_hangul(it.get("title")) else "en"
    return item(f"papers-{i}", esc(it.get("title")), it.get("url"), body, meta, tl)


def tool_item(it, i):
    title = str(it.get("title") or "")
    if "/" in title:
        owner, name = title.split("/", 1)
        title_html = f'<span translate="no"><span class="owner">{esc(owner)}/</span>{esc(name)}</span>'
    else:
        title_html = f'<span translate="no">{esc(title)}</span>'
    desc = tidy_excerpt(it.get("desc"), 300)
    body = f'<p class="item-desc" lang="{"ko" if has_hangul(desc) else "en"}">{esc(desc)}</p>' if desc else ""
    lang = it.get("language") or ""
    color = LANG_COLORS.get(lang)
    dot = f'<i class="lang-dot" style="--c:{color}" aria-hidden="true"></i>' if color else '<i class="lang-dot" aria-hidden="true"></i>'
    stars = it.get("stars")
    meta = meta_row([
        f'{dot}<span translate="no">{esc(lang)}</span>' if lang else "",
        f'{I_STAR}<span class="sr-only">스타 </span><span class="tnum">{esc(fmt_num(stars))}</span>' if stars else "",
    ])
    return item(f"tools-{i}", title_html, it.get("url"), body, meta)


ITEM_FN = {"trending": trending_item, "papers": paper_item, "tools": tool_item}


def summary_note(d):
    """트렌딩 한국어 요약 상태를 한 줄로 — 요약 0건인 날도 의도된 지면으로 보이게."""
    items = d.get("trending") or []
    if not items:
        return ""
    n = sum(1 for it in items if ko_summary(it))
    if n == 0 and all(has_hangul(it.get("desc")) for it in items):
        return ""  # 초기 호: 설명을 처음부터 한국어로 적었다
    if n == 0:
        return "이 호는 한국어 요약 없이 원문 제목만 실었습니다."
    if n < len(items):
        return f"{len(items)}건 중 {n}건에 한국어 한 줄 요약을 붙였습니다."
    return "모든 글에 한국어 한 줄 요약을 붙였습니다."


def render_section(d, key):
    title, source, sub, empty = SECTIONS[key]
    items = d.get(key) or []
    n = len(items)
    rows = "".join(ITEM_FN[key](it, i + 1) for i, it in enumerate(items))
    note = summary_note(d) if key == "trending" else ""
    note_html = f'<p class="sec-note">{esc(note)}</p>' if note else ""
    body = f'<ol class="items">{rows}\n    </ol>' if rows else f'<p class="sec-empty">{esc(empty)}</p>'
    return f'''
  <section class="sec" id="{key}" aria-labelledby="{key}-h" data-search-group>
    <header class="sec-head">
      <h2 id="{key}-h"><i class="src src-{key}" aria-hidden="true"></i>{esc(title)}</h2>
      <p class="sec-src"><span translate="no">{esc(source)}</span>에서 <span class="tnum">{n}</span>건</p>
      {note_html}
    </header>
    {body}
  </section>'''


# --------------------------------------------------------------------------
# 공통 틀
# --------------------------------------------------------------------------
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect width='32' height='32' rx='7' fill='%2318181b'/%3E"
           "%3Cpath d='M8 10h16M8 16h11M8 22h7' stroke='%23fff' stroke-width='2.6' stroke-linecap='round'/%3E%3C/svg%3E")

THEME_BOOT = """<script>(function(){try{var t=localStorage.getItem('aibrief-theme');if(t!=='dark'&&t!=='light'){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}document.documentElement.setAttribute('data-theme',t);}catch(e){}})();</script>"""

BRAND_MARK = ('<svg class="brand-mark" viewBox="0 0 20 20" aria-hidden="true" focusable="false">'
              '<rect width="20" height="20" rx="5"/><path d="M5 6.5h10M5 10h7M5 13.5h4"/></svg>')


def head(title, root, description):
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}" />
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)" />
<meta name="theme-color" content="#131316" media="(prefers-color-scheme: dark)" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(description)}" />
<link rel="icon" href="{FAVICON}" />
{THEME_BOOT}
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<link rel="stylesheet" href="{root}assets/style.css?v={ASSET_VERSION}" />
<script src="{root}assets/site.js?v={ASSET_VERSION}" defer></script>
</head>'''


def topbar(root, current, placeholder):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{root}{href}"{cur}>{label}</a>'
    return f'''
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{root}index.html">{BRAND_MARK}<span translate="no">{esc(SITE_TITLE)}</span></a>
    <nav class="topnav" aria-label="사이트">
      {nav("index.html", "오늘 호", "latest")}
      {nav("archive.html", "지난 호", "archive")}
    </nav>
    <div class="tools" role="search">
      <label class="search">
        {I_SEARCH}
        <span class="sr-only">검색</span>
        <input id="siteSearch" type="search" placeholder="{esc(placeholder)}" autocomplete="off" enterkeyhint="search" />
        <kbd class="kbd" aria-hidden="true">/</kbd>
      </label>
    </div>
    <button class="icon-btn" id="darkToggle" type="button" aria-pressed="false">{I_MOON}{I_SUN}<span class="tb-label sr-only">어둡게</span></button>
  </div>
</header>'''


def translate_slot():
    return '''<div class="translate"><span class="translate-label">페이지 번역</span><div id="gt-mount" class="gt"></div></div>'''


def footer(root, extra=""):
    return f'''
<footer class="site-foot">
  <div class="foot-in">
    <p class="foot-brand" translate="no">{esc(SITE_TITLE)}</p>
    <p>HackerNews, arXiv, GitHub 공개 API에서 키 없이 모아 매일 아침(KST 7시대) 자동으로 발행합니다. 한국어 한 줄 요약은 무료 모델이 응답한 날에만 붙습니다.</p>
    {extra}
    <p class="foot-links"><a href="{root}archive.html">지난 호 전체</a><a href="{REPO_URL}" target="_blank" rel="noopener">소스 코드<span class="sr-only"> (새 창)</span></a></p>
  </div>
</footer>'''


def issue_numbers(issues):
    """발행 순서대로 호수(제N호)를 매긴다. issues 는 최신순."""
    asc = sorted((d["date"] for d in issues))
    return {date: i + 1 for i, date in enumerate(asc)}


def neighbours(d, issues):
    idx = next((i for i, x in enumerate(issues) if x["date"] == d["date"]), None)
    if idx is None:
        return None, None
    older = issues[idx + 1] if idx + 1 < len(issues) else None
    newer = issues[idx - 1] if idx > 0 else None
    return older, newer


def day_strip(d, issues, root, nums):
    """날짜 띠: 이 호 앞뒤 일주일. 호가 없는 날은 흐리게, 양끝 화살표는 이전·다음 호."""
    by_date = {x["date"]: x for x in issues}
    cur = date_of(d)
    latest, first = date_of(issues[0]), date_of(issues[-1])
    one = datetime.timedelta(days=1)
    start, end = cur - 3 * one, cur + 3 * one
    if end > latest:
        start -= (end - latest)
        end = latest
    if start < first:
        end = min(end + (first - start), latest)
        start = first
    days = []
    day = start
    while day <= end:
        days.append(day)
        day += one
    # 좁은 화면에선 현재 날짜에서 가장 먼 두 칸을 숨긴다
    far = set(sorted(days, key=lambda x: (-abs((x - cur).days), x))[:2]) if len(days) > 5 else set()
    cells = []
    for day in days:
        iso = day.isoformat()
        cls = "day" + (" is-far" if day in far else "")
        inner = f'<span class="day-wd">{WD1[day.weekday()]}</span><span class="day-n tnum">{day.day}</span>'
        if day == cur:
            cells.append(f'<li><a class="{cls} is-current" href="{root}issues/{iso}.html" aria-current="page" '
                         f'aria-label="{esc(ko_date(day, False))} {WEEKDAYS[day.weekday()]}, 지금 보는 호">{inner}</a></li>')
        elif iso in by_date:
            cells.append(f'<li><a class="{cls}" href="{root}issues/{iso}.html" '
                         f'aria-label="{esc(ko_date(day, False))} {WEEKDAYS[day.weekday()]}, 제{nums[iso]}호">{inner}</a></li>')
        else:
            cells.append(f'<li><span class="{cls} is-empty" title="이날은 발행하지 않았습니다">'
                         f'{inner}<span class="sr-only">, 발행 안 함</span></span></li>')
    older, newer = neighbours(d, issues)

    def arrow(x, rel, label, ico):
        if x:
            return (f'<a class="day-arrow" rel="{rel}" href="{root}issues/{esc(x["date"])}.html" '
                    f'aria-label="{label} {esc(ko_date(date_of(x), False))}">{ico}</a>')
        return f'<span class="day-arrow is-off" aria-hidden="true">{ico}</span>'
    return f'''<nav class="days" aria-label="날짜별 호">
      {arrow(older, "prev", "이전 호", I_LEFT)}
      <ol class="day-list">{"".join(cells)}</ol>
      {arrow(newer, "next", "다음 호", I_RIGHT)}
    </nav>'''


def issue_head(d, issues, root, nums, is_latest):
    dt = date_of(d)
    c = counts_of(d)
    total = sum(c.values())
    return f'''
  <header class="issue-head">
    <h1><span class="tnum">{dt.month}월 {dt.day}일</span> {WEEKDAYS[dt.weekday()]}</h1>
    <p class="issue-meta"><span><span class="tnum">{dt.year}</span>년 제<span class="tnum">{nums.get(d["date"], "")}</span>호</span><span>모두 <span class="tnum">{total}</span>건</span></p>
    {day_strip(d, issues, root, nums) if issues else ""}
    {translate_slot()}
  </header>'''


def sec_tabs(d):
    c = counts_of(d)
    zero = ' class="is-zero"'
    links = "".join(
        f'<a href="#{k}" data-spy="{k}"{zero if not c[k] else ""}>{esc(SECTIONS[k][0])}'
        f'<span class="n tnum">{c[k]}</span></a>'
        for k in SECTION_ORDER
    )
    return f'<nav class="sec-tabs" aria-label="섹션 바로가기">{links}</nav>'


def toc(d):
    c = counts_of(d)
    groups = []
    for k in SECTION_ORDER:
        items = d.get(k) or []
        lis = "".join(
            f'<li><a href="#{k}-{i + 1}" data-spy="{k}-{i + 1}"><span>{esc(it.get("title"))}</span></a></li>'
            for i, it in enumerate(items)
        )
        lst = f'<ol class="toc-items">{lis}</ol>' if lis else ""
        groups.append(f'''
        <li class="toc-g">
          <a class="toc-sec{" is-zero" if not c[k] else ""}" href="#{k}" data-spy="{k}"><i class="src src-{k}" aria-hidden="true"></i>{esc(SECTIONS[k][0])}<span class="n tnum">{c[k]}</span></a>
          {lst}
        </li>''')
    return f'''
  <aside class="rail">
    <nav class="toc" aria-labelledby="toc-h">
      <p class="rail-h" id="toc-h">이 호의 차례</p>
      <ol class="toc-groups">{"".join(groups)}
      </ol>
    </nav>
  </aside>'''


def issue_pager(d, issues, root, nums):
    older, newer = neighbours(d, issues)
    if older is None and newer is None and not issues:
        return ""

    def card(x, rel, label, cls):
        dt = date_of(x)
        return (f'<a class="pg {cls}" rel="{rel}" href="{root}issues/{esc(x["date"])}.html">'
                f'<span class="pg-k">{label}</span>'
                f'<span class="pg-d">{esc(ko_date(dt, False))} {WEEKDAYS[dt.weekday()]} <span class="pg-n">제{nums[x["date"]]}호</span></span></a>')
    parts = [card(older, "prev", "이전 호", "pg-prev") if older else '<span class="pg pg-none">첫 호입니다</span>',
             card(newer, "next", "다음 호", "pg-next") if newer else '<span class="pg pg-none pg-next">가장 최신 호입니다</span>']
    return f'<nav class="pager" aria-label="다른 호">{"".join(parts)}</nav>'


def topics_line(d):
    topics = ", ".join(esc(ko_topic(t, d)) for t in d.get("topics", []))
    return f'<p class="topics">이 호가 살펴본 주제: {topics}</p>' if topics else ""


def no_hits(msg):
    return f'<p class="no-hits" id="noHits" hidden>{esc(msg)}</p>'


def issue_main(d, issues, root, nums, is_latest, msg, after=""):
    body = "".join(render_section(d, k) for k in SECTION_ORDER)
    return f'''
<div class="layout">
  {toc(d)}
  <main id="contents" class="main">
  {issue_head(d, issues, root, nums, is_latest)}
  {sec_tabs(d)}
  <p class="search-status" id="searchStatus" role="status" aria-live="polite"></p>
  {no_hits(msg)}
  {body}
  {topics_line(d)}
  {issue_pager(d, issues, root, nums)}
  {after}
  </main>
</div>'''


def render_issue(d, issues, nums):
    root = "../"
    dt = date_of(d)
    is_latest = bool(issues) and issues[0]["date"] == d["date"]
    c = counts_of(d)
    title = f"{ko_date(dt, False)} {WEEKDAYS[dt.weekday()]} · 제{nums.get(d['date'], '')}호 — {SITE_TITLE}"
    desc = f"{ko_date(dt)} AI 브리프 — 트렌딩 {c['trending']} · 논문 {c['papers']} · 오픈소스 {c['tools']}"
    return f'''{head(title, root, desc)}
<body class="page-issue">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar(root, "latest" if is_latest else "", "이 호에서 찾기")}
{issue_main(d, issues, root, nums, is_latest, "이 호에는 검색어와 맞는 항목이 없습니다. 검색어를 지우면 전체 목록으로 돌아갑니다.")}
{footer(root)}
</body>
</html>
'''


def lead_of(d):
    for key in SECTION_ORDER:
        items = d.get(key) or []
        if items:
            first = items[0]
            if key == "trending" and ko_summary(first):
                return ko_summary(first)
            return first.get("title", "")
    return ""


def arc_counts(c):
    return "".join(
        f'<span class="ac" title="{SECTIONS[k][0]} {c[k]}건"><i class="src src-{k}" aria-hidden="true"></i>'
        f'<span class="sr-only">{SECTIONS[k][0]} </span><b class="tnum">{c[k]}</b></span>'
        for k in SECTION_ORDER
    )


def archive_row(d, root, nums, show_month=False):
    dt = date_of(d)
    c = counts_of(d)
    lead = lead_of(d)
    day = f"{dt.month}월 {dt.day}일" if show_month else f"{dt.day}일"
    return f'''
      <li class="arc-row" data-search-item="{esc(d["date"])} {dt.month}.{dt.day:02d} {dt.month}/{dt.day} {dt.month}월 {dt.day}일 제{nums.get(d["date"], "")}호">
        <a href="{root}issues/{esc(d["date"])}.html">
          <span class="arc-date"><span class="tnum">{esc(day)}</span><span class="arc-wd">{WD1[dt.weekday()]}</span></span>
          <span class="arc-lead" lang="{"ko" if has_hangul(lead) else "en"}">{esc(lead) or "수집된 항목 없음"}</span>
          <span class="arc-count"><span class="sr-only">제{nums.get(d["date"], "")}호, </span>{arc_counts(c)}</span>
        </a>
      </li>'''


def render_index(issues, nums):
    if not issues:
        return f'''{head(f"{SITE_TITLE} — 매일 아침 AI 브리프", "", SITE_TAGLINE)}
<body class="page-issue">
{topbar("", "latest", "찾기")}
<div class="layout layout-solo"><main id="contents" class="main">
  <header class="issue-head"><h1>아직 발행된 호가 없습니다</h1><p class="issue-meta">{esc(SITE_TAGLINE)}</p></header>
</main></div>
{footer("")}
</body>
</html>
'''
    latest = issues[0]
    dt = date_of(latest)
    c = counts_of(latest)
    recent = "".join(archive_row(d, "", nums, show_month=True) for d in issues[1:9])
    recent_html = f'''
  <section class="sec recent" aria-labelledby="recent-h">
    <header class="sec-head">
      <h2 id="recent-h">지난 호</h2>
      <p class="sec-src"><a class="more" href="archive.html">전체 <span class="tnum">{len(issues)}</span>호 보기</a></p>
    </header>
    <ol class="arc-list">{recent}
    </ol>
  </section>''' if recent else ""
    permalink = f'<p>이 호의 고정 주소: <a href="issues/{esc(latest["date"])}.html">issues/{esc(latest["date"])}.html</a></p>'
    desc = f"{ko_date(dt)} AI 브리프 — 트렌딩 {c['trending']} · 논문 {c['papers']} · 오픈소스 {c['tools']}"
    return f'''{head(f"{SITE_TITLE} — 매일 아침 AI 브리프", "", desc)}
<body class="page-issue">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar("", "latest", "오늘 호에서 찾기")}
{issue_main(latest, issues, "", nums, True, "오늘 호에는 검색어와 맞는 항목이 없습니다. 검색어를 지우면 전체 목록으로 돌아갑니다.", recent_html)}
{footer("", permalink)}
</body>
</html>
'''


def heat_level(n):
    """트렌딩 글 수 → 달력 칸 농도(0~4)."""
    if n <= 0:
        return 0
    return min(4, (n + 1) // 2)


def month_calendar(y, m, by_date, root, nums):
    first = datetime.date(y, m, 1)
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    lead = (first.weekday() + 1) % 7  # 일요일 시작
    cells = ['<li class="cal-pad" aria-hidden="true"></li>'] * lead
    day = first
    while day < nxt:
        iso = day.isoformat()
        x = by_date.get(iso)
        if x:
            n = counts_of(x)["trending"]
            cells.append(f'<li><a class="cal-d lv{heat_level(n)}" href="{root}issues/{iso}.html" '
                         f'aria-label="{m}월 {day.day}일 제{nums[iso]}호, 트렌딩 {n}건" '
                         f'title="{m}월 {day.day}일 · 트렌딩 {n}건"><span class="tnum">{day.day}</span></a></li>')
        else:
            cells.append(f'<li><span class="cal-d is-empty" aria-hidden="true"><span class="tnum">{day.day}</span></span></li>')
        day += datetime.timedelta(days=1)
    wds = "".join(f"<span>{w}</span>" for w in "일월화수목금토")
    return f'''
      <section class="cal" aria-labelledby="cal-{y}-{m:02d}">
        <h3 id="cal-{y}-{m:02d}"><a href="#m-{y}-{m:02d}">{y}년 {m}월</a></h3>
        <div class="cal-wd" aria-hidden="true">{wds}</div>
        <ol class="cal-grid">{"".join(cells)}</ol>
      </section>'''


def render_archive(issues, nums):
    months = {}
    for d in issues:
        dt = date_of(d)
        months.setdefault((dt.year, dt.month), []).append(d)
    by_date = {d["date"]: d for d in issues}
    blocks = []
    for (y, m), items in months.items():
        rows = "".join(archive_row(d, "", nums) for d in items)
        blocks.append(f'''
  <section class="sec month" id="m-{y}-{m:02d}" aria-labelledby="m-{y}-{m:02d}-h" data-search-group>
    <header class="sec-head">
      <h2 id="m-{y}-{m:02d}-h">{y}년 {m}월</h2>
      <p class="sec-src"><span class="tnum">{len(items)}</span>호</p>
    </header>
    <ol class="arc-list">{rows}
    </ol>
  </section>''')
    month_nav = "".join(
        f'<a href="#m-{y}-{m:02d}">{y % 100:02d}년 {m}월<span class="n tnum">{len(v)}</span></a>'
        for (y, m), v in months.items()
    )
    cals = "".join(month_calendar(y, m, by_date, "", nums) for (y, m) in months)
    legend = ('<div class="cal-legend"><span>트렌딩 글</span><span class="lg-scale" aria-hidden="true">'
              + "".join(f'<i class="cal-sw lv{k}"></i>' for k in range(5))
              + '</span><span class="lg-ends"><span>0건</span><span>7건 이상</span></span></div>')
    first = date_of(issues[-1]) if issues else None
    since = f"{ko_date(first)}부터 " if first else ""
    body = "".join(blocks) or '<p class="sec-empty">아직 발행된 호가 없습니다.</p>'
    return f'''{head(f"지난 호 — {SITE_TITLE}", "", f"The AI Brief 지난 호 {len(issues)}개")}
<body class="page-archive">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar("", "archive", "지난 호에서 찾기")}
<div class="layout">
  <aside class="rail rail-cal">
    <nav aria-labelledby="cal-h">
      <p class="rail-h" id="cal-h">발행 달력</p>
      <p class="rail-note">칸이 진할수록 그날 HackerNews 트렌딩 글이 많았습니다.</p>
      {legend}
      {cals}
    </nav>
  </aside>
  <main id="contents" class="main">
  <header class="issue-head">
    <h1>지난 호</h1>
    <p class="issue-meta"><span>{esc(since)}<span class="tnum">{len(issues)}</span>호 발행</span></p>
    <p class="issue-note">이미 열어 본 호는 첫 기사 줄이 흐리게 바뀝니다.</p>
    {translate_slot()}
  </header>
  <nav class="month-nav" aria-label="월별 바로가기">{month_nav}</nav>
  <p class="search-status" id="searchStatus" role="status" aria-live="polite"></p>
  {no_hits("검색어와 맞는 호가 없습니다. 검색어를 지우면 전체 목록으로 돌아갑니다.")}
  {body}
  </main>
</div>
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
