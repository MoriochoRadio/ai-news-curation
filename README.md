<img src="docs/readme/banner.png" width="100%" alt="The AI Brief — 하루 한 호, 한국어로 읽는 AI 소식. 1인 개인 프로젝트, AI 코딩 도구로 만든 자동 발행 사이트, 2026.06 ~ 12. 85호 발행(그중 83호는 09-30 이후), 09-30 ~ 12-23의 85일 중 83일 발행, 지난 글 867건을 회사 · 주제 · 낱말로 검색. 오른쪽은 12월 22일 호 화면">

<div align="center">

[![Daily AI Curation](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml/badge.svg)](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml) ![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-매일_예약_실행-2088FF?logo=githubactions&logoColor=white) ![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-정적_사이트-222222?logo=githubpages&logoColor=white) ![OpenRouter](https://img.shields.io/badge/OpenRouter-무료_모델_요약-6467F2)

**바로 보기 → [moriochoradio.github.io/ai-news-curation](https://moriochoradio.github.io/ai-news-curation/)**

**한국어** | [English](README.en.md)

</div>

> [!IMPORTANT]
> AI 코딩 도구(Claude)로 만든 개인 자동화 프로젝트입니다. 실린 글은 HackerNews · arXiv · GitHub에서 자동으로 모은 것이고, 한국어 문장은 AI 모델이 쓴 요약이라 원문과 다를 수 있습니다. 내가 한 일과 AI가 한 일은 [아래](#ai와-나눈-일)에 나눠 적었습니다.

## 한눈에 보기

<table>
<tr><th width="110" align="left">기획 의도</th><td>HackerNews · arXiv · GitHub에 흩어진 AI 소식을 하루 한 번 모아, 서버와 유료 키 없이 한국어 한 줄로 읽게 하자</td></tr>
<tr><th align="left">기간 · 인원</th><td>2026.06 ~ 12 · 1인 · 개인 프로젝트 (예약 실행으로 매일 발행, 2026-12-23 호까지 확인)</td></tr>
<tr><th align="left">기술</th><td>Python 3.11 (표준 라이브러리 + PyYAML) · GitHub Actions · GitHub Pages · OpenRouter 무료 모델 · HTML · CSS · JavaScript (프레임워크 없음)</td></tr>
<tr><th align="left">내 역할</th><td><b>주제와 요구사항을 정하고, AI 코딩 도구(Claude)가 만든 코드를 실행해 확인한 뒤 반영 · API 키 등록과 GitHub Pages 배포 설정</b></td></tr>
<tr><th align="left">주요 결과</th><td><b>85호</b> 발행 (지금 형식의 날짜별 파일 기준, 2026-06-13 ~ 12-23, 그중 83호는 발행이 끊긴 원인을 고친 09-30 이후)<br>09-30 ~ 12-23의 85일 가운데 <b>83일</b> 발행<br>지난 글 <b>867건</b>을 회사 · 주제 · 낱말로 검색, 자동 테스트 38개 통과</td></tr>
</table>

<p align="center">
<a href="#1-왜-만들었나">왜 만들었나</a> ·
<a href="#2-무엇을-하나">무엇을 하나</a> ·
<a href="#3-어떻게-만들었나">어떻게 만들었나</a> ·
<a href="#4-결과와-한계">결과와 한계</a> ·
<a href="#5-리뷰">리뷰</a> ·
<a href="#코드와-실행">코드와 실행</a>
</p>

## 1. 왜 만들었나

AI 소식은 커뮤니티(HackerNews), 논문(arXiv), 오픈소스(GitHub)에 따로 올라오고 대부분 영어입니다. 처음에는 크레딧을 쓰는 검색 서비스로 모았는데, 크레딧이 떨어진 날에는 빈 호가 나갔습니다(옛 형식 23호 중 16호).

| 문제 | 지금은 | 이 프로젝트는 |
|---|---|---|
| **흩어진&nbsp;출처** | 소식 · 논문 · 오픈소스를 세 곳에서 따로 찾아봄 | 세 곳을 하루 한 번 모아 한 호로 묶고, 앞선 호에 이미 실린 글은 새 글과 나눠 보여 줌 |
| **영어&nbsp;제목** | 제목만 봐서는 무슨 일인지 바로 알기 어려움 | 추천 많은 소식 5건까지 한국어 한 줄 요약을 제목 자리에 두고, 원제목은 그 아래에 둠 |
| **끊기는&nbsp;자동화** | 크레딧제 서비스가 멈추면 빈 호가 나가고, 고정한 모델 하나가 사라지면 요약이 끊김 | 키 없이 쓸 수 있는 공개 API 세 곳으로 모으고, 요약이 실패해도 원문 제목으로 발행 |

## 2. 무엇을 하나

매일 한 번 세 곳에서 AI 관련 글을 모아 하루치 JSON으로 저장하고, 그 파일들로 그날의 호 · 지난 호 목록 · 검색 색인 · 피드를 만들어 GitHub Pages에 올립니다.

<img src="docs/readme/screens.png" width="100%" alt="배포된 사이트의 휴대폰 화면 세 장(2026-12-24 캡처). 1번 하루치 호: 12월 22일 화요일 제84호. 주요 소식의 제목 자리에 한국어 한 줄 요약이 놓이고 그 아래에 영어 원제목과 추천 190 · 댓글 135, 이어서 지난 호의 OpenAI 소식이 날짜와 함께 붙는다. 2번 지난 호: 2026년 6월 13일부터 85호, 회사와 주제 바로가기(Anthropic 45, Google 23, OpenAI 15, 성능 평가 95, 멀티모달 93 등), 그날 새로 실린 글 수로 칠한 12월 발행 달력. 3번 지난 글 검색: 구글로 찾으면 23건이 나오고 한국어 요약의 구글과 원제목의 Google이 함께 칠해진다">

| 쓰는 사람 | 할 수 있는 일 |
|---|---|
| **그날 소식을 훑는 사람** | 한국어 한 줄로 주요 소식을 읽고, 같은 회사의 앞선 소식과 앞선 일주일 화제 5건을 이어 봄. 논문은 제목과 주제를 먼저 보고 초록은 눌러서 폄 |
| **지난 글을 찾는 사람** | 발행 달력, 회사 8곳 · 주제 10개 바로가기, 전체 검색으로 찾음 ("구글"로 찾아도 Google 글이 나옴) |
| **구독하는 사람** | RSS 리더에서 피드(`assets/feed.xml`, Atom 형식)로 최근 20호를 받아 봄 |

## 3. 어떻게 만들었나

수집(`curate.py`)과 화면 만들기(`build.py`)를 나눴습니다. 하루치 JSON이 원본으로 남아서, 화면 틀을 바꾸면 다음 빌드에서 지난 호 전체가 새 틀로 다시 만들어집니다(12월에 화면을 세 번 바꿨습니다).

```mermaid
flowchart LR
    S[주제 · 키 · 배포 설정<br/>config.yaml · Secrets · Pages] --> A[예약 실행<br/>GitHub Actions 매일]
    A --> B[수집<br/>HackerNews · arXiv · GitHub]
    B --> C[한국어 한 줄 요약<br/>OpenRouter 무료 모델]
    C --> D[하루치 원본<br/>날짜별 JSON]
    D --> E[정적 빌드<br/>호 · 지난 호 · 검색 색인 · 피드]
    E --> F[커밋 · push<br/>GitHub Pages 배포]
    F --> H[상태 점검 health<br/>사람이 볼 일만 실패]
    H -.-> R[결과 확인<br/>고친 코드 반영]
    classDef mine fill:#FFFFFF,stroke:#C8322B,stroke-width:3px,color:#C8322B
    classDef plain fill:#FFFFFF,stroke:#9AA0A8,stroke-width:1px,color:#2B3038
    class S,R mine
    class A,B,C,D,E,F,H plain
```

<p align="center"><sub>빨간 굵은 테두리 = 내가 정하고 확인하는 부분 · 회색 = AI 코딩 도구로 만든 자동 단계</sub></p>

### AI와 나눈 일

| | 맡은 일 |
|---|---|
| **AI&nbsp;코딩&nbsp;도구** | 수집기 · 빌드 스크립트 · 화면(CSS · JavaScript) · 워크플로 · 테스트 38개 작성, 고장 원인 정리와 수리. 지금 코드(스크립트 · 테스트 · 화면 · 워크플로 · 설정) 3,551줄 중 3,086줄(87%)이 `Co-Authored-By: Claude`가 붙은 커밋에서 마지막으로 바뀐 줄이고, 나머지 465줄은 도구 표기가 없는 2026-06 ~ 07 커밋에서 온 줄입니다 (git blame, 2026-12-24) |
| **나** | 주제와 요구사항을 정함, AI가 만든 코드를 실행해 확인한 뒤 내 계정으로 반영, OpenRouter 키 등록과 GitHub Pages 배포 설정 |

<img src="docs/readme/recovery.png" width="100%" alt="고치기 전(2026-07-09 ~ 09-29): 예약 실행 83회가 모두 성공으로 끝났지만, 커밋만 하고 push하지 않아 저장소에 남은 호는 0개. 고친 뒤(2026-09-30 ~ 12-23) 워크플로가 매일 하는 순서: 수집 · 빌드(한 건도 못 모으면 그 자리에서 실패), 커밋 · push(실패하면 3번까지 다시 시도), Pages 배포(그날 호를 사이트에 올림), health 점검(사람이 볼 일만 실패로 알림). 결과는 85일 중 83일 발행, 10-01부터의 예약 실행 84회 중 82회 성공">

<p align="center"><sub>실행 횟수는 GitHub Actions 기록, 발행한 날은 <code>data/</code>의 날짜별 파일로 셌습니다 (2026-12-24).</sub></p>

<table>
<tr><th width="70" align="left">상황</th><td>2026-07-09 ~ 09-29의 예약 실행 83회가 모두 성공으로 끝났는데, 저장소에 남은 호는 하나도 없었습니다. 워크플로가 커밋만 하고 push하지 않아 전날 호의 주소가 열리지 않았고, 고정해 둔 무료 요약 모델도 사라져 요약이 0건이었습니다.</td></tr>
<tr><th align="left">한 일</th><td>Claude와 함께 만든 수정(커밋 <code>012463f</code>)으로 재시도하는 push 단계를 넣고, 요약 모델은 실행 때마다 공개 목록에서 고르게 바꿨습니다. 키 거부 · 요약 3회 연속 0건 · 소스 7회 연속 0건 · push 실패일 때만 실패하는 <code>health</code> 작업을 맨 뒤에 붙였습니다.</td></tr>
<tr><th align="left">결과</th><td>09-30부터 12-23까지 <b>85일 중 83일</b> 호가 저장소에 남았습니다. 11-16에 겹친 실행으로 push가 실패하자 <code>health</code>가 실패로 알렸고, 같은 날 고쳤습니다.</td></tr>
</table>

## 4. 결과와 한계

| 항목 | 결과 |
|---|---|
| 발행 | **85호** (2026-06-13 ~ 12-23, 지금 형식인 `data/`의 날짜별 파일 기준), 그중 83호가 09-30 이후. 옛 형식 마크다운 호 23개는 06-13 하나만 지금 형식으로 옮겨 이 수에 들어 있고, 나머지 22개는 세지 않음. 09-30 ~ 12-23의 85일 가운데 **83일** 발행했고, 빠진 이틀은 예약 실행이 자정을 넘겨 시작된 날 |
| 예약&nbsp;실행 | 10-01 ~ 12-23 **84회 중 82회 성공** (GitHub Actions 기록, 09-30 아침 실행은 고치기 전 코드로 돌아 뺌). 실패는 Pages 배포 단계 1회, 겹친 실행의 push 충돌 1회 |
| 한국어&nbsp;요약 | 09-30 이후 83호 중 **71호**에 한 건 이상 실림. 11-26부터 26호는 모두 실림 |
| 지난&nbsp;글 | 검색 색인 **867건** (소식 210 · 논문 450 · 오픈소스 207), 같은 글은 한 번만 셈 |
| 테스트 | 수집 · 빌드 규칙 **38개 통과** (네트워크 없이 실행) |

숫자는 2026-12-24에 저장소 파일과 실행 기록에서 다시 센 값이고, 호 수와 색인은 매일 늘어납니다.

> [!WARNING]
> **한계** — 한국어 요약은 HackerNews 소식 상위 5건에만 붙고, 무료 모델이 쓴 문장을 사람 검수 없이 실어서 원문과 다를 수 있습니다. 2026-07-09 ~ 09-29의 호는 저장되지 않아 남아 있지 않습니다. 예약 시각은 07:23(KST)이지만 실제 시작은 중앙값으로 3.9시간 늦었고(10-01 ~ 12-23의 84회), 설정한 주제 6개 중 앞의 3개만 검색에 쓰입니다. 읽는 사람 수는 재지 않았습니다.

## 5. 리뷰

여섯 달 동안 자동 발행은 세 가지로 조용히 고장 났습니다 — 크레딧이 떨어져 빈 호가 나갔고(6 ~ 7월), push가 빠져 호가 남지 않았고(7 ~ 9월), 요약이 두 차례 끊겼습니다(고정한 무료 모델이 사라졌을 때, 그리고 시도 횟수 상한에 걸려 마지막 무료 모델이 불리지 않던 10 ~ 11월). 세 가지 모두 **실행은 성공으로 표시되는데 기대한 결과(내용 · 저장된 호 · 요약)가 빠져 있었고**, 그때마다 결과를 직접 세는 점검(0건이면 실패 · 연속 0건 알림 · push 실패 알림)을 더했습니다.

**다시 한다면** 실행이 성공했는지가 아니라 그날 호 파일이 저장소에 생겼는지를 처음부터 성공 조건으로 두겠습니다.

## 코드와 실행

| 위치 | 내용 |
|---|---|
| [`scripts/curate.py`](scripts/curate.py) | 수집(HackerNews · arXiv · GitHub), 한국어 요약, 하루치 JSON 저장, 알릴 일 판단 |
| [`scripts/build.py`](scripts/build.py) | 하루치 JSON 전체 → 최신 호 · 지난 호 · 호별 페이지 · 검색 색인 · 피드 |
| [`assets/`](assets/) | 화면 스타일(`style.css`), 검색 · 다크모드 · 번역(`site.js`), 생성된 검색 색인과 피드 |
| [`tests/`](tests/) | 수집 · 빌드 규칙 테스트 38개 |
| [`.github/workflows/daily.yml`](.github/workflows/daily.yml) | 예약 실행 · 수집 · 빌드 · push · Pages 배포 · 상태 점검 |
| [`data/`](data/) · [`issues/`](issues/) | 날짜별 원본 JSON · 호별 고정 주소 페이지 |

```bash
pip install pyyaml
python -m unittest discover -s tests   # 테스트 38개 (네트워크 없이)
python scripts/build.py                # data/*.json으로 사이트 전체를 다시 만듦
python -m http.server 8000             # http://localhost:8000 에서 확인
```

Python 3.11(워크플로 기준, 위 명령은 3.12에서 확인)과 PyYAML이 필요하고, Windows에서 출력 인코딩 오류가 나면 `PYTHONUTF8=1`을 붙입니다. 수집(`scripts/curate.py`)은 GitHub Actions에서 돌고, 한국어 요약에는 `OPENROUTER_API_KEY`가 필요합니다.

## 더 보기

| 문서 | 내용 |
|---|---|
| [프로젝트&nbsp;기록&nbsp;전체](docs/프로젝트_기록.md) | 이전 README 전체 (주요 특징 · 자동화 설명 · 기술 선택 Q&A · 설정 바꾸기) |
| [기술&nbsp;선택&nbsp;Q&A](docs/프로젝트_기록.md#왜-이렇게-만들었나--기술-선택-qa) | 정적 사이트 · 세 소스 · 표준 라이브러리 · 요약을 옵션으로 둔 이유 |
| [워크플로](.github/workflows/daily.yml) · [실행&nbsp;기록](https://github.com/MoriochoRadio/ai-news-curation/actions/workflows/daily.yml) | 매일 하는 순서와 날마다의 실행 결과 |
| [최신&nbsp;호](https://moriochoradio.github.io/ai-news-curation/) · [지난&nbsp;호](https://moriochoradio.github.io/ai-news-curation/archive.html) · [피드](https://moriochoradio.github.io/ai-news-curation/assets/feed.xml) | 배포된 사이트 |
| [옛&nbsp;형식&nbsp;발행물](daily/) | 2026-06-13 ~ 07-05의 마크다운 호 23개 (크레딧을 쓰는 검색 서비스로 모으던 때) |
| [ai-daily-trends](https://github.com/MoriochoRadio/ai-daily-trends) | 같은 날 만든 다른 수집 사이트 (GitHub Trending · Hacker News · Reddit 등) |

<sub>출처: HackerNews (Algolia 검색 API) · arXiv API · GitHub Search API · 요약: OpenRouter 무료 모델 · 글꼴: Pretendard · 코드 [MIT License](LICENSE) · [가져온 자료의 조건](THIRD_PARTY_NOTICES.md)<br>한국어 문장은 AI 모델이 쓴 요약이라 원문과 다를 수 있고, 추천 · 댓글 수는 모은 때 기준입니다.</sub>
