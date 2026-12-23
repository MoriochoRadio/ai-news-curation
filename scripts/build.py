#!/usr/bin/env python3
"""
AI News Curation — static site builder

data/YYYY-MM-DD.json 파일들을 읽어 정적 HTML을 생성한다.
  - index.html               : 최신 호 전체 + 최근 호 목록
  - archive.html             : 전체 호 목록(월별) + 지난 호 전체 검색
  - issues/YYYY-MM-DD.html   : 각 호 개별 페이지(고정 주소)
  - assets/search-index.json : 지난 호 전체 검색용 색인(archive.html 이 검색할 때만 받는다)
  - assets/feed.xml          : 최근 호 Atom 피드(RSS 리더 구독용)
    ※ 색인·피드를 assets/ 에 두는 까닭: 매일 도는 워크플로가 커밋하는 경로가
      data/ index.html archive.html issues/ assets/ 뿐이라서다.

한 호의 차례: 주요 소식(한국어 문장이 제목) + 앞선 일주일 화제 → 논문 · 오픈소스 압축 목록 → 이전 호.
같은 회사가 나온 앞선 소식을 이어 붙이고, 이전 호에 이미 실린 글은 새 글과 나눠 뒤에 둔다.
위쪽 날짜 띠로 앞뒤 날의 호를 오가고, 지난 호는 달력 · 월별 목록 · 전체 글 검색으로 찾는다.
본문은 빌드 시점에 완성되고, 자바스크립트는 검색·다크모드·번역·늦은 발행 안내에만 쓴다.
스타일은 assets/style.css, 동작은 assets/site.js.
"""
import os
import json
import html
import datetime
import glob
import re
from urllib.parse import quote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
SITE_TITLE = "The AI Brief"
SITE_TAGLINE = "하루 한 호, 한국어로 읽는 AI 소식"
SITE_INTRO = "HackerNews에서 추천받은 AI 소식을 한국어 한 줄로 옮기고, 새 논문과 오픈소스를 함께 싣습니다."
SITE_URL = "https://moriochoradio.github.io/ai-news-curation/"
REPO_URL = "https://github.com/MoriochoRadio/ai-news-curation"
ASSET_VERSION = "5"  # style.css / site.js 를 바꾸면 올린다(브라우저 캐시 무효화)
FEED_PATH = "assets/feed.xml"
INDEX_PATH = "assets/search-index.json"
FEED_ISSUES = 20

WEEKDAYS = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]

# 섹션: (제목, 출처(HTML), 비었을 때 문장)
SECTIONS = {
    "trending": ("주요 소식", '<span translate="no">HackerNews</span>',
                 "이날은 기준을 넘은 HackerNews 글이 없었습니다."),
    "papers": ("논문", '<span translate="no">arXiv</span>',
               "이날은 arXiv에서 새로 모인 논문이 없었습니다."),
    "tools": ("오픈소스", '<span translate="no">GitHub</span>',
              "이날은 GitHub에서 새로 모인 프로젝트가 없었습니다."),
}
SECTION_SHORT = {"trending": "소식", "papers": "논문", "tools": "오픈소스"}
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


ARXIV_RE = re.compile(r"^https?://arxiv\.org/(?:abs|pdf)/(.+?)(v\d+)?(?:\.pdf)?/?$")


def norm_url(u):
    """같은 글을 가리키는 주소를 하나로 본다(arXiv 는 판 번호 · abs/pdf 구분 없이)."""
    u = str(u or "").strip()
    m = ARXIV_RE.match(u)
    if m:
        return "arxiv:" + m.group(1)
    return u.rstrip("/").lower()


def arxiv_links(u):
    """arXiv 주소 → (번호, 초록 쪽 주소, PDF 주소). arXiv 가 아니면 None."""
    m = ARXIV_RE.match(str(u or "").strip())
    if not m:
        return None
    ident, ver = m.group(1), m.group(2) or ""
    return ident, f"https://arxiv.org/abs/{ident}{ver}", f"https://arxiv.org/pdf/{ident}{ver}"


# 주소별로 처음 실린 호 날짜 · 실린 호 수. main() 이 index_seen() 으로 채운다.
FIRST_SEEN = {}
SEEN_IN = {}


def index_seen(issues):
    FIRST_SEEN.clear()
    SEEN_IN.clear()
    STORY_LOG.clear()
    for d in sorted(issues, key=lambda x: x["date"]):
        urls = {norm_url(it.get("url")) for k in SECTION_ORDER for it in d.get(k) or []}
        for u in urls:
            if u:
                FIRST_SEEN.setdefault(u, d["date"])
                SEEN_IN[u] = SEEN_IN.get(u, 0) + 1
        for i, it in enumerate(d.get("trending") or [], 1):
            u = norm_url(it.get("url"))
            log = STORY_LOG.setdefault(u, [])
            if u and not (log and log[-1][0] == d["date"]):
                log.append((d["date"], i, it))


def carried_from(d, it):
    """이 글이 더 앞선 호에 이미 실렸으면 처음 실린 날짜, 이 호가 처음이면 None."""
    first = FIRST_SEEN.get(norm_url(it.get("url")))
    return first if first and first < d["date"] else None


def new_count(d, key=None):
    keys = [key] if key else SECTION_ORDER
    return sum(1 for k in keys for it in d.get(k) or [] if not carried_from(d, it))



# --------------------------------------------------------------------------
# 소식 고르기: 여러 호에 걸친 같은 글을 하나로 묶고, 앞선 소식을 이어 붙인다.
# 모두 data/*.json 의 추천 수 · 날짜 · 제목만으로 계산한다(모델 호출 없음).
# --------------------------------------------------------------------------
# 회사 이름: (표시 이름, 찾을 때 같은 말로 칠 낱말, 글에서 알아볼 정규식).
# 정규식은 site.js 의 검색도 그대로 쓰므로 파이썬 · 자바스크립트에서 똑같이 동작하는 문법만 쓴다.
def _name_re(latin, hangul=""):
    r = rf"(?:^|[^a-z0-9])(?:{latin})(?:[^a-z0-9]|$)"
    return f"{r}|{hangul}" if hangul else r


def _name_words(rx):
    """정규식에 든 낱말들(찾은 글에서 형광펜으로 칠할 말)."""
    return sorted(set(re.findall(r"[a-z]{3,}|[가-힣]{2,}(?:ai)?|(?:오픈)ai|챗gpt", re.sub(r"\(\?[=!].*?\)", "", rx))))


NAMES = [
    ("OpenAI", ["openai", "오픈ai", "오픈에이아이"], _name_re("openai|chatgpt", "오픈ai|오픈에이아이|챗gpt")),
    ("Anthropic", ["anthropic", "앤트로픽", "앤스로픽"], _name_re("anthropic|claude", "앤트로픽|앤스로픽|클로드")),
    ("Google", ["google", "구글"], _name_re("google|gemini|deepmind", "구글|제미나이|제미니|딥마인드")),
    ("Apple", ["apple", "애플"], _name_re("apple", "애플(?!리|릿)")),
    ("Microsoft", ["microsoft", "마이크로소프트"], _name_re("microsoft|copilot", "마이크로소프트|코파일럿")),
    ("Meta", ["meta", "메타"], _name_re("meta(?!-)", "메타(?=[^가-힣]|의|가|는|에|와)")),
    ("Amazon", ["amazon", "아마존"], _name_re("amazon|aws", "아마존")),
    ("NVIDIA", ["nvidia", "엔비디아"], _name_re("nvidia", "엔비디아")),
]
NAME_RES = [(label, re.compile(rx)) for label, _, rx in NAMES]

# 주제: 논문은 제목, 저장소는 이름과 설명에 나온 낱말로 붙인다. 위에서부터 둘까지.
TOPICS = [
    ("보안", r"\bsecur|\battack|injection|jailbreak|red.team|\bsafe|vulnerab|malicious|threat|privacy|guardrail|adversarial|misalign"),
    ("성능 평가", r"bench|evaluat|leaderboard"),
    ("코딩", r"\bcoding|software engineer|\bswe\b|pull request"),
    ("로봇", r"robot|embodied|humanoid"),
    ("의료", r"medic|clinic|\bhealth|patient|\bgenetic|genom|\bdrug|protein|radiolog"),
    ("추론", r"reasoning|\breason\b|chain.of.thought|theorem"),
    ("속도", r"\bkv\b|inference|latency|throughput|quantiz|\bserving\b|\bscheduling\b|\bgpu"),
    ("메모리", r"\bmemory\b"),
    ("멀티모달", r"multi-?modal|vision|visual|\bvideo|\bimages?\b|\baudio|speech"),
    ("지식 검색", r"retriev|\brag\b|knowledge (graph|base)"),
]
TOPIC_RES = [(label, re.compile(rx)) for label, rx in TOPICS]


def names_in(*texts):
    hay = " ".join(str(t or "") for t in texts).lower()
    return [label for label, rx in NAME_RES if rx.search(hay)]


def topics_of(key, it):
    if key == "trending":
        return []
    text = str(it.get("title") or "")
    if key == "tools":
        text += " " + str(it.get("desc") or "")
    found = [label for label, rx in TOPIC_RES if rx.search(text.lower())][:2]
    return found or (["에이전트"] if "agent" in text.lower() else [])  # 워낙 흔해서 다른 주제가 없을 때만 적는다


STOPWORDS = set("a an the of for to in on at by with from and or not no is are was be as it its this that your you my i we "
                "our do does how what why when who into over after before can could will would now new show ask hn launch yc "
                "use using make makes made build built ai agent agents agentic llm llms model models open source open-source "
                "tool tools".split())


def title_words(title):
    words = re.findall(r"[a-z0-9][a-z0-9.+-]*", str(title or "").lower())
    out = set()
    for w in words:
        w = w.strip(".-")
        if len(w) > 5:
            w = re.sub(r"(ing|ed|es|s)$", "", w)
        if len(w) > 1 and w not in STOPWORDS:
            out.add(w)
    return out


def same_event(a, b):
    """제목 낱말이 절반 넘게 겹치면 같은 일을 다룬 글로 본다(매체만 다른 기사)."""
    x, y = title_words(a.get("title")), title_words(b.get("title"))
    shared = len(x & y)
    return shared >= 3 and shared * 2 >= min(len(x), len(y))


def points_of(it):
    try:
        return int(it.get("points") or 0)
    except (TypeError, ValueError):
        return 0


# 소식(트렌딩) 한 건이 실린 호들: 주소 → [(날짜, 그 호 안 순번, 글), …] 오래된 순. index_seen() 이 채운다.
STORY_LOG = {}


class Story:
    """여러 호에 걸쳐 실린 같은 소식 하나. until 까지의 기록만 본다."""

    def __init__(self, url, log):
        self.url = url
        self.first = log[0][0]
        self.last = log[-1][0]
        self.points = max(points_of(it) for _, _, it in log)
        summarized = [row for row in log if ko_summary(row[2])]
        self.date, self.pos, self.it = (summarized or log)[-1]

    @property
    def text(self):
        return headline(self.it)

    def href(self, root):
        return f"{root}issues/{self.date}.html#trending-{self.pos}"


def stories(since, until):
    """since ~ until 호에 실린 소식 모음(추천 많은 순)."""
    out = []
    for url, log in STORY_LOG.items():
        seen = [row for row in log if row[0] <= until]
        if seen and seen[-1][0] >= since:
            out.append(Story(url, seen))
    return sorted(out, key=lambda s: (-s.points, s.first, s.url))


def days_before(d, n):
    return (date_of(d) - datetime.timedelta(days=n)).isoformat()


WEEK_POOL = 8  # 견줄 글이 이보다 적은 주에는 순위를 적지 않는다


def week_rank(d, it):
    """최근 7일 소식 가운데 추천 수 순위(3위까지만). 순위를 말할 만큼 글이 없으면 None."""
    pool = stories(days_before(d, 6), d["date"])
    mine = points_of(it)
    if len(pool) < WEEK_POOL or not mine:
        return None
    rank = 1 + sum(1 for s in pool if s.points > mine)
    return rank if rank <= 3 else None


def earlier_stories(d, it, limit=3):
    """같은 회사가 나온 앞선 소식. → (회사 이름, [Story]) 최신순. 같은 일을 다룬 글은 추천 많은 쪽만."""
    here = {norm_url(x.get("url")) for x in d.get("trending") or []}
    past = [s for s in stories("", days_before(d, 1)) if s.url not in here]
    for name in names_in(it.get("title"), ko_summary(it)):
        picked = []
        for s in past:  # 추천 많은 순이라 같은 일이면 많이 읽힌 글이 먼저 남는다
            if name in names_in(s.it.get("title"), ko_summary(s.it)) and not any(same_event(s.it, p.it) for p in picked):
                picked.append(s)
        if picked:
            return name, sorted(picked, key=lambda s: s.date, reverse=True)[:limit]
    return None, []


def week_stories(d, skip=(), limit=5):
    """앞선 일주일에 추천을 많이 받은 소식. 이 호에 실린 글과 같은 일을 다룬 글은 뺀다."""
    today = d.get("trending") or []
    here = {norm_url(x.get("url")) for x in today} | {s.url for s in skip}
    known = list(today) + [s.it for s in skip]
    out = []
    for s in stories(days_before(d, 7), days_before(d, 1)):
        if s.url in here or any(same_event(s.it, k) for k in known):
            continue
        out.append(s)
        known.append(s.it)
        if len(out) == limit:
            break
    return out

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
I_DOWN = icon(["m6 9 6 6 6-6"], "ico ico-sm")
I_LANG = icon(["m5 8 6 6", "m4 14 6-6 2-3", "M2 5h12", "M7 2h1", "m22 22-5-10-5 10", "M14 18h6"])
I_RSS = icon(["M4 11a9 9 0 0 1 9 9", "M4 4a16 16 0 0 1 16 16", '<circle cx="5" cy="19" r="1"/>'], "ico ico-sm")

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
NEW_TAB = '<span class="sr-only" translate="no"> (새 창)</span>'


def spans(parts):
    return "".join(f"<span>{p}</span>" for p in parts if p)


def has_hangul(s):
    return any("가" <= ch <= "힣" for ch in str(s or ""))


def lang_attrs(text):
    """한국어면 그대로, 영어면 번역 대상(data-tr) — '한국어 번역'을 켰을 때 그 부분만 옮긴다."""
    return 'lang="ko"' if has_hangul(text) else 'lang="en" data-tr'


def ko_summary(it):
    """모델이 JSON·영어 추론문을 그대로 돌려준 날의 요약은 싣지 않는다(데이터는 그대로 둠)."""
    s = str(it.get("summary_ko") or "").strip()
    if not s or s[0] in "{[" or not has_hangul(s):
        return ""
    return s


def headline(it):
    """제목 자리에 놓을 문장: 한국어 요약(끝 마침표 없이), 없으면 원제목."""
    ko = ko_summary(it)
    if ko:
        return ko[:-1] if ko.endswith(".") and not ko.endswith("..") else ko
    return str(it.get("title") or "")


def carried_note(first):
    return f'<span class="tnum">{esc(short_md(first))}</span> 호부터 실림' if first else ""


def thread(d, it, root):
    """'지난 호의 OpenAI 소식' — 같은 회사가 나온 앞선 소식을 날짜와 함께 잇는다."""
    name, past = earlier_stories(d, it)
    if not past:
        return "", []
    rows = "".join(
        f'<li><a href="{esc(s.href(root))}"><time datetime="{esc(s.date)}" class="tnum">{esc(short_md(s.date))}</time>'
        f'<span {lang_attrs(s.text)}>{esc(s.text)}</span></a></li>' for s in past)
    return f'''
        <div class="thread">
          <p class="thread-h">지난 호의 <span translate="no">{esc(name)}</span> 소식</p>
          <ol>{rows}</ol>
        </div>''', past


def story_item(d, it, i, root="", carried=None, lead=False, thread_html=""):
    text = headline(it)
    title = str(it.get("title") or "")
    orig = f'<span class="story-orig" lang="en">{esc(title)}</span>' if text != title else ""
    desc = "" if ko_summary(it) else str(it.get("desc") or "")
    desc_html = f'<p class="item-desc" {lang_attrs(desc)}>{esc(desc)}</p>' if desc else ""
    dom = domain_of(it.get("url"))
    rank = None if carried else week_rank(d, it)
    pts, com = it.get("points"), it.get("comments")
    meta = spans([
        f'<b class="rank">최근 7일 추천 {rank}위</b>' if rank else "",
        "HackerNews 토론" if dom == "news.ycombinator.com" else f'<span class="dom" translate="no">{esc(dom)}</span>' if dom else "",
        f'추천 <span class="tnum">{esc(fmt_num(pts))}</span>' if pts else "",
        f'댓글 <span class="tnum">{esc(fmt_num(com))}</span>' if com else "",
        carried_note(carried) or (f'<span class="tnum">{esc(short_md(it.get("date")))}</span> 게시' if it.get("date") else ""),
    ])
    cls = "story" + (" is-lead" if lead else "") + (" is-carried" if carried else "")
    return f'''
      <li class="{cls}" id="trending-{i}" data-search-item>
        <h3 class="story-h"><a href="{esc(it.get("url"))}" target="_blank" rel="noopener"><span class="story-t" {lang_attrs(text)}>{esc(text)}</span>{orig}{NEW_TAB}</a></h3>
        {desc_html}<p class="meta">{meta}</p>{thread_html}
      </li>'''


def paper_item(it, i, carried=None):
    """논문 한 줄: 제목 + 주제 · 날짜. 초록 · 저자 · PDF 는 눌러서 편다."""
    title, href = str(it.get("title") or ""), it.get("url")
    ax = arxiv_links(href)
    links = ""
    if ax:  # 제목은 초록 쪽으로(휴대폰에서 PDF 가 바로 내려받아지지 않게), PDF 는 펼친 곳에 따로
        ident, href, pdf = ax
        links = f'<p class="abs-links">arXiv <span class="tnum">{esc(ident)}</span><a href="{esc(pdf)}" target="_blank" rel="noopener">PDF 열기{NEW_TAB}</a></p>'
    desc = tidy_excerpt(it.get("desc"))
    authors = f'<p class="abs-authors" lang="en" translate="no">{esc(it.get("authors"))}</p>' if it.get("authors") else ""
    abstract = f'<p class="abs-text" {lang_attrs(desc)}>{esc(desc)}</p>' if desc else ""
    meta = spans([f'<span class="topic">{esc(t)}</span>' for t in topics_of("papers", it)] + [
        carried_note(carried) or (f'<span class="tnum">{esc(short_md(it.get("date")))}</span> 제출' if it.get("date") else "")])
    if authors or abstract:
        foot = (f'<details class="abs"><summary class="meta">{meta}<span class="abs-t">초록<span class="sr-only"> 보기</span>{I_DOWN}</span></summary>'
                f'<div class="abs-b">{authors}{abstract}{links}</div></details>')
    else:
        foot = f'<p class="meta">{meta}</p>'
    return f'''
      <li class="item{" is-carried" if carried else ""}" id="papers-{i}" data-search-item>
        <h3 class="item-title" {lang_attrs(title)}><a href="{esc(href)}" target="_blank" rel="noopener">{esc(title)}{NEW_TAB}</a></h3>
        {foot}
      </li>'''


def tool_item(it, i, carried=None):
    title = str(it.get("title") or "")
    if "/" in title:
        owner, name = title.split("/", 1)
        title_html = f'<span class="owner">{esc(owner)}/</span>{esc(name)}'
    else:
        title_html = esc(title)
    desc = tidy_excerpt(it.get("desc"), 300)
    desc_html = f'<p class="item-desc" {lang_attrs(desc)}>{esc(desc)}</p>' if desc else ""
    lang, stars = it.get("language") or "", it.get("stars")
    color = LANG_COLORS.get(lang)
    dot = f'<i class="lang-dot"{f" style=--c:{color}" if color else ""} aria-hidden="true"></i>'
    meta = spans([f'<span class="topic">{esc(t)}</span>' for t in topics_of("tools", it)] + [
        f'스타 <span class="tnum">{esc(fmt_num(stars))}</span>' if stars else "",
        f'{dot}<span translate="no">{esc(lang)}</span>' if lang else "",
        carried_note(carried),
    ])
    return f'''
      <li class="item{" is-carried" if carried else ""}" id="tools-{i}" data-search-item>
        <h3 class="item-title" lang="en"><a href="{esc(it.get("url"))}" target="_blank" rel="noopener"><span translate="no">{title_html}</span>{NEW_TAB}</a></h3>
        {desc_html}<p class="meta">{meta}</p>
      </li>'''


ITEM_FN = {"papers": paper_item, "tools": tool_item}


def split_items(d, key):
    """(새 글, 앞선 호에서 이어진 글). 각 원소 = (원래 순번, 글, 처음 실린 날짜). 소식은 추천 많은 순."""
    rows = [(i, it, carried_from(d, it)) for i, it in enumerate(d.get(key) or [], 1)]
    if key == "trending":
        rows.sort(key=lambda r: -points_of(r[1]))
    return [r for r in rows if not r[2]], [r for r in rows if r[2]]


def sec_open(key, note="", fresh=0, all_old=False):
    title, sub, _ = SECTIONS[key]
    if fresh:
        sub += f' 새 글 <span class="tnum">{fresh}</span>건'
    elif all_old:
        sub += ', 모두 앞선 호에 실린 글'
    note_html = f'\n      <p class="sec-note">{note}</p>' if note else ""
    return f'''
  <section class="sec sec-{key}" id="{key}" aria-labelledby="{key}-h" data-search-group>
    <header class="sec-head">
      <h2 id="{key}-h">{esc(title)}</h2>
      <p class="sec-src">{sub}</p>{note_html}
    </header>'''


def render_news(d, root=""):
    """주요 소식. 맨 앞 새 글을 크게, 앞선 호에서 이어진 글은 뒤에 따로. → (HTML, 이미 보여 준 앞선 소식)"""
    fresh, old = split_items(d, "trending")
    if not fresh and not old:
        return sec_open("trending") + f'<p class="sec-empty">{esc(SECTIONS["trending"][2])}</p>\n  </section>', []
    note = ""
    if not any(has_hangul(headline(it)) or has_hangul(it.get("desc")) for _, it, _ in fresh + old):
        note = "이 호는 한국어 요약 없이 원문 제목만 실었습니다."
    shown, used, rows = [], set(), []
    for n, (i, it, _) in enumerate(fresh):
        html_, past = thread(d, it, root)
        key = tuple(s.url for s in past)
        if key in used:  # 같은 회사 소식이 잇달아 실리면 앞선 소식은 첫 글에만 단다
            html_, past = "", []
        used.add(key)
        shown += past
        rows.append(story_item(d, it, i, root, lead=n == 0, thread_html=html_))
    out = [sec_open("trending", note, len(fresh))]
    if rows:
        out.append(f'<ol class="stories">{"".join(rows)}\n    </ol>')
    if old:
        head_ = ("앞선 호에서 이어진 소식" if rows else "이 호에는 새 소식이 없어 앞선 호의 글이 이어집니다.")
        lis = "".join(story_item(d, it, i, root, carried=c) for i, it, c in old)
        out.append(f'<div class="cont"><p class="cont-h">{head_}</p><ol class="stories">{lis}\n    </ol></div>')
    return "\n    ".join(out) + "\n  </section>", shown


def render_section(d, key, root=""):
    """논문 · 오픈소스: 새 글 목록, 앞선 호에 실린 글은 접어 둔다. 새 글이 없으면 접지 않고 그대로 보인다."""
    if key == "trending":
        return render_news(d, root)[0]
    fresh, old = split_items(d, key)
    fn = ITEM_FN[key]

    def ol(rows):
        return f'<ol class="items">{"".join(fn(it, i, c) for i, it, c in rows)}\n    </ol>'
    if fresh:
        body = ol(fresh)
        if old:
            body += (f'\n    <details class="more-old"><summary><span>앞선 호에 실린 글 <span class="tnum">{len(old)}</span>건</span>{I_DOWN}</summary>{ol(old)}</details>')
    elif old:
        body = ol(old)
    else:
        body = f'<p class="sec-empty">{esc(SECTIONS[key][2])}</p>'
    return f'{sec_open(key, fresh=len(fresh), all_old=bool(old))}\n    {body}\n  </section>'


def render_week(d, root, skip):
    """앞선 일주일 화제: 새 소식이 적은 날에도 요즘 무슨 일이 있었는지 알 수 있게."""
    rows = week_stories(d, skip)
    if not rows:
        return ""
    lis = "".join(f'''
      <li><a href="{esc(s.href(root))}">
        <span class="wk-t" {lang_attrs(s.text)}>{esc(s.text)}</span>
        <span class="wk-m"><span class="tnum">{esc(ko_date(datetime.date.fromisoformat(s.date), False))}</span><span>추천 <span class="tnum">{esc(fmt_num(s.points))}</span></span></span></a></li>''' for s in rows)
    return f'''
  <aside class="week" aria-labelledby="week-h">
    <h2 id="week-h">앞선 일주일 화제</h2>
    <ol>{lis}
    </ol>
  </aside>'''


# --------------------------------------------------------------------------
# 공통 틀
# --------------------------------------------------------------------------
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Crect width='32' height='32' rx='7' fill='%2318181b'/%3E%3Crect x='7' y='8' width='10' height='16' rx='1.5' fill='%23fff'/%3E"
           "%3Cpath d='M21 9.5h4M21 16h4M21 22.5h4' stroke='%23fff' stroke-width='2.6' stroke-linecap='round'/%3E%3C/svg%3E")

# 첫 칠 전에: 화면 모드(저장된 선택 > 시스템 설정) · '자바스크립트 됨' 표시(깜빡임 방지)
THEME_BOOT = """<script>(function(){var r=document.documentElement;r.className+=' js';try{var t=localStorage.getItem('aibrief-theme');if(t!=='dark'&&t!=='light'){t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}r.setAttribute('data-theme',t);}catch(e){}})();</script>"""

BRAND_MARK = ('<svg class="brand-mark" viewBox="0 0 32 32" aria-hidden="true" focusable="false">'
              '<rect class="bm-bg" width="32" height="32" rx="7"/><rect class="bm-fg" x="7" y="8" width="10" height="16" rx="1.5"/>'
              '<path class="bm-ln" d="M21 9.5h4M21 16h4M21 22.5h4"/></svg>')

FONT_CSS = "https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"


def head(title, root, description, path=""):
    """path: 사이트 뿌리 기준 이 쪽의 주소(대표 주소 · 공유 카드용)."""
    url = SITE_URL + path
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}" />
<link rel="canonical" href="{esc(url)}" />
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)" />
<meta name="theme-color" content="#131316" media="(prefers-color-scheme: dark)" />
<meta property="og:type" content="{"website" if not path.startswith("issues/") else "article"}" />
<meta property="og:site_name" content="{esc(SITE_TITLE)}" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:title" content="{esc(title)}" />
<meta property="og:description" content="{esc(description)}" />
<meta property="og:url" content="{esc(url)}" />
<meta property="og:image" content="{SITE_URL}assets/og.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" href="{FAVICON}" />
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png" />
<link rel="alternate" type="application/atom+xml" title="{esc(SITE_TITLE)}" href="{root}{FEED_PATH}" />
{THEME_BOOT}
<link rel="stylesheet" href="{root}assets/style.css?v={ASSET_VERSION}" />
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin />
<link rel="stylesheet" href="{FONT_CSS}" media="print" onload="this.media='all'" />
<noscript><link rel="stylesheet" href="{FONT_CSS}" /></noscript>
<script src="{root}assets/site.js?v={ASSET_VERSION}" defer></script>
</head>'''


def topbar(root, current, placeholder, scope="issue", stamp=""):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == current else ""
        return f'<a href="{root}{href}"{cur}>{label}</a>'
    data = (f' data-scope="archive" data-index="{root}{INDEX_PATH}?v={esc(stamp)}"' if scope == "archive"
            else f' data-scope="issue" data-archive="{root}archive.html"')
    return f'''
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{root}index.html">{BRAND_MARK}<span translate="no">{esc(SITE_TITLE)}</span></a>
    <nav class="topnav" aria-label="사이트">
      {nav("index.html", "최신 호", "latest")}
      {nav("archive.html", "지난 호", "archive")}
    </nav>
    <div class="tools" role="search">
      <label class="search">
        {I_SEARCH}
        <span class="sr-only">검색</span>
        <input id="siteSearch" type="search" name="q" placeholder="{esc(placeholder)}" autocomplete="off" spellcheck="false" enterkeyhint="search"{data} />
        <kbd class="kbd" aria-hidden="true">/</kbd>
      </label>
      <button class="tr-btn" id="trToggle" type="button" aria-pressed="false">{I_LANG}<span>영어 글 번역</span></button>
    </div>
    <button class="icon-btn" id="darkToggle" type="button" aria-pressed="false">{I_MOON}{I_SUN}<span class="tb-label sr-only">어둡게</span></button>
  </div>
  <div class="view-line"><p class="view-status" id="viewStatus" role="status" aria-live="polite"></p></div>
  <div id="gt-mount" class="gt" hidden></div>
</header>'''


def footer(root, extra_links=""):
    return f'''
<footer class="site-foot">
  <div class="foot-in">
    <p>HackerNews, arXiv, GitHub에 올라온 AI 소식을 하루 한 번 자동으로 모읍니다. 한국어 문장은 AI 모델이 쓴 요약이라 원문과 다를 수 있습니다. 추천과 댓글 수는 모은 때를 기준으로 적었습니다.</p>
    <p class="foot-links">{extra_links}<a href="{root}archive.html">지난 호</a><a href="{root}{FEED_PATH}">{I_RSS}RSS 피드</a><a href="{REPO_URL}" target="_blank" rel="noopener">소스 코드{NEW_TAB}</a></p>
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


def strip_window(d, issues):
    """날짜 띠에 놓을 호: 이 호 앞뒤로 셋씩(끝에서는 한쪽으로 밀어 일곱 칸을 채운다). 오래된 순."""
    asc = sorted(issues, key=lambda x: x["date"])
    idx = next((i for i, x in enumerate(asc) if x["date"] == d["date"]), None)
    if idx is None:
        return [], set()
    hi = min(len(asc) - 1, max(0, idx - 3) + 6)
    lo = max(0, hi - 6)
    win = asc[lo:hi + 1]
    # 좁은 화면에선 이 호에서 가장 먼 두 칸을 숨긴다
    far = set()
    if len(win) > 5:
        order = sorted(range(lo, hi + 1), key=lambda i: (-abs(i - idx), i))
        far = {asc[i]["date"] for i in order[:len(win) - 5]}
    return win, far


def strip_marks(seq, cur):
    """칸 앞에 놓을 표시: 달이 바뀌면 ('m', '11월'), 같은 달인데 날짜가 건너뛰면 ('g', 빠진 날 수)."""
    marks, prev = {}, None
    for x in seq:
        dt = date_of(x)
        if prev is None:
            mark = ("m", f"{dt.month}월") if (dt.year, dt.month) != (cur.year, cur.month) else None
        elif (dt.year, dt.month) != (prev.year, prev.month):
            mark = ("m", f"{dt.month}월")
        elif (dt - prev).days > 1:
            mark = ("g", (dt - prev).days - 1)
        else:
            mark = None
        marks[x["date"]] = mark
        prev = dt
    return marks


def day_strip(d, issues, root, nums):
    """날짜 띠: 발행된 호만 놓는다. 달이 바뀌는 자리엔 달 이름, 발행을 건너뛴 자리엔 가는 금."""
    win, far = strip_window(d, issues)
    cur = date_of(d)
    wide = strip_marks(win, cur)
    narrow = strip_marks([x for x in win if x["date"] not in far], cur)

    def mark_html(mark, cls):
        if not mark:
            return ""
        if mark[0] == "m":
            return f'<span class="day-mk is-m{cls}" aria-hidden="true">{esc(mark[1])}</span>'
        return f'<span class="day-mk is-g{cls}" aria-hidden="true" title="이 사이 {mark[1]}일은 발행하지 않았습니다"></span>'

    cells = []
    for x in win:
        iso, day = x["date"], date_of(x)
        w, n = wide.get(iso), narrow.get(iso)
        marks = mark_html(w, "") if w == n else mark_html(w, " mk-w") + mark_html(n, " mk-n")
        inner = f'<span class="day-wd">{WD1[day.weekday()]}</span><span class="day-n tnum">{day.day}</span>'
        label = f'{esc(ko_date(day, False))} {WEEKDAYS[day.weekday()]}'
        if day == cur:
            a = (f'<a class="day is-current" href="{root}issues/{iso}.html" aria-current="page" '
                 f'aria-label="{label}, 지금 보는 호">{inner}</a>')
        else:
            a = f'<a class="day" href="{root}issues/{iso}.html" aria-label="{label}, 제{nums[iso]}호">{inner}</a>'
        cells.append(f'<li{" class=is-far" if iso in far else ""}>{marks}{a}</li>')
    older, newer = neighbours(d, issues)

    def arrow(x, rel, label, ico):
        if x:
            return (f'<a class="day-arrow" rel="{rel}" href="{root}issues/{esc(x["date"])}.html" '
                    f'aria-label="{label} {esc(ko_date(date_of(x), False))}" title="{label}">{ico}</a>')
        return f'<span class="day-arrow is-off" aria-hidden="true">{ico}</span>'
    has_m = any(m and m[0] == "m" for m in list(wide.values()) + list(narrow.values()))
    return f'''<nav class="days{" has-m" if has_m else ""}" aria-label="앞뒤 호">
      {arrow(older, "prev", "이전 호", I_LEFT)}
      <ol class="day-list">{"".join(cells)}</ol>
      {arrow(newer, "next", "다음 호", I_RIGHT)}
    </nav>'''


def issue_head(d, issues, root, nums, intro=False):
    dt = date_of(d)
    intro_html = f'<span class="issue-intro">{esc(SITE_INTRO)}</span>' if intro else ""
    stale = f'\n    <p class="stale" id="staleNote" data-date="{esc(d["date"])}" role="status" hidden></p>' if intro else ""
    return f'''
  <header class="issue-head">
    <div class="issue-title">
      <h1>{dt.month}월 {dt.day}일 {WEEKDAYS[dt.weekday()]}</h1>
      <p class="issue-meta"><span>{dt.year}년 제{nums.get(d["date"], "")}호</span>{intro_html}</p>
    </div>
    {day_strip(d, issues, root, nums) if issues else ""}{stale}
  </header>'''


def sec_tabs(d):
    c = counts_of(d)
    zero = ' class="is-zero"'
    links = "".join(
        f'<a href="#{k}" data-spy="{k}"{zero if not c[k] else ""}>{esc(SECTION_SHORT[k])}'
        f'<span class="n tnum">{c[k]}</span></a>'
        for k in SECTION_ORDER
    )
    return f'<nav class="sec-tabs" aria-label="섹션 바로가기">{links}</nav>'


def issue_pager(d, issues, root, nums):
    older, newer = neighbours(d, issues)
    if older is None and newer is None and not issues:
        return ""

    def card(x, rel, label):
        lead = lead_of(x)
        lead_html = f'<span class="pg-t" {lang_attrs(lead)}>{esc(lead)}</span>' if lead else ""
        return (f'<a class="pg" rel="{rel}" href="{root}issues/{esc(x["date"])}.html">'
                f'<span class="pg-k">{label}</span><span class="pg-d">{esc(ko_date(date_of(x), False))} {WEEKDAYS[date_of(x).weekday()]}</span>'
                f'{lead_html}</a>')
    parts = [card(older, "prev", "이전 호")] if older else []
    if newer:
        parts.append(card(newer, "next", "다음 호"))
    parts.append(f'<a class="pg" href="{root}archive.html"><span class="pg-k">지난 호 전체</span>'
                 f'<span class="pg-d">1호부터 {len(issues)}호까지</span><span class="pg-t">날짜, 회사, 주제로 찾기</span></a>')
    return f'<nav class="pager" aria-label="다른 호">{"".join(parts)}</nav>'


def topics_line(d):
    topics = ", ".join(esc(ko_topic(t, d)) for t in d.get("topics", []))
    return f'<p class="topics">이 호를 모을 때 살펴본 주제: {topics}</p>' if topics else ""


def no_hits(msg):
    return f'<p class="no-hits" id="noHits" hidden>{esc(msg)}</p>'


def issue_main(d, issues, root, nums, msg, intro=False):
    news, shown = render_news(d, root)
    return f'''
<main id="contents" class="wrap">
  {issue_head(d, issues, root, nums, intro)}
  {sec_tabs(d)}
  <p class="search-status" id="searchStatus" role="status" aria-live="polite"></p>
  {no_hits(msg)}
  <div class="top-row">{news}{render_week(d, root, shown)}
  </div>
  <div class="two-col">{render_section(d, "papers", root)}{render_section(d, "tools", root)}
  </div>
  {issue_pager(d, issues, root, nums)}
  {topics_line(d)}
</main>'''


def issue_desc(d):
    dt = date_of(d)
    c = counts_of(d)
    lead = lead_of(d) if d.get("trending") else ""
    tail = f"HackerNews 소식 {c['trending']}건, arXiv 논문 {c['papers']}건, GitHub 오픈소스 {c['tools']}건."
    return f"{ko_date(dt)} {WEEKDAYS[dt.weekday()]} 호. " + (f"{lead}. " if lead else "") + tail


def render_issue(d, issues, nums):
    root = "../"
    dt = date_of(d)
    is_latest = bool(issues) and issues[0]["date"] == d["date"]
    title = f"{ko_date(dt, False)} {WEEKDAYS[dt.weekday()]} · 제{nums.get(d['date'], '')}호 — {SITE_TITLE}"
    return f'''{head(title, root, issue_desc(d), f"issues/{d['date']}.html")}
<body class="page-issue">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar(root, "latest" if is_latest else "", "이 호에서 찾기")}
{issue_main(d, issues, root, nums, "이 호에는 검색어와 맞는 글이 없습니다.")}
{footer(root)}
</body>
</html>
'''


def day_stories(d):
    """지난 호 목록에 보일 그날의 소식: 새로 실린 것을 추천(그 뒤 호까지 센 가장 큰 값) 많은 순으로.
    새 소식이 없던 날은 앞선 호에서 이어진 소식. → ([(글, 추천)], 새 소식인지)"""
    fresh, old = split_items(d, "trending")

    def peak(it):
        return max([points_of(x) for _, _, x in STORY_LOG.get(norm_url(it.get("url")), [])] or [points_of(it)])
    rows = [(it, peak(it)) for _, it, _ in fresh or old]
    return sorted(rows, key=lambda r: -r[1]), bool(fresh)


def lead_of(d):
    """그 호를 대표하는 한 줄."""
    rows, _ = day_stories(d)
    if rows:
        return headline(rows[0][0])
    for key in ("papers", "tools"):
        for it in d.get(key) or []:
            title = str(it.get("title") or "")
            if key == "tools" and it.get("desc"):  # 저장소 이름만으로는 무슨 글인지 알 수 없다
                return f'{title.split("/")[-1]}: {tidy_excerpt(it.get("desc"), 120)}'
            return title
    return ""


def month_top(items):
    """그 달 소식 가운데 추천이 가장 많은 셋이 실린 날 → {날짜: 순위}. 열 호가 안 되는 달은 매기지 않는다."""
    if len(items) < 10:
        return {}
    best = []
    for d in items:
        rows, fresh = day_stories(d)
        if fresh and rows and rows[0][1]:
            best.append((rows[0][1], d["date"]))
    best.sort(key=lambda x: (-x[0], x[1]))
    return {date: i + 1 for i, (_, date) in enumerate(best[:3])}


def archive_row(d, root, nums, rank=None):
    dt = date_of(d)
    rows, fresh = day_stories(d)
    lead = headline(rows[0][0]) if rows else lead_of(d)
    second = headline(rows[1][0]) if len(rows) > 1 and fresh else ""
    pts = rows[0][1] if rows and fresh else 0
    second_html = f'<span class="arc-second" {lang_attrs(second)}>{esc(second)}</span>' if second else ""
    if rows and not fresh:
        second_html = '<span class="arc-second">새 소식 없이 앞선 호에서 이어진 글</span>'
    rank_html = f'<b class="arc-rank">이달 {rank}위</b>' if rank else ""
    pts_html = f'<span>추천 <span class="tnum">{esc(fmt_num(pts))}</span></span>' if pts else ""
    return f'''
      <li class="arc-row{" is-top" if rank else ""}{"" if fresh or not rows else " is-cont"}" data-search-item="{esc(d["date"])} {dt.month}.{dt.day:02d} {dt.month}.{dt.day} {dt.month}/{dt.day} {dt.month}월 {dt.day}일 제{nums.get(d["date"], "")}호">
        <a href="{root}issues/{esc(d["date"])}.html">
          <span class="arc-date"><span class="tnum">{dt.day}일</span> <span class="arc-wd">{WD1[dt.weekday()]}</span></span>
          <span class="arc-body"><span class="arc-lead" {lang_attrs(lead) if lead else ""}>{esc(lead) or "수집된 글 없음"}</span>{second_html}</span>
          <span class="arc-side">{rank_html}{pts_html}</span>
        </a>
      </li>'''


def render_index(issues, nums):
    title = f"{SITE_TITLE} — {SITE_TAGLINE}"
    if not issues:
        return f'''{head(title, "", SITE_INTRO)}
<body class="page-issue">
{topbar("", "latest", "찾기")}
<main id="contents" class="wrap">
  <header class="issue-head"><div class="issue-title"><h1>아직 발행된 호가 없습니다</h1><p class="issue-meta">{esc(SITE_INTRO)}</p></div></header>
</main>
{footer("")}
</body>
</html>
'''
    latest = issues[0]
    permalink = f'<a href="issues/{esc(latest["date"])}.html">이 호의 고정 주소</a>'
    return f'''{head(title, "", f"{SITE_INTRO} 최신 호: {issue_desc(latest)}")}
<body class="page-issue">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar("", "latest", "이 호에서 찾기")}
{issue_main(latest, issues, "", nums, "이 호에는 검색어와 맞는 글이 없습니다.", intro=True)}
{footer("", permalink)}
</body>
</html>
'''


# 달력 농도: 그날 새로 실린 글 수(앞선 호에 없던 글). 구간은 지금까지의 분포(대략 다섯 토막)에 맞췄다.
HEAT_STEPS = (1, 9, 12, 17)


def heat_level(n):
    """새 글 수 → 달력 칸 농도(0~4)."""
    return sum(1 for s in HEAT_STEPS if n >= s)


def month_calendar(y, m, by_date, root, nums, inline=False):
    first = datetime.date(y, m, 1)
    nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
    lead = (first.weekday() + 1) % 7  # 일요일 시작
    cells = ['<li class="cal-pad" aria-hidden="true"></li>'] * lead
    day = first
    while day < nxt:
        iso = day.isoformat()
        x = by_date.get(iso)
        if x:
            n = new_count(x)
            cells.append(f'<li><a class="cal-d lv{heat_level(n)}" href="{root}issues/{iso}.html" '
                         f'aria-label="{m}월 {day.day}일 제{nums[iso]}호, 새 글 {n}건" '
                         f'title="{m}월 {day.day}일 · 새 글 {n}건"><span class="tnum">{day.day}</span></a></li>')
        else:
            cells.append(f'<li><span class="cal-d is-empty" aria-hidden="true"><span class="tnum">{day.day}</span></span></li>')
        day += datetime.timedelta(days=1)
    wds = "".join(f"<span>{w}</span>" for w in "일월화수목금토")
    if inline:  # 좁은 화면: 월별 목록 머리에 놓는 달력(옆 달력과 같은 내용이라 제목은 달지 않는다)
        return f'''
    <div class="cal cal-inline">
      <div class="cal-wd" aria-hidden="true">{wds}</div>
      <ol class="cal-grid" aria-label="{y}년 {m}월 발행 달력">{"".join(cells)}</ol>
    </div>'''
    return f'''
      <section class="cal" aria-labelledby="cal-{y}-{m:02d}">
        <h3 id="cal-{y}-{m:02d}"><a href="#m-{y}-{m:02d}">{y}년 {m}월</a></h3>
        <div class="cal-wd" aria-hidden="true">{wds}</div>
        <ol class="cal-grid">{"".join(cells)}</ol>
      </section>'''


def cal_legend():
    return ('<div class="cal-legend"><span class="lg-h">그날 새로 실린 글</span><span>0건</span>'
            '<span class="lg-scale" aria-hidden="true">'
            + "".join(f'<i class="cal-sw lv{k}"></i>' for k in range(5))
            + f'</span><span>{HEAT_STEPS[-1]}건 이상</span></div>')


def finder(rows):
    """회사 · 주제 바로가기. 숫자는 눌렀을 때 나오는 글 수와 같다(search_index 와 같은 규칙으로 센다)."""
    def group(label, words):
        links = "".join(f'<a href="?q={quote(w)}" data-q="{esc(w)}">{esc(w)}<span class="n tnum">{n}</span></a>'
                        for w, n in words)
        return f'<div class="find-g"><span class="find-h">{label}</span><div class="find-l">{links}</div></div>' if words else ""
    names = [(n, sum(1 for r in rows if query_hits(n, r))) for n, _, _ in NAMES]
    topics = [(t, sum(1 for r in rows if query_hits(t, r))) for t, _ in TOPICS]

    def ranked(words):
        return sorted([w for w in words if w[1] >= 3], key=lambda w: -w[1])
    return (f'<nav class="finder" aria-label="회사와 주제로 찾기">{group("회사", ranked(names))}'
            f'{group("주제", ranked(topics))}</nav>')


def render_archive(issues, nums):
    months = {}
    for d in issues:
        dt = date_of(d)
        months.setdefault((dt.year, dt.month), []).append(d)
    by_date = {d["date"]: d for d in issues}
    blocks = []
    for (y, m), items in months.items():
        top = month_top(items)
        rows = "".join(archive_row(d, "", nums, top.get(d["date"])) for d in items)
        inline_cal = month_calendar(y, m, by_date, "", nums, inline=True) if len(items) >= 4 else ""
        blocks.append(f'''
  <section class="sec month" id="m-{y}-{m:02d}" aria-labelledby="m-{y}-{m:02d}-h" data-search-group>
    <header class="sec-head">
      <h2 id="m-{y}-{m:02d}-h">{y}년 {m}월</h2>
      <p class="sec-src"><span class="tnum">{len(items)}</span>호</p>
    </header>{inline_cal}
    <ol class="arc-list">{rows}
    </ol>
  </section>''')
    month_nav = "".join(
        f'<a href="#m-{y}-{m:02d}">{y % 100:02d}년 {m}월<span class="n tnum">{len(v)}</span></a>'
        for (y, m), v in months.items()
    )
    cals = "".join(month_calendar(y, m, by_date, "", nums) for (y, m) in months)
    first = date_of(issues[-1]) if issues else None
    since = f"{ko_date(first)}부터 {len(issues)}호를 냈습니다." if first else ""
    stamp = f"{issues[0]['date']}-{len(issues)}-{ASSET_VERSION}" if issues else "0"
    body = "".join(blocks) or '<p class="sec-empty">아직 발행된 호가 없습니다.</p>'
    desc = f"{SITE_TITLE} 지난 호 {len(issues)}개. 날짜로 고르거나 회사, 주제, 낱말로 지난 글을 찾을 수 있습니다."
    return f'''{head(f"지난 호 — {SITE_TITLE}", "", desc, "archive.html")}
<body class="page-archive">
<a class="skip" href="#contents">본문으로 건너뛰기</a>
{topbar("", "archive", "지난 글 전체에서 찾기", "archive", stamp)}
<main id="contents" class="wrap arc-layout">
  <div class="arc-main">
  <header class="issue-head">
    <div class="issue-title">
      <h1>지난 호</h1>
      <p class="issue-meta"><span>{esc(since)}</span></p>
    </div>
  </header>
  {finder(search_index(issues)["items"])}
  <p class="search-status" id="searchStatus" role="status" aria-live="polite"></p>
  {no_hits("검색어와 맞는 글이나 호가 없습니다. 낱말을 줄이거나 바꿔서 찾아보세요.")}
  <section class="sec results" id="results" aria-labelledby="results-h" hidden>
    <h2 class="sr-only" id="results-h">찾은 글</h2>
    <ol class="items" id="resultsList"></ol>
    <button class="more-btn" id="resultsMore" type="button" hidden>더 보기</button>
  </section>
  <nav class="month-nav" aria-label="월별 바로가기">{month_nav}</nav>
  <div class="cal-key">{cal_legend()}</div>
  {body}
  </div>
  <aside class="rail">
    <nav aria-labelledby="cal-h">
      <h2 class="rail-h" id="cal-h">발행 달력</h2>
      {cal_legend()}
      {cals}
    </nav>
  </aside>
</main>
{footer("")}
</body>
</html>
'''


def query_hits(q, row):
    """site.js 의 지난 호 검색과 같은 규칙: 회사 이름이면 그 이름의 정규식, 아니면 낱말이 모두 든 글."""
    hay = " ".join([row[3], row[4], row[5], row[8]]).lower()
    for label, words, rx in NAMES:
        if q.lower() in words:
            return bool(re.search(rx, hay))
    return all(t in hay for t in q.lower().split())


def search_index(issues):
    """지난 호 전체 검색용 색인. 같은 글은 처음 실린 호 한 번만 담는다.
    한 줄 = [날짜, 섹션 번호, 그 호 안 순번, 제목, 한국어 요약, 설명, 주소, 실린 호 수, 주제]"""
    rows, seen = [], set()
    for d in sorted(issues, key=lambda x: x["date"]):
        for si, key in enumerate(SECTION_ORDER):
            for i, it in enumerate(d.get(key) or []):
                u = norm_url(it.get("url"))
                if u in seen:
                    continue
                seen.add(u)
                ko = ""
                if key == "trending":  # 처음 실린 날 요약이 없었으면 뒤 호의 요약을 쓴다
                    ko = ko_summary(it) or next((ko_summary(x) for _, _, x in STORY_LOG.get(u, []) if ko_summary(x)), "")
                desc = "" if ko else tidy_excerpt(it.get("desc"), 200)
                url = it.get("url") or ""
                ax = arxiv_links(url)
                rows.append([d["date"], si, i + 1, str(it.get("title") or ""), ko, desc,
                             ax[1] if ax else url, SEEN_IN.get(u, 1), " ".join(topics_of(key, it))])
    rows.sort(key=lambda r: r[0], reverse=True)  # 최신순, 같은 호 안에서는 실린 순서대로
    return {"sections": [SECTION_SHORT[k] for k in SECTION_ORDER],
            "names": [[label, words, rx, _name_words(rx)] for label, words, rx in NAMES], "items": rows}


def feed_time(d):
    try:
        t = datetime.datetime.fromisoformat(str(d.get("generated_at")))
        if t.tzinfo:
            return t.isoformat(timespec="seconds")
    except Exception:
        pass
    return f'{d["date"]}T07:30:00+09:00'


def render_feed(issues, nums):
    """최근 호 Atom 피드. 한 호 = 한 항목, 본문은 섹션별 제목 목록(트렌딩은 한국어 요약 포함)."""
    entries = []
    for d in issues[:FEED_ISSUES]:
        dt = date_of(d)
        url = f"{SITE_URL}issues/{d['date']}.html"
        parts = []
        for key in SECTION_ORDER:
            items = d.get(key) or []
            if not items:
                continue
            lis = []
            for it in items:
                ax = arxiv_links(it.get("url"))
                href = ax[1] if ax else it.get("url")
                ko = ko_summary(it) if key == "trending" else ""
                tail = f" — {esc(ko)}" if ko else ""
                lis.append(f'<li><a href="{esc(href)}">{esc(it.get("title"))}</a>{tail}</li>')
            parts.append(f"<h3>{esc(SECTIONS[key][0])}</h3><ul>{''.join(lis)}</ul>")
        title = f"{ko_date(dt)} {WEEKDAYS[dt.weekday()]} · 제{nums.get(d['date'], '')}호"
        entries.append(f'''  <entry>
    <id>{esc(url)}</id>
    <title>{esc(title)}</title>
    <link rel="alternate" type="text/html" href="{esc(url)}" />
    <updated>{feed_time(d)}</updated>
    <summary>{esc(lead_of(d))}</summary>
    <content type="html">{esc("".join(parts))}</content>
  </entry>''')
    updated = feed_time(issues[0]) if issues else "1970-01-01T00:00:00+00:00"
    return f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="ko">
  <id>{SITE_URL}</id>
  <title>{esc(SITE_TITLE)}</title>
  <subtitle>{esc(SITE_TAGLINE)}</subtitle>
  <link rel="self" type="application/atom+xml" href="{SITE_URL}{FEED_PATH}" />
  <link rel="alternate" type="text/html" href="{SITE_URL}" />
  <updated>{updated}</updated>
  <author><name>{esc(SITE_TITLE)}</name></author>
{chr(10).join(entries)}
</feed>
'''


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    issues = load_all_data()
    nums = issue_numbers(issues)
    index_seen(issues)

    for d in issues:
        write(os.path.join("issues", f"{d['date']}.html"), render_issue(d, issues, nums))
    write("index.html", render_index(issues, nums))
    write("archive.html", render_archive(issues, nums))
    write(INDEX_PATH, json.dumps(search_index(issues), ensure_ascii=False, separators=(",", ":")))
    write(FEED_PATH, render_feed(issues, nums))

    print(f"[build] 완료 — 호 {len(issues)}개, index/archive/issues/검색 색인/피드 생성")


if __name__ == "__main__":
    main()
