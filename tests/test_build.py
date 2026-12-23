"""build.py — 새 글/앞선 호 판정, 소식 묶기, 날짜 띠, 지난 호 대표 글, 검색 색인, 피드."""
import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build  # noqa: E402


def issue(date, trending=(), papers=(), tools=()):
    def items(urls, **extra):
        return [dict({"title": f"title {u}", "url": u}, **extra) for u in urls]
    return {"date": date, "trending": items(trending), "papers": items(papers), "tools": items(tools)}


class SeenTest(unittest.TestCase):
    def setUp(self):
        self.issues = [
            issue("2026-12-03", ["https://a.dev/x", "https://b.dev/new"], ["https://arxiv.org/pdf/2612.00001v2"]),
            issue("2026-12-02", ["https://a.dev/x/"], ["https://arxiv.org/abs/2612.00001v1"], ["https://github.com/o/r"]),
            issue("2026-11-30", ["https://old.dev/"]),
        ]
        build.index_seen(self.issues)

    def test_norm_url_treats_arxiv_versions_and_abs_pdf_as_one(self):
        self.assertEqual(build.norm_url("https://arxiv.org/pdf/2612.00001v2"),
                         build.norm_url("http://arxiv.org/abs/2612.00001v1"))
        self.assertEqual(build.norm_url("https://A.dev/x/"), build.norm_url("https://a.dev/x"))

    def test_arxiv_links_point_title_to_abstract_page(self):
        self.assertEqual(build.arxiv_links("https://arxiv.org/pdf/2612.24873v1"),
                         ("2612.24873", "https://arxiv.org/abs/2612.24873v1", "https://arxiv.org/pdf/2612.24873v1"))
        self.assertIsNone(build.arxiv_links("https://www.nature.com/articles/x"))

    def test_carried_items_remember_first_issue(self):
        latest = self.issues[0]
        self.assertEqual(build.carried_from(latest, latest["trending"][0]), "2026-12-02")
        self.assertIsNone(build.carried_from(latest, latest["trending"][1]))
        self.assertEqual(build.carried_from(latest, latest["papers"][0]), "2026-12-02")
        self.assertEqual(build.new_count(latest), 1)
        self.assertEqual(build.new_count(self.issues[1]), 3)  # 그 호가 처음인 글은 모두 새 글

    def test_lead_prefers_item_new_in_that_issue(self):
        self.assertEqual(build.lead_of(self.issues[0]), "title https://b.dev/new")

    def test_carried_item_is_marked_in_html(self):
        html = build.render_section(self.issues[0], "trending")
        self.assertEqual(html.count('class="story is-carried"'), 1)
        self.assertIn("12.02</span> 호부터 실림", html)
        self.assertIn("새 글 <span class=\"tnum\">1</span>건", html)

    def test_search_index_keeps_one_row_per_article(self):
        idx = build.search_index(self.issues)
        urls = [row[6] for row in idx["items"]]
        self.assertEqual(len(urls), len(set(urls)))
        row = next(r for r in idx["items"] if r[6] == "https://a.dev/x/")
        self.assertEqual((row[0], row[1], row[2], row[7]), ("2026-12-02", 0, 1, 2))  # 처음 실린 호 · 실린 호 수
        self.assertEqual(idx["items"][0][0], "2026-12-03")  # 최신순

    def test_feed_is_wellformed_atom_with_one_entry_per_issue(self):
        root = ET.fromstring(build.render_feed(self.issues, build.issue_numbers(self.issues)))
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = root.findall("a:entry", ns)
        self.assertEqual(len(entries), 3)
        self.assertTrue(entries[0].find("a:id", ns).text.endswith("issues/2026-12-03.html"))


class StoryTest(unittest.TestCase):
    """여러 호에 걸친 소식 묶기 · 앞선 소식 · 일주일 화제 · 순위."""

    @staticmethod
    def day(date, *rows):
        keys = ("title", "url", "points", "summary_ko")
        return {"date": date, "trending": [dict(zip(keys, r)) for r in rows], "papers": [], "tools": []}

    def setUp(self):
        self.issues = [
            self.day("2026-12-23", ("OpenAI Halts Agents That Threw a Wedding", "https://w.com/1", 16, "오픈AI가 실험을 중단했다.")),
            self.day("2026-12-22",
                     ("OpenAI halts experiment after agents pursue own goals", "https://a.com/1", 190, "OpenAI가 실험을 멈췄다"),
                     ("OpenAI Halts Experimental AI After Agents Pursue Own Goals", "https://b.com/1", 17, "실험 중단 사례")),
            self.day("2026-12-21", ("Google releases a token tool", "https://g.com/1", 113, "구글이 도구를 냈다")),
            self.day("2026-12-20", ("Google releases a token tool", "https://g.com/1", 95, "구글 도구 공개"),
                     ("Applying metadata at scale", "https://m.com/1", 20, "애플리케이션 메타데이터")),
            self.day("2026-12-10", ("Old hit", "https://o.com/1", 900, "오래된 화제")),
        ]
        build.index_seen(self.issues)

    def test_names_match_korean_and_english_but_not_lookalikes(self):
        self.assertEqual(build.names_in("Claude Ship", "앤트로픽 출시"), ["Anthropic"])
        self.assertEqual(build.names_in("", "구글이 제미나이를 공개"), ["Google"])
        self.assertEqual(build.names_in("Applying metadata", "애플리케이션 메타데이터"), [])
        self.assertEqual(build.names_in("MetaEDA-Bench: pineapple"), [])

    def test_same_story_across_issues_is_one_with_peak_points(self):
        google = [s for s in build.stories("2026-12-17", "2026-12-23") if s.url == "https://g.com/1"]
        self.assertEqual(len(google), 1)
        self.assertEqual((google[0].points, google[0].date, google[0].text), (113, "2026-12-21", "구글이 도구를 냈다"))
        # 그 호 이후의 기록은 보지 않는다(지난 호를 다시 만들어도 내용이 바뀌지 않게)
        self.assertEqual([s.points for s in build.stories("2026-12-20", "2026-12-20") if s.url == "https://g.com/1"], [95])

    def test_earlier_stories_share_company_and_collapse_same_event(self):
        d = self.issues[0]
        name, past = build.earlier_stories(d, d["trending"][0])
        self.assertEqual(name, "OpenAI")
        self.assertEqual([s.url for s in past], ["https://a.com/1"])

    def test_week_stories_skip_todays_and_shown_and_older_than_a_week(self):
        d = self.issues[0]
        _, past = build.earlier_stories(d, d["trending"][0])
        self.assertEqual([s.url for s in build.week_stories(d, past)], ["https://g.com/1", "https://m.com/1"])

    def test_week_rank_needs_enough_stories(self):
        d = self.issues[1]
        self.assertIsNone(build.week_rank(d, d["trending"][0]))
        many = [self.day("2026-12-22", *[(f"t{i}", f"https://x.com/{i}", 100 - i, "") for i in range(8)])]
        build.index_seen(many)
        self.assertEqual([build.week_rank(many[0], it) for it in many[0]["trending"][:4]], [1, 2, 3, None])

    def test_day_without_new_story_falls_back_to_carried_one(self):
        rows, fresh = build.day_stories(self.issues[2])
        self.assertFalse(fresh)
        self.assertEqual(build.lead_of(self.issues[2]), "구글이 도구를 냈다")
        self.assertIn("이 호에는 새 소식이 없어", build.render_section(self.issues[2], "trending"))
        self.assertEqual(rows[0][1], 113)

    def test_headline_uses_korean_summary_and_skips_model_garbage(self):
        self.assertEqual(build.headline({"title": "T", "summary_ko": "한국어 요약이다."}), "한국어 요약이다")
        self.assertEqual(build.headline({"title": "T", "summary_ko": '{"1": "요약"}'}), "T")
        self.assertEqual(build.headline({"title": "T", "summary_ko": "We need to summarize"}), "T")

    def test_finder_counts_follow_search_rules(self):
        rows = build.search_index(self.issues)["items"]
        self.assertEqual(sum(build.query_hits("OpenAI", r) for r in rows), 3)
        self.assertEqual(sum(build.query_hits("구글", r) for r in rows), 1)
        self.assertEqual(sum(build.query_hits("메타", r) for r in rows), 0)

    def test_topics_come_from_title_words(self):
        self.assertEqual(build.topics_of("papers", {"title": "CloudOpsBench: Evaluating Agents", "desc": "secure"}), ["성능 평가"])
        self.assertEqual(build.topics_of("papers", {"title": "Prompt Injection in Robots with Video"}), ["보안", "로봇"])
        self.assertEqual(build.topics_of("papers", {"title": "Agent Teams"}), ["에이전트"])
        self.assertEqual(build.topics_of("papers", {"title": "Modal Logic"}), [])


class StripTest(unittest.TestCase):
    def setUp(self):
        dates = ["2026-06-13", "2026-07-08", "2026-09-30"] + [f"2026-10-{d:02d}" for d in range(1, 11)]
        self.issues = [issue(d) for d in reversed(dates)]  # 최신순

    def test_strip_holds_published_issues_only_and_fills_seven_cells_at_edges(self):
        first, _ = build.strip_window(self.issues[-1], self.issues)
        self.assertEqual([x["date"] for x in first][:3], ["2026-06-13", "2026-07-08", "2026-09-30"])
        self.assertEqual(len(first), 7)
        latest, far = build.strip_window(self.issues[0], self.issues)
        self.assertEqual(latest[-1]["date"], "2026-10-10")
        self.assertEqual(len(latest), 7)
        self.assertEqual(far, {"2026-10-04", "2026-10-05"})  # 좁은 화면에서 숨길, 가장 먼 두 칸

    def test_strip_marks_month_changes_and_skipped_days(self):
        win, _ = build.strip_window(self.issues[-1], self.issues)
        marks = build.strip_marks(win, build.date_of(self.issues[-1]))
        self.assertIsNone(marks["2026-06-13"])
        self.assertEqual(marks["2026-07-08"], ("m", "7월"))
        self.assertEqual(marks["2026-10-01"], ("m", "10월"))
        gap = build.strip_marks([issue("2026-12-14"), issue("2026-12-16")], build.date_of(issue("2026-12-16")))
        self.assertEqual(gap["2026-12-16"], ("g", 1))

    def test_heat_level_steps(self):
        self.assertEqual([build.heat_level(n) for n in (0, 1, 8, 9, 11, 12, 16, 17, 30)], [0, 1, 1, 2, 2, 3, 3, 4, 4])


if __name__ == "__main__":
    unittest.main()
