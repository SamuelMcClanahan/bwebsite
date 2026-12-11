#!/usr/bin/env python3
"""Round 42, fixer: one test class for each real finding of the two reviewers.
Standard library only. No network: curl is replaced by a function that gives stored or synthetic answers.
State, snapshots and reports go to a temporary folder. The real data folder is not used.

Run:  python3 tests/test_round42_fixes.py (see tests/run_tests.sh)
"""
import contextlib
import datetime as real_dt
import io
import json
import shutil
import subprocess as real_subprocess
import sys
import tempfile
import time as real_time
import types
import unittest
import zipfile
from pathlib import Path

import os
# FIX42_REPO: a folder with a different copy of the scripts (the copy before the fixes), to show that the tests fail there.
REPO = Path(os.environ.get("FIX42_REPO", "/home/user/bwebsite/biocore-tracker"))
sys.path.insert(0, str(REPO))
import tracker as T          # noqa: E402
import census_watch as C     # noqa: E402
C.detail.RELEASE = {}       # these tests use a false 'curl' for month 202611; the release-date guard has its own test file (guard/test_guard.py)

TMP_ROOT = Path(os.environ.get("FIX42_TMP") or Path(__file__).resolve().parent / "tmp")
TMP_ROOT.mkdir(parents=True, exist_ok=True)
DL = Path(os.environ.get("FIX42_DL") or Path(__file__).resolve().parent / "fixtures" / "round40_dl")      # pages of 2026-12-10 (data only)
CFG = json.loads((REPO / "sources.json").read_text())
SRC = {s["id"]: s for s in CFG["sources"]}
IDS = ["first_kit_of_parts_page", "first_kickoff_blog", "first_volunteer_roles", "first_role_official_scorer",
       "first_role_field_resetter", "first_role_field_supervisor", "first_emcee_training_page"]
PAGE_FILE = {"first_kit_of_parts_page": "kop.html", "first_kickoff_blog": "topic_kickoff.html", "first_volunteer_roles": "roles_frc.html",
             "first_role_official_scorer": "role_official_scorer.html", "first_role_field_resetter": "role_field-resetter.html",
             "first_role_field_supervisor": "role_field-supervisor.html", "first_emcee_training_page": "emcee.html"}
HAVE_PAGES = all((DL / f).is_file() for f in PAGE_FILE.values())
GOOD = {SRC[i]["url"]: (DL / f).read_bytes() for i, f in PAGE_FILE.items()} if HAVE_PAGES else {}
HOST = "www.firstinspires.org"
MAINT = ("<html><head><title>Site maintenance</title></head><body><h1>We will be back soon</h1>"
         + "<p>Please try again later.</p>" * 900 + "</body></html>").encode()
MENU = "<div>K-8 Programs: 2027 &amp; Beyond</div><div>K-8 Programs: 2027 &amp; Beyond</div>"
CARD = ('<a class="blog-post-card" href="{href}"><div class="content"><div class="meta"><span class="date">{date}</span></div>'
        '<h2 class="title">{title}</h2></div><span class="read-more">Read More</span></a>\n')
TOPIC = ('<html><head><title>FIRST Community Blog | Kickoff</title></head><body>' + MENU
         + '<a href="/community-blog/topic/frc">View <em>FIRST</em> Robotics Competition Blog</a><div>{cards}</div><span>Stay updated</span></body></html>')
POST = ('<html><head><title>{title}</title></head><body>' + MENU + '<h1 class="title"><span>{title}</span></h1><div>{body}</div>'
        '<h2>Related Posts</h2><div>Stay updated</div></body></html>')
BLOG = "https://www.firstinspires.org/community-blog/"
OLD_CARD = CARD.format(href=BLOG + "2026-kitbot-shopping-list-for-2027", date="December 9, 2026", title="2027 KitBot Shopping List")


class Clock:
    """Replaces the time module of tracker.py. sleep() moves the clock. Nothing waits."""
    def __init__(self):
        self.t = 1_000_000.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += max(0, s)


class Net:
    """Replaces subprocess.run of tracker.py. answers: url -> (status, body, redirect address, curl exit code, seconds),
    or a list of such answers (the last one repeats). A url that is not in the table gives HTTP 404."""
    def __init__(self, clock, answers):
        self.clock, self.answers, self.calls = clock, {k: (list(v) if isinstance(v, list) else [v]) for k, v in answers.items()}, []

    def run(self, cmd, capture_output=True, timeout=None, **kw):
        assert cmd[0] == "curl", cmd
        url = cmd[-1]
        self.calls.append({"t": self.clock.t, "url": url, "L": "-L" in cmd, "m": int(cmd[cmd.index("-m") + 1])})
        a = self.answers.get(url)
        status, body, target, rc, secs = (a.pop(0) if len(a) > 1 else a[0]) if a else (404, b"not found", "", 0, 0.3)
        wfmt = cmd[cmd.index("-w") + 1]
        if secs > self.calls[-1]["m"]:      # the answer is slower than the limit of curl (-m): curl stops with exit 28
            self.clock.t += self.calls[-1]["m"]
            return types.SimpleNamespace(stdout=(b"\n" if "redirect_url" in wfmt else b"") + b"\n000", stderr=b"curl: (28) fake timeout", returncode=28)
        self.clock.t += secs
        tail = (b"\n" + target.encode() if "redirect_url" in wfmt else b"") + b"\n" + (b"%03d" % status)
        return types.SimpleNamespace(stdout=body + tail, stderr=b"curl: (%d) fake" % rc if rc else b"", returncode=rc)

    def urls(self):
        return [c["url"] for c in self.calls]


def ok(body=b"", status=200, target="", rc=0, secs=0.3):
    return (status, body if isinstance(body, bytes) else body.encode(), target, rc, secs)


class Sandbox(unittest.TestCase):
    """Empty state folders, a clock that does not wait, and no real curl."""
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="fix42_", dir=TMP_ROOT))
        self.keep = {k: getattr(T, k) for k in ("DATA", "STATE_DIR", "SNAP_DIR", "EVENTS", "REPORT", "HEALTH", "time", "subprocess", "fetch")}
        T.DATA, T.STATE_DIR, T.SNAP_DIR = self.dir, self.dir / "state", self.dir / "snapshots"
        T.EVENTS, T.REPORT, T.HEALTH = self.dir / "events.jsonl", self.dir / "REPORT.md", self.dir / "health.json"
        T.STATE_DIR.mkdir()
        self.clock = Clock()
        T.time = self.clock
        self.net = None
        self.use({})
        T._last_hit.clear()
        T._host_stopped.clear()

    def tearDown(self):
        for k, v in self.keep.items():
            setattr(T, k, v)
        T._last_hit.clear()
        T._host_stopped.clear()
        shutil.rmtree(self.dir, ignore_errors=True)

    def use(self, answers):
        """New answers of the fake curl. The list of calls starts again."""
        self.net = Net(self.clock, answers)
        T.subprocess = types.SimpleNamespace(run=self.net.run, TimeoutExpired=real_subprocess.TimeoutExpired)
        return self.net

    def poll(self, ids, new_run=True, srcs=None):
        """One run of some sources, as main() does it (an error of one source does not stop the others)."""
        if new_run:
            T._host_stopped.clear()
            self.clock.t += 12 * 3600
        run = T.Run(CFG)
        for i in ids:
            s = (srcs or SRC)[i]
            try:
                T.HANDLERS[s["type"]](s, run)
            except Exception as e:      # noqa: BLE001
                run.set_health(s, "error", f"EXCEPTION {type(e).__name__}: {e}")
        return run

    def seed(self, ids=IDS):
        """A first run with the good pages of 2026-12-10. It gives the stored state and no change event."""
        self.use({u: ok(b) for u, b in GOOD.items()})
        run = self.poll(ids)
        assert [e for e in run.events if not e["baseline"]] == [], run.events
        return {i: T.load_state(i) for i in ids}


def rule(text, words=()):
    return T.box_rule(T.parse_box(text), words)


def alert(e):
    return e["score"] >= CFG["alert_score"]


# ---------------------------------------------------------------- finding 1 (correctness): a box of exactly 10 lb
class F01_TenPounds(unittest.TestCase):
    def test_10_lb_is_0_6_and_11_lb_is_0_36(self):
        r = rule("~14 in. x 10 in. x 8 in., ~10lbs")                 # 0.65 cubic feet, 10 lb
        self.assertIn(("weight", 0.6), r["readings"])
        self.assertEqual((r["used"], r["lr"]), ("volume", 1.85))     # |ln 1.85| is larger than |ln 0.6|
        self.assertEqual((f"{r['a']:.2f}", f"{r['b']:.2f}"), ("0.70", "0.40"))
        self.assertIn("Weight 10 lb (10 lb): LR approximately 0.6.", r["text"])
        self.assertTrue(r["conflict"])
        r = rule("20 x 14 x 10 in, 10 lb")                           # 1.62 cubic feet: the volume (0.52) is stronger than 0.6
        self.assertEqual((r["used"], r["lr"]), ("volume", 0.52))
        self.assertEqual(rule("~14 in. x 10 in. x 8 in., ~11lbs")["lr"], 0.36)
        self.assertEqual(rule("~14 in. x 10 in. x 8 in., ~12lbs")["lr"], 0.36)
        self.assertEqual(dict(rule("~23 in. x 11 in. x 8 in., ~9lbs")["readings"])["weight"], 1.0)


# ---------------------------------------------------------------- findings 2 (correctness) and 3 (safety): a post that was not read
class F02_PostThatWasNotRead(Sandbox):
    HREF = BLOG + "2027-kit-of-parts-details"
    KEY = "January 6, 2027|2027 Kit of Parts Details"

    def setUp(self):
        super().setUp()
        self.src = dict(SRC["first_kickoff_blog"], id="t", baseline_posts=["December 9, 2026|2027 KitBot Shopping List"])
        self.topic = TOPIC.format(cards=CARD.format(href=self.HREF, date="January 6, 2027", title="2027 Kit of Parts Details") + OLD_CARD)
        self.post = POST.format(title="2027 Kit of Parts Details",
                                body="<p>The “Season Specific” box (~14 in. x 10 in. x 8 in., ~6lbs) includes a ball pump and needles.</p>")

    def posts(self, run):
        return [e for e in run.events if e["kind"] in ("blog_post", "post_not_read")]

    def test_timeout_then_read_at_the_next_run(self):
        u = self.src["url"]
        self.use({u: ok(self.topic), self.HREF: ok(b"", status=0, rc=28)})       # the post page gives a timeout
        ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertEqual(len(ev), 1)
        self.assertIn("[NOT READ]", ev[0]["title"])
        self.assertIn("The tracker tries again at the next run", ev[0]["detail"])
        st = T.load_state("t")
        self.assertNotIn(self.KEY, st["posts"])                                   # the post is not marked as read
        self.assertEqual(st["pending"][self.KEY]["tries"], 1)
        self.assertIn(HOST, T._host_stopped)                                      # a timeout stops the host for this run
        net = self.use({u: ok(self.topic), self.HREF: ok(self.post)})             # run 2: the post page answers
        ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertEqual(net.urls(), [u, self.HREF])
        self.assertEqual(len(ev), 1)
        self.assertIn("FRC post, read now (January 6, 2027): 2027 Kit of Parts Details [BOX SIZE:", ev[0]["title"])
        self.assertTrue(alert(ev[0]))
        self.assertIn("LR for A = 2.2 (reading used: words)", ev[0]["detail"])
        self.assertIn("0.65 cubic feet", ev[0]["detail"])
        st = T.load_state("t")
        self.assertIn(self.KEY, st["posts"])
        self.assertEqual(st["pending"], {})
        net = self.use({u: ok(self.topic), self.HREF: ok(self.post)})             # run 3: no event, no request for the post
        self.assertEqual(self.posts(self.poll(["t"], srcs={"t": self.src})), [])
        self.assertEqual(net.urls(), [u])

    def test_http_500_is_tried_again_and_one_event_only(self):
        u = self.src["url"]
        for n in (1, 2):
            self.use({u: ok(self.topic), self.HREF: ok(b"error", status=500)})
            ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
            self.assertEqual(len(ev), 1 if n == 1 else 0)                         # the "not read" event comes one time
        self.assertEqual(T.load_state("t")["pending"][self.KEY]["tries"], 2)

    def test_post_number_4_is_read_at_the_next_run(self):
        u = self.src["url"]
        cards = "".join(CARD.format(href=f"{BLOG}post-{i}", date="January 5, 2027", title=f"Post {i}") for i in range(1, 5))
        page = TOPIC.format(cards=cards + OLD_CARD)
        ans = {u: ok(page)}
        ans.update({f"{BLOG}post-{i}": ok(POST.format(title=f"Post {i}", body="<p>Text.</p>")) for i in range(1, 5)})
        net = self.use(ans)
        ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertEqual(len(net.calls), 1 + T.MAX_POST_READS)
        self.assertEqual([("[NOT READ]" in e["title"]) for e in ev], [False, False, False, True])
        net = self.use(ans)
        ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertEqual(net.urls(), [u, f"{BLOG}post-4"])
        self.assertEqual([e["title"] for e in ev], ["FRC post, read now (January 5, 2027): Post 4"])

    def test_a_person_gets_an_alert_after_the_last_try(self):
        u = self.src["url"]
        n_events = []
        for n in range(1, T.MAX_POST_TRIES + 2):
            net = self.use({u: ok(self.topic), self.HREF: ok(b"error", status=500)})
            ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
            n_events.append([e["kind"] for e in ev])
        self.assertEqual(n_events[0], ["blog_post"])
        self.assertEqual(n_events[1:T.MAX_POST_TRIES - 1], [[]] * (T.MAX_POST_TRIES - 2))
        self.assertEqual(n_events[T.MAX_POST_TRIES - 1], ["post_not_read"])
        self.assertEqual(n_events[T.MAX_POST_TRIES], [])                          # after the last try: no event
        self.assertEqual(net.urls(), [u])                                         # and no request for the post
        e = [x for x in T.Run(CFG).events]                                        # (a new Run has no events)
        self.assertEqual(e, [])

    def test_post_not_read_alert_score(self):
        u = self.src["url"]
        last = None
        for n in range(T.MAX_POST_TRIES):
            self.use({u: ok(self.topic), self.HREF: ok(b"error", status=500)})
            last = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertTrue(last and alert(last[0]))
        self.assertIn("A person must read it", last[0]["title"])

    def test_cut_post_page_is_not_a_read(self):
        u = self.src["url"]
        self.use({u: ok(self.topic), self.HREF: ok(self.post[:len(self.post) // 2])})      # HTTP 200, curl exit 0, no </html>
        ev = self.posts(self.poll(["t"], srcs={"t": self.src}))
        self.assertIn("not complete", ev[0]["detail"])
        self.assertIn(self.KEY, T.load_state("t")["pending"])


# ---------------------------------------------------------------- finding 3 (correctness): start values
class F03_StartValues(unittest.TestCase):
    def test_both_pairs_are_in_the_code_and_in_the_text(self):
        self.assertEqual((T.MODEL_A, T.MODEL_B, C.MODEL_A, C.MODEL_B), (0.76, 0.64, 0.76, 0.64))      # FINDINGS, first paragraph (changed in round 47)
        self.assertEqual((T.TABLE_A, T.TABLE_B, C.TABLE_A, C.TABLE_B), (0.56, 0.32, 0.56, 0.32))      # tables of 0.40 and 0.41
        r = rule("~9 in. x 14 in. x 9 in., ~5lbs")                                                     # 0.66 cubic feet
        self.assertEqual((f"{r['a']:.2f}", f"{r['b']:.2f}", f"{r['a_now']:.2f}", f"{r['b_now']:.2f}"), ("0.70", "0.40", "0.85", "0.72"))
        self.assertIn("New A = 0.85, new B = 0.72 from the present estimates (A 0.76, B 0.64).", r["text"])
        self.assertIn("New A = 0.70, new B = 0.40 from the table values of FINDINGS.md section 0.40 (A 0.56, B 0.32).", r["text"])
        self.assertIn("If A or B changed before, use the LR and not the new values.", r["text"])
        r = rule("24 x 14 x 10 in, 8 lb")                                                              # LR 0.52
        self.assertEqual((f"{r['a_now']:.2f}", f"{r['b_now']:.2f}"), ("0.62", "0.52"))

    def test_export_section_has_both_pairs(self):
        for lr, now, table in ((1.2, ("0.79", "0.67"), ("0.60", "0.34")), (0.7, ("0.69", "0.58"), ("0.47", "0.27")), (1.0, ("0.76", "0.64"), ("0.56", "0.32"))):
            a, b = C.posterior(lr)
            a2, b2 = C.posterior(lr, C.MODEL_A, C.MODEL_B)
            self.assertEqual(((f"{a2:.2f}", f"{b2:.2f}"), (f"{a:.2f}", f"{b:.2f}")), (now, table))
        text = "\n".join(C.export_lines({}, set()))
        self.assertIn("| 1.2 (1.1 to 1.3) | 0.79, 0.67 | 0.60, 0.34 |", text)
        self.assertIn("The present estimates are A = 0.76 and B = 0.64 (first paragraph of FINDINGS.md, after round 47)", text)
        x = {("NH", "6021", "950662", "202611"): dict(val=4000, air_val=4000, air_kg=150, ves_val=0, ves_kg=0, cnt_val=0, cnt_kg=0,
                                                         ytd_val=4000, ytd_air_kg=150, ytd_ves_kg=0)}
        top = C.export_top(C.export_test(x, {"202611"}))
        self.assertIn("New A = 0.79, new B = 0.67 from the present estimates (A 0.76, B 0.64).", top)
        self.assertIn("New A = 0.60, new B = 0.34 from the table values of FINDINGS.md section 0.41 (A 0.56, B 0.32).", top)


# ---------------------------------------------------------------- finding 4 (correctness): the box exception
class F04_BoxException(unittest.TestCase):
    def test_the_foam_box_of_2026_gets_no_plus(self):
        r = rule("~18.25 in. x 12 in. x 11 in., ~8lbs")              # 1.39 cubic feet, 10 foam balls. One side of 11.5 to 12.5 in.
        self.assertEqual((r["used"], r["lr"], f"{r['a']:.2f}", f"{r['b']:.2f}"), ("volume", 0.52, "0.40", "0.23"))
        self.assertEqual(rule("~24 in. x 18 in. x 12 in., ~9lbs")["lr"], 0.52)

    def test_two_sides_give_the_exception(self):
        r = rule("~16 in. x 12 in. x 12 in., ~8lbs")
        self.assertEqual((r["used"], r["lr"]), ("shape", 1.25))
        self.assertEqual(rule("~17 in. x 12 in. x 11.5 in., ~8lbs")["lr"], 1.25)     # 1.36 cubic feet
        self.assertEqual(rule("~17 in. x 12 in. x 11.4 in., ~8lbs")["lr"], 0.52)     # one side only
        self.assertEqual(rule("~30 in. x 12 in. x 12 in., ~8lbs")["lr"], 1.25)
        self.assertEqual(T.EXCEPTION_SIDES, 2)


# ---------------------------------------------------------------- finding 5 (correctness): poll D, a link that is not in the set pattern
class F05_LinkWithWatchWord(unittest.TestCase):
    src = SRC["first_emcee_training_page"]
    BASE = "".join(f'<a href="https://www.firstinspires.org/hubfs/web/volunteer/frc/f{i}.pdf?hsLang=en">File {i}</a>' for i in range(3))
    ST = {"items": [f"https://www.firstinspires.org/hubfs/web/volunteer/frc/f{i}.pdf" for i in range(3)], "hot_lines": [], "hot_hrefs": [], "last_ok": "x"}

    def test_each_link_form_gives_a_high_event_one_time(self):
        for a in ('<a href="/hubfs/web/volunteer/frc/2027-biocore-game-overview.pdf?hsLang=en">Game Overview</a>',      # relative address
                  '<a href="https://www.firstinspires.org/hubfs/web/program/frc/2027-biocore-cheat-sheet.pdf">Cheat Sheet</a>',   # different folder
                  '<a href="https://firstinspires.org/hubfs/web/volunteer/frc/BIOCORE-terms.pdf">Terms</a>',           # host without www
                  "<a href='https://x.hubspotusercontent.net/hubfs/1/2027-game.pdf'>Overview</a>"):                    # different host
            new, ev, _ = T.watch_check(self.src, MENU + self.BASE + a, dict(self.ST))
            hot = [e for e in ev if e["kind"] == "link_hot"]
            self.assertEqual(len(hot), 1, a)
            self.assertTrue(hot[0]["high"])
            self.assertIn("did not open", hot[0]["detail"])
            self.assertEqual(T.watch_check(self.src, MENU + self.BASE + a, new)[1], [], a)        # no second event

    def test_no_double_event_for_a_file_of_the_set(self):
        a = '<a href="https://www.firstinspires.org/hubfs/web/volunteer/frc/2027-x.pdf?hsLang=en">Script</a>'
        new, ev, _ = T.watch_check(self.src, MENU + self.BASE + a, dict(self.ST))
        self.assertEqual([(e["kind"], e["high"]) for e in ev], [("set_changed", True)])

    def test_neutral_link_gives_no_event(self):
        a = '<a href="/hubfs/web/program/frc/2026-game-overview.pdf">Game Overview</a><a href="/community/about">About</a>'
        self.assertEqual(T.watch_check(self.src, MENU + self.BASE + a, dict(self.ST))[1], [])

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_stored_page_has_no_such_link(self):
        new, ev, note = T.watch_check(self.src, GOOD[self.src["url"]].decode(), {})
        self.assertEqual((ev, new["hot_hrefs"], len(new["items"])), ([], [], 20))
        self.assertEqual(self.src["href_hot_baseline"], [])


# ---------------------------------------------------------------- finding 6 (correctness): the size of a different box
class F06_OtherBox(unittest.TestCase):
    def test_numbers_of_a_different_box_are_not_read(self):
        self.assertEqual(T.box_texts("The Season Specific box ships from Manchester next week. The Systemcore box is 6 in. x 6 in. x 3 in. and 1 lb."), [])
        self.assertEqual(T.box_texts("Season Specific box: weight tbd. Rookie Kit (~27 in. x 17 in. x 12 in., ~30lbs)"), [])
        self.assertEqual(T.box_texts("“Season Specific” box (size and weight tbd) Black Tote (~27 in. x 17 in. x 12 in., ~30lbs)"), [])

    def test_text_without_brackets_is_read_and_marked(self):
        body = "<p>The Season Specific box is 14 in. x 10 in. x 8 in. and 6 lb. The Black Tote is 27 in. x 17 in. x 12 in.</p>"
        chk = T.post_check(POST.format(title="X", body=body), "X")
        self.assertEqual(chk["boxes"], ["is 14 in. x 10 in. x 8 in. and 6 lb. The Black"])
        self.assertTrue(chk["loose"])
        self.assertEqual(T.parse_box(chk["boxes"][0])["dims"], [14.0, 10.0, 8.0])
        e = T.post_event(SRC["first_kickoff_blog"], {"date": "January 6, 2027", "title": "X"}, chk)
        self.assertIn(T.LOOSE_NOTE, e["detail"])
        chk = T.post_check(POST.format(title="X", body="<p>a “Season Specific” box (~14 in. x 10 in. x 8 in., ~6lbs)</p>"), "X")
        self.assertFalse(chk["loose"])

    def test_post_with_the_box_name_and_a_size_is_high_without_numbers_of_the_rule(self):
        body = "<p>The Season Specific box ships from Manchester next week. The Systemcore box is 6 in. x 6 in. x 3 in. and 1 lb.</p>"
        chk = T.post_check(POST.format(title="Shipping news", body=body), "Shipping news")
        self.assertEqual((chk["boxes"], chk["rule"]), ([], None))
        e = T.post_event(SRC["first_kickoff_blog"], {"date": "January 6, 2027", "title": "Shipping news"}, chk)
        self.assertTrue(e["high"])
        self.assertNotIn("BOX SIZE", e["title"])
        self.assertNotIn("LR for A", e["detail"])
        self.assertIn("The script did not read a box text. A person must read the post.", e["detail"])


# ---------------------------------------------------------------- findings 7 (correctness) and 8 (safety): "ball" inside a word
class F07_WholeWordBall(unittest.TestCase):
    def test_role_page_words(self):
        src = SRC["first_role_field_resetter"]
        st = {"words": [], "last_ok": "x"}
        for text in ("FIRST teams compete globally. Give instructions verbally.", "A football and a balloon.", "Basketball season."):
            self.assertEqual(T.watch_check(src, MENU + f"<p>{text}</p>", dict(st))[1], [], text)
        for text in ("Put each ball back.", "Count the BALLS.", "Use the pump.", "The tubes are inflated."):
            new, ev, _ = T.watch_check(src, MENU + f"<p>{text}</p>", dict(st))
            self.assertTrue(len(ev) == 1 and ev[0]["high"], text)
        self.assertEqual(SRC["first_role_field_supervisor"]["word_regex"], src["word_regex"])

    def test_role_list_slugs(self):
        src = SRC["first_volunteer_roles"]
        base = "".join(f'<a href="/community/volunteers/roles/role-{i}?hsLang=en">Role {i}</a>' for i in range(3))
        st = {"items": [f"role-{i}" for i in range(3)], "last_ok": "x"}
        for a, high in (('<a href="/community/volunteers/roles/elementary-coach">Coach for an elementary school team</a>', False),
                        ('<a href="/community/volunteers/roles/global-lead">Works globally and verbally</a>', False),
                        ('<a href="/community/volunteers/roles/ball-inflator">Ball Inflator</a>', True),
                        ('<a href="/community/volunteers/roles/element-manager">Scoring Element Manager</a>', True),
                        ('<a href="/community/volunteers/roles/field-helper">Returns the balls to the field</a>', True)):
            new, ev, _ = T.watch_check(src, base + a, dict(st))
            self.assertEqual([(e["kind"], e["high"]) for e in ev], [("set_changed", high)], a)

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_stored_pages_have_no_watch_word(self):
        for i in ("first_role_field_resetter", "first_role_field_supervisor"):
            new, ev, _ = T.watch_check(SRC[i], GOOD[SRC[i]["url"]].decode(), {})
            self.assertEqual((new["words"], ev), ([], []))


# ---------------------------------------------------------------- finding 8 (correctness): text forms of the box
class F08_TextForms(unittest.TestCase):
    def test_approximately_sign_before_each_number(self):
        b = T.parse_box("~18.25 in. x ~12 in. x ~11 in., ~8lbs")
        self.assertEqual((b["dims"], b["lb"]), ([18.25, 12.0, 11.0], 8.0))
        self.assertEqual(T.parse_box("approx. 14 in x approx. 10 in x about 8 in, 6 lb")["dims"], [14.0, 10.0, 8.0])

    def test_bracket_inside_the_bracket(self):
        t = T.box_texts("a “Season Specific” box (~14 in. x 10 in. x 8 in. (36 x 25 x 20 cm), ~12lbs) - all teams")
        self.assertEqual(t, ["~14 in. x 10 in. x 8 in. (36 x 25 x 20 cm), ~12lbs"])
        b = T.parse_box(t[0])
        self.assertEqual((b["dims"], b["lb"]), ([14.0, 10.0, 8.0], 12.0))
        r = T.box_rule(b)
        self.assertEqual((r["used"], r["lr"], r["conflict"]), ("weight", 0.36, True))

    def test_weight_range(self):
        b = T.parse_box("~14 in. x 10 in. x 8 in., ~8-10lbs")
        self.assertEqual((b["lb"], b["lb_range"]), (9.0, [8.0, 10.0]))
        r = T.box_rule(b)
        self.assertEqual(dict(r["readings"])["weight"], 1.0)
        self.assertIn("Weight 8 to 10 lb (the middle value 9 lb is used)", r["text"])
        self.assertEqual(T.parse_box("8 to 10 lbs")["lb"], 9.0)
        self.assertEqual(dict(rule("~20 in. x 12 in. x 8 in., 10 to 12 lbs")["readings"])["weight"], 0.36)
        self.assertEqual(T.parse_box("~18.25 in. x 12 in. x 11 in., ~8lbs")["lb_range"], None)


# ---------------------------------------------------------------- finding 9 (correctness): the word psi
class F09_Psi(unittest.TestCase):
    def test_psi_is_a_word_of_the_rule(self):
        self.assertEqual(T.found_words("Recommended pressure: 9 PSI", T.BOX_WORDS), ["psi"])
        self.assertEqual(T.found_words("epsilon and Epsilon", T.BOX_WORDS), [])
        r = rule("", ["psi"])
        self.assertEqual((r["used"], r["lr"]), ("words", 2.2))
        self.assertIn("the rules for pneumatic parts also use psi", r["text"])
        chk = T.post_check(POST.format(title="X", body="<p>Fill each ball to 9 psi.</p>"), "X")
        self.assertEqual(chk["pump"], ["psi"])
        self.assertTrue(T.post_event(SRC["first_kickoff_blog"], {"date": "January 6, 2027", "title": "X"}, chk)["high"])

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_stored_kop_page_has_no_word(self):
        src = SRC["first_kit_of_parts_page"]
        st, ev, _ = T.kop_check(src, GOOD[src["url"]].decode(), None)
        self.assertEqual((st["words"], ev), ([], []))


# ---------------------------------------------------------------- finding 10 (correctness): one copy of the sentence is gone
class F10_SentenceCount(unittest.TestCase):
    S = "<p>This role is not available for <em>FIRST</em> Robotics Competition events in the {y} season.</p>"
    src = SRC["first_role_official_scorer"]

    def check(self, body):
        return T.watch_check(self.src, MENU + body, {"values": ["2027", "2027"], "last_ok": "x"})

    def test_count_and_value(self):
        s27 = self.S.format(y=2027)
        self.assertEqual(self.check(s27 + s27)[1], [])
        for body in (s27, "", s27 + self.S.format(y=2028), s27 * 3):
            new, ev, _ = self.check(body)
            self.assertEqual([(e["kind"], e["high"]) for e in ev], [("value_changed", True)], body[:40])
        new, ev, _ = self.check(s27)
        self.assertEqual(new["values"], ["2027"])
        self.assertEqual(T.watch_check(self.src, MENU + s27, new)[1], [])        # no second event


# ---------------------------------------------------------------- finding 11 (correctness): an old post comes back into the block
class F11_OldPostComesBack(Sandbox):
    def test_no_event_and_no_request(self):
        src = dict(SRC["first_kickoff_blog"], id="t")
        u = src["url"]
        base = src["baseline_posts"]
        cards = lambda pairs: "".join(CARD.format(href=BLOG + f"p{n}", date=k.split("|")[0], title=k.split("|")[1]) for n, k in enumerate(pairs))
        old_pair = "October 15, 2026|2027 Event & Robot Rule Preview - Part 1"
        net = self.use({u: ok(TOPIC.format(cards=cards(base[1:] + [old_pair])))})     # the newest post is gone, an older post is card 6
        run = self.poll(["t"], srcs={"t": src})
        self.assertEqual([e for e in run.events if e["kind"] == "blog_post"], [])
        self.assertEqual(net.urls(), [u])
        self.assertIn("1 old posts came back", run.health["t"]["note"])
        self.assertIn(old_pair, T.load_state("t")["posts"])
        new_pair = "December 20, 2026|Holiday schedule"
        net = self.use({u: ok(TOPIC.format(cards=cards([new_pair] + base[1:]))), BLOG + "p0": ok(POST.format(title="Holiday schedule", body="<p>Text.</p>"))})
        run = self.poll(["t"], srcs={"t": src})
        self.assertEqual([e["title"] for e in run.events if e["kind"] == "blog_post"], ["New FRC post (December 20, 2026): Holiday schedule"])
        self.assertEqual(net.urls(), [u, BLOG + "p0"])


# ---------------------------------------------------------------- finding 1 (safety): a page that arrives cut
class F12_CutPage(Sandbox):
    def test_curl_exit_code_makes_the_answer_an_error(self):
        for rc in (28, 18, 56):
            T._host_stopped.clear()
            self.use({f"https://{HOST}/x": ok(b"<html><body>part", rc=rc)})
            r = T.fetch(f"https://{HOST}/x", timeout=25)
            self.assertEqual((r.status, r.ok, r.body), (0, False, b""), rc)
            self.assertIn(f"curl exit {rc}", r.err)
            self.assertIn(HOST, T._host_stopped)
            r2 = T.fetch(f"https://{HOST}/y")
            self.assertIn("no request", r2.err)
        self.assertEqual(len(self.net.calls), 1)

    def test_other_hosts_do_not_use_a_cut_answer(self):
        """Round 51 (owner decision): a cut answer (curl exit 18) is not used on any host. The host is stopped for the run."""
        T._host_stopped.clear()
        net = self.use({"https://example.org/x": ok(b"<html><body>part", rc=18)})
        r = T.fetch("https://example.org/x", tries=3)
        self.assertEqual((r.status, r.ok, r.body), (0, False, b""))
        self.assertIn("curl exit 18", r.err)
        self.assertEqual(len(net.calls), 1)                                       # no second try
        self.assertIn("example.org", T._host_stopped)
        self.assertIn("no request", T.fetch("https://example.org/y").err)
        self.assertEqual(len(net.calls), 1)                                       # no more request to the host in this run

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_cut_page_with_exit_28_no_event_and_state_kept(self):
        before = self.seed()
        url = SRC["first_kit_of_parts_page"]["url"]
        net = self.use(dict({u: ok(b) for u, b in GOOD.items()}, **{url: ok(GOOD[url][:60000], rc=28)}))
        run = self.poll(IDS)
        self.assertEqual(run.events, [])
        self.assertEqual(len(net.calls), 1)                                       # the host is stopped: no request for the other 6 sources
        self.assertEqual({h["status"] for h in run.health.values()}, {"error"})
        self.assertEqual({i: T.load_state(i) for i in IDS}, before)

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_cut_page_with_exit_0_no_event_and_state_kept(self):
        """A cut page with HTTP 200 and curl exit 0 (for example from a proxy). Each source, a cut at each 20,000 bytes."""
        before = self.seed()
        n = 0
        for i in IDS:
            u, raw = SRC[i]["url"], GOOD[SRC[i]["url"]]
            for cut in list(range(2000, len(raw) - 100, 20000)) + [len(raw) - 100]:
                n += 1
                self.use({u: ok(raw[:cut])})
                run = self.poll([i])
                self.assertEqual([e for e in run.events if e["kind"] != "page_unexpected"], [], (i, cut))
                self.assertEqual(run.health[i]["status"], "error", (i, cut))
                st = T.load_state(i)
                self.assertGreaterEqual(st.pop("bad_pages"), 1)
                self.assertEqual(st, before[i], (i, cut))
            self.use({u: ok(raw)})
            run = self.poll([i])                                                  # the next good run: no event
            self.assertEqual(run.events, [], i)
            self.assertEqual(T.load_state(i), dict(before[i], **({"last_ok": run.ts} if "last_ok" in before[i] else {})), i)
        self.assertGreater(n, 50)


# ---------------------------------------------------------------- finding 2 (safety): a wrong page with HTTP 200
class F13_WrongPage(Sandbox):
    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_wrong_page_keeps_the_state_and_gives_one_alert_after_2_runs(self):
        before = self.seed()
        wrong = {u: ok(MAINT) for u in GOOD}
        self.use(wrong)
        run = self.poll(IDS)                                                      # run 1
        self.assertEqual(run.events, [])
        self.assertEqual({h["status"] for h in run.health.values()}, {"error"})
        self.assertTrue(all("not the expected page" in h["note"] for h in run.health.values()))
        for i in IDS:
            st = T.load_state(i)
            self.assertEqual(st.pop("bad_pages"), 1)
            self.assertEqual(st, before[i], i)
        self.use(wrong)
        run = self.poll(IDS)                                                      # run 2: one HIGH event for each source
        self.assertEqual(sorted(e["source"] for e in run.events), sorted(IDS))
        self.assertTrue(all(e["kind"] == "page_unexpected" and alert(e) for e in run.events))
        self.use(wrong)
        self.assertEqual(self.poll(IDS).events, [])                               # run 3: no more events
        self.use({u: ok(b) for u, b in GOOD.items()})
        run = self.poll(IDS)                                                      # run 4: the good pages. No event.
        self.assertEqual(run.events, [])
        self.assertEqual({h["status"] for h in run.health.values()}, {"ok"})
        for i in IDS:
            st = T.load_state(i)
            self.assertNotIn("bad_pages", st)
            self.assertEqual({k: v for k, v in st.items() if k != "last_ok"}, {k: v for k, v in before[i].items() if k != "last_ok"}, i)

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_a_real_change_between_two_wrong_pages_is_not_hidden(self):
        self.seed()
        src = SRC["first_role_official_scorer"]
        good = GOOD[src["url"]].decode()
        changed = good.replace("events in the 2027 season", "events in the 2028 season")
        self.assertNotEqual(changed, good)
        self.use({src["url"]: ok(MAINT)})
        self.assertEqual(self.poll([src["id"]]).events, [])
        self.use({src["url"]: ok(changed)})
        run = self.poll([src["id"]])
        self.assertEqual([(e["kind"], alert(e)) for e in run.events], [("value_changed", True)])
        self.assertIn("before ['2027', '2027'], now ['2028', '2028']", run.events[0]["title"])

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_the_real_page_without_the_sentence_is_still_high(self):
        self.seed()
        src = SRC["first_role_official_scorer"]
        good = GOOD[src["url"]].decode()
        gone = good.replace("This role is not available for", "This role is open for")
        self.use({src["url"]: ok(gone)})
        run = self.poll([src["id"]])
        self.assertEqual([(e["kind"], alert(e)) for e in run.events], [("value_changed", True)])

    def test_marks_are_in_the_configuration(self):
        for i in IDS[2:]:
            self.assertTrue(SRC[i].get("title_regex") and SRC[i].get("mark_regex") == "K-8 Programs", i)
        self.assertEqual(T.page_problem({}, "<html><body>x</body>"), "the page is not complete (no </html> at the end)")
        self.assertEqual(T.page_problem({"title_regex": "Emcee"}, "<html><title>Emcee &amp; Game Announcer</title></html>"), "")
        self.assertIn("page title", T.page_problem({"title_regex": "Emcee"}, MAINT.decode()))


# ---------------------------------------------------------------- finding 4 (safety): rows of the export file that fail the format test
def xrow(hs6, cty, st, month, val=0, air_kg=0, ves_kg=0, pad=""):
    n = [val, val if air_kg else 0, air_kg, val if ves_kg else 0, ves_kg, 0, 0, val, 0, air_kg, 0, ves_kg, 0, 0]
    return f"{hs6}{cty}{st}{month}" + "".join(f"{v:015d}" for v in n) + pad


class CensusSandbox(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="fix42c_", dir=TMP_ROOT))
        self.keep = {k: getattr(C, k) for k in ("OUT_DIR", "EXPORT_STORE", "REPORT", "subprocess", "time", "dt")}
        C.OUT_DIR, C.EXPORT_STORE = self.dir, self.dir / "state_exp_nh_in.csv.gz"

    def tearDown(self):
        for k, v in self.keep.items():
            setattr(C, k, v)
        C._export_error[0] = ""
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_main(self, import_answer, export_file=None):
        """main() of census_watch.py on 2027-01-08 with a fake curl. import_answer: (http code text, stderr text).
        export_file: a ZIP file that the export request gets with HTTP 200. None = HTTP 404."""
        calls, slept = [], []

        def fake_run(cmd, **kw):
            if cmd[0] != "curl":
                return real_subprocess.run(cmd, **kw)
            calls.append(cmd[-1].rsplit("/", 1)[-1])
            code, err = import_answer if "ISTHSM" in cmd[-1] else ("404", "")
            if "ISTHSM" not in cmd[-1] and export_file:
                shutil.copy(export_file, cmd[cmd.index("-o") + 1])
                code = "200"
            return types.SimpleNamespace(stdout=code, stderr=err, returncode=0)

        class FakeDate(real_dt.date):
            @classmethod
            def today(cls):
                return cls(2027, 1, 8)

        C.dt = types.SimpleNamespace(date=FakeDate, datetime=real_dt.datetime, timezone=real_dt.timezone, timedelta=real_dt.timedelta)
        C.REPORT = self.dir / "CENSUS.md"
        C.subprocess = types.SimpleNamespace(run=fake_run, Popen=real_subprocess.Popen, DEVNULL=real_subprocess.DEVNULL)
        C.time = types.SimpleNamespace(sleep=slept.append, time=real_time.time)
        C._export_error[0] = ""
        argv, sys.argv = sys.argv, ["census_watch.py"]
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = C.main()
        finally:
            sys.argv = argv
        return rc, calls, slept, buf.getvalue()

    def zip(self, rows, month="202611", name=None):
        z = self.dir / (name or f"STHS6M{month[2:]}.ZIP")
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr(f"STHS6M{month[2:]}.TXT", "\r\n".join(rows + [xrow("010121", "1220", "TX", month, 5)]) + "\r\n")
        return z


class F15_ExportLayout(CensusSandbox):
    M = "202611"

    def test_rows_with_a_different_length_stop_the_month(self):
        C.subprocess = types.SimpleNamespace(run=lambda *a, **k: (_ for _ in ()).throw(AssertionError("no request in this test")))
        self.zip([xrow("950662", "6021", "NH", self.M, 9000, air_kg=200, pad=" ")])
        r = C.ingest_export(self.M, self.dir)
        self.assertIn("do not have the known layout", r)
        self.assertNotEqual(r, "ok")
        self.assertFalse(C.EXPORT_STORE.exists())                                 # no marker: the next run reads the month again
        res = C.export_test(*C.load_exports())
        self.assertFalse(res["published"])                                        # the report does not say E3
        self.assertEqual(C.export_top(res), "November 2026 export file: not published yet")

    def test_report_tells_a_person_that_the_file_was_not_readable(self):
        rows = [xrow("010121", "1220", "TX", self.M, 1000 + i, pad=" ") for i in range(4600)]       # more than 1,000,000 bytes
        z = self.dir / "bad.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
            zf.writestr("STHS6M2611.TXT", "\r\n".join(rows + [xrow("950662", "6021", "NH", self.M, 9000, air_kg=200, pad=" ")]) + "\r\n")
        rc, calls, slept, out = self.run_main(("404", ""), export_file=z)
        self.assertEqual((rc, calls), (0, ["ISTHSM2611.ZIP", "STHS6M2611.ZIP"]))
        self.assertIn("census export 202611: the file is not readable (ValueError: 4,601 of 4,601 rows", out)
        self.assertNotIn("outcome E3", out)
        report = C.REPORT.read_text()
        self.assertIn("**November 2026 export file: not published yet**", report)
        self.assertIn("**The request for the export file gave an error in this run: month 202611: the file is not readable", report)
        self.assertIn("The next run tries again. A person can look.**", report)
        self.assertNotIn("202611", C.load_exports()[1])

    def test_one_row_with_letters_in_a_number_stops_the_month(self):
        bad = xrow("950662", "6021", "NH", self.M, 9000, air_kg=200)
        bad = bad[:40] + "X" + bad[41:]
        self.zip([bad, xrow("950300", "6021", "NH", self.M, 100, air_kg=10)])
        self.assertIn("1 of 3 rows", C.ingest_export(self.M, self.dir))
        self.assertFalse(C.EXPORT_STORE.exists())

    def test_good_file_gives_e1(self):
        self.zip([xrow("950662", "6021", "NH", self.M, 9000, air_kg=200)])
        self.assertEqual(C.ingest_export(self.M, self.dir), "ok")
        self.assertEqual(C.export_test(*C.load_exports())["outcome"], "E1")

    def test_a_bad_row_of_a_different_state_does_not_stop_the_month(self):
        other = xrow("950662", "6021", "TX", self.M, 9000, air_kg=200)
        other = other[:40] + "X" + other[41:]                                     # 228 characters, not New Hampshire or Indiana
        self.zip([other, xrow("950662", "6021", "IN", self.M, 9000, air_kg=200)])
        self.assertEqual(C.ingest_export(self.M, self.dir), "ok")


# ---------------------------------------------------------------- finding 5 (safety): no export request after a refusal for the import file
class F16_NoSecondCensusRequest(CensusSandbox):
    def test_http_429_403_and_no_answer(self):
        for code, err in (("429", ""), ("403", ""), ("000", "curl: (28) Operation timed out"), ("503", "")):
            rc, calls, slept, out = self.run_main((code, err))
            self.assertEqual((rc, calls, slept), (0, ["ISTHSM2611.ZIP"], []), code)
            self.assertIn("census export 202611: no request, because the import request failed in this run", out)
            self.assertIn("November 2026 export file: not published yet", out)

    def test_http_404_is_the_normal_state_and_the_export_file_is_asked(self):
        rc, calls, slept, out = self.run_main(("404", ""))
        self.assertEqual((rc, calls, slept), (0, ["ISTHSM2611.ZIP", "STHS6M2611.ZIP"], [C.EXPORT_DELAY_S]))
        self.assertIn("census export 202611: not published yet", out)


# ---------------------------------------------------------------- finding 6 (safety): curl -L for the older FIRST sources
class F17_NoCurlRedirectForFirstHosts(Sandbox):
    def test_each_request_to_a_first_host_has_no_L(self):
        for host in sorted(T.STRICT_HOSTS):
            T._host_stopped.clear()
            net = self.use({f"https://{host}/feed": ok(b"<rss></rss>")})
            self.assertTrue(T.fetch(f"https://{host}/feed").ok)                   # the call of h_page and h_feed: no same_host argument
            self.assertEqual([c["L"] for c in net.calls], [False], host)
        net = self.use({"https://example.org/feed": ok(b"<rss></rss>")})
        T.fetch("https://example.org/feed")
        self.assertEqual([c["L"] for c in net.calls], [True])                     # other hosts: no change

    def test_redirect_rules_for_an_old_source(self):
        u = f"https://{HOST}/community-blog/rss.xml"
        net = self.use({u: ok(b"", status=301, target=f"https://{HOST}/blog/rss.xml"), f"https://{HOST}/blog/rss.xml": ok(b"<rss></rss>")})
        r = T.fetch(u)
        self.assertTrue(r.ok)
        self.assertEqual([c["L"] for c in net.calls], [False, False])
        self.assertGreaterEqual(net.calls[1]["t"] - net.calls[0]["t"], 7.0)       # the redirect step waits 7 seconds
        T._last_hit.clear()
        net = self.use({u: ok(b"", status=302, target="https://other.example/rss.xml")})
        r = T.fetch(u)
        self.assertEqual((r.ok, len(net.calls)), (False, 1))
        self.assertIn("redirect not followed", r.err)

    def test_the_old_first_sources_use_the_strict_hosts(self):
        old = [s for s in CFG["sources"] if not s.get("disabled") and s.get("url") and s["id"] not in IDS
               and T.urllib.parse.urlsplit(s["url"]).netloc.endswith("firstinspires.org")]
        self.assertTrue(old)
        for s in old:
            self.assertIn(T.urllib.parse.urlsplit(s["url"]).netloc, T.STRICT_HOSTS, s["id"])


# ---------------------------------------------------------------- finding 7 (safety): a limit for the total time
class F18_TimeLimit(Sandbox):
    def new_posts(self):
        topic = GOOD[SRC["first_kickoff_blog"]["url"]].decode()
        cards = "".join(CARD.format(href=f"{BLOG}np-{i}", date="January 5, 2027", title=f"New post {i}") for i in range(1, 4))
        j = topic.find("<a", topic.find("Robotics Competition Blog"))
        return topic[:j] + cards + topic[j:]

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_slow_host_stops_at_the_limit(self):
        self.seed()
        ans = {u: ok(b, secs=20) for u, b in GOOD.items()}                        # 20 s for each answer: below the 25 s limit of curl
        ans[SRC["first_kickoff_blog"]["url"]] = ok(self.new_posts(), secs=20)
        ans.update({f"{BLOG}np-{i}": ok(POST.format(title=f"New post {i}", body="<p>Text.</p>"), secs=20) for i in range(1, 4)})
        net = self.use(ans)
        self.clock.t += 12 * 3600
        t0 = self.clock.t
        run = self.poll(IDS, new_run=False)
        self.assertLessEqual(self.clock.t - t0, T.NEW_BUDGET_S)
        self.assertLessEqual(len(net.calls), 4)
        self.assertEqual(T._host_stopped, {})                                     # the limit is not a refusal of the host
        skipped = [i for i, h in run.health.items() if "time limit" in h["note"]]
        self.assertGreaterEqual(len(skipped), 4)
        self.assertTrue(all(run.health[i]["status"] == "error" for i in skipped))
        self.assertTrue(T.load_state("first_kickoff_blog")["pending"])            # the posts wait for the next run
        self.assertTrue(all(c["m"] <= 25 for c in net.calls))

    @unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
    def test_normal_host_reads_all_sources_and_3_posts(self):
        self.seed()
        ans = {u: ok(b, secs=1.0) for u, b in GOOD.items()}
        ans[SRC["first_kickoff_blog"]["url"]] = ok(self.new_posts(), secs=1.0)
        ans.update({f"{BLOG}np-{i}": ok(POST.format(title=f"New post {i}", body="<p>Text.</p>"), secs=1.0) for i in range(1, 4)})
        net = self.use(ans)
        self.clock.t += 12 * 3600
        t0 = self.clock.t
        run = self.poll(IDS, new_run=False)
        self.assertEqual(len(net.calls), 10)
        self.assertLessEqual(self.clock.t - t0, T.NEW_BUDGET_S)
        self.assertEqual({h["status"] for h in run.health.values()}, {"ok"})
        gaps = [b["t"] - a["t"] for a, b in zip(net.calls, net.calls[1:])]
        self.assertGreaterEqual(min(gaps), 7.0)

    def test_the_time_of_a_redirect_step_is_inside_the_limit(self):
        u = f"https://{HOST}/a"
        net = self.use({u: ok(b"", status=302, target=f"https://{HOST}/b", secs=20), f"https://{HOST}/b": ok(b"<html></html>", secs=20)})
        T.Run(CFG)                                                                # a new run: the used time is 0
        T._new_used[0] = T.NEW_BUDGET_S - 35                                      # 35 s are left
        r = T.first_fetch(u)
        self.assertEqual(len(net.calls), 1)                                       # 15 s are left after the first answer, and the wait is 7 s: too little
        self.assertIn("redirect not followed: the time limit", r.err)
        self.assertEqual(T._host_stopped, {})
        T._new_used[0] = T.NEW_BUDGET_S - 5
        r = T.first_fetch(u)
        self.assertIn("no request: the time limit of 90 s", r.err)
        self.assertEqual(len(net.calls), 1)
        T.Run(CFG)
        self.assertEqual(T._new_used[0], 0.0)


# ---------------------------------------------------------------- the baselines of the plan do not change
@unittest.skipUnless(HAVE_PAGES, "the stored pages of 2026-12-10 are gone")
class Baselines(Sandbox):
    def test_first_run_with_the_stored_pages(self):
        st = self.seed()
        self.assertEqual(len(self.net.calls), 7)
        self.assertEqual([c["L"] for c in self.net.calls], [False] * 7)
        box = st["first_kit_of_parts_page"]["box"]
        self.assertEqual((box["count"], box["section_sha256"], box["box_texts"], box["words"]),
                         (8, SRC["first_kit_of_parts_page"]["section_sha256"], [], []))
        b = st["first_kickoff_blog"]
        self.assertEqual((b["block_sha256"], sorted(b["posts"]), b["pending"]),
                         (SRC["first_kickoff_blog"]["block_sha256"], sorted(SRC["first_kickoff_blog"]["baseline_posts"]), {}))
        self.assertEqual(len(st["first_volunteer_roles"]["items"]), 75)
        self.assertEqual(st["first_role_official_scorer"]["values"], ["2027", "2027"])
        self.assertEqual((st["first_role_field_resetter"]["words"], st["first_role_field_supervisor"]["words"]), ([], []))
        e = st["first_emcee_training_page"]
        self.assertEqual((len(e["items"]), e["hot_lines"], e["hot_hrefs"]), (20, [], []))

    def test_no_em_dash_in_the_new_texts(self):
        texts = [rule("~14 in. x 10 in. x 8 in., ~8-10lbs", ["psi"])["text"], T.LOOSE_NOTE, "\n".join(C.export_lines({}, set()))]
        self.assertTrue(all("—" not in t for t in texts))


if __name__ == "__main__":
    unittest.main(verbosity=1)
