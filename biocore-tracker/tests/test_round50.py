#!/usr/bin/env python3
"""Tests of the watch rules of round 50 (tracker.py).

Run:  python3 -I -B test_round50.py
The folder of the tracker and the folder of the saved pages can be set with ROUND50_REPO and ROUND50_PAGES.

The tests make no network request and start no program. The guard below is installed before the
tracker module is imported. The saved pages are read as text only.
"""
import copy
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

# ---------------------------------------------------------------- guard: no network, no subprocess
GUARD_HITS = []


def _blocked(name):
    def stop(*a, **k):
        GUARD_HITS.append(name)
        raise RuntimeError(f"guard: {name} is not permitted in this test")
    return stop


ROUND56_PAGES = ("solitaire-logistic-private", "sporting-syndicate-int-pvt-ltd")

class _NoSocket(socket.socket):
    def __init__(self, *a, **k):
        GUARD_HITS.append("socket.socket")
        raise RuntimeError("guard: socket use is not permitted in this test")


socket.socket = _NoSocket
for _n in ("create_connection", "getaddrinfo", "gethostbyname", "socketpair"):
    setattr(socket, _n, _blocked("socket." + _n))
for _n in ("run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"):
    setattr(subprocess, _n, _blocked("subprocess." + _n))
for _n in ("system", "popen", "execv", "execve", "execvp", "fork", "posix_spawn", "posix_spawnp"):
    if hasattr(os, _n):
        setattr(os, _n, _blocked("os." + _n))

# ---------------------------------------------------------------- paths
# The folders come from the place of this file, or from the environment (ROUND50_REPO, ROUND50_PAGES).
HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("ROUND50_REPO") or "/home/user/bwebsite/biocore-tracker")
PAGES = Path(os.environ.get("ROUND50_PAGES") or HERE.parent / "rival-taiwan-lane" / "pages")
SNAPS = REPO / "data" / "snapshots" / "andymark_am5901_product"
BEFORE_SOURCES = HERE / "sources_before_round50.json.txt"
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO))
import correlate  # noqa: E402
import tracker  # noqa: E402

ASF, IFS, IFSTW = "asf-global-llc", "international-freight-services", "international-freight-services-taiw"
PROF = json.loads((REPO / "andymark_profile.json").read_text())


def page(slug: str) -> str:
    return (PAGES / f"{slug}.html").read_text(encoding="utf-8", errors="replace")


def row_html(date, shipper, consignee, goods, origin, us_port, bol) -> str:
    """One row in the form of the saved pages."""
    cons = f'<a href="/i/x">{consignee}</a>' if consignee else ""
    return f'''<li class="dwnnor">
<div class="dwncol ship dwn1"><p> {date} </p></div>
<div class="dwncol ship dwn2"><p><a href="/i/x"> {shipper} </a></p></div>
<div class="dwncol ship dwn3"><p> {cons} </p></div>
<div class="dwncol ship dwn4"><p class="desc"> {goods} </p></div>
<div class="dwncol ship dwn5"><p class="desc"> 58309 {origin} </p></div>
<div class="dwncol ship dwn5"><p class="desc"> 2704 {us_port} </p></div>
<div class="dwncol ship dwn5"><p class="desc"> Unavailable </p></div>
<div class="dwncol ship dwn5"><p class="desc"><span class="bolbutton">{bol}</span></p></div>
</li>
'''


def add_row(doc: str, *a) -> str:
    """The page with one more row before the first row."""
    i = doc.index('<li class="dwnnor">')
    return doc[:i] + row_html(*a) + doc[i:]


def set_chart(doc: str, month_label: str, value: int) -> str:
    """The page with a different count for one month of the chart."""
    lab = re.search(r"labels\s*:\s*\[([^\]]*)\]", doc)
    dat = re.search(r"data\s*:\s*\[([^\]]*)\]", doc)
    labels = re.findall(r"'([^']+)'", lab.group(1))
    vals = [v.strip() for v in dat.group(1).split(",")]
    vals[labels.index(month_label)] = str(value)
    return doc[:dat.start(1)] + ", ".join(vals) + doc[dat.end(1):]


def set_port(doc: str, name: str, value: int) -> str:
    """The page with a different count for one port of the port panel."""
    rx = re.compile(r"(<p[^>]*>" + re.escape(name) + r"</p>\s*</div>\s*<div class=\"dwncol dwnp1\">\s*<p[^>]*>)\d+(</p>)")
    assert rx.search(doc), name
    return rx.sub(lambda m: m.group(1) + str(value) + m.group(2), doc, count=1)


def poll(slug, doc, st, ts="2026-12-11T10:00:00Z", port_alert=None):
    if port_alert is None:
        port_alert = ("Kaohsiung", "Los Angeles") if slug == ASF else ()
    return tracker.lane_check(slug, tracker.lane_parse(doc), st, PROF, ts, port_alert)


def levels(flags):
    return [f["level"] for f in flags]


def first_state(slug):
    st, flags = poll(slug, page(slug), {}, "2026-12-10T10:00:00Z")
    return st


# ---------------------------------------------------------------- rule 1: parse
class ParseSavedPages(unittest.TestCase):
    def test_ifs_page_chart_panel_rows(self):
        p = tracker.lane_parse(page(IFS))
        self.assertEqual(p["problems"], [])
        self.assertEqual(p["ports"], {"KAO HSIUNG, CHINA": 29, "LOS ANGELES, CALIFORNIA": 26, "SAVANNAH, GEORGIA": 22,
                                      "SHANGHAI, CHINA": 17, "OAKLAND, CALIFORNIA": 8})
        self.assertEqual(p["chart"]["2026-12"], 2)
        self.assertEqual(p["chart"]["2026-11"], 4)
        self.assertEqual(len(p["chart"]), 13)
        self.assertEqual(len(p["rows"]), 5)
        r = p["rows"][0]
        self.assertEqual((r["arrival_date"], r["consignee"], r["bol"]), ("2026-12-01", "COSMIC EXPRESS CORP", "EGLV003601319244"))
        self.assertIn("Kao Hsiung", r["origin_port"])
        self.assertIn("Los Angeles", r["us_port"])
        self.assertIn("SOCKETS", r["description"])

    def test_asf_and_taiwan_pages(self):
        a, t = tracker.lane_parse(page(ASF)), tracker.lane_parse(page(IFSTW))
        self.assertEqual(a["problems"], [])
        self.assertEqual(t["problems"], [])
        self.assertEqual(a["ports"]["LOS ANGELES, CALIFORNIA"], 2363)
        self.assertEqual(a["chart"]["2026-11"], 925)
        self.assertEqual(a["chart"]["2026-12"], 223)
        self.assertEqual(t["ports"]["KAO HSIUNG, CHINA"], 452)
        self.assertEqual(sorted(t["chart"])[-1], "2026-11")
        self.assertEqual(t["chart"]["2026-11"], 18)
        self.assertEqual(tracker.port_count(a["ports"], "Kaohsiung"), None)
        self.assertEqual(tracker.port_count(t["ports"], "Kaohsiung"), 452)

    def test_parse_reuses_the_result_of_the_present_parser(self):
        rows, chart = tracker._importkey_parse(page(IFS))
        self.assertEqual(tracker.lane_parse(page(IFS), rows, chart), tracker.lane_parse(page(IFS)))


# ---------------------------------------------------------------- rule 1: first poll and no change
class FirstPoll(unittest.TestCase):
    def test_first_poll_of_the_saved_pages_gives_no_alert(self):
        for slug in (ASF, IFS, IFSTW):
            st, flags = poll(slug, page(slug), {})
            self.assertNotIn("ALERT", levels(flags), slug)
            self.assertEqual(levels(flags), ["NOTE"], slug)
            self.assertTrue(flags[0]["baseline"])
            self.assertIn("first read", flags[0]["title"])
            self.assertEqual(len(st["history"]), 1)
            self.assertTrue(st["rows_init"])
            h = st["history"][0]
            self.assertTrue(h["chart"] and h["ports"] and h["rows"])
            self.assertEqual(set(h["rows"][0]), {"arrival_date", "shipper", "consignee", "description", "origin_port",
                                                 "us_port", "hs_code", "bol"})

    def test_second_poll_with_the_same_page_gives_nothing(self):
        for slug in (ASF, IFS, IFSTW):
            st = first_state(slug)
            st2, flags = poll(slug, page(slug), st)
            self.assertEqual(flags, [], slug)
            self.assertEqual(len(st2["history"]), 2)

    def test_lane_check_does_not_change_the_state_of_the_caller(self):
        st = first_state(IFS)
        keep = copy.deepcopy(st)
        poll(IFS, add_row(page(IFS), "2026-12-08", "IFS", "ASF GLOBAL LLC", "AM-5901", "Kao Hsiung, China", "Los Angeles, California", "B1"), st)
        self.assertEqual(st, keep)

    def test_first_read_with_a_row_that_agrees_gives_a_note_only(self):
        doc = add_row(page(IFS), "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC", "AM-5901 BIOCORE 150MM",
                      "Kao Hsiung, China", "Los Angeles, California", "ONEYTPEG90000001")
        st, flags = poll(IFS, doc, {})
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertIn("ONEYTPEG90000001", flags[0]["title"])
        self.assertIn("1 row agrees with lane rule 1 or lane rule 2", flags[0]["title"])       # round 52 (L4)


# ---------------------------------------------------------------- rule 1 and rule 2: new rows
class NewRows(unittest.TestCase):
    def new_row(self, slug, *a):
        st = first_state(slug)
        return poll(slug, add_row(page(slug), *a), st)

    def test_alert_kaohsiung_to_los_angeles_for_asf_global(self):
        st, flags = self.new_row(IFS, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC",
                                 "940 CTNS PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "ONEYTPEG90000001")
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertEqual(flags[0]["kind"], "lane_row")
        self.assertIn("rule 1", flags[0]["title"])
        self.assertIn("ONEYTPEG90000001", flags[0]["title"])
        self.assertIn("ASF GLOBAL", flags[0]["title"])
        # the row is seen now: the next poll gives no second alert
        st2, flags2 = poll(IFS, add_row(page(IFS), "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC",
                                        "940 CTNS PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "ONEYTPEG90000001"), st)
        self.assertEqual(flags2, [])

    def test_alert_for_each_spelling_of_asf_global(self):
        for name in ("ASF GLOBAL", "ASF GLOBAL LLC", "A.S.F. GLOBAL, LLC", "Asf Global Llc"):
            st, flags = self.new_row(IFS, "2026-12-08", "IFS", name, "PLASTIC ARTICLES", "Keelung, China", "Savannah, Georgia", "B2")
            self.assertEqual(levels(flags), ["ALERT"], name)

    def test_alert_for_taiwan_ports_and_us_west_coast_ports(self):
        for origin in ("Kao Hsiung, China", "Kaohsiung, Taiwan", "Keelung, China", "Chi Lung, China", "Taibei, China", "Taipei, Taiwan", "Taichung, China"):
            st, flags = self.new_row(IFSTW, "2026-12-08", "IFS", "", "PLASTIC ARTICLES", origin, "Savannah, Georgia", "B3")
            self.assertEqual(levels(flags), ["ALERT"], origin)
            # decision D2 (round 51): routine goods for a hidden buyer give a NOTE, not an ALERT
            st, flags = self.new_row(IFSTW, "2026-12-08", "IFS", "", "OIL SEALS", origin, "Savannah, Georgia", "B3")
            self.assertEqual(levels(flags), ["NOTE"], origin)
        for us in ("Los Angeles, California", "Long Beach, California", "Tacoma, Washington", "Seattle, Washington", "Oakland, California"):
            st, flags = self.new_row(ASF, "2026-12-08", "ASF ASIA", "ASF GLOBAL LLC", "CUPS", "Yantian, China", us, "B4")
            self.assertEqual(levels(flags), ["ALERT"], us)
            self.assertIn("US west coast port", flags[0]["title"])
        st, flags = self.new_row(ASF, "2026-12-08", "ASF ASIA", "ASF GLOBAL LLC", "CUPS", "Yantian, China", "Mobile, Alabama", "B5")
        self.assertEqual(flags, [])

    def test_us_port_list_of_one_page_can_be_set(self):
        row = {"arrival_date": "2026-12-08", "shipper": "ASF ASIA", "consignee": "ASF GLOBAL LLC", "description": "CUPS",
               "origin_port": "Yantian, China", "us_port": "Los Angeles, California", "bol": "B5"}
        self.assertEqual(tracker.lane_row_check(row, PROF)["level"], "ALERT")
        self.assertEqual(tracker.lane_row_check(row, PROF, ())["level"], "")
        self.assertEqual(tracker.lane_row_check(dict(row, origin_port="Kao Hsiung, China"), PROF, ())["level"], "ALERT")
        st = first_state(ASF)
        doc = add_row(page(ASF), "2026-12-08", "ASF ASIA", "ASF GLOBAL LLC", "CUPS", "Yantian, China", "Los Angeles, California", "B5")
        self.assertEqual(tracker.lane_check(ASF, tracker.lane_parse(doc), st, PROF, "2026-12-11T10:00:00Z", (), ())[1], [])

    def test_round_ball_in_a_hardware_text_of_a_named_buyer_is_no_alert(self):
        st, flags = self.new_row(IFS, "2026-12-08", "IFS", "COSMIC EXPRESS CORP", "ROUND BALL KNOBS AND HANDLES 40 CTNS", "Kao Hsiung, China",
                                 "Los Angeles, California", "B13")
        self.assertEqual(flags, [])

    def test_alert_for_andymark_first_and_hidden_consignee(self):
        for name in ("ANDYMARK INC", "ANDY MARK INC", "FOR INSPIRATION AND RECOG", "FIRST", "FIRST LAW", "", "UNKNOWN", "Not Available"):
            st, flags = self.new_row(IFS, "2026-12-08", "IFS", name, "PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "B6")
            self.assertEqual(levels(flags), ["ALERT"], name)

    def test_alert_on_goods_text_am_5901_150mm(self):
        st, flags = self.new_row(IFS, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "COSMIC EXPRESS CORP",
                                 "AM-5901 FOAM PIECE 150MM 940 CTNS", "Shanghai, China", "Savannah, Georgia", "EGLV000000000001")
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("rule 2", flags[0]["title"])
        self.assertIn("AM-59", flags[0]["title"])
        self.assertEqual(tracker.one_word_mm("AM-5901 150MM", PROF), "")       # a part number is not a product word
        self.assertEqual(tracker.one_word_mm('" ( MM) ROUNDBALL . . . .', PROF), "ROUNDBALL")

    def test_alert_on_each_watch_word_on_each_page(self):
        for slug in (ASF, IFS, IFSTW):
            for goods in ("AM-5901", "AM5901 BALLS", "KK-AM5901 - FIRST FRC", "biocore scoring element", "ROUNDBALL . . . .",
                          "Roundball", "RUGBY BALLS SIZE 5"):
                st, flags = self.new_row(slug, "2026-12-08", "SOME SHIPPER", "OTHER BUYER INC", goods, "Busan, South Korea", "Mobile, Alabama", "B7")
                self.assertEqual(levels(flags), ["ALERT"], (slug, goods))
                self.assertIn("lane rule 2", flags[0]["title"])

    def test_profile_words_alert_for_a_watched_buyer_and_note_for_a_different_buyer(self):
        # finding Q3: "95066940", "game piece" and "scoring element" are not in the rule text
        for goods in ("HS CODE: 95066940", "GAME PIECES 940 CTNS", "SCORING ELEMENT"):
            for buyer, want in (("OTHER BUYER INC", ["NOTE"]), ("ASF GLOBAL LLC", ["ALERT"]), ("", ["ALERT"]), ("ANE GLOBAL LOGISTICS", ["ALERT"])):
                st, flags = self.new_row(IFS, "2026-12-08", "SOME SHIPPER", buyer, goods, "Busan, South Korea", "Mobile, Alabama", "B7")
                self.assertEqual(levels(flags), want, (goods, buyer))

    def test_alert_on_one_product_word_and_a_size_in_mm(self):
        for goods in ('" ( MM) SEEDPOD . . . .', "150MM SEEDPOD", "SEEDPOD (150 MM) 940 CTNS", '5.91" (150MM) POD 12 PLTS'):
            st, flags = self.new_row(IFS, "2026-12-08", "IFS", "", goods, "Busan, South Korea", "Mobile, Alabama", "B8")
            self.assertEqual(levels(flags), ["ALERT"], goods)
            self.assertIn("one product word", flags[0]["title"])
        # 2 goods words, a routine part word, or no size: no alert
        for goods in ("SAFETY GLASSES 150MM", "25MM MOTOR", "M8 X 25MM BOLT", "SEEDPOD", "COMMON SEEDPOD"):
            st, flags = self.new_row(IFS, "2026-12-08", "IFS", "", goods, "Busan, South Korea", "Mobile, Alabama", "B9")
            self.assertEqual(flags, [], goods)

    def test_one_product_word_for_a_different_named_buyer_is_a_note(self):
        st, flags = self.new_row(IFS, "2026-12-08", "IFS", "COSMIC EXPRESS CORP", "12MM SOCKET 40 CTNS", "Kao Hsiung, China",
                                 "Los Angeles, California", "B10")
        self.assertEqual(levels(flags), ["NOTE"])

    def test_no_alert_on_a_new_cosmic_express_tool_row(self):
        st, flags = self.new_row(IFS, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "COSMIC EXPRESS CORP",
                                 "SOCKETS,WRENCH,DIE GRINDER 465 CTNS = 16 PLTS SOCKETS / 820420000 WRENCH / 82041100 AIR TOOLS 10MM",
                                 "Kao Hsiung, China", "Los Angeles, California", "EGLV003601399999")
        self.assertEqual(flags, [])
        self.assertEqual(len(st["history"][-1]["rows"]), 6)      # the row is stored

    def test_no_alert_on_other_named_buyers_with_tool_or_hardware_goods(self):
        for buyer, goods in (("PG US LLC", "530 CTNS = 30 PLTS OIL SEAL HS CODE: 401693"), ("WORLDWIDE EXPRESS INC", "1178 CTNS = 42 PLTS OIL SEALS"),
                             ("LAUBE TECHNOLOGY", "E-CLIP 304 SS HARDENED PLAINFINISH"), ("MALTA DYNAMICS LLC", "SAFETY GLASSES SG1016-12"),
                             ("FIRST CHOICE TOOLS INC", "HAND TOOLS 25MM WRENCH SETS"), ("US ENGINEERING LEAGUE", "MATRIX MISSIONGO SET")):
            for slug in (IFS, IFSTW):
                st, flags = self.new_row(slug, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", buyer, goods,
                                         "Kao Hsiung, China", "Long Beach, California", "OOLU2349999999")
                self.assertEqual(flags, [], (slug, buyer))

    def test_tile_bill_kk_am2499_gives_a_note(self):
        st, flags = self.new_row(IFS, "2026-11-05", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC",
                                 "KK-AM2499 - First Ftc Soft Tiles 500 CTNS", "Kao Hsiung, China", "Los Angeles, California", "ONEYTPEG82101300")
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertEqual(flags[0]["kind"], "lane_row_note")
        self.assertIn("known AndyMark freight", flags[0]["title"])
        # the same text with hidden digits is also the known freight
        st, flags = self.new_row(IFS, "2026-11-05", "IFS", "ASF GLOBAL LLC", "KK-AM - FIRST FTC SOFT TILES", "Kao Hsiung, China",
                                 "Los Angeles, California", "ONEYTPEG82101300")
        self.assertEqual(levels(flags), ["NOTE"])
        # a tile bill that also has the game-piece number is an alert
        st, flags = self.new_row(IFS, "2026-11-05", "IFS", "ASF GLOBAL LLC", "KK-AM2499 TILES AND KK-AM5901", "Kao Hsiung, China",
                                 "Los Angeles, California", "ONEYTPEG82101300")
        self.assertEqual(levels(flags), ["ALERT"])

    def test_part_number_with_hidden_digits_is_an_alert(self):
        st, flags = self.new_row(IFS, "2026-12-08", "IFS", "COSMIC EXPRESS CORP", "KK-AM - FIRST FRC ITEM", "Shanghai, China", "Savannah, Georgia", "B11")
        self.assertEqual(levels(flags), ["ALERT"])

    def test_same_bill_with_a_new_goods_text_is_a_new_row(self):
        st = first_state(IFSTW)        # bill OOLU2343183440 is on the saved page with 4 goods texts
        st2, flags = poll(IFSTW, add_row(page(IFSTW), "2026-11-24", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC",
                                         "KK-AM5901 940 CTNS", "Kao Hsiung, China", "Long Beach, California", "OOLU2343183440"), st)
        self.assertEqual(levels(flags), ["ALERT"])

    def test_one_alert_for_a_row_that_the_page_shows_2_times(self):
        st = first_state(IFS)
        doc = page(IFS)
        for _ in range(2):
            doc = add_row(doc, "2026-12-08", "IFS", "ASF GLOBAL LLC", "PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "B12")
        st2, flags = poll(IFS, doc, st)
        self.assertEqual(levels(flags), ["ALERT"])

    def test_buyer_classes(self):
        b = lambda s: tracker.lane_buyer(s, PROF)
        self.assertEqual([b("ASF GLOBAL LLC"), b("AndyMark Inc"), b("FIRST"), b(""), b(None), b("COSMIC EXPRESS CORP"), b("FIRST CHOICE TOOLS INC"),
                          b("FOR INSPIRATION AND RECOG"), b("FIRST LAW")],
                         ["asf", "andymark", "first", "hidden", "hidden", "other", "other", "first", "first"])


# ---------------------------------------------------------------- rule 3: chart
class ChartChange(unittest.TestCase):
    def test_note_when_a_newest_month_changes_by_2_or_more(self):
        st = first_state(IFS)
        st2, flags = poll(IFS, set_chart(page(IFS), "Dec 2026", 4), st)
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertEqual(flags[0]["kind"], "lane_chart")
        self.assertIn("2026-12 changed from 2 to 4 (+2)", flags[0]["title"])
        st3, flags = poll(IFS, set_chart(page(IFS), "Nov 2026", 1), st)
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertIn("(-3)", flags[0]["title"])

    def test_no_note_for_a_change_of_1_or_for_an_older_month(self):
        st = first_state(IFS)
        self.assertEqual(poll(IFS, set_chart(page(IFS), "Dec 2026", 3), st)[1], [])
        self.assertEqual(poll(IFS, set_chart(page(IFS), "Oct 2026", 70), st)[1], [])

    def test_chart_is_never_an_alert(self):
        st = first_state(ASF)
        st2, flags = poll(ASF, set_chart(page(ASF), "Dec 2026", 900), st)
        self.assertEqual(levels(flags), ["NOTE"])

    def test_new_month_label(self):
        st = first_state(IFSTW)        # the saved chart ends at Nov 2026
        doc = page(IFSTW).replace("'Nov 2026']", "'Nov 2026', 'Dec 2026']", 1)
        dat = re.search(r"data\s*:\s*\[([^\]]*)\]", doc)
        doc = doc[:dat.end(1)] + ", 5" + doc[dat.end(1):]
        st2, flags = poll(IFSTW, doc, st)
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertIn("2026-12 changed from 0 to 5", flags[0]["title"])


# ---------------------------------------------------------------- rule 4: port panel
class PortPanel(unittest.TestCase):
    def test_alert_when_los_angeles_rises_on_the_asf_page(self):
        st = first_state(ASF)
        st2, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2364), st)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertEqual(flags[0]["kind"], "lane_port")
        self.assertIn("Los Angeles rose from 2363 to 2364", flags[0]["title"])

    def test_alert_when_kaohsiung_comes_into_the_asf_panel(self):
        st = first_state(ASF)
        st2, flags = poll(ASF, page(ASF).replace("YANTIAN, CHINA</p>", "KAO HSIUNG, CHINA</p>", 1), st)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("Kaohsiung is new in the port panel with a count of 1597.", flags[0]["title"])        # finding T1 (b)

    def test_no_alert_when_the_count_falls_or_a_different_port_rises(self):
        st = first_state(ASF)
        self.assertEqual(poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2300), st)[1], [])
        self.assertEqual(poll(ASF, set_port(page(ASF), "SAVANNAH, GEORGIA", 3900), st)[1], [])

    def test_no_port_alert_on_the_ifs_pages(self):
        st = first_state(IFS)
        st2, flags = poll(IFS, set_port(page(IFS), "KAO HSIUNG, CHINA", 31), st)
        self.assertEqual(flags, [])
        self.assertEqual(st2["history"][-1]["ports"]["KAO HSIUNG, CHINA"], 31)     # the value is stored


# ---------------------------------------------------------------- layout, history, month table
class LayoutAndState(unittest.TestCase):
    def test_broken_layout_gives_problems_and_no_exception(self):
        for doc, n in (("<html><body><h1>Maintenance</h1></body></html>", 3), ("", 3), ("\x00\xff<<<", 3),
                       (page(IFS).replace("Top ports used by", "Ports"), 1),
                       (page(IFS).replace("labels:", "names:"), 1),
                       (page(IFS).replace('class="dwnnor"', 'class="row2"'), 2)):
            p = tracker.lane_parse(doc)
            self.assertEqual(len(p["problems"]), n, p["problems"])
            st, flags = poll(IFS, doc, first_state(IFS))
            self.assertEqual(flags, [])
            self.assertEqual(st["history"][-1]["problems"], p["problems"])

    def test_no_false_alert_after_a_broken_poll(self):
        st = first_state(ASF)
        st, flags = poll(ASF, "<html>error</html>", st)
        self.assertEqual(flags, [])
        st, flags = poll(ASF, page(ASF), st)        # the page is back with the same content
        self.assertEqual(flags, [])
        st, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2370), st)     # comparison with the last good read
        self.assertEqual(levels(flags), ["ALERT"])

    def test_broken_first_poll_then_good_poll_is_a_first_read(self):
        st, flags = poll(IFS, "<html>error</html>", {})
        self.assertEqual(flags, [])
        doc = add_row(page(IFS), "2026-12-08", "IFS", "ASF GLOBAL LLC", "AM-5901", "Kao Hsiung, China", "Los Angeles, California", "B20")
        st, flags = poll(IFS, doc, st)
        self.assertEqual(levels(flags), ["NOTE"])

    def test_history_has_60_polls_at_most(self):
        st = {}
        for i in range(65):
            st, flags = poll(IFS, page(IFS), st, f"2026-12-{10 + i // 2:02d}T{10 + i % 2}:00:00Z")
        self.assertEqual(len(st["history"]), 60)
        self.assertEqual(tracker.LANE_HISTORY, 60)
        self.assertEqual(st["history"][-1]["ts"], "2026-12-42T10:00:00Z")
        json.dumps(st)          # the state is JSON

    def test_month_table_counts_distinct_bills_and_rows(self):
        st = first_state(IFSTW)       # 5 rows of 2026-11-24 with 2 bills
        self.assertEqual(len(st["months"]["2026-11"]["bills"]), 2)
        self.assertEqual(len(st["months"]["2026-11"]["rows"]), 5)
        st = first_state(ASF)         # 5 rows of 2026-12-04 with 4 bills (one bill has 2 goods texts)
        self.assertEqual(len(st["months"]["2026-12"]["bills"]), 4)
        self.assertEqual(len(st["months"]["2026-12"]["rows"]), 5)
        lines = "\n".join(tracker.lane_report(IFSTW, first_state(IFSTW)))
        self.assertIn("| 2026-11 | 18 | 2 | 5 |", lines)
        self.assertIn("KAO HSIUNG, CHINA 452", lines)
        self.assertIn("OOLU2343183440", lines)
        self.assertNotIn("—", lines)

    def test_report_lines_for_an_empty_state(self):
        self.assertIn("No stored read.", tracker.lane_report(IFS, {}))


# ---------------------------------------------------------------- rule 2: product data
def flat_now() -> dict:
    return json.loads(sorted(SNAPS.glob("*.json"))[-1].read_text())


class ProductWatch(unittest.TestCase):
    def test_no_change_gives_no_alert(self):
        self.assertEqual(tracker.product_check(flat_now(), flat_now()), [])

    def test_saved_snapshots_text_change_only_gives_no_alert(self):
        snaps = sorted(SNAPS.glob("*.json"))
        self.assertGreaterEqual(len(snaps), 2)
        a, b = json.loads(snaps[0].read_text()), json.loads(snaps[-1].read_text())
        self.assertNotEqual(a["product.body_html"], b["product.body_html"])
        self.assertEqual(tracker.product_check(a, b), [])

    def test_present_weight_is_the_placeholder(self):
        f = flat_now()
        self.assertEqual(f["product.variants[0].grams"], 453139)
        self.assertTrue(tracker.is_placeholder(453139))
        self.assertTrue(tracker.is_placeholder(453138.7776))
        self.assertFalse(tracker.is_placeholder(4990))
        self.assertFalse(tracker.is_placeholder(None))

    def test_typed_weight_453139_to_4990(self):
        new = flat_now()
        new["product.variants[0].grams"] = 4990
        new["product.variants[0].weight"] = 4990.0
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        t = flags[0]["title"]
        self.assertEqual(flags[0]["kind"], "product_weight")
        self.assertIn("old value 453139 g (placeholder)", t)
        self.assertIn("new value 4990 g", t)
        self.assertIn("4.99 kg", t)
        self.assertIn("the listing weight of the 2026 piece had a padding factor of approximately 1.48 (GUESS): "
                      "the true mass can be approximately 3.37 kg", t)
        self.assertIn("am-5901_kop", t)
        self.assertNotIn("for each piece", t)       # the title "# included in the Kit of Parts" names no count

    def test_typed_weight_of_the_2_variants(self):
        new = flat_now()
        new["product.variants[0].grams"] = 4990
        new["product.variants[1].grams"] = 20400
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT", "ALERT"])
        self.assertIn("13.78 kg", flags[1]["title"])       # 20.4 / 1.48

    def test_mass_for_each_piece_from_the_variant_title(self):
        old, new = flat_now(), flat_now()
        for f in (old, new):
            f["product.variants[0].title"] = "10 (Qty in Kit of Parts)"
            f["product.variants[0].option1"] = "10 (Qty in Kit of Parts)"
        new["product.variants[0].grams"] = 4990
        flags = tracker.product_check(old, new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("The variant title names 10 pieces: 499 g for each piece from the listing weight, "
                      "approximately 337 g for each piece with the padding factor (GUESS)", flags[0]["title"])

    def test_mass_for_each_piece_from_the_description(self):
        new = flat_now()
        new["product.variants[1].grams"] = 20400
        new["product.body_html"] = "The Kit of Parts has 10 scoring elements. A full field has 210 BIOCORE scoring elements."
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("If this variant has 10 pieces: 2040 g for each piece", flags[0]["title"])
        self.assertIn("If this variant has 210 pieces: 97 g for each piece", flags[0]["title"])
        self.assertEqual(tracker.COUNT_TEXT_RX.findall(flat_now()["product.body_html"]), [])     # the present text names no count
        self.assertEqual(tracker.COUNT_TEXT_RX.findall("Pre-Orders for 2027 Scoring Elements. Ships 1/18 pieces. 1,200 balls. 12 game pieces"), ["12"])

    def test_title_count_is_not_a_fraction(self):
        self.assertEqual(tracker.title_count("10 (Qty in Kit of Parts)"), 10)
        self.assertEqual(tracker.title_count("42 (1/12 of a Full Field)"), 42)
        self.assertIsNone(tracker.title_count("1/5 of Full Field"))
        self.assertIsNone(tracker.title_count("# included in the Kit of Parts"))

    def test_barcode_appears(self):
        new = flat_now()
        new["product.variants[1].barcode"] = "0850012345678"
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertEqual(flags[0]["kind"], "product_barcode")
        self.assertIn("old value none, new value 0850012345678", flags[0]["title"])

    def test_image_count_change(self):
        new = flat_now()
        new["product.images[1].id"] = 42709141094999
        new["product.images[1].src"] = "https://cdn.shopify.com/s/files/1/0644/2303/5052/files/am-5901_2.jpg?v=1"
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertEqual(flags[0]["kind"], "product_images")
        self.assertIn("count of images changed: old value 1, new value 2", flags[0]["title"])
        flags = tracker.product_check(new, flat_now())
        self.assertIn("old value 2, new value 1", flags[0]["title"])

    def test_image_change_with_the_same_count(self):
        new = flat_now()
        new["product.images[0].src"] = "https://cdn.shopify.com/s/files/1/0644/2303/5052/files/am-5901.jpg?v=1790000000"
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("image changed", flags[0]["title"])
        self.assertIn("v=1780496914", flags[0]["title"])
        self.assertIn("v=1790000000", flags[0]["title"])

    def test_variant_title_option_and_image_change(self):
        new = flat_now()
        new["product.variants[0].title"] = "10 (Qty in Kit of Parts)"
        new["product.variants[0].option1"] = "10 (Qty in Kit of Parts)"
        new["product.variants[0].image_id"] = 42709141094572
        new["product.options[0].values[0]"] = "10 (Qty in Kit of Parts)"
        flags = tracker.product_check(flat_now(), new)
        # findings C12 (a) and R1 (c): the title, the option and the product option list are one edit and give one line
        self.assertEqual(levels(flags), ["ALERT"] * 2)
        self.assertEqual(flags[0]["title"].count("old value '# included in the Kit of Parts', new value '10 (Qty in Kit of Parts)'"), 1)
        self.assertIn("text of variant am-5901_kop changed: title and option 1: old value '# included in the Kit of Parts', "
                      "new value '10 (Qty in Kit of Parts)'.", flags[0]["title"])
        self.assertIn("The title names 10 pieces", flags[0]["title"])
        self.assertIn("Product options: old value [Quantity: # included in the Kit of Parts / 1/5 of Full Field], "
                      "new value [Quantity: 10 (Qty in Kit of Parts) / 1/5 of Full Field].", flags[0]["title"])
        self.assertIn("image of variant am-5901_kop changed: old value 'None', new value '42709141094572'", flags[1]["title"])
        # a change of the product option list alone is one line too
        new = flat_now()
        new["product.options[0].values[2]"] = "Full Field"
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("options changed", flags[0]["title"])

    def test_new_variant_and_variant_gone(self):
        new = flat_now()
        for k, v in flat_now().items():
            if k.startswith("product.variants[1]."):
                new[k.replace("[1]", "[2]")] = v
        new["product.variants[2].id"] = 46355672199999
        new["product.variants[2].sku"] = "am-5901_full"
        new["product.variants[2].title"] = "210 (Full Field)"
        new["product.variants[2].grams"] = 21000
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("new variant am-5901_full", flags[0]["title"])
        self.assertIn("100 g for each piece", flags[0]["title"])
        flags = tracker.product_check(new, flat_now())
        self.assertIn("is gone", flags[0]["title"])

    def test_variant_order_change_is_not_a_change(self):
        new = flat_now()
        for k, v in flat_now().items():
            m = re.match(r"product\.variants\[(\d)\]\.(.+)", k)
            if m:
                new[f"product.variants[{1 - int(m.group(1))}].{m.group(2)}"] = v
        self.assertEqual(tracker.product_check(flat_now(), new), [])

    def test_weight_back_to_the_placeholder_is_a_note(self):
        old = flat_now()
        old["product.variants[0].grams"] = 4990
        self.assertEqual(levels(tracker.product_check(old, flat_now())), ["NOTE"])

    def test_empty_and_odd_input_gives_no_exception(self):
        self.assertEqual(tracker.product_check({}, {}), [])
        tracker.product_check({}, flat_now())
        tracker.product_check(flat_now(), {})
        tracker.product_check({"product.variants[0].grams": "x"}, {"product.variants[0].grams": None})


# ---------------------------------------------------------------- handlers with a stub in place of the fetch
class HandlerCase(unittest.TestCase):
    """h_importkey and h_json with saved input. tracker.fetch is a stub: no request. All files go to a new folder."""

    def setUp(self):
        (HERE / "tmp").mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=HERE / "tmp"))
        self.keep = {(mod, n): getattr(mod, n) for mod, names in ((tracker, ("DATA", "STATE_DIR", "SNAP_DIR", "EVENTS", "REPORT", "HEALTH", "fetch")),
                                                                  (correlate, ("DATA", "SHIPMENTS", "MANUAL", "OUT"))) for n in names}
        d = self.tmp / "data"
        d.mkdir()
        tracker.DATA, tracker.STATE_DIR, tracker.SNAP_DIR = d, d / "state", d / "snapshots"
        tracker.EVENTS, tracker.REPORT, tracker.HEALTH = d / "events.jsonl", d / "REPORT.md", d / "health.json"
        correlate.DATA, correlate.SHIPMENTS, correlate.MANUAL, correlate.OUT = d, d / "shipments.jsonl", d / "manual", d / "CORRELATION.md"
        self.calls = []
        self.answers = {}

        def stub(url, *a, **k):
            self.calls.append(url)
            body = self.answers[url]
            return tracker.Fetched(200, body.encode("utf-8") if isinstance(body, str) else body)
        tracker.fetch = stub
        cfg = json.loads((REPO / "sources.json").read_text())
        self.cfg = {"alert_score": cfg["alert_score"], "keywords": cfg["keywords"], "sources": []}
        ik = next(s for s in cfg["sources"] if s["id"] == "importkey_companies")
        self.ik = dict(ik, companies=[c for c in ik["companies"] if c.get("lane_watch")])
        self.product = next(s for s in cfg["sources"] if s["id"] == "andymark_am5901_product")
        self.cfg["sources"] = [self.ik, self.product]
        for slug in (ASF, IFS, IFSTW):
            self.answers[f"https://importkey.com/i/{slug}"] = page(slug)

    def tearDown(self):
        for (mod, n), v in self.keep.items():
            setattr(mod, n, v)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_source(self, src):
        run = tracker.Run(self.cfg)
        out = io.StringIO()
        with redirect_stdout(out):
            tracker.HANDLERS[src["type"]](src, run)
        return run, out.getvalue().splitlines()


class Handlers(HandlerCase):
    def test_the_3_pages_have_the_watch_switch_in_sources_json(self):
        self.assertEqual(sorted(c["slug"] for c in self.ik["companies"]), sorted([ASF, IFS, IFSTW]))
        # decision D1 (round 51): the ASF page watches Kaohsiung only, and a row with only a US west coast port is a NOTE
        self.assertEqual([c.get("lane_port_alert") for c in self.ik["companies"] if c["slug"] == ASF], [["Kaohsiung"]])
        self.assertEqual([c.get("lane_west_level") for c in self.ik["companies"] if c["slug"] == ASF], ["NOTE"])
        self.assertEqual([(c.get("lane_port_alert"), c.get("lane_west_level")) for c in self.ik["companies"] if c["slug"] != ASF], [(None, None)] * 2)
        self.assertTrue(self.product.get("product_watch"))

    def test_importkey_handler_first_poll_then_new_row_then_broken_page(self):
        run, lines = self.run_source(self.ik)
        self.assertEqual(sorted(self.calls), sorted(self.answers))                  # each page one time
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [])
        self.assertEqual(len([l for l in lines if l.startswith("NOTE")]), 3)
        self.assertEqual(run.health["importkey_companies"]["status"], "ok")
        self.assertIn("lane watch (round 50): 3 pages", run.health["importkey_companies"]["note"])
        for slug in (ASF, IFS, IFSTW):
            st = json.loads((tracker.STATE_DIR / f"importkey_lane_{slug}.json").read_text())
            self.assertEqual(len(st["history"]), 1)
        self.assertTrue(all(e["baseline"] for e in run.events if e["kind"].startswith("lane_")))

        # poll 2: a new row to ASF GLOBAL on the IFS page. On the ASF page: a chart change, a rise of Los Angeles, and Kaohsiung
        # comes into the panel. Decision D1 (round 51): Los Angeles is not a watched port of the ASF page.
        self.calls.clear()
        self.answers[f"https://importkey.com/i/{IFS}"] = add_row(page(IFS), "2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC",
                                                                 "KK-AM5901 940 CTNS", "Kao Hsiung, China", "Los Angeles, California", "ONEYTPEG90000001")
        self.answers[f"https://importkey.com/i/{ASF}"] = set_port(set_chart(page(ASF), "Dec 2026", 260), "LOS ANGELES, CALIFORNIA", 2370).replace(
            "YANTIAN, CHINA</p>", "KAO HSIUNG, CHINA</p>", 1)
        run, lines = self.run_source(self.ik)
        self.assertEqual(len(self.calls), 3)
        alerts = [l for l in lines if l.startswith("ALERT ")]
        notes = [l for l in lines if l.startswith("NOTE ")]
        self.assertEqual(len(alerts), 2, lines)
        self.assertTrue(any("ONEYTPEG90000001" in l and "lane rule 1" in l and "lane rule 2" in l for l in alerts))
        self.assertTrue(any("Kaohsiung is new in the port panel with a count of 1597." in l for l in alerts))
        self.assertFalse(any("Los Angeles rose" in l for l in lines))
        self.assertEqual(len(notes), 1)
        self.assertIn("2026-12 changed from 223 to 260", notes[0])
        alert_score = self.cfg["alert_score"]
        ev = {e["kind"]: e for e in run.events}
        self.assertGreaterEqual(ev["lane_row"]["score"], alert_score)
        self.assertGreaterEqual(ev["lane_port"]["score"], alert_score)
        self.assertLess(ev["lane_chart"]["score"], alert_score)
        self.assertEqual(set(ev["lane_row"]), {"ts", "source", "kind", "title", "url", "detail", "score", "hits", "baseline"})   # the event format
        self.assertIn("correlation: combined", ev["lane_row"]["detail"])

        # poll 3: one page has a different layout. A health warning, no exception, no alert.
        self.answers[f"https://importkey.com/i/{ASF}"] = "<html><body>Service is not available</body></html>"
        run, lines = self.run_source(self.ik)
        h = run.health["importkey_companies"]
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith("LAYOUT WARNING: asf-global-llc (chart, panel, rows); "), h["note"])       # finding C11
        self.assertTrue(any("port panel not found" in l for l in lines))       # the NOTE line of the output has the full text
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [])
        self.assertTrue(any(l.startswith("NOTE lane watch " + ASF) and "layout" in l for l in lines))

        # the report has the section, made by the report writer
        tracker.EVENTS.write_text("".join(json.dumps(e) + "\n" for e in run.events))
        tracker.write_report(self.cfg, run.ts, run.health)
        rep = tracker.REPORT.read_text()
        self.assertIn("## 7. Round 50 watch rules", rep)
        self.assertIn("KAO HSIUNG, CHINA 29", rep)
        self.assertIn("ONEYTPEG90000001", rep)
        self.assertIn("2026-12 260", rep)              # the last good chart of the ASF page
        self.assertIn("month chart not found", rep)
        self.assertNotIn("—", rep)

    def test_lane_fault_does_not_stop_the_importkey_handler(self):
        keep = tracker.lane_check
        tracker.lane_check = lambda *a, **k: 1 / 0
        try:
            run, lines = self.run_source(self.ik)
        finally:
            tracker.lane_check = keep
        self.assertEqual(run.health["importkey_companies"]["status"], "error")
        self.assertIn("ZeroDivisionError", run.health["importkey_companies"]["note"])
        self.assertIn("LANE WATCH FAULT: ", run.health["importkey_companies"]["note"])      # finding C9: a code fault is not a layout warning
        self.assertNotIn("LAYOUT WARNING", run.health["importkey_companies"]["note"])
        self.assertTrue((tracker.STATE_DIR / "importkey_companies.json").exists())    # the record check stored its state

    def test_json_handler_typed_weight(self):
        url = self.product["url"]
        self.answers[url] = json.dumps(flat_now())
        run, lines = self.run_source(self.product)             # first read: no comparison
        self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [])
        new = flat_now()
        new["product.variants[0].grams"] = 4990
        new["product.variants[0].barcode"] = "0850012345678"
        self.answers[url] = json.dumps(new)
        self.calls.clear()
        run, lines = self.run_source(self.product)
        self.assertEqual(self.calls, [url])                    # one request, as before
        alerts = [l for l in lines if l.startswith("ALERT ")]
        self.assertEqual(len(alerts), 2)
        self.assertIn("old value 453139 g (placeholder), new value 4990 g", alerts[0])
        self.assertIn("the true mass can be approximately 3.37 kg", alerts[0])
        kinds = [e["kind"] for e in run.events]
        self.assertEqual(sorted(kinds), ["json_changed", "product_barcode", "product_weight"])
        self.assertTrue(all(e["score"] >= self.cfg["alert_score"] for e in run.events))
        self.assertIn("product watch (round 50): 2 alerts", run.health[self.product["id"]]["note"])
        run, lines = self.run_source(self.product)             # no change: nothing
        self.assertEqual(lines, [])
        self.assertEqual(run.events, [])
        tracker.write_report(self.cfg, run.ts, run.health)
        rep = tracker.REPORT.read_text()
        self.assertIn("weight 4990 g = 4.99 kg", rep)
        self.assertIn("weight 453139 g (placeholder, no typed weight)", rep)


# ---------------------------------------------------------------- tests for the findings of the review (one group for each finding)
def new_row(slug, *a, st=None, **k):
    """Poll 1: the saved page. Poll 2: the saved page plus one row."""
    return poll(slug, add_row(page(slug), *a), st or first_state(slug), **k)


def check(consignee, goods, origin="Kao Hsiung, China", us_port="Los Angeles, California", **k):
    """The level of lane_row_check() for one row: ALERT, NOTE or ""."""
    row = {"arrival_date": "2026-12-08", "shipper": "SOME SHIPPER", "consignee": consignee, "description": goods,
           "origin_port": origin, "us_port": us_port, "bol": "B1"}
    return tracker.lane_row_check(row, PROF, **k)["level"]


TOOLS_640 = ("SOCKETS WRENCH DIE GRINDER 465 CTNS 16 PLTS " * 20)[:640]


class FindingC1LongText(unittest.TestCase):
    def test_watch_word_after_character_600_gives_an_alert(self):
        goods = TOOLS_640 + " KK-AM5901 BIOCORE BALL 940 CTNS"
        st, flags = new_row(IFS, "2026-12-08", "IFS", "COSMIC EXPRESS CORP", goods, "Kao Hsiung, China", "Los Angeles, California", "B1")
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("KK-AM59", flags[0]["title"])
        self.assertIn("goods text near the watch word (character 642): ", flags[0]["detail"])
        self.assertIn("KK-AM5901 BIOCORE BALL", flags[0]["detail"])
        self.assertLess(len(flags[0]["detail"]), 1500)             # the event keeps 1500 characters of the detail
        stored = st["history"][-1]["rows"][0]["description"]
        self.assertEqual(len(stored), tracker.LANE_TEXT_MAX)       # the state file keeps the start of the text only
        # the same long text without the watch word gives nothing, and the key is the hash of the full text
        st2, flags2 = new_row(IFS, "2026-12-08", "IFS", "COSMIC EXPRESS CORP", TOOLS_640 + " OIL DRAIN PAN", "Kao Hsiung, China", "Los Angeles, California", "B1")
        self.assertEqual(flags2, [])
        self.assertNotEqual(st["seen"][-1], st2["seen"][-1])

    def test_same_long_row_in_the_next_poll_is_not_new(self):
        goods = TOOLS_640 + " KK-AM5901"
        a = ("2026-12-08", "IFS", "COSMIC EXPRESS CORP", goods, "Kao Hsiung, China", "Los Angeles, California", "B1")
        st, flags = new_row(IFS, *a)
        self.assertEqual(poll(IFS, add_row(page(IFS), *a), st)[1], [])


class FindingC2PatternForANamedBuyer(unittest.TestCase):
    def test_product_word_and_mm_is_an_alert_for_each_buyer(self):
        for buyer in ("ANE GLOBAL LOGISTICS", "COSMIC EXPRESS CORP", "PG US LLC", "", "ASF GLOBAL LLC"):
            for goods in ("( MM) BALL", "BALL 300MM", "BALLS (300 MM) 940 CTNS", "AM- BALL ( MM)", '" ( MM) SEEDPOD . . . .'):
                self.assertEqual(check(buyer, goods, "Busan, South Korea", "Mobile, Alabama"), "ALERT", (buyer, goods))

    def test_tool_word_and_mm_is_a_note_for_a_named_buyer(self):
        for buyer in ("ANE GLOBAL LOGISTICS", "COSMIC EXPRESS CORP", "WORLDWIDE EXPRESS INC"):
            for goods in ("SOCKET 10MM", "WRENCH 12 MM 400 CTNS", "12MM SOCKETS 40 CTNS", "HOSE 19MM", "25MM VALVE", "WASHERS 8MM"):
                self.assertEqual(check(buyer, goods), "NOTE", (buyer, goods))
        self.assertEqual(check("COSMIC EXPRESS CORP", "25MM MOTOR"), "")         # a routine part word of the profile: no pattern
        self.assertEqual(check("", "SOCKET 10MM", "Busan, South Korea", "Mobile, Alabama"), "ALERT")     # hidden buyer: the rule text gives an ALERT


class FindingC3Q7BuyerSpellings(unittest.TestCase):
    def test_classes(self):
        want = {"asf": ("ASF GLOBAL LLC", "AASF GLOBAL LLC", "ASF-GLOBAL LLC", "ASF GLOBA", "ASF GLOBL LLC", "ASF GLBL LLC", "ASF GLOBAL, LLC.",
                        "A.S.F. GLOBAL LLC", "ASFGLOBAL LLC", "ASF GLOBAL LOGISTICS", "TO ORDER OF ASF GLOBAL", "ASF GLOBAL LLC 874 WALT MILLER"),
                "andymark": ("ANDYMARK INC", "ANDY MARK INC", "ANDY-MARK INC", "AndyMark, Inc."),
                "first": ("FIRST", "FIRST, INC", "F.I.R.S.T.", "UNITED STATES FIRST", "US FIRST", "FIRST LAW", "FOR INSPIRATION AND RECOGNITION OF", "FIRST C/O ANDY"),
                "hidden": ("", None, "No Record", "NOT AVAILABLE.", "XXXXXXXXXXXX", "****", "TO THE ORDER OF", "TO ORDER", "TO THE ORDER OF THE SHIPPER",
                           "TO THE ORDER OF WELLS FARGO BANK", "N/A", "--"),
                "forwarder": ("ANE GLOBAL LOGISTICS", "WELL TRANS SUPPLY CHAIN CO"),
                "other": ("COSMIC EXPRESS CORP", "PG US LLC", "WORLDWIDE EXPRESS INC", "FIRST CHOICE TOOLS INC", "INNOVATION FIRST INTERNATIONAL INC",
                          "PETS FIRST COMPANY", "ASF LOGISTICS INC", "TO THE ORDER OF MERCHSOURCE LLC", "TEXAS F GLOBAL INC", "BRANDY MARKETS", "RANDY OVESON")}
        for cls, names in want.items():
            for n in names:
                self.assertEqual(tracker.lane_buyer(n, PROF), cls, n)

    def test_lane_rule_1_for_the_spellings(self):
        for n in ("AASF GLOBAL LLC", "ASF-GLOBAL LLC", "ASF GLBL LLC", "ANDY-MARK INC", "FIRST, INC", "F.I.R.S.T.", "TO THE ORDER OF", "XXXXXXXXXXXX", "NOT AVAILABLE."):
            st, flags = new_row(IFS, "2026-12-08", "IFS", n, "PLASTIC PARTS", "Kao Hsiung, China", "Los Angeles, California", "B1")
            self.assertEqual(levels(flags), ["ALERT"], n)
            self.assertIn("lane rule 1", flags[0]["title"])
        for n in ("FIRST CHOICE TOOLS INC", "ANE GLOBAL LOGISTICS", "TO THE ORDER OF MERCHSOURCE LLC"):
            self.assertEqual(check(n, "PLASTIC PARTS"), "", n)


class FindingC4PartNumberForms(unittest.TestCase):
    def test_forms_that_the_site_makes(self):
        for goods in ("AM - 5901 BALL", "AM- 5901 BALL", "AM#5901 BALL", "AM.5901 BALL", "AM-59XX BALL", "AM-59 BALL", "am-5901_kop",
                      "BIO CORE BALL", "BIO-CORE BALL", "KK-AMXXXX BALL", "KK-AM-XXXX BALL", "KK-AM BALL", "KKAM5901"):
            self.assertEqual(check("COSMIC EXPRESS CORP", goods, "Shanghai, China", "Savannah, Georgia"), "ALERT", goods)

    def test_am_with_hidden_digits(self):
        self.assertEqual(check("COSMIC EXPRESS CORP", "AM-XXXX PARTS AND KITS"), "NOTE")       # a different named buyer
        self.assertEqual(check("ASF GLOBAL LLC", "AM-XXXX PARTS AND KITS", "Busan, South Korea", "Mobile, Alabama"), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "AM- PARTS AND KITS"), "NOTE")           # "AM-" with no digits: a NOTE only
        self.assertEqual(check("ASF GLOBAL LLC", "AM- PARTS AND KITS", "Busan, South Korea", "Mobile, Alabama"), "NOTE")
        self.assertEqual(check("COSMIC EXPRESS CORP", "AM- INFLATABLE BALL ( MM)"), "ALERT")   # and one product word with a size in mm

    def test_no_match_on_other_numbers(self):
        for goods in ("PARTY CITY ITEM AM59050977-P BALLOON WEIGHT", "ITEM AM60050977-P", "AM1022523", "DELIVERY 8 AM 5900 MAIN ST", "OPEN 9AM-5PM",
                      "AM-590 PARTS", "DIAGRAM 5901", "PROGRAM-5901"):
            self.assertEqual(check("COSMIC EXPRESS CORP", goods), "", goods)


class FindingC5TaiwanPortForms(unittest.TestCase):
    def test_taiwan_port_of_loading(self):
        for origin in ("All Other China (Taiwan) Ports, China", "Taoyuan, Taiwan", "Kaoshiung, Taiwan", "Tai Chung, China", "Chi Lung, China"):
            self.assertEqual(check("ASF GLOBAL LLC", "PLASTIC PARTS", origin, "Savannah, Georgia"), "ALERT", origin)
        for origin in ("Shanghai, China", "Busan, South Korea", "All Other China Ports, China"):
            self.assertEqual(check("ASF GLOBAL LLC", "PLASTIC PARTS", origin, "Savannah, Georgia"), "", origin)

    def test_profile_is_not_changed(self):
        self.assertNotIn("taiwan", PROF["taiwan_ports"])
        self.assertEqual(correlate.load_profile()["taiwan_ports"], PROF["taiwan_ports"])


class FindingC6PartLayout(unittest.TestCase):
    def test_row_with_a_different_date_form_is_a_layout_problem(self):
        for date in ("12/11/2026", "Dec 11, 2026", "2026/12/11", "11-12-2026"):
            doc = add_row(page(ASF), date, "X", "ASF GLOBAL LLC", "PARTS", "Kao Hsiung, China", "Los Angeles, California", "B9")
            p = tracker.lane_parse(doc)
            self.assertEqual(len(p["rows"]), 5)
            self.assertEqual(p["problems"], ["1 row items not read (the first cell is not a date of the form YYYY-MM-DD)"], date)
            self.assertEqual(tracker.lane_short(p["problems"]), "rows")
        for slug in (ASF, IFS, IFSTW):          # the script template of the page is not a row item
            self.assertEqual(tracker.lane_parse(page(slug))["problems"], [])

    def test_chart_with_more_labels_than_values_gives_no_comparison(self):
        doc = page(IFS)
        m = re.search(r"data\s*:\s*\[([^\]]*)\]", doc)
        doc = doc[:m.start(1)] + m.group(1).split(",", 1)[1] + doc[m.end(1):]         # the first value is gone
        p = tracker.lane_parse(doc)
        self.assertEqual(p["problems"], ["month chart has 13 labels and 12 values (no chart comparison)"])
        self.assertIsNone(p["chart"])
        st, flags = poll(IFS, doc, first_state(IFS))
        self.assertEqual(flags, [])                                # no false NOTE of lane rule 3
        rows, chart = tracker._importkey_parse(doc)
        self.assertEqual(tracker.lane_parse(doc, rows, chart)["problems"], p["problems"])      # also with the result of the present parser

    def test_month_label_with_a_different_form(self):
        for bad in ("'Dec 26'", "'Dec2026'", "'2026-12'"):
            p = tracker.lane_parse(page(IFS).replace("'Dec 2026'", bad))
            self.assertEqual(len(p["problems"]), 1, bad)
            self.assertIn("month chart entry not read", p["problems"][0])
            self.assertEqual(tracker.lane_short(p["problems"]), "chart")
            self.assertEqual(poll(IFS, page(IFS).replace("'Dec 2026'", bad), first_state(IFS))[1], [])

    def test_panel_count_that_is_not_a_number(self):
        doc = page(ASF).replace('<p style="text-align: center;">2363</p>', '<p style="text-align: center;">2.364</p>')
        self.assertNotEqual(doc, page(ASF))
        p = tracker.lane_parse(doc)
        self.assertEqual(p["problems"], ["port panel count not read: LOS ANGELES, CALIFORNIA ('2.364')"])
        self.assertEqual(len(p["ports"]), 4)
        self.assertEqual(poll(ASF, doc, first_state(ASF))[1], [])
        doc = page(ASF).replace('<p style="text-align: center;">2363</p>', '<p style="text-align: center;">2,364</p>')
        self.assertEqual(tracker.lane_parse(doc)["ports"]["LOS ANGELES, CALIFORNIA"], 2364)


class FindingC7OneLineForEachBill(unittest.TestCase):
    A = ("2026-12-08", "X", "ASF GLOBAL LLC", "PARTS", "Kao Hsiung, China", "Los Angeles, California")

    def test_bill_number_that_comes_later_and_a_small_text_change(self):
        st, f1 = new_row(ASF, *self.A, "")                         # the row has no bill number
        self.assertEqual(levels(f1), ["ALERT"])
        st, f2 = poll(ASF, add_row(page(ASF), *self.A, "EGLV000222"), st)      # the site adds the bill number
        self.assertEqual(f2, [])
        a = list(self.A)
        a[3] = "PARTS."
        st, f3 = poll(ASF, add_row(page(ASF), *a, "EGLV000222"), st)           # one more character in the text
        self.assertEqual(f3, [])
        a[3] = "PARTS AND AM-5901 BALLS"
        st, f4 = poll(ASF, add_row(page(ASF), *a, "EGLV000222"), st)           # a watch word that the rows before did not have
        self.assertEqual(levels(f4), ["ALERT"])
        self.assertIn("the tracker saw this bill before", f4[0]["title"])
        st, f5 = poll(ASF, add_row(page(ASF), *a, "EGLV000222"), st)
        self.assertEqual(f5, [])

    def test_4_rows_of_one_bill_give_one_line(self):
        doc = page(IFSTW)
        for i in range(4):
            doc = add_row(doc, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES TAIW", "", f"PLASTIC ARTICLES LOT {i}", "Kao Hsiung, China",
                          "Long Beach, California", "OOLU2349999999")
        st, flags = poll(IFSTW, doc, first_state(IFSTW))
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("4 new rows of bill OOLU2349999999", flags[0]["title"])
        self.assertEqual(flags[0]["detail"].count("PLASTIC ARTICLES LOT"), 5)  # the first row, and the list of the 4 rows
        self.assertEqual(len([b for b in st["bills"] if b["bol"] == "OOLU2349999999"]), 1)
        # a fifth row of the bill in the next poll, same cause: no second line
        st, flags = poll(IFSTW, add_row(doc, "2026-12-08", "INTERNATIONAL FREIGHT SERVICES TAIW", "", "PLASTIC ARTICLES LOT 9", "Kao Hsiung, China",
                                        "Long Beach, California", "OOLU2349999999"), st)
        self.assertEqual(flags, [])

    def test_consignee_is_in_the_key_of_a_row(self):
        doc = add_row(page(IFS), "2026-12-08", "IFS", "COSMIC EXPRESS CORP", "PARTS", "Kao Hsiung, China", "Los Angeles, California", "B77")
        st, flags = poll(IFS, doc, first_state(IFS))
        self.assertEqual(flags, [])
        doc = add_row(doc, "2026-12-08", "IFS", "ASF GLOBAL LLC", "PARTS", "Kao Hsiung, China", "Los Angeles, California", "B77")
        st, flags = poll(IFS, doc, st)                             # same bill and same text for a second consignee
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertEqual(len(st["history"][-1]["rows"]), 7)

    def test_bills_of_the_first_read_are_known(self):
        doc = add_row(page(IFS), *self.A, "B88")
        st, flags = poll(IFS, doc, {})
        self.assertEqual(levels(flags), ["NOTE"])
        a = list(self.A)
        a[3] = "PARTS LOT 2"
        st, flags = poll(IFS, add_row(doc, *a, "B88"), st)
        self.assertEqual(flags, [])


class FindingC8Q2PortPanel(unittest.TestCase):
    def test_port_that_leaves_the_panel_and_comes_back(self):
        st = first_state(ASF)
        st, flags = poll(ASF, page(ASF).replace("LOS ANGELES, CALIFORNIA</p>", "TACOMA, WASHINGTON</p>", 1), st)
        self.assertEqual(flags, [])
        for n, want in ((2300, []), (2363, []), (2364, ["ALERT"])):
            st2, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", n), st)
            self.assertEqual(levels(flags), want, n)
        self.assertIn("rose from 2363 to 2364 (+1)", flags[0]["title"])

    def test_port_that_is_absent_for_many_reads_keeps_its_last_count(self):
        st = first_state(ASF)
        for i in range(tracker.LANE_PORT_READS + 2):
            st, flags = poll(ASF, page(ASF).replace("LOS ANGELES, CALIFORNIA</p>", "TACOMA, WASHINGTON</p>", 1), st)
        self.assertEqual(st["port_seen"]["Los Angeles"], 2363)
        self.assertEqual(poll(ASF, page(ASF), st)[1], [])
        self.assertEqual(levels(poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2400), st)[1]), ["ALERT"])

    def test_count_that_moves_between_2_values_gives_one_line(self):
        st, n = first_state(ASF), 0
        for i in range(10):
            st, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2364 - i % 2), st)
            n += len(flags)
        self.assertEqual(n, 1)

    def test_rise_after_a_fall_below_the_highest_count_gives_nothing(self):
        st = first_state(ASF)
        st, f1 = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2350), st)
        st, f2 = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2355), st)
        self.assertEqual((f1, f2), ([], []))

    def test_min_rise_from_sources_json_makes_a_small_rise_a_note(self):
        st = first_state(ASF)
        parsed = tracker.lane_parse(set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2368))
        st2, flags = tracker.lane_check(ASF, parsed, st, PROF, "2026-12-11T10:00:00Z", ("Los Angeles",), port_min_rise={"Los Angeles": 20})
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_port_note")])
        parsed = tracker.lane_parse(set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2383))
        st2, flags = tracker.lane_check(ASF, parsed, st, PROF, "2026-12-11T10:00:00Z", ("Los Angeles",), port_min_rise={"Los Angeles": 20})
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_port")])

    def test_report_names_a_watched_port_that_the_panel_does_not_show(self):
        lines = "\n".join(tracker.lane_report(ASF, first_state(ASF), ("Kaohsiung", "Los Angeles")))
        self.assertIn("Watched ports that the panel does not show: Kaohsiung. The panel shows 5 ports.", lines)
        self.assertNotIn("does not show: Kaohsiung, Los Angeles", lines)
        self.assertNotIn("does not show", "\n".join(tracker.lane_report(IFS, first_state(IFS), ())))


class FindingC9StateWithAWrongForm(unittest.TestCase):
    BAD = ({"rows_init": True, "seen": None, "history": []}, {"rows_init": True, "seen": [], "history": None},
           {"rows_init": True, "seen": [], "history": [1, "x", None]}, {"rows_init": True, "seen": [], "history": [], "months": []},
           {"rows_init": True, "seen": [1, 2], "history": [{"chart": {"2026-12": "2"}, "ports": [], "rows": "x"}]},
           {"rows_init": True, "seen": [], "bills": {"B1": 1}, "nobill": "x", "port_seen": {"Los Angeles": "many"}, "history": []},
           [], "text", {"history": [{"ts": "t", "chart": None, "ports": {"A": 1}, "rows": [1]}]})

    def test_no_exception_and_a_note(self):
        for bad in self.BAD:
            st, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2370), copy.deepcopy(bad))
            self.assertNotIn("ALERT", levels(flags), bad)
            if isinstance(bad, dict):
                self.assertEqual(flags[0]["kind"], "lane_state", bad)
                self.assertIn("the stored state had a wrong form", flags[0]["title"])
            st, flags = poll(ASF, page(ASF), st)                   # the state is good again
            self.assertEqual(flags, [], bad)
            self.assertEqual(tracker.lane_state_clean(st)[1], [])
            json.dumps(st)
            tracker.lane_report(ASF, bad)                          # the report writer gets the same file

    def test_lost_row_list_makes_a_first_read(self):
        doc = add_row(page(IFS), "2026-12-08", "IFS", "ASF GLOBAL LLC", "AM-5901", "Kao Hsiung, China", "Los Angeles, California", "B1")
        st, flags = poll(IFS, doc, {"rows_init": True, "seen": None, "history": []})
        self.assertEqual([f["kind"] for f in flags], ["lane_state", "lane_first_read"])
        self.assertIn("The next read of the rows is a first read.", flags[0]["title"])
        self.assertTrue(st["rows_init"])

    def test_good_state_is_not_changed(self):
        st = first_state(IFS)
        clean, bad = tracker.lane_state_clean(json.loads(json.dumps(st, sort_keys=True)))
        self.assertEqual(bad, [])
        self.assertEqual(clean, st)


class FindingC10C11T1Texts(unittest.TestCase):
    def test_panel_is_in_the_order_of_the_page_after_the_state_file(self):
        st = json.loads(json.dumps(first_state(ASF), indent=1, sort_keys=True))         # the form of save_state()
        lines = tracker.lane_report(ASF, st)
        self.assertIn("- Port panel (the highest count first): VUNG TAU, VIETNAM 6188; SAVANNAH, GEORGIA 3856; LOS ANGELES, CALIFORNIA 2363; "
                      "NEW YORK/NEWARK AREA, NEWARK, NEW JERSEY 1895; YANTIAN, CHINA 1597.", lines)
        st, flags = poll(ASF, set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2364), st)
        self.assertIn("panel now: VUNG TAU, VIETNAM 6188; SAVANNAH, GEORGIA 3856; LOS ANGELES, CALIFORNIA 2364; ", flags[0]["detail"])
        self.assertIn("panel before: VUNG TAU, VIETNAM 6188; SAVANNAH, GEORGIA 3856; LOS ANGELES, CALIFORNIA 2363; ", flags[0]["detail"])

    def test_rule_names(self):
        st, flags = new_row(IFS, "2026-12-08", "IFS", "ASF GLOBAL LLC", "RUGBY BALLS", "Kao Hsiung, China", "Los Angeles, California", "B1")
        self.assertIn("Cause: lane rule 2: the goods text has RUGBY; lane rule 1: Taiwan port of loading and US west coast port of unlading", flags[0]["title"])
        text = "\n".join(tracker.round50_lines({"sources": []}))
        self.assertIn("Lane rules 1 to 4: ", text)
        self.assertIn("Product rule: ", text)
        src = (REPO / "tracker.py").read_text()
        self.assertIsNone(re.search(r"(?<![Ll]ane )(?<![Pp]roduct )\b[Rr]ule [1-4]\b", src))       # no "rule 2" with 2 meanings

    def test_reading_sentence_of_the_month_table(self):
        text = "\n".join(tracker.lane_report(IFSTW, first_state(IFSTW)))
        self.assertIn("the chart counts bills, not rows.", text)
        self.assertNotIn("(containers)", text)


class FindingC12R1Product(unittest.TestCase):
    def test_title_change_and_typed_weight_give_2_lines(self):
        new = flat_now()
        for k in ("product.variants[0].title", "product.variants[0].option1", "product.options[0].values[0]"):
            new[k] = "10 (Qty in Kit of Parts)"
        new["product.variants[0].grams"] = 4990
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual([f["kind"] for f in flags], ["product_weight", "product_variant"])
        self.assertIn("499 g for each piece", flags[0]["title"])

    def test_answer_with_no_product_data_gives_one_alert(self):
        for new in ({"errors": "Not Found"}, {}, {"product.id": 1}):
            flags = tracker.product_check(flat_now(), new)
            self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "product_no_data")])
            self.assertIn("the answer has no product data", flags[0]["title"])
            self.assertIn("2 variants and 1 image.", flags[0]["title"])            # finding T1 (c): "1 image"
        self.assertEqual([f["level"] for f in tracker.product_check({"errors": "Not Found"}, flat_now())], ["NOTE"])

    def test_variant_ids_absent_in_one_read(self):
        no_id = {k: v for k, v in flat_now().items() if not re.match(r"product\.variants\[\d\]\.id$", k)}
        self.assertEqual(tracker.product_check(flat_now(), no_id), [])
        self.assertEqual(tracker.product_check(no_id, flat_now()), [])
        self.assertEqual(tracker.product_check(no_id, no_id), [])
        no_id["product.variants[0].grams"] = 4990
        flags = tracker.product_check(flat_now(), no_id)
        self.assertEqual([f["kind"] for f in flags], ["product_weight"])

    def test_second_placeholder_gets_no_mass_reading(self):
        for grams, cause in ((453592, "a full number of pounds (1000 lb)"), (45359, "a full number of pounds (100 lb)"), (226796, "a full number of pounds (500 lb)"),
                             (150000, "more than 100 kg")):
            new = flat_now()
            new["product.variants[0].grams"] = grams
            flags = tracker.product_check(flat_now(), new)
            self.assertEqual(levels(flags), ["ALERT"], grams)
            self.assertIn("The value can be a second placeholder: the value is " + cause, flags[0]["title"])
            self.assertNotIn("true mass", flags[0]["title"])
            self.assertNotIn("TYPED WEIGHT", flags[0]["title"])
        self.assertEqual(tracker.odd_weight(4990), "")
        self.assertEqual(tracker.odd_weight(20400), "")
        self.assertEqual(tracker.odd_weight(99000), "")
        self.assertEqual(tracker.odd_weight(45000), "")            # 99.2 lb
        self.assertNotEqual(tracker.odd_weight(99790), "")         # 220 lb is 99790 g: a full number of pounds from 100 lb up
        self.assertEqual(tracker.odd_weight(22680), "")            # 50 lb: below 100 lb, a typed weight

    def test_one_pound_is_a_typed_weight_with_a_caution(self):
        new = flat_now()
        new["product.variants[0].grams"] = 454
        flags = tracker.product_check(flat_now(), new)
        self.assertIn("TYPED WEIGHT", flags[0]["title"])
        self.assertIn("A weight of 1 lb can be a default value of the shop.", flags[0]["title"])

    def test_change_between_2_placeholder_values(self):
        new = flat_now()
        new["product.variants[0].grams"] = 453140
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["NOTE"])
        self.assertIn("is a placeholder value: old value 453139 g (placeholder), new value 453140 g (placeholder).", flags[0]["title"])
        self.assertNotIn("again", flags[0]["title"])

    def test_grams_as_text(self):
        new = flat_now()
        new["product.variants[0].grams"] = "4990"
        flags = tracker.product_check(flat_now(), new)
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("TYPED WEIGHT", flags[0]["title"])
        self.assertIn("the true mass can be approximately 3.37 kg", flags[0]["title"])
        old = flat_now()
        old["product.variants[0].grams"] = "453139"
        self.assertEqual(tracker.product_check(old, flat_now()), [])
        new["product.variants[0].grams"] = "heavy"
        flags = tracker.product_check(flat_now(), new)
        self.assertIn("This is not a typed weight.", flags[0]["title"])

    def test_title_count_is_1_to_999(self):
        self.assertIsNone(tracker.title_count("2027 Kit"))
        self.assertIsNone(tracker.title_count("1000 pieces"))
        self.assertEqual(tracker.title_count("999 pieces"), 999)
        self.assertEqual(tracker.title_count("1 (Single)"), 1)

    def test_one_image_text(self):
        new = flat_now()
        new["product.images[0].src"] = "https://cdn.shopify.com/s/files/1/0644/2303/5052/files/am-5901.jpg?v=1790000000"
        self.assertIn("image changed (1 image): ", tracker.product_check(flat_now(), new)[0]["title"])


class FindingC13PatternTime(unittest.TestCase):
    def test_time_of_the_mm_pattern_and_of_the_row_check_is_small(self):
        import time
        for text in (" " * 20000, "1" * 20000, "( " * 10000, "MM " * 6000, "AM- " * 5000, "K K " * 5000, "NO: " * 5000, "\t \n" * 7000):
            t = time.perf_counter()
            tracker.MM_RX.search(text)
            tracker.one_word_mm(text, PROF)
            tracker.lane_row_check({"description": text, "consignee": text[:300], "origin_port": text[:300], "us_port": "x", "bol": "b"}, PROF)
            self.assertLess(time.perf_counter() - t, 1.0, repr(text[:6]))

    def test_whitespace_is_one_space_for_the_check_and_for_the_key(self):
        a = {"description": "(150   MM)\n\tSEEDPOD", "consignee": "", "bol": "B1"}
        b = {"description": "(150 MM) SEEDPOD", "consignee": "", "bol": "B1"}
        self.assertEqual(tracker.one_word_mm(a["description"], PROF), "SEEDPOD")
        self.assertEqual(tracker.lane_row_key(a), tracker.lane_row_key(b))


class FindingQ1WestCoastRowsOfTheAsfPage(unittest.TestCase):
    """The rule text gives an ALERT for each new ASF row to a US west coast port. The code keeps this.
    2 switches of sources.json can make the page more quiet. The owner of the rules decides."""
    ROW = ("2026-12-08", "ASF ASIA SHANGHAI LIMITED", "ASF GLOBAL LLC", "UPHOLSTERED FURNITURE SOFA", "Yantian, China", "Los Angeles, California", "B2")
    TW = ("2026-12-08", "IFS", "ASF GLOBAL LLC", "PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "B3")

    def lane(self, row, **k):
        return tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), *row)), first_state(ASF), PROF, "2026-12-11T10:00:00Z", **k)[1]

    def test_default_is_the_rule_text(self):
        self.assertEqual(levels(self.lane(self.ROW)), ["ALERT"])

    def test_switch_lane_us_ports(self):
        self.assertEqual(self.lane(self.ROW, us_ports=()), [])
        self.assertEqual(levels(self.lane(self.TW, us_ports=())), ["ALERT"])

    def test_switch_lane_west_level(self):
        flags = self.lane(self.ROW, west_level="NOTE")
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertEqual(levels(self.lane(self.TW, west_level="NOTE")), ["ALERT"])                     # a Taiwan port of loading
        row = list(self.ROW)
        row[3] = "AM-5901 BALLS"
        self.assertEqual(levels(self.lane(row, west_level="NOTE")), ["ALERT"])                         # a watch word
        self.assertEqual(check("ASF GLOBAL LLC", "SOFA", "Yantian, China", "Los Angeles, California", west_level="x"), "ALERT")

    def test_switches_are_not_set_in_sources_json(self):
        # Decision D1 (round 51): the switch "lane_west_level" is set to NOTE for the ASF page, and only there.
        # The 2 other switches are not set.
        cfg = json.loads((REPO / "sources.json").read_text())
        text = json.dumps(cfg)
        self.assertEqual(text.count("lane_west_level"), 1)
        self.assertNotIn("lane_us_ports", text)
        self.assertNotIn("lane_port_min_rise", text)
        asf = [c for s in cfg["sources"] if s["type"] == "importkey" for c in s["companies"] if isinstance(c, dict) and c["slug"] == ASF]
        self.assertEqual([(c.get("lane_west_level"), c.get("lane_port_alert")) for c in asf], [("NOTE", ["Kaohsiung"])])
        # the row of the finding (furniture, Yantian > Los Angeles) with the values of sources.json: a NOTE. A Taiwan port: an ALERT.
        k = dict(port_alert=tuple(asf[0]["lane_port_alert"]), west_level=asf[0]["lane_west_level"])
        self.assertEqual([(f["level"], f["kind"]) for f in self.lane(self.ROW, **k)], [("NOTE", "lane_row_note")])
        self.assertEqual(levels(self.lane(self.TW, **k)), ["ALERT"])


class FindingQ3WordLimits(unittest.TestCase):
    def test_built_rows(self):
        self.assertEqual(check("ASF GLOBAL LLC", "BOARD GAME PIECES AND DICE HTS 9504", "Ningbo, China", "Savannah, Georgia"), "")
        self.assertEqual(check("ASF GLOBAL LLC", "GAME PIECES 940 CTNS", "Ningbo, China", "Savannah, Georgia"), "ALERT")
        self.assertEqual(check("PARTY CITY CORP", "PARTY CITY ITEM AM59050977-P BALLOON WEIGHT", "Ningbo, China", "Savannah, Georgia"), "")
        self.assertEqual(check("X INC", "DELIVERY 8 AM 5900 MAIN ST", "Ningbo, China", "Savannah, Georgia"), "")
        # RUGBY is a word of the rule text: an ALERT for each buyer
        self.assertEqual(check("DICKS SPORTING GOODS INC", "SPORTING GOODS: SOCCER BALL, BASKETBALL, RUGBY BALL, VOLLEYBALL, PUMP 1200 CTNS",
                               "Ningbo, China", "Savannah, Georgia"), "ALERT")


class FindingQ4TileTextAndOtherParts(unittest.TestCase):
    def test_tile_text_with_other_goods_keeps_the_alert(self):
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM2499 - FIRST FTC SOFT TILES; KK-AM6100 - FIRST FRC FOAM BALL 150MM"), "ALERT")
        self.assertEqual(check("ASF GLOBAL LLC", "FTC SOFT TILES 500 CTNS AND 940 CTNS PLASTIC BALLS"), "ALERT")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM2499 - FIRST FTC SOFT TILES; KK-AM - FIRST FRC ITEM"), "ALERT")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM2499 - First Ftc Soft Tiles 500 CTNS"), "NOTE")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM2499 - FIRST FTC SOFT TILES (EVA FOAM TILES) 500 CTNS"), "NOTE")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM - FIRST FTC SOFT TILES"), "NOTE")
        self.assertEqual(check("COSMIC EXPRESS CORP", "KK-AM2499 - First Ftc Soft Tiles 500 CTNS"), "NOTE")

    def test_other_kk_am_numbers(self):
        self.assertEqual(check("COSMIC EXPRESS CORP", "KK-AM6100 - FIRST FRC GAME BALL"), "NOTE")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM6100 - FIRST FRC GAME BALL", "Shanghai, China", "Savannah, Georgia"), "ALERT")
        self.assertEqual(check("", "KK-AM6100 - FIRST FRC GAME BALL", "Shanghai, China", "Savannah, Georgia"), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "KK-AMXXXX - FIRST FRC XXXX"), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "KK-AM5901 - FIRST FRC"), "ALERT")


class FindingQ5PatternWords(unittest.TestCase):
    def test_bill_words_and_material_words_are_not_goods_words(self):
        for goods in ("(150 MM) BALL 940 CTNS", "(150 MM) BALL FREIGHT COLLECT", "( MM) BALL SC XXXXXXX", "( MM) BALL S/C: XXXXXXXX BULLET NO:GCFL",
                      "150MM PU FOAM BALL", "FOAM BALL 150MM", "BALL SIZE 150MM HS CODE 9506.62", "PO# 12345 BALL (150MM)"):
            self.assertEqual(tracker.one_word_mm(goods, PROF), "BALL", goods)
        self.assertEqual(tracker.one_word_mm("FOAM 150MM", PROF), "FOAM")
        for goods in ("SAFETY GLASSES 150MM", "SOFA CHAIR 150MM", "NOZZLE POD 150MM", "BALL", "2PK 9OZ INS ACT SC XXXXXXX BULLET NO:GCFL FREIGHT COLLECT"):
            self.assertEqual(tracker.one_word_mm(goods, PROF), "", goods)

    def test_asf_row_in_the_usual_text_form(self):
        st, flags = new_row(ASF, "2026-12-08", "NINGBO KEYUN LOGISTICS CO LTD", "ASF GLOBAL LLC", "(150 MM) BALL 940 CTNS FREIGHT COLLECT SC XXXXXXX BULLET NO:GCFL",
                            "Ning Bo, China", "Norfolk, Virginia", "CMDU0000001")
        self.assertEqual(levels(flags), ["ALERT"])
        self.assertIn("one product word (BALL) and a size in mm", flags[0]["title"])


class FindingQ6WordsWithASpace(unittest.TestCase):
    def test_word_that_the_site_cut(self):
        self.assertEqual(check("ASF GLOBAL LLC", "( MM) ROUNDB ALL", "Ningbo, China", "Norfolk, Virginia"), "ALERT")
        self.assertEqual(check("ASF GLOBAL LLC", "BIOC ORE SCORING ELEM ENT 940 CTNS", "Ningbo, China", "Savannah, Georgia"), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "KK-AM5 901 - FIRST FRC BALL"), "ALERT")
        self.assertEqual(check("ASF GLOBAL LLC", "KK-AM24 99 - FIRST FTC SOF T TILES"), "NOTE")
        self.assertEqual(check("COSMIC EXPRESS CORP", "ROUND BALL 940 CTNS"), "NOTE")
        self.assertEqual(check("ASF GLOBAL LLC", "ROUND BALL 940 CTNS", "Ningbo, China", "Savannah, Georgia"), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "ROUND BALL KNOBS AND HANDLES 40 CTNS"), "")      # hardware goods of a named buyer
        self.assertEqual(check("COSMIC EXPRESS CORP", "GROUND BALLAST 40 CTNS"), "")
        self.assertEqual(check("COSMIC EXPRESS CORP", "AMBIOCORE"), "ALERT")


class FindingQ8HiddenBuyerWithRoutineGoods(unittest.TestCase):
    def test_rule_text_is_kept(self):
        # Decision D2 (round 51): a hidden buyer with routine goods (no watch word, no product word) gives a NOTE.
        # The rule text is kept for a hidden buyer with an empty goods text or with a text that has no routine word.
        self.assertEqual(check("No Record", "94 CTNS = 4 PLTS OIL SEALS HS CODE:8487.90 SCAC CODE: CXNC HB/L NO: IFS2612001",
                               "Kao Hsiung, China", "Long Beach, California"), "NOTE")
        self.assertEqual(check("No Record", "", "Kao Hsiung, China", "Long Beach, California"), "ALERT")
        self.assertEqual(check("No Record", "94 CTNS = 4 PLTS PLASTIC ARTICLES", "Kao Hsiung, China", "Long Beach, California"), "ALERT")


# ---------------------------------------------------------------- finding A1: one request for each page, and the stop rule
class FindingA1AccessRules(unittest.TestCase):
    """tracker._curl is a stub: no request. time.sleep is a stub that counts the wait. All files go to a new folder."""
    A, I, T = (f"https://importkey.com/i/{s}" for s in (ASF, IFS, IFSTW))

    def setUp(self):
        import time
        (HERE / "tmp").mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=HERE / "tmp"))
        self.keep = {(mod, n): getattr(mod, n) for mod, names in ((tracker, ("DATA", "STATE_DIR", "SNAP_DIR", "EVENTS", "REPORT", "HEALTH", "_curl")),
                                                                  (correlate, ("DATA", "SHIPMENTS", "MANUAL", "OUT")), (time, ("sleep",))) for n in names}
        d = self.tmp / "data"
        d.mkdir()
        tracker.DATA, tracker.STATE_DIR, tracker.SNAP_DIR = d, d / "state", d / "snapshots"
        tracker.EVENTS, tracker.REPORT, tracker.HEALTH = d / "events.jsonl", d / "REPORT.md", d / "health.json"
        correlate.DATA, correlate.SHIPMENTS, correlate.MANUAL, correlate.OUT = d, d / "shipments.jsonl", d / "manual", d / "CORRELATION.md"
        tracker._host_stopped.clear()
        tracker._last_hit.clear()
        self.log, self.fault = [], {}
        self.waits = []                 # the wait before each request to importkey.com

        def fake_sleep(s):
            self.slept += s
        time.sleep = fake_sleep
        self.slept = 0.0

        def stub(url, timeout, headers, follow):
            self.log.append(url)
            self.waits.append(self.slept)
            self.slept = 0.0
            self.assertFalse(headers)                              # no extra header
            kind = self.fault.get(url)
            if callable(kind):
                kind = kind(self.log.count(url))
            if kind in (401, 403, 429, 503):
                return tracker.Fetched(kind, b"<html>refused</html>"), ""
            if kind == "timeout":
                return tracker.Fetched(0, b"", "curl exit 28: Operation timed out"), ""
            if kind == "captcha":
                return tracker.Fetched(200, b"<html><title>Just a moment...</title><body>captcha</body></html>"), ""
            if kind == "big captcha":
                return tracker.Fetched(200, b"<html><title>Just a moment...</title><body>" + b"x" * 30000 + b"</body></html>"), ""
            if kind == "empty":
                return tracker.Fetched(200, b""), ""
            if "/i/" in url:
                f = PAGES / (url.rsplit("/", 1)[1] + ".html")
                return tracker.Fetched(200, f.read_bytes() if f.exists() else b"<html><body><ul></ul><p>No data found</p></body></html>"), ""
            return tracker.Fetched(200, b"<html><body><p>No shipments</p></body></html>"), ""
        tracker._curl = stub
        cfg = json.loads((REPO / "sources.json").read_text())
        self.cfg = cfg
        self.sources = [s for s in cfg["sources"] if not s.get("disabled") and "importkey.com" in json.dumps(s.get("url", "")) or s["type"] == "importkey"]
        self.ik = next(s for s in self.sources if s["type"] == "importkey")
        self.slugs = [c if isinstance(c, str) else c["slug"] for c in self.ik["companies"]]

    def tearDown(self):
        for (mod, n), v in self.keep.items():
            setattr(mod, n, v)
        tracker._host_stopped.clear()
        tracker._last_hit.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def poll(self):
        run = tracker.Run(self.cfg)
        out = io.StringIO()
        with redirect_stdout(out):
            for s in self.sources:
                tracker.HANDLERS[s["type"]](s, run)
        return run, out.getvalue().splitlines()

    def test_all_pages_answer_one_request_for_each_page(self):
        run, lines = self.poll()
        self.assertEqual(len(self.log), 52)
        self.assertEqual(len(set(self.log)), 52)
        self.assertTrue(all(w >= 2.9 for w in self.waits[1:]), min(self.waits[1:]))       # 3 seconds or more between 2 requests
        self.assertEqual(run.health["importkey_companies"]["status"], "ok")
        self.assertEqual(tracker._host_stopped, {})

    def test_timeout_one_request_and_no_more_request_in_the_run(self):
        self.fault[self.A] = "timeout"
        run, lines = self.poll()
        n = self.slugs.index(ASF) + 1
        self.assertEqual(self.log.count(self.A), 1)                # no second try
        self.assertEqual(len(self.log), n)                         # no page after it, and no /countries/ page
        self.assertEqual(self.log[-1], self.A)
        h = run.health["importkey_companies"]
        self.assertEqual(h["status"], "blocked")
        self.assertTrue(h["note"].startswith(f"STOPPED at {ASF}: curl exit 28"), h["note"])       # finding T1 (h): the note names the page
        self.assertIn(f"{n - 1} of {len(self.slugs)} pages read, no more request to importkey.com in this run", h["note"])
        for s in self.sources:
            if s["type"] == "page":
                self.assertEqual(run.health[s["id"]]["status"], "error")
                self.assertIn("no request: the run stopped for importkey.com", run.health[s["id"]]["note"])
        # the state of the pages that were read is stored: the next poll does not store their rows again
        st = json.loads((tracker.STATE_DIR / "importkey_companies.json").read_text())
        self.assertEqual(len(st["companies"]), n - 1)
        rows_1 = (tracker.DATA / "shipments.jsonl").read_text().count("\n")
        tracker._host_stopped.clear()                              # the next scheduled run is a new process
        self.fault.clear()
        self.log.clear()
        run, lines = self.poll()
        self.assertEqual(len(self.log), 52)
        first_pages = [u.rsplit("/", 1)[1] for u in self.log[:n - 1]]
        new_records = [json.loads(l) for l in (tracker.DATA / "shipments.jsonl").read_text().splitlines()[rows_1:]]
        self.assertFalse([r for r in new_records if r["source_url"].rsplit("/", 1)[1] in first_pages])

    def test_refusal_stops_the_run_for_the_host(self):
        for code in (401, 403, 429):
            tracker._host_stopped.clear()
            self.log.clear()
            self.fault = {self.I: code}
            run, lines = self.poll()
            self.assertEqual(len(self.log), self.slugs.index(IFS) + 1, code)
            self.assertEqual(run.health["importkey_companies"]["status"], "blocked")
            self.assertIn(f"STOPPED at {IFS}: HTTP {code}", run.health["importkey_companies"]["note"])

    def test_bot_check_page_with_http_200_stops_the_run_for_the_host(self):
        for kind in ("captcha", "big captcha"):
            tracker._host_stopped.clear()
            self.log.clear()
            self.fault = {self.A: kind}
            run, lines = self.poll()
            self.assertEqual(len(self.log), self.slugs.index(ASF) + 1, kind)
            self.assertEqual(run.health["importkey_companies"]["status"], "blocked")
            self.assertIn("bot check", run.health["importkey_companies"]["note"])
            self.assertEqual([l for l in lines if l.startswith("ALERT")], [])
            self.assertFalse((tracker.STATE_DIR / f"importkey_lane_{ASF}.json").exists())      # the bot page is not a read of the lane watch

    def test_http_503_and_empty_answer_one_request_and_the_poll_continues(self):
        for kind in (503, "empty"):
            tracker._host_stopped.clear()
            self.log.clear()
            self.fault = {self.I: kind}
            run, lines = self.poll()
            self.assertEqual(self.log.count(self.I), 1, kind)
            self.assertEqual(len(self.log), 52)
            h = run.health["importkey_companies"]
            self.assertEqual(h["status"], "error")
            self.assertIn(f"1 page errors ({IFS} HTTP {503 if kind == 503 else 200})", h["note"])

    def test_refusal_on_a_countries_page_stops_the_host_too(self):
        first = next(s for s in self.sources if s["type"] == "page")
        self.fault = {first["url"]: 429}
        run = tracker.Run(self.cfg)
        with redirect_stdout(io.StringIO()):
            tracker.HANDLERS["page"](first, run)
            tracker.HANDLERS["importkey"](self.ik, run)
        self.assertEqual(self.log, [first["url"]])
        self.assertEqual(run.health[first["id"]]["status"], "blocked")
        self.assertEqual(run.health["importkey_companies"]["status"], "blocked")

    def test_other_hosts_keep_their_tries(self):
        # Decision D3 (round 51): a different host keeps its 3 tries for HTTP 5xx only. A timeout stops each host after one try.
        self.fault["https://example.org/x"] = 503
        r = tracker.fetch("https://example.org/x")
        self.assertEqual(self.log.count("https://example.org/x"), 3)
        self.assertNotIn("example.org", tracker._host_stopped)
        self.fault["https://example.org/y"] = "timeout"
        r = tracker.fetch("https://example.org/y")
        self.assertEqual(self.log.count("https://example.org/y"), 1)
        self.assertIn("example.org", tracker._host_stopped)

    def test_health_note_of_3_layout_warnings_is_complete(self):
        # finding C11: the health note keeps 300 characters
        self.poll()
        self.log.clear()
        broken = (self.A, self.I, self.T)
        keep = tracker._curl

        def stub(url, timeout, headers, follow):
            if url in broken:
                self.log.append(url)
                return tracker.Fetched(200, b"<html><body><h1>Maintenance</h1></body></html>"), ""
            return keep(url, timeout, headers, follow)
        tracker._curl = stub
        run, lines = self.poll()
        note = run.health["importkey_companies"]["note"]
        self.assertLessEqual(len(note), 300)
        self.assertTrue(note.startswith(f"LAYOUT WARNING: {ASF} (chart, panel, rows); {IFS} (chart, panel, rows); {IFSTW} (chart, panel, rows); "), note)
        self.assertIn("lane watch (round 50): 3 pages", note)
        self.assertEqual(len([l for l in lines if l.startswith("NOTE lane watch") and "month chart not found, port panel not found, no visible rows found" in l]), 3)

    def test_state_file_with_a_wrong_form_is_repaired_by_the_handler(self):
        self.poll()
        f = tracker.STATE_DIR / f"importkey_lane_{IFS}.json"
        f.write_text(json.dumps({"rows_init": True, "seen": None, "history": []}))
        run, lines = self.poll()
        h = run.health["importkey_companies"]
        self.assertEqual(h["status"], "error")
        self.assertIn(f"LANE STATE REPAIRED: {IFS}", h["note"])
        self.assertNotIn("LAYOUT WARNING", h["note"])
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [])
        run, lines = self.poll()                                   # the next poll is good again
        self.assertEqual(run.health["importkey_companies"]["status"], "ok")
        tracker.write_report(self.cfg, run.ts, run.health)
        rep = tracker.REPORT.read_text()
        self.assertIn("KAO HSIUNG, CHINA 29; LOS ANGELES, CALIFORNIA 26; SAVANNAH, GEORGIA 22; SHANGHAI, CHINA 17; OAKLAND, CALIFORNIA 8.", rep)
        self.assertIn("Watched ports that the panel does not show: Kaohsiung.", rep)


class FindingC12ProductHandler(HandlerCase):
    def test_answer_with_no_product_data_keeps_the_stored_data(self):
        url = self.product["url"]
        self.answers[url] = json.dumps(flat_now())
        self.run_source(self.product)
        self.answers[url] = json.dumps({"errors": "Not Found"})
        run, lines = self.run_source(self.product)                  # poll 2: one ALERT, a health warning
        self.assertEqual(len([l for l in lines if l.startswith("ALERT ")]), 1, lines)
        self.assertIn("the answer has no product data", lines[0])
        h = run.health[self.product["id"]]
        self.assertEqual(h["status"], "error")
        self.assertIn("PRODUCT WATCH WARNING: the answer has no product data, the stored product data stays", h["note"])
        run, lines = self.run_source(self.product)                  # poll 3: the same answer, no second ALERT
        self.assertEqual(lines, [])
        self.assertEqual(run.health[self.product["id"]]["status"], "error")
        tracker.write_report(self.cfg, run.ts, run.health)
        rep = tracker.REPORT.read_text()
        self.assertIn("The answers have no product data since ", rep)
        self.assertIn("weight 453139 g (placeholder, no typed weight)", rep)
        new = flat_now()
        new["product.variants[0].grams"] = 4990
        self.answers[url] = json.dumps(new)
        run, lines = self.run_source(self.product)                  # poll 4: the data is back, with a typed weight
        self.assertEqual([l.split(":")[0] for l in lines], ["NOTE product watch am-5901", "ALERT product watch am-5901"])
        self.assertIn("the answer has product data again", lines[0])
        self.assertIn("old value 453139 g (placeholder), new value 4990 g", lines[1])
        self.assertEqual(run.health[self.product["id"]]["status"], "ok")
        self.assertEqual(len(self.calls), 4)                        # one request for each poll


class FindingP1TestFile(unittest.TestCase):
    def test_no_absolute_path_of_a_work_folder_in_this_file(self):
        text = Path(__file__).read_text()
        self.assertNotIn("/" + "tmp" + "/", text)
        self.assertNotIn("scratch" + "pad", text)



# ---------------------------------------------------------------- access rules stay as they are
def importkey_urls(cfg: dict) -> list[str]:
    """Each importkey.com address that one poll of tracker.py reads, from sources.json."""
    urls = []
    for s in cfg["sources"]:
        if s.get("disabled"):
            continue
        if s["type"] == "importkey":
            urls += ["https://importkey.com/i/" + (c if isinstance(c, str) else c["slug"]) for c in s["companies"]]
        elif "importkey.com" in json.dumps({k: v for k, v in s.items() if k in ("url", "urls", "base")}):
            urls.append(s["url"])
    return urls


class AccessRules(unittest.TestCase):
    def test_request_count_to_importkey_is_the_same_as_before(self):
        before = importkey_urls(json.loads(BEFORE_SOURCES.read_text()))
        after = importkey_urls(json.loads((REPO / "sources.json").read_text()))
        # round 56: 2 more pages (other name forms of the origin agent and of the maker; the addresses are
        # in the company directory that the site map of the site lists)
        new56 = [f"https://importkey.com/i/{s}" for s in ROUND56_PAGES]
        self.assertEqual(before, [u for u in after if u not in new56])
        self.assertEqual(sorted(u for u in after if u in new56), sorted(new56))
        self.assertEqual(len(after), 52)
        self.assertEqual(len(set(after)), 52)                  # no page 2 times in one poll
        self.assertEqual(sum("/i/" in u for u in after), 48)
        for u in after:
            self.assertRegex(u, r"^https://importkey\.com/(i/[a-z0-9-]+|countries/[a-z-]+/[a-z0-9-]+)$")
        for slug in (ASF, IFS, IFSTW):
            self.assertEqual(after.count(f"https://importkey.com/i/{slug}"), 1)

    def test_sources_differ_only_in_the_watch_switches(self):
        before, after = json.loads(BEFORE_SOURCES.read_text()), json.loads((REPO / "sources.json").read_text())

        def strip(o):
            if isinstance(o, dict):
                return {k: strip(v) for k, v in o.items() if k not in ("lane_watch", "lane_port_alert", "lane_west_level", "product_watch", "blast_watch")}
            if isinstance(o, list):         # round 56: without the 2 new pages
                return [strip(x) for x in o if not (isinstance(x, dict) and x.get("slug") in ROUND56_PAGES)]
            return o
        self.assertEqual(strip(after), before)
        # round 52 (task F1): the switch of the blast watch, on one source only
        self.assertEqual([s["id"] for s in after["sources"] if "blast_watch" in s], ["first_team_blast_page"])

    def test_user_agent_delay_and_hosts(self):
        self.assertEqual(tracker.UA, "biocore-tracker/1.0 (automated hobby script; two polls per day)")
        self.assertGreaterEqual(tracker.HOST_DELAYS["importkey.com"], 3.0)
        src = (REPO / "tracker.py").read_text()
        old = (HERE / "tracker_before_round50.py.txt").read_text()
        self.assertNotIn("api.importkey.com", src)
        self.assertNotIn("importkey.com/search", src)
        hosts = lambda t: sorted(set(re.findall(r"https?://([A-Za-z0-9.-]+)", t)))
        self.assertEqual(hosts(src), hosts(old))               # no new host in the code
        self.assertEqual(src.count("fetch("), old.count("fetch(") + 1)         # round 52 (task F1): one new request, the email read of the blast watch
        self.assertEqual(src.count("subprocess."), old.count("subprocess."))
        self.assertEqual(src.count("_curl("), old.count("_curl("))

    def test_new_text_is_simple(self):
        src = (REPO / "tracker.py").read_text()
        old = (HERE / "tracker_before_round50.py.txt").read_text()
        new_lines = [l for l in src.splitlines() if l not in set(old.splitlines())]
        text = "\n".join(new_lines)
        self.assertNotIn("—", text)
        self.assertNotIn("–", text)
        self.assertIsNone(re.search(r"\babout\b", text))


# ---------------------------------------------------------------- round 51: decisions D1 to D3 and defects N1 to N5
NEW_BILL = ("2026-12-09", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC", "AM-5901 OVAL BALL 280MM", "Kao Hsiung, China",
            "Los Angeles, California", "EGLV003601399999")


def url_of(slug: str) -> str:
    return f"https://importkey.com/i/{slug}"


class Round51D1DecidedConfiguration(HandlerCase):
    """Decision D1: the values of the asf-global-llc entry of sources.json, through the handler."""

    def test_los_angeles_rise_and_west_coast_row_on_the_asf_page(self):
        self.run_source(self.ik)                                    # poll 1: first read
        self.answers[url_of(ASF)] = add_row(set_port(page(ASF), "LOS ANGELES, CALIFORNIA", 2400), "2026-12-08", "ASF ASIA SHANGHAI LIMITED",
                                            "ASF GLOBAL LLC", "UPHOLSTERED FURNITURE SOFA", "Yantian, China", "Los Angeles, California", "B2")
        run, lines = self.run_source(self.ik)
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [])           # no port ALERT and no row ALERT
        notes = [l for l in lines if l.startswith("NOTE ")]
        self.assertEqual(len(notes), 1, lines)
        self.assertIn("lane rule 1: US west coast port of unlading, and the consignee is ASF GLOBAL", notes[0])
        ev = [e for e in run.events if e["kind"].startswith("lane_")]
        self.assertEqual([e["kind"] for e in ev], ["lane_row_note"])
        self.assertLess(ev[0]["score"], self.cfg["alert_score"])

    def test_taiwan_port_and_kaohsiung_in_the_panel_keep_the_alert(self):
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF).replace("YANTIAN, CHINA</p>", "KAO HSIUNG, CHINA</p>", 1), "2026-12-08", "IFS", "ASF GLOBAL LLC",
                                            "PLASTIC ARTICLES", "Kao Hsiung, China", "Los Angeles, California", "B3")
        run, lines = self.run_source(self.ik)
        alerts = [l for l in lines if l.startswith("ALERT ")]
        self.assertEqual(len(alerts), 2, lines)
        self.assertTrue(any("lane rule 1: Taiwan port of loading" in l for l in alerts))
        self.assertTrue(any("Kaohsiung is new in the port panel" in l for l in alerts))


class Round51D2HiddenBuyerWithRoutineGoods(unittest.TestCase):
    """Decision D2: a hidden buyer with routine goods (no watch word, no product word) gives a NOTE, not an ALERT."""
    TW = ("Kao Hsiung, China", "Long Beach, California")

    def test_routine_goods_give_a_note(self):
        for goods in ("OIL SEALS", "1178 CTNS = 42 PLTS OIL SEALS", "530 CTNS = 30 PLTS OIL SEAL HS CODE: 401693", "HAND TOOLS, WRENCH SETS",
                      "MOTOR USE(STATOR AND ROTOR)", "BICYCLE PARTS (KS ELC CHNSTY CLAMP MNT)", "STEEL BOLTS AND NUTS", "gearbox and bearings"):
            for buyer in ("", "No Record", "UNKNOWN", "TO ORDER", "XXXXXXXX"):
                self.assertEqual(check(buyer, goods, *self.TW), "NOTE", (buyer, goods))
            self.assertEqual(check("", goods, "Keelung, China", "Savannah, Georgia"), "NOTE", goods)       # a Taiwan port only

    def test_cause_text(self):
        row = {"consignee": "No Record", "description": "94 CTNS = 4 PLTS OIL SEALS HS CODE:8487.90", "origin_port": "Kao Hsiung, China",
               "us_port": "Long Beach, California", "bol": "B1"}
        c = tracker.lane_row_check(row, PROF)
        self.assertEqual(c["level"], "NOTE")
        self.assertEqual(c["why"], ["lane rule 1: Taiwan port of loading and US west coast port of unlading, and the consignee is hidden or empty",
                                    "the goods text has routine words (SEALS), no watch word and no product word: with a hidden consignee this is a "
                                    "NOTE, not an ALERT"])
        self.assertEqual(tracker.routine_words("SOCKETS, WRENCH, STEEL BOLT, Motor, sockets", PROF), ["SOCKETS", "WRENCH", "STEEL", "BOLT", "MOTOR"])
        self.assertEqual(tracker.routine_words("HEADGEAR KEYCHAINS WHEELCHAIR SEALED TOOLING", PROF), [])      # full words only
        self.assertEqual(tracker.routine_words("", PROF), [])
        self.assertEqual(tracker.routine_words("SEALS", {}), ["SEALS"])                 # no profile list: the tool words of the code

    def test_empty_text_and_text_with_no_routine_word_keep_the_alert(self):
        for goods in ("", "   ", "PLASTIC ARTICLES 940 CTNS", "XXXXXXXXXXXXXXXXXXXXXXXXXXX SET . . . .", "940 CTNS", "HEADGEAR 40 CTNS", "KEYCHAINS"):
            self.assertEqual(check("No Record", goods, *self.TW), "ALERT", goods)
            self.assertEqual(check("", goods, "Keelung, China", "Savannah, Georgia"), "ALERT", goods)

    def test_watch_word_or_product_word_keeps_the_alert(self):
        for goods in ("OIL SEALS AND AM-5901", "OIL SEALS KK-AM - FIRST FRC", "TOOLS AND ROUND BALL", "WRENCH AND BIOCORE", "SEALS AM-5901KOP",
                      "INFLATABLE BALL WITH PUMP AND HOSE", "FOAM PIECES AND TOOLS", "STEEL BALLS", "RUGBY BALLS AND PUMP HOSE", "SCORING ELEMENT TOOL",
                      "12MM SOCKET 40 CTNS", "SEEDPOD 150MM"):
            self.assertEqual(check("", goods, *self.TW), "ALERT", goods)
        self.assertEqual(check("", "OIL SEALS AM- PARTS", *self.TW), "ALERT")           # also a weak watch word ("AM-" with no digits)

    def test_other_watched_buyers_keep_the_alert(self):
        for buyer in ("ASF GLOBAL LLC", "ANDYMARK INC", "FIRST", "FOR INSPIRATION AND RECOG"):
            self.assertEqual(check(buyer, "OIL SEALS", *self.TW), "ALERT", buyer)

    def test_named_buyer_and_row_with_no_lane_port_give_nothing(self):
        self.assertEqual(check("COSMIC EXPRESS CORP", "OIL SEALS", *self.TW), "")
        self.assertEqual(check("", "OIL SEALS", "Busan, South Korea", "Mobile, Alabama"), "")

    def test_us_west_coast_port_only(self):
        self.assertEqual(check("", "OIL SEALS", "Yantian, China", "Long Beach, California"), "NOTE")
        self.assertEqual(check("", "PLASTIC ARTICLES", "Yantian, China", "Long Beach, California"), "ALERT")
        self.assertEqual(check("", "OIL SEALS", "Yantian, China", "Long Beach, California", us_ports=()), "")

    def test_line_of_the_lane_check_and_a_later_row_with_a_watch_word(self):
        a = ("2026-12-08", "INTERNATIONAL FREIGHT SERVICES TAIW", "", "94 CTNS = 4 PLTS OIL SEALS HS CODE:8487.90", "Kao Hsiung, China",
             "Long Beach, California", "OOLU2349999999")
        st, flags = new_row(IFSTW, *a)
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertTrue(flags[0]["title"].startswith("lane watch international-freight-services-taiw: new row 2026-12-08 INTERNATIONAL FREIGHT SERVICES TAIW "
                                                     "> (hidden): 94 CTNS = 4 PLTS OIL SEALS HS CODE:8487.90; Kao Hsiung, China > Long Beach, California; "
                                                     "bill OOLU2349999999. Cause: lane rule 1: "), flags[0]["title"])
        self.assertTrue(flags[0]["title"].endswith("with a hidden consignee this is a NOTE, not an ALERT."))
        doc = add_row(page(IFSTW), *a)
        st, flags = poll(IFSTW, doc, st)                            # the same page: nothing
        self.assertEqual(flags, [])
        b = list(a)
        b[3] = "KK-AM5901 940 CTNS"
        st, flags = poll(IFSTW, add_row(doc, *b), st)               # a new row of the bill with a watch word: a higher level
        self.assertEqual(levels(flags), ["ALERT"])


class Round51NetCase(unittest.TestCase):
    """The fetch function with a stub in place of curl: no request. time.sleep is a stub. All files go to a new folder."""

    def setUp(self):
        import time
        (HERE / "tmp").mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(dir=HERE / "tmp"))
        self.keep = {(mod, n): getattr(mod, n) for mod, names in ((tracker, ("DATA", "STATE_DIR", "SNAP_DIR", "EVENTS", "REPORT", "HEALTH", "_curl")),
                                                                  (correlate, ("DATA", "SHIPMENTS", "MANUAL", "OUT")), (time, ("sleep",)),
                                                                  (subprocess, ("run",))) for n in names}
        d = self.tmp / "data"
        d.mkdir()
        tracker.DATA, tracker.STATE_DIR, tracker.SNAP_DIR = d, d / "state", d / "snapshots"
        tracker.EVENTS, tracker.REPORT, tracker.HEALTH = d / "events.jsonl", d / "REPORT.md", d / "health.json"
        correlate.DATA, correlate.SHIPMENTS, correlate.MANUAL, correlate.OUT = d, d / "shipments.jsonl", d / "manual", d / "CORRELATION.md"
        tracker._host_stopped.clear()
        tracker._last_hit.clear()
        time.sleep = lambda s: None
        self.log, self.fault = [], {}
        self.cfg = json.loads((REPO / "sources.json").read_text())
        self.src = {s["id"]: s for s in self.cfg["sources"]}

        def stub(url, timeout, headers, follow):
            self.log.append(url)
            kind = self.fault.get(url, 200)
            if callable(kind):
                kind = kind(self.log.count(url))
            if kind == "timeout":
                return tracker.Fetched(0, b"", "curl exit 28: Operation timed out"), ""
            if kind == "reset":
                return tracker.Fetched(0, b"", "curl exit 56: Recv failure: Connection reset by peer"), ""
            if kind == "captcha":
                return tracker.Fetched(200, b"<html><title>Just a moment...</title><body>captcha</body></html>"), ""
            if kind == "captcha 503":
                return tracker.Fetched(503, b"<html><title>Just a moment...</title><body>captcha</body></html>"), ""
            if kind == "empty":
                return tracker.Fetched(200, b""), ""
            if kind == 200 and "/i/" in url and (PAGES / (url.rsplit("/", 1)[1] + ".html")).exists():
                return tracker.Fetched(200, (PAGES / (url.rsplit("/", 1)[1] + ".html")).read_bytes()), ""
            return tracker.Fetched(kind, b'{"a": 1}' if kind == 200 else b"<html>answer</html>"), ""
        tracker._curl = stub

    def tearDown(self):
        for (mod, n), v in self.keep.items():
            setattr(mod, n, v)
        tracker._host_stopped.clear()
        tracker._last_hit.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_sources(self, ids):
        run = tracker.Run(self.cfg)
        out = io.StringIO()
        with redirect_stdout(out):
            for i in ids:
                tracker.HANDLERS[self.src[i]["type"]](self.src[i], run)
        return run, out.getvalue().splitlines()


class Round51D3StopRuleForEachHost(Round51NetCase):
    """Decision D3: after HTTP 401, 403 or 429, a bot check page, a timeout or a reset: no second try, and no more request
    to that host in the run. HTTP 404, 410 and 5xx answers and an empty answer do not stop the host."""
    HOSTS = ("example.org", "andymark.com", "www.chiefdelphi.com", "www.youtube.com", "importkey.com", "www.firstinspires.org")

    def test_refusal_or_no_answer_one_try_and_no_more_request_to_the_host(self):
        for host in self.HOSTS:
            for kind in (401, 403, 429, "captcha", "captcha 503", "timeout", "reset"):
                tracker._host_stopped.clear()
                self.log.clear()
                a, b = f"https://{host}/a", f"https://{host}/b"
                self.fault = {a: kind}
                r = tracker.fetch(a)
                self.assertEqual(self.log, [a], (host, kind))                       # no second try
                self.assertFalse(r.ok and not r.blocked, (host, kind))
                self.assertIn(host, tracker._host_stopped, (host, kind))
                r2 = tracker.fetch(b)
                r3 = tracker.fetch(a, tries=5)
                self.assertEqual(self.log, [a], (host, kind))                       # no more request to the host in this run
                for x in (r2, r3):
                    self.assertEqual((x.status, x.body, x.ok, x.blocked), (0, b"", False, False))
                    self.assertIn(f"no request: the run stopped for {host} (", x.err)
                # the stop is for one host: a different host gets its request
                other = "https://other.example/x"
                self.assertTrue(tracker.fetch(other).ok)
                self.assertEqual(self.log, [a, other])

    def test_cause_text_of_the_stop(self):
        for kind, text in ((403, "HTTP 403"), ("captcha", "HTTP 200 bot check"), ("timeout", "no answer, timeout or reset: curl exit 28: Operation timed out")):
            tracker._host_stopped.clear()
            self.fault = {"https://example.org/a": kind}
            tracker.fetch("https://example.org/a")
            self.assertEqual(tracker._host_stopped, {"example.org": text})

    def test_404_410_5xx_and_empty_answer_do_not_stop_the_host(self):
        for host in ("example.org", "andymark.com", "www.chiefdelphi.com"):
            for kind, tries in ((404, 1), (410, 3), (500, 3), (502, 3), (503, 3), ("empty", 3)):       # the count of tries is the count before round 51
                self.log.clear()
                a, b = f"https://{host}/a", f"https://{host}/b"
                self.fault = {a: kind}
                r = tracker.fetch(a)
                self.assertEqual(self.log, [a] * tries, (host, kind))
                self.assertFalse(r.ok)
                self.assertFalse(r.blocked)
                self.assertEqual(tracker._host_stopped, {}, (host, kind))
                self.assertTrue(tracker.fetch(b).ok)                                 # the next request to the host is made
                self.assertEqual(self.log, [a] * tries + [b])
            self.log.clear()
            self.fault = {f"https://{host}/a": 500}
            tracker.fetch(f"https://{host}/a", tries=1)                              # a caller that asks for one try gets one try
            self.assertEqual(len(self.log), 1)

    def test_5xx_and_then_a_good_answer(self):
        self.fault = {"https://example.org/a": lambda n: 500 if n == 1 else 200}
        r = tracker.fetch("https://example.org/a")
        self.assertTrue(r.ok)
        self.assertEqual(len(self.log), 2)
        self.assertEqual(tracker._host_stopped, {})

    def test_5xx_then_refusal_stops_the_tries(self):
        self.fault = {"https://example.org/a": lambda n: 500 if n == 1 else 429}
        r = tracker.fetch("https://example.org/a")
        self.assertEqual(len(self.log), 2)                                          # no third try after the refusal
        self.assertEqual(tracker._host_stopped, {"example.org": "HTTP 429"})

    def test_hosts_with_one_try_keep_one_try_for_5xx(self):
        for host in ("importkey.com", "www.firstinspires.org", "firstinspires.org", "community.firstinspires.org"):
            for kind in (500, 503, "empty", 410):
                self.log.clear()
                self.fault = {f"https://{host}/a": kind}
                tracker.fetch(f"https://{host}/a")
                self.assertEqual(len(self.log), 1, (host, kind))
                self.assertEqual(tracker._host_stopped, {}, (host, kind))

    def test_large_page_with_a_marker_word_is_not_a_bot_check(self):
        url = "https://example.org/big"
        keep = tracker._curl
        tracker._curl = lambda *a, **k: (tracker.Fetched(200, b"<html><body>captcha " + b"x" * 30000 + b"</body></html>"), "")
        try:
            r = tracker.fetch(url)
        finally:
            tracker._curl = keep
        self.assertTrue(r.ok and not r.blocked)
        self.assertEqual(tracker._host_stopped, {})
        tracker._curl = lambda *a, **k: (tracker.Fetched(200, b'{"title": "captcha solver"}'), "")      # JSON, not an HTML page
        try:
            r = tracker.fetch(url)
        finally:
            tracker._curl = keep
        self.assertTrue(r.ok and not r.blocked)

    def test_one_refusal_stops_the_other_sources_of_the_host_in_the_run(self):
        ids = [s["id"] for s in self.cfg["sources"] if not s.get("disabled") and s["type"] in ("json", "page", "sitemap", "shopify_catalog")
               and "//andymark.com/" in (s.get("url") or s.get("base", "") + "/")]
        self.assertEqual(len(ids), 6)
        for kind in (403, 429, "timeout", "captcha"):
            tracker._host_stopped.clear()
            self.log.clear()
            self.fault = {self.src[ids[0]]["url"]: kind}
            run, lines = self.run_sources(ids)
            self.assertEqual(self.log, [self.src[ids[0]]["url"]], kind)             # one request to andymark.com in this run
            self.assertEqual(run.health[ids[0]]["status"], "error" if kind == "timeout" else "blocked")
            for i in ids[1:]:
                self.assertEqual(run.health[i]["status"], "error", (kind, i))
                self.assertIn("no request: the run stopped for andymark.com", run.health[i]["note"])
            self.assertEqual([l for l in lines if l.startswith("ALERT")], [])
            self.assertEqual(run.events, [])                                        # no event from an answer that was not read

    def test_http_500_on_one_source_does_not_stop_the_other_sources(self):
        ids = ["andymark_am5901_product", "andymark_biocore_collection", "andymark_new_for_2027"]
        self.fault = {self.src[ids[0]]["url"]: 500}
        run, lines = self.run_sources(ids)
        self.assertEqual(self.log.count(self.src[ids[0]]["url"]), 3)                # the count of tries before round 51
        self.assertEqual(len(self.log), 5)
        self.assertEqual([run.health[i]["status"] for i in ids], ["error", "ok", "ok"])

    def test_chief_delphi_429_stops_the_forum_for_the_run(self):
        ids = [s["id"] for s in self.cfg["sources"] if s["type"] in ("discourse_topic", "discourse_latest")]
        self.assertGreater(len(ids), 10)
        first = self.src[ids[0]]
        self.assertEqual(first["type"], "discourse_topic")
        self.fault = {f"{first['base'].rstrip('/')}/t/{first['topic_id']}.json": 429}
        run, lines = self.run_sources(ids)
        self.assertEqual(len(self.log), 1)                                          # one request to the forum in this run
        self.assertEqual(run.health[ids[0]]["status"], "blocked")
        topics = [i for i in ids[1:] if self.src[i]["type"] == "discourse_topic"]
        self.assertTrue(all(run.health[i]["status"] == "error" and "no request: the run stopped for www.chiefdelphi.com" in run.health[i]["note"]
                            for i in topics))
        self.assertEqual(run.events, [])

    def test_supplier_scan_stops_after_no_answer(self):
        import scan_suppliers
        self.fault = {url_of("first-co-ltd"): "timeout"}
        res = scan_suppliers.scan_one({"name": "First Co Ltd", "importkey_slug": "first-co-ltd"}, PROF, "2026-12-10T12:00:00Z")
        self.assertEqual(self.log, [url_of("first-co-ltd")])                        # one request, no second page name
        self.assertFalse(res["found"])
        self.assertIn("no more request to importkey.com in this run (no answer, timeout or reset: curl exit 28", res["error"])   # the scan stops on "error"
        res = scan_suppliers.scan_one({"name": "ASF GLOBAL LLC", "importkey_slug": ASF}, PROF, "2026-12-10T12:00:00Z")
        self.assertEqual(len(self.log), 1)
        self.assertIn("no more request to importkey.com", res["error"])

    def test_supplier_scan_with_good_answers_and_with_404(self):
        import scan_suppliers
        self.fault = {url_of("first-co-ltd"): 404, url_of("first"): 404}
        res = scan_suppliers.scan_one({"name": "First Co Ltd", "importkey_slug": "first-co-ltd"}, PROF, "2026-12-10T12:00:00Z")
        self.assertFalse(res["found"])
        self.assertNotIn("error", res)                                              # a page that is not there does not stop the scan
        res = scan_suppliers.scan_one({"name": "ASF GLOBAL LLC", "importkey_slug": ASF}, PROF, "2026-12-10T12:00:00Z")
        self.assertTrue(res["found"])
        self.assertEqual(len(res["records"]), 5)
        self.fault = {url_of(IFS): 403}
        res = scan_suppliers.scan_one({"name": "IFS", "importkey_slug": IFS}, PROF, "2026-12-10T12:00:00Z")
        self.assertEqual(res["error"], "blocked HTTP 403")                          # as before


class Round51N3CurlExitCodes(Round51NetCase):
    """Defect N3: each curl exit code that is not 0 is "no answer". The tracker does not use the cut body.
    subprocess.run is a fake that starts no program. tracker._curl is the real function."""

    def setUp(self):
        super().setUp()
        tracker._curl = self.keep[(tracker, "_curl")]
        self.cmds, self.plan = [], {}

        def fake_run(cmd, capture_output=False, timeout=None):
            self.cmds.append(list(cmd))
            rc, code, body = self.plan[cmd[-1]]
            tail = b"\n\n" if "redirect_url" in cmd[cmd.index("-w") + 1] else b"\n"
            return type("P", (), {"returncode": rc, "stdout": body + tail + str(code).encode(),
                                  "stderr": f"curl: ({rc}) HTTP/2 stream 1 was not closed cleanly".encode() if rc else b""})()
        subprocess.run = fake_run

    def test_exit_code_with_http_200_and_a_part_of_the_body_is_no_answer(self):
        part = page(ASF).encode()[:60000]
        for host in ("importkey.com", "example.org", "andymark.com", "www.firstinspires.org"):
            for rc in (16, 18, 23, 28, 52, 56, 61, 92, 95, 96):
                tracker._host_stopped.clear()
                self.cmds.clear()
                a, b = f"https://{host}/i/asf-global-llc", f"https://{host}/i/international-freight-services"
                self.plan = {a: (rc, 200, part), b: (0, 200, b"good")}
                r = tracker.fetch(a)
                self.assertEqual((r.status, r.body, r.ok), (0, b"", False), (host, rc))
                self.assertTrue(r.err.startswith(f"curl exit {rc}: "), r.err)
                self.assertIn(host, tracker._host_stopped)
                tracker.fetch(b)
                self.assertEqual(len(self.cmds), 1, (host, rc))                     # one request, no second try, no more request to the host

    def test_exit_0_gives_the_body_and_the_command_has_no_new_part(self):
        url = url_of(ASF)
        self.plan = {url: (0, 200, b"<html>" + b"x" * 30000 + b"</html>")}
        r = tracker.fetch(url)
        self.assertTrue(r.ok)
        self.assertEqual(len(r.body), 30013)
        # round 56 (defect F1): no redirect for importkey.com. The command has no -L, and curl gives the redirect address. No new header.
        self.assertEqual(self.cmds, [["curl", "-sS", "--compressed", "-m", "40", "-A", tracker.UA, "-H", "Accept-Language: en-US,en;q=0.9",
                                      "-w", "\n%{redirect_url}\n%{http_code}", url]])

    def test_cut_page_is_not_a_read_of_the_lane_watch(self):
        ik = dict(self.src["importkey_companies"], companies=[c for c in self.src["importkey_companies"]["companies"]
                                                                if isinstance(c, dict) and c.get("lane_watch")])
        self.src["ik3"] = dict(ik, id="ik3")
        slugs = [c["slug"] for c in ik["companies"]]
        self.plan = {url_of(s): (0, 200, page(s).encode()) for s in slugs}
        self.plan[url_of(slugs[1])] = (92, 200, page(slugs[1]).encode()[:60000])
        run, lines = self.run_sources(["ik3"])
        self.assertEqual(len(self.cmds), 2)                                         # page 1, page 2 (cut), and no page 3
        h = run.health["ik3"]
        self.assertEqual(h["status"], "blocked")
        self.assertTrue(h["note"].startswith(f"STOPPED at {slugs[1]}: curl exit 92"), h["note"])
        self.assertNotIn("LAYOUT WARNING", h["note"])
        self.assertTrue((tracker.STATE_DIR / f"importkey_lane_{slugs[0]}.json").exists())
        self.assertFalse((tracker.STATE_DIR / f"importkey_lane_{slugs[1]}.json").exists())


class Round51N1OneLineForOneBillInOneRun(HandlerCase):
    """Defect N1: one bill on 2 lane pages gives one ALERT or NOTE line and one lane event in one run. The line names each page."""

    def lane_flags(self, slug, row, **k):
        return tracker.lane_check(slug, tracker.lane_parse(add_row(page(slug), *row)), first_state(slug), PROF, "2026-12-11T10:00:00Z", **k)[1]

    def reads(self, *pairs):
        return [{"slug": slug, "url": url_of(slug), "flags": flags} for slug, flags in pairs]

    def test_handler_one_line_and_one_lane_event(self):
        self.run_source(self.ik)                                    # poll 1: first read
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)
        shown = [l for l in lines if "EGLV003601399999" in l]
        self.assertEqual(len(shown), 1, lines)
        self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], shown)
        self.assertEqual(shown[0], "ALERT lane watch asf-global-llc and international-freight-services: new row 2026-12-09 INTERNATIONAL FREIGHT SERVICES "
                                   "> ASF GLOBAL LLC: AM-5901 OVAL BALL 280MM; Kao Hsiung, China > Los Angeles, California; bill EGLV003601399999. "
                                   "Cause: lane rule 2: the goods text has AM-5901; lane rule 1: Taiwan port of loading and US west coast port of "
                                   "unlading, and the consignee is ASF GLOBAL. 2 pages show this bill in this poll: it is one bill.")
        lane = [e for e in run.events if e["kind"].startswith("lane_")]
        self.assertEqual([e["kind"] for e in lane], ["lane_row"])
        self.assertGreaterEqual(lane[0]["score"], self.cfg["alert_score"])
        self.assertTrue(lane[0]["detail"].startswith("pages: asf-global-llc, international-freight-services\n"))
        self.assertEqual(set(lane[0]), {"ts", "source", "kind", "title", "url", "detail", "score", "hits", "baseline"})      # the event format
        # the "shipment" events of the code before round 50 stay: one for each page
        old = [e for e in run.events if e["kind"] == "shipment" and "EGLV003601399999" in e["detail"]]
        self.assertEqual(sorted(e["url"] for e in old), sorted([url_of(ASF), url_of(IFS)]))
        # the state of the 2 pages has the bill: the next poll gives nothing
        for slug in (ASF, IFS):
            st = json.loads((tracker.STATE_DIR / f"importkey_lane_{slug}.json").read_text())
            self.assertEqual([b["level"] for b in st["bills"] if b["bol"] == "EGLV003601399999"], ["ALERT"])
        run, lines = self.run_source(self.ik)
        self.assertEqual(lines, [])
        self.assertEqual([e for e in run.events if e["kind"].startswith("lane_")], [])

    def test_bill_on_3_pages_and_a_second_bill_on_one_page(self):
        self.run_source(self.ik)
        other = ("2026-12-09", "IFS", "ASF GLOBAL LLC", "PLASTIC ARTICLES", "Kao Hsiung, China", "Savannah, Georgia", "ONEYTPEG00000002")
        for slug in (ASF, IFS, IFSTW):
            self.answers[url_of(slug)] = add_row(page(slug), *NEW_BILL)
        self.answers[url_of(IFSTW)] = add_row(self.answers[url_of(IFSTW)], *other)
        run, lines = self.run_source(self.ik)
        alerts = [l for l in lines if l.startswith("ALERT ")]
        self.assertEqual(len(alerts), 2, lines)
        self.assertTrue(alerts[0].startswith(f"ALERT lane watch {ASF} and {IFS} and {IFSTW}: new row "))
        self.assertTrue(alerts[0].endswith(" 3 pages show this bill in this poll: it is one bill."))
        self.assertTrue(alerts[1].startswith(f"ALERT lane watch {IFSTW}: new row ") and "ONEYTPEG00000002" in alerts[1])
        self.assertNotIn("pages show this", alerts[1])
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row", "lane_row"])

    def test_join_is_a_function_with_no_file(self):
        fa, fi = self.lane_flags(ASF, NEW_BILL), self.lane_flags(IFS, NEW_BILL)
        self.assertEqual((len(fa), len(fi)), (1, 1))
        self.assertEqual(fa[0]["row"]["group"], "EGLV003601399999")
        out = tracker.lane_join(self.reads((ASF, fa), (IFS, fi)))
        self.assertEqual(len(out), 1)
        url, f = out[0]
        self.assertEqual(url, url_of(ASF))
        self.assertEqual((f["level"], f["kind"]), ("ALERT", "lane_row"))
        self.assertEqual(f["row"]["pages"], [ASF, IFS])
        self.assertEqual(fa[0]["row"]["pages"], [ASF])              # the flags of the caller do not change
        self.assertEqual(tracker.lane_join(self.reads((ASF, fa))), [(url_of(ASF), fa[0])])       # one page: the flag stays as it is
        self.assertEqual(tracker.lane_join([]), [])
        self.assertEqual(tracker.lane_join(self.reads((ASF, []), (IFS, fi))), [(url_of(IFS), fi[0])])

    def test_highest_level_and_all_causes(self):
        # the ASF page has "lane_west_level": "NOTE" (decision D1): the same row is a NOTE on the ASF page and an ALERT on the IFS page
        row = ("2026-12-09", "IFS", "ASF GLOBAL LLC", "PLASTIC ARTICLES", "Yantian, China", "Los Angeles, California", "ONEYTPEG00000003")
        fa, fi = self.lane_flags(ASF, row, west_level="NOTE"), self.lane_flags(IFS, row)
        self.assertEqual((levels(fa), levels(fi)), (["NOTE"], ["ALERT"]))
        for reads in (self.reads((ASF, fa), (IFS, fi)), self.reads((IFS, fi), (ASF, fa))):
            out = tracker.lane_join(reads)
            self.assertEqual(len(out), 1)
            self.assertEqual((out[0][1]["level"], out[0][1]["kind"]), ("ALERT", "lane_row"))
            self.assertEqual(out[0][0], url_of(IFS))                # the address of the page with the highest level
            self.assertIn("2 pages show this bill in this poll", out[0][1]["title"])
        # a cause that only one page gives is in the line
        fa[0]["row"]["causes"].append("cause of page 1")
        text = tracker.lane_join(self.reads((ASF, fa), (IFS, fi)))[0][1]
        self.assertIn("; cause of page 1.", text["title"])
        self.assertIn("\ncause of page 1", text["detail"])

    def test_row_with_no_bill_number_on_2_pages(self):
        row = list(NEW_BILL[:6]) + [""]
        fa, fi = self.lane_flags(ASF, row), self.lane_flags(IFS, row)
        self.assertTrue(fa[0]["row"]["group"].startswith("|"))
        out = tracker.lane_join(self.reads((ASF, fa), (IFS, fi)))
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0][1]["title"].endswith("; bill (none). Cause: lane rule 2: the goods text has AM-5901; lane rule 1: Taiwan port of loading and "
                                                    "US west coast port of unlading, and the consignee is ASF GLOBAL. 2 pages show this row in this poll: "
                                                    "it is one row."), out[0][1]["title"])
        # 2 rows with no bill number and a different goods text are 2 rows
        row2 = list(row)
        row2[3] = "AM-5901 OVAL BALL 300MM"
        self.assertEqual(len(tracker.lane_join(self.reads((ASF, fa), (IFS, self.lane_flags(IFS, row2))))), 2)

    def test_other_flags_stay_one_for_each_page(self):
        st = first_state(ASF)
        fa = poll(ASF, add_row(set_chart(page(ASF), "Dec 2026", 260), *NEW_BILL), st)[1]
        st = first_state(IFS)
        fi = poll(IFS, add_row(set_chart(page(IFS), "Dec 2026", 9), *NEW_BILL), st)[1]
        out = tracker.lane_join(self.reads((ASF, fa), (IFS, fi)))
        self.assertEqual([f["kind"] for _, f in out], ["lane_row", "lane_chart", "lane_chart"])
        self.assertEqual([u for u, _ in out], [url_of(ASF), url_of(ASF), url_of(IFS)])

    def test_bill_on_one_page_has_the_text_of_round_50(self):
        f = self.lane_flags(IFS, NEW_BILL)[0]
        self.assertTrue(f["title"].startswith("lane watch international-freight-services: new row 2026-12-09 "))
        self.assertTrue(f["title"].endswith("and the consignee is ASF GLOBAL."))
        self.assertTrue(f["detail"].startswith("page: international-freight-services\ngoods text: AM-5901 OVAL BALL 280MM\nroute: Kao Hsiung, China > "
                                               "Los Angeles, California\nbill: EGLV003601399999\nlane rule 2: the goods text has AM-5901\n"))
        self.assertIn("\ncorrelation: combined ", f["detail"])

    def test_lines_come_also_if_a_later_page_gives_an_exception(self):
        self.run_source(self.ik)
        src = dict(self.ik, companies=[c for c in self.ik["companies"] if c["slug"] == IFS] + [{"slug": "page-with-no-answer"}])
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, out = tracker.Run(self.cfg), io.StringIO()
        with self.assertRaises(KeyError), redirect_stdout(out):     # the stub has no answer for the second page
            tracker.h_importkey(src, run)
        lines = out.getvalue().splitlines()
        self.assertEqual(len([l for l in lines if l.startswith("ALERT ") and "EGLV003601399999" in l]), 1)
        st = json.loads((tracker.STATE_DIR / f"importkey_lane_{IFS}.json").read_text())
        self.assertEqual(len(st["history"]), 2)                     # the state is stored together with the line

    def test_line_after_a_stop_of_the_host(self):
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        keep = tracker.fetch

        def stub(url, *a, **k):
            if url == url_of(IFS):
                return tracker.Fetched(403, b"<html>no</html>")
            return keep(url, *a, **k)
        tracker.fetch = stub
        run, lines = self.run_source(self.ik)
        self.assertEqual(run.health["importkey_companies"]["status"], "blocked")
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row")]), 1, lines)


class Round51N2LongNumbers(unittest.TestCase):
    """Defect N2: a number has 1 to 12 digits. A longer value is a layout problem, not an exception."""
    BIG = "9" * 5000

    def panel(self, value: str) -> str:
        doc = page(ASF)
        rx = re.compile(r"(<p[^>]*>LOS ANGELES, CALIFORNIA</p>\s*</div>\s*<div class=\"dwncol dwnp1\">\s*<p[^>]*>)\d+(</p>)")
        return rx.sub(lambda m: m.group(1) + value + m.group(2), doc, count=1)

    def test_port_panel(self):
        for value in (self.BIG, "1" * 13, "1,234,567,890,123"):
            bad = []
            ports = tracker.importkey_ports(self.panel(value), bad)
            self.assertNotIn("LOS ANGELES, CALIFORNIA", ports)
            self.assertEqual(len(bad), 1)
            self.assertTrue(bad[0].startswith("LOS ANGELES, CALIFORNIA ('"))
            self.assertLess(len(bad[0]), 80)
            p = tracker.lane_parse(self.panel(value))
            self.assertEqual([x.split(":")[0] for x in p["problems"]], ["port panel count not read"])
            st, flags = poll(ASF, self.panel(value), first_state(ASF))             # the check of the page gives no line and no exception
            self.assertEqual(flags, [])
        for value, n in (("1", 1), ("999999999999", 999999999999), ("123,456,789,012", 123456789012), ("2,363", 2363)):
            self.assertEqual(tracker.importkey_ports(self.panel(value))["LOS ANGELES, CALIFORNIA"], n)

    def test_month_chart(self):
        for value in (self.BIG, "1" * 13):
            bad = []
            self.assertEqual(tracker.chart_months({"Dec 2026": value, "Nov 2026": "925"}, bad), {"2026-11": 925})
            self.assertEqual(len(bad), 1)
            p = tracker.lane_parse(set_chart(page(ASF), "Dec 2026", 0).replace(", 0]", ", " + value + "]", 1))
            self.assertEqual([x.split(":")[0] for x in p["problems"]], ["month chart entry not read"], value[:20])
        self.assertEqual(tracker.chart_months({"Dec 2026": " 999999999999 "}), {"2026-12": 999999999999})

    def test_variant_title_and_product_data(self):
        self.assertIsNone(tracker.title_count(self.BIG + " (Qty in Kit of Parts)"))
        self.assertIsNone(tracker.title_count("1" * 13))
        self.assertEqual(tracker.title_count("010 (Qty in Kit of Parts)"), 10)
        old = flat_now()
        new = dict(old)
        new["product.variants[0].title"] = self.BIG + " pieces"
        new["product.variants[0].grams"] = 4990
        new[f"product.variants[{self.BIG}].title"] = "x"            # a key with a number that is not a place in a list
        new["product.body_html"] = self.BIG + " scoring elements"
        flags = tracker.product_check(old, new)
        self.assertEqual([f["kind"] for f in flags], ["product_weight", "product_variant"])
        self.assertNotIn("pieces:", flags[0]["title"])              # no count from the long number

    def test_handler_gives_a_layout_warning_and_not_a_fault(self):
        case = HandlerCase("run_source")
        case.setUp()
        try:
            case.answers[url_of(ASF)] = self.panel(self.BIG)
            run, lines = case.run_source(case.ik)
            note = run.health["importkey_companies"]["note"]
            self.assertTrue(note.startswith("LAYOUT WARNING: asf-global-llc (panel); "), note)
            self.assertNotIn("LANE WATCH FAULT", note)
        finally:
            case.tearDown()


class Round51N4UncertainFormsOfAm59(unittest.TestCase):
    """Defect N4: AM-59 with letters after the number, with a digit before AM, with a different sign, or with a space in the digits."""
    FORMS = ("AM-5901KOP", "AM-5901PARTIAL", "AM5901BALL", "AM-5901X2", "PO12345AM-5901", "AM_5901", "AM/5901", "AM:5901", "AM-5 901", "AM-590 1")
    NO_PORT = ("Busan, South Korea", "Mobile, Alabama")             # lane rule 1 does not apply

    def test_lane_rule_2_for_each_form(self):
        for goods in self.FORMS:
            for text in (goods, goods + " 940 CTNS", "940 CTNS " + goods.lower(), "FIRST FRC " + goods + " - ITEM"):
                for buyer in ("ASF GLOBAL LLC", "ANDYMARK INC", "FIRST", "", "No Record"):         # a watched or hidden buyer
                    self.assertEqual(check(buyer, text, *self.NO_PORT), "ALERT", (buyer, text))
                self.assertEqual(check("COSMIC EXPRESS CORP", text, *self.NO_PORT), "NOTE", text)  # a different named buyer: the level of AM-XXXX
                self.assertEqual(check("ANE GLOBAL LOGISTICS", text, *self.NO_PORT), "ALERT", text)    # a forwarder of the profile, as AM-XXXX
            row = {"consignee": "ASF GLOBAL LLC", "description": goods, "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}
            c = tracker.lane_row_check(row, PROF)
            self.assertEqual(c["why"], [f"lane rule 2: the goods text has AM-59 in an uncertain form ('{goods}')"], goods)
            self.assertEqual(c["pos"], goods.index("AM"))
            row["consignee"] = "COSMIC EXPRESS CORP"
            self.assertEqual(tracker.lane_row_check(row, PROF)["why"][0][-37:], ", but the row names a different buyer")
        self.assertEqual(check("COSMIC EXPRESS CORP", "AM-XXXX PARTS", *self.NO_PORT), "NOTE")     # the level of the present code for AM-XXXX

    def test_no_hit(self):
        for goods in ("AM59050977-P", "PARTY CITY ITEM AM59050977-P BALLOON WEIGHT", "8 AM 5900 MAIN ST", "DELIVERY 8 AM 5900 MAIN ST", "BOARD GAME PIECES",
                      "ITEM AM60050977-P", "AM1022523", "OPEN 9AM-5PM", "AM-590 PARTS", "DIAGRAM 5901", "PROGRAM-5901", "PROGRAM-5901KOP", "FOAM-5901",
                      "TEAM_5901", "AM5901234", "AM-5 90 10", "8 AM 5901KOP ST", "AM-6001KOP", "RAM/5901"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "", (buyer, goods))
            self.assertEqual(tracker.lane_hits(goods, PROF), [], goods)

    def test_fifth_digit_is_a_note(self):
        for goods in ("AM-59010", "AM-59010 940 CTNS", "ITEM AM#59012", "AM_59010"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP", "ANE GLOBAL LOGISTICS"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "NOTE", (buyer, goods))
        row = {"consignee": "", "description": "AM-59010", "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}
        self.assertEqual(tracker.lane_row_check(row, PROF)["why"], ["the goods text has AM-59 and a fifth digit ('AM-59010')"])
        self.assertEqual(check("", "AM-590100", *self.NO_PORT), "")                  # 6 digits: a different number

    def test_exact_forms_stay_strong(self):
        for goods in ("AM-5901", "AM5901", "AM 5901", "AM-59", "AM-59XX", "AM#5901", "AM.5901", "AM - 5901", "AM-5901_KOP", "(AM-5901)", "NO.AM-5901",
                      "AM-5901-10", "AM 59 01", "am-5902", "AM-5901A", "KK-AM5901KOP", "AM-5901 AND AM-5901KOP"):
            self.assertEqual(check("COSMIC EXPRESS CORP", goods, *self.NO_PORT), "ALERT", goods)
            labels = [h[1] for h in tracker.lane_hits(goods, PROF)]
            self.assertFalse([x for x in labels if "uncertain" in x or "fifth" in x], (goods, labels))


class Round51N5ReportTexts(HandlerCase):
    """Defect N5: the reading sentence names the 2 causes, and the fault sentence is in active voice."""

    def test_reading_sentence_names_the_second_cause(self):
        st = first_state(IFS)
        doc = page(IFS)
        for i in range(3):          # 3 new bills of 2026-12. The chart count of 2026-12 on the saved page is 2.
            doc = add_row(doc, "2026-12-09", "IFS", "COSMIC EXPRESS CORP", f"PARTS LOT {i}", "Kao Hsiung, China", "Savannah, Georgia", f"BILL00{i}")
        st, flags = poll(IFS, doc, st)
        text = "\n".join(tracker.lane_report(IFS, st))
        self.assertIn("The tracker saw more distinct bills than the chart count of a month: the chart does not count bills, or the chart is behind the rows. ", text)
        self.assertNotIn("the chart does not count bills. ", text)
        self.assertIn("the chart counts bills, not rows.", text)

    def test_fault_sentence_of_the_report_section(self):
        keep = tracker.round50_lines
        tracker.round50_lines = lambda cfg: 1 / 0
        try:
            tracker.write_report({"alert_score": 40, "sources": []}, "2026-12-11T10:00:00Z", {})
        finally:
            tracker.round50_lines = keep
        self.assertEqual(tracker.REPORT.read_text().splitlines()[-1], "The tracker did not make this section: ZeroDivisionError: division by zero")
        src = (REPO / "tracker.py").read_text()
        self.assertNotIn("was not made", src)


# ---------------------------------------------------------------- round 51, pass 2
class Round51Pass2OneBillInTwoRuns(HandlerCase):
    """Pass 2, defect 1: page A shows a bill in one poll and page B shows it in a later poll. Page B gives one NOTE that
    names page A, not a second ALERT. The full line comes again only for a higher level or a new watch word."""
    NOTE_LINE = ("NOTE lane watch international-freight-services: bill EGLV003601399999 is now on this page also. The tracker saw this bill in "
                 "an earlier poll on page asf-global-llc (level ALERT). The level is not higher and the row has no new watch word: this line is "
                 "information only. Row: 2026-12-09 INTERNATIONAL FREIGHT SERVICES > ASF GLOBAL LLC: AM-5901 OVAL BALL 280MM; Kao Hsiung, China > "
                 "Los Angeles, California; bill EGLV003601399999.")

    def marks(self, slug, row, **k):
        """Poll 1 and poll 2 of one page (direct calls). Poll 2 has one more row. The state of the page goes to the state folder."""
        st, flags = tracker.lane_check(slug, tracker.lane_parse(add_row(page(slug), *row)), first_state(slug), PROF, "2026-12-11T10:00:00Z", **k)
        tracker.save_state(tracker.lane_state_id(slug), st)
        return flags

    def later(self, slug, row, others, **k):
        """A later poll of a different page (direct call) with the marks of the other pages."""
        other = tracker.lane_other_marks(others)
        return tracker.lane_check(slug, tracker.lane_parse(add_row(page(slug), *row)), first_state(slug), PROF, "2026-12-11T22:00:00Z", other=other, **k)

    def test_handler_second_page_in_the_next_poll(self):
        self.run_source(self.ik)                                    # poll 1: first read
        self.run_source(self.ik)                                    # poll 2: the same pages
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 3: the bill is on the ASF page only
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row")]), 1, lines)
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row"])
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 4: the IFS page shows the bill
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [], lines)
        self.assertEqual([l for l in lines if l.startswith("NOTE")], [self.NOTE_LINE])
        lane = [e for e in run.events if e["kind"].startswith("lane_")]
        self.assertEqual([e["kind"] for e in lane], ["lane_row_note"])
        self.assertLess(lane[0]["score"], self.cfg["alert_score"])
        self.assertEqual(lane[0]["url"], url_of(IFS))
        self.assertTrue(lane[0]["detail"].startswith("page: international-freight-services\ngoods text: AM-5901 OVAL BALL 280MM\n"))
        self.assertIn("\nthe tracker saw this bill in an earlier poll on page asf-global-llc (level ALERT)", lane[0]["detail"])
        self.assertEqual(set(lane[0]), {"ts", "source", "kind", "title", "url", "detail", "score", "hits", "baseline"})      # the event format
        # the "shipment" event of the code before round 50 stays
        self.assertEqual([e["url"] for e in run.events if e["kind"] == "shipment" and "EGLV003601399999" in e["detail"]], [url_of(IFS)])
        st = json.loads((tracker.STATE_DIR / f"importkey_lane_{IFS}.json").read_text())
        self.assertEqual([(b["level"], b["words"]) for b in st["bills"] if b["bol"] == "EGLV003601399999"], [("ALERT", ["AM-5901"])])
        run, lines = self.run_source(self.ik)                       # poll 5: nothing
        self.assertEqual(lines, [])
        self.assertEqual([e for e in run.events if e["kind"].startswith("lane_")], [])
        self.assertEqual(len(self.calls), 15)                       # 3 pages, 5 polls: one request for each page and poll

    def test_handler_stop_at_the_second_page_then_a_normal_poll(self):
        self.run_source(self.ik)
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        keep = tracker.fetch

        def stub(url, *a, **k):                                     # a timeout on the IFS page: the stop rule ends the run for the host
            if url == url_of(IFS):
                tracker._host_stopped["importkey.com"] = "no answer, timeout or reset: curl exit 28"
                return tracker.Fetched(0, b"", "curl exit 28: Operation timed out")
            return keep(url, *a, **k)
        tracker.fetch = stub
        try:
            run, lines = self.run_source(self.ik)                   # poll 3
        finally:
            tracker.fetch = keep
            tracker._host_stopped.clear()
        self.assertEqual(run.health["importkey_companies"]["status"], "blocked")
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row")]), 1, lines)
        self.assertFalse((tracker.STATE_DIR / f"importkey_lane_{IFS}.json").read_text().count("EGLV003601399999"))
        run, lines = self.run_source(self.ik)                       # poll 4: all pages have an answer
        self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [self.NOTE_LINE])
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row_note"])
        run, lines = self.run_source(self.ik)                       # poll 5
        self.assertEqual(lines, [])

    def test_two_pages_show_the_bill_in_the_later_poll(self):
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        self.run_source(self.ik)
        for slug in (IFS, IFSTW):
            self.answers[url_of(slug)] = add_row(page(slug), *NEW_BILL)
        run, lines = self.run_source(self.ik)
        self.assertEqual(len(lines), 1, lines)                      # one bill, one run: one line
        self.assertTrue(lines[0].startswith("NOTE lane watch international-freight-services and international-freight-services-taiw: bill "
                                            "EGLV003601399999 is now on these pages also. The tracker saw this bill in an earlier poll on page "
                                            "asf-global-llc (level ALERT). "), lines[0])
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row_note"])

    def test_first_run_of_all_pages_gives_no_line_for_a_bill_on_2_pages(self):
        for slug in (ASF, IFS):
            self.answers[url_of(slug)] = add_row(page(slug), *NEW_BILL)
        run, lines = self.run_source(self.ik)
        self.assertEqual([l.split(":")[0] for l in lines], [f"NOTE lane watch {s}" for s in (ASF, IFS, IFSTW)])        # 3 first reads
        self.assertTrue(all("first read" in l for l in lines))

    def test_higher_level_gives_the_full_line(self):
        # the ASF page has "lane_west_level": "NOTE": the row is a NOTE there. On the IFS page the same row is an ALERT.
        row = ("2026-12-09", "IFS", "ASF GLOBAL LLC", "PLASTIC ARTICLES", "Yantian, China", "Los Angeles, California", "ONEYTPEG00000003")
        self.assertEqual(levels(self.marks(ASF, row, west_level="NOTE")), ["NOTE"])
        st, flags = self.later(IFS, row, [ASF])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_row")])
        self.assertTrue(flags[0]["title"].endswith("lane rule 1: US west coast port of unlading, and the consignee is ASF GLOBAL; the tracker saw this "
                                                   "bill in an earlier poll on page asf-global-llc; the new row has a higher level or a new watch word."))
        # the same level on the second page: a NOTE that names the level of the earlier poll
        st, flags = self.later(IFSTW, row, [ASF], west_level="NOTE")
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertIn("in an earlier poll on page asf-global-llc (level NOTE). The level is not higher", flags[0]["title"])

    def test_new_watch_word_gives_the_full_line(self):
        self.assertEqual(levels(self.marks(ASF, NEW_BILL)), ["ALERT"])
        row = list(NEW_BILL)
        row[3] = "AM-5901 OVAL BALL 280MM BIOCORE"
        st, flags = self.later(IFS, row, [ASF, IFSTW])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_row")])
        self.assertIn("the new row has a higher level or a new watch word", flags[0]["title"])
        self.assertEqual([b["words"] for b in st["bills"] if b["bol"] == NEW_BILL[6]], [["AM-5901", "BIOCORE"]])

    def test_row_with_no_bill_number(self):
        row = list(NEW_BILL[:6]) + [""]
        self.assertEqual(levels(self.marks(ASF, row)), ["ALERT"])
        st, flags = self.later(IFS, row, [ASF])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertTrue(flags[0]["title"].startswith("lane watch international-freight-services: a row with no bill number is now on this page also. "
                                                     "The tracker saw this row in an earlier poll on page asf-global-llc (level ALERT). "))
        row2 = list(row)
        row2[3] = "AM-5901 OVAL BALL 300MM"                         # a different goods text: a different row
        self.assertEqual(levels(self.later(IFS, row2, [ASF])[1]), ["ALERT"])

    def test_a_row_with_no_level_and_a_bill_that_no_page_has(self):
        plain = ("2026-12-09", "IFS", "COSMIC EXPRESS CORP", "SOCKETS 40 CTNS", "Kao Hsiung, China", "Savannah, Georgia", "ONEYTPEG00000009")
        self.assertEqual(self.marks(ASF, plain), [])
        self.assertEqual(self.later(IFS, plain, [ASF])[1], [])      # no level: no line
        self.assertEqual(levels(self.later(IFS, NEW_BILL, [ASF])[1]), ["ALERT"])       # the other page does not have this bill

    def test_marks_of_the_other_pages(self):
        self.assertEqual(tracker.lane_other_marks([ASF, IFS]), {"bills": {}, "nobill": {}, "keys": {}})        # no state file
        self.marks(ASF, NEW_BILL)
        (tracker.STATE_DIR / f"importkey_lane_{IFSTW}.json").write_text("{not json")                # a damaged file gives no mark
        m = tracker.lane_other_marks([ASF, IFS, IFSTW])
        self.assertEqual(m["bills"]["EGLV003601399999"], {"level": "ALERT", "words": ["AM-5901"], "pages": [ASF], "line": True})
        self.assertIn("EGLV003601399999", m["keys"].values())
        self.assertEqual(tracker.lane_other_mark(m, "EGLV003601399999", []), m["bills"]["EGLV003601399999"])
        self.assertIsNone(tracker.lane_other_mark(m, "NOBILL", []))
        self.assertIsNone(tracker.lane_other_mark(None, "EGLV003601399999", []))

    def test_check_with_no_marks_is_the_check_of_one_page(self):
        self.marks(ASF, NEW_BILL)
        flags = tracker.lane_check(IFS, tracker.lane_parse(add_row(page(IFS), *NEW_BILL)), first_state(IFS), PROF, "2026-12-11T22:00:00Z")[1]
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_row")])       # the function reads no file of a different page
        self.assertNotIn("also", flags[0]["title"])

    def test_join_of_a_full_line_and_a_line_for_an_earlier_poll(self):
        self.marks(ASF, NEW_BILL)
        note = self.later(IFS, NEW_BILL, [ASF])[1]
        full = tracker.lane_check(IFSTW, tracker.lane_parse(add_row(page(IFSTW), *NEW_BILL)), first_state(IFSTW), PROF, "2026-12-11T22:00:00Z")[1]
        for reads in ([{"slug": IFS, "url": url_of(IFS), "flags": note}, {"slug": IFSTW, "url": url_of(IFSTW), "flags": full}],
                      [{"slug": IFSTW, "url": url_of(IFSTW), "flags": full}, {"slug": IFS, "url": url_of(IFS), "flags": note}]):
            out = tracker.lane_join(reads)
            self.assertEqual(len(out), 1)
            self.assertEqual((out[0][0], out[0][1]["level"], out[0][1]["kind"]), (url_of(IFSTW), "ALERT", "lane_row"))
            self.assertIn("2 pages show this bill in this poll", out[0][1]["title"])


class Round51Pass2LongIntegers(HandlerCase):
    """Pass 2, defect 2: an integer of more than 308 digits in the product data gives no exception."""

    def test_to_number(self):
        for v in (10 ** 400, -10 ** 400, 10 ** 309, 10 ** 12, -10 ** 12, 1e300, -1e300, float("inf"), float("nan"), True, "x", None, "9" * 13):
            self.assertIsNone(tracker.to_number(v), repr(v)[:20])
        for v, want in ((10 ** 12 - 1, 10 ** 12 - 1), (-5, -5), (0, 0), (4990, 4990), (4990.5, 4990.5), ("4990", 4990), ("4990.5", 4990.5)):
            self.assertEqual(tracker.to_number(v), want)
        self.assertEqual(tracker.grams_text(None), "none")
        self.assertEqual(tracker.grams_text(4990), "4990 g")
        self.assertEqual(tracker.grams_text(10 ** 400), "a number of more than 12 digits")
        self.assertFalse(tracker.is_placeholder(10 ** 400))
        self.assertEqual(tracker.odd_weight(10 ** 400), "")

    def test_product_check_and_product_parts(self):
        big = 10 ** 400
        new = dict(flat_now(), **{"product.variants[0].grams": big})
        out = tracker.product_check(flat_now(), new)
        self.assertEqual([(f["level"], f["kind"]) for f in out], [("ALERT", "product_weight")])
        self.assertIn("changed: old value 453139 g (placeholder), new value a number of more than 12 digits. This is not a typed weight.", out[0]["title"])
        self.assertLess(len(out[0]["title"]), 300)
        back = tracker.product_check(new, flat_now())
        self.assertEqual([(f["level"], f["kind"]) for f in back], [("NOTE", "product_weight")])
        self.assertIn("old value a number of more than 12 digits, new value 453139 g (placeholder)", back[0]["title"])
        self.assertEqual(tracker.product_check(new, new), [])
        for weight in (big, 1e300, 10 ** 13):                       # the weight field in place of the grams field
            f = dict(flat_now(), **{"product.variants[0].grams": None, "product.variants[0].weight": weight, "product.variants[0].weight_unit": "kg"})
            self.assertIsNone(tracker.product_parts(f)["variants"][str(flat_now()["product.variants[0].id"])]["grams"])
            self.assertEqual(len(tracker.product_check(flat_now(), f)), 1)
        f = dict(flat_now(), **{"product.variants[0].id": None, "product.variants[0].sku": None, "product.variants[0].grams": big})
        self.assertEqual(len(tracker.product_check(flat_now(), f)), 2)         # a variant is new and a variant is gone: no exception
        self.assertIn("new variant", tracker.product_check(flat_now(), f)[0]["title"])
        self.assertIn("Weight: a number of more than 12 digits.", tracker.product_check(flat_now(), f)[0]["title"])

    def test_random_values_give_no_exception(self):
        import random
        rnd = random.Random(51)
        vals = [10 ** 400, -10 ** 400, 10 ** 309, 10 ** 13, 10 ** 12 - 1, "9" * 400, 4990, 453139, None, 0, float("inf"), 1e300, -1e300, True, "x", [], {}]
        keys = ["product.variants[0].grams", "product.variants[0].weight", "product.variants[1].grams", "product.variants[0].title",
                "product.variants[0].barcode", "product.variants[0].weight_unit"]
        for _ in range(1500):
            a, b = flat_now(), flat_now()
            for f in (a, b):
                for k in rnd.sample(keys, 3):
                    f[k] = rnd.choice(vals + ["kg", "lb"])
            for x in tracker.product_check(a, b):
                self.assertLess(len(x["title"]), 1500)

    def test_handler_keeps_the_comparison(self):
        url = self.product["url"]
        self.answers[url] = json.dumps(flat_now())
        self.run_source(self.product)
        self.answers[url] = json.dumps(dict(flat_now(), **{"product.variants[0].grams": 10 ** 400}))
        run, lines = self.run_source(self.product)
        h = run.health[self.product["id"]]
        self.assertEqual(h["status"], "ok", h)
        self.assertNotIn("WARNING", h["note"])
        self.assertIn("product watch (round 50): 1 alerts", h["note"])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("ALERT product watch am-5901: weight of variant "))
        tracker.write_report(self.cfg, run.ts, run.health)
        self.assertIn("weight a number of more than 12 digits; barcode", tracker.REPORT.read_text())
        new = flat_now()
        new["product.variants[0].grams"] = 4990
        self.answers[url] = json.dumps(new)
        run, lines = self.run_source(self.product)                  # the next poll compares with the long value: a typed weight
        self.assertEqual(len(lines), 1)
        self.assertIn("TYPED WEIGHT of variant", lines[0])
        self.assertIn("old value a number of more than 12 digits, new value 4990 g", lines[0])


class Round51Pass2RoutineWordsAndBallWords(unittest.TestCase):
    """Pass 2, defects 3 and 4 (decision D2): FASTENERS and BATTERIES are routine words. A word that ends with BALL or BALLS is a
    product word: with a routine word the row of a hidden buyer keeps the ALERT."""
    TW = ("Kao Hsiung, China", "Long Beach, California")

    def test_fasteners_and_a_plural_with_ies(self):
        for goods in ("FASTENERS", "FASTENER", "BATTERIES", "BATTERY", "STEEL FASTENERS", "SCREWS AND BOLTS", "40 CTNS FASTENERS HS CODE 7318", "batteries"):
            self.assertEqual(check("", goods, *self.TW), "NOTE", goods)
            self.assertEqual(check("No Record", goods, "Keelung, China", "Savannah, Georgia"), "NOTE", goods)
        self.assertEqual(tracker.routine_words("FASTENERS, BATTERIES, BATTERY, SEALS", PROF), ["FASTENERS", "BATTERIES", "BATTERY", "SEALS"])
        self.assertEqual(tracker.routine_words("BATTERYS BATTERIE FASTENERSHIP", PROF), [])     # full words only
        self.assertEqual(tracker._plural("battery"), "batter(?:y|ies)")
        self.assertEqual(tracker._plural("key"), "key(?:e?s)?")       # a vowel before the y: the plural has an s
        self.assertEqual(tracker._plural("seal"), "seal(?:e?s)?")
        self.assertEqual(tracker.routine_words("ASSEMBLIES", {"desc_routine": {"assembly": -1}}), ["ASSEMBLIES"])
        self.assertIn("fastener", tracker.TOOL_WORDS)

    def test_a_named_buyer_with_fasteners_gets_the_level_of_a_tool_word(self):
        self.assertEqual(check("COSMIC EXPRESS CORP", "FASTENER 10MM"), "NOTE")       # one product word and mm, but a hardware word
        self.assertEqual(check("COSMIC EXPRESS CORP", "SOCKET 10MM"), "NOTE")
        self.assertEqual(check("COSMIC EXPRESS CORP", "SEEDPOD 10MM"), "ALERT")

    def test_a_ball_word_with_letters_before_it_keeps_the_alert(self):
        for goods in ("RUBBER FOOTBALL WITH VALVE", "PU FOOTBALLS, PUMP WITH HOSE", "BASKETBALLS WITH STEEL NEEDLE", "DODGEBALLS, HANDLE",
                      "HANDBALL WITH VALVE", "football with valve", "STEEL BALLS", "BALL VALVE"):
            self.assertEqual(check("", goods, *self.TW), "ALERT", goods)
            self.assertEqual(check("No Record", goods, "Keelung, China", "Savannah, Georgia"), "ALERT", goods)

    def test_a_word_that_starts_with_ball_is_not_a_ball_word(self):
        for goods in ("BALLAST TANK VALVE", "BALLPOINT PENS, STEEL", "BALLOONS, HOSE", "BALLASTS AND SEALS"):
            self.assertEqual(check("", goods, *self.TW), "NOTE", goods)

    def test_other_buyers_do_not_change(self):
        self.assertEqual(check("ASF GLOBAL LLC", "FASTENERS", *self.TW), "ALERT")
        self.assertEqual(check("COSMIC EXPRESS CORP", "FASTENERS", *self.TW), "")
        self.assertEqual(check("COSMIC EXPRESS CORP", "RUBBER FOOTBALL WITH VALVE", *self.TW), "")


class Round51Pass2MoreFormsOfAm59(unittest.TestCase):
    """Pass 2, defect 5: more uncertain forms of AM-59, and no hit for AM after a time of day or a radio band."""
    NO_PORT = ("Yantian, China", "Savannah, Georgia")             # lane rule 1 does not apply
    FORMS = ("AM5 901", "AM 5 901", "AM590 1", "A M-5901", "AM–5901", "AM‑5901", "AM—5901", "AM‐5901", "AM−5901", "AM=5901",
             "AM+5901", "AM*5901", "AM~5901", "AM\\5901", "AM|5901", "AM,5901", "AM'5901", "ITEMAM-5901", "12345AM5901", "AM – 5901", "SKUAM5901KOP",
             "AM5 901KOP", "am590 1.")

    def test_uncertain_forms_give_the_level_of_am_xxxx(self):
        for goods in self.FORMS:
            for buyer in ("ASF GLOBAL LLC", "ANDYMARK INC", "", "No Record"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "ALERT", (buyer, goods))
            self.assertEqual(check("COSMIC EXPRESS CORP", goods, *self.NO_PORT), "NOTE", goods)
            hits = tracker.lane_hits(goods, PROF)
            self.assertEqual([h[0] for h in hits], ["part"], goods)
            self.assertTrue(hits[0][1].startswith("AM-59 in an uncertain form ('"), hits)
        c = tracker.lane_row_check({"consignee": "", "description": "940 CTNS AM=5901", "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}, PROF)
        self.assertEqual(c["why"], ["lane rule 2: the goods text has AM-59 in an uncertain form ('AM=5901')"])

    def test_time_of_day_and_radio_band_give_nothing(self):
        # round 52 (L1): "9.15 AM-5901" is not in this list. A decimal number with a full stop is not a time of day.
        for goods in ("9:15 AM:5901 PCS", "10 AM. 5901 CTNS", "FM/AM 5901 RADIO", "FM-AM 5901 RADIO", "FM / AM-5901", "9:15 AM-5901",
                      "DELIVERY 8 AM 5901 MAIN ST", "8 AM 5 901", "AM/FM 5901", "AM:59:01", "10 AM-5 PM"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP", "ANE GLOBAL LOGISTICS"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "", (buyer, goods))
            self.assertEqual(tracker.lane_hits(goods, PROF), [], goods)

    def test_exact_form_after_a_number_stays_a_watch_word(self):
        for goods in ("8 AM-5901", "QTY 2 AM-5901 BALL", "40 CTNS 12 AM#5901", "PO12345AM-5901", "PO 123456 AM-5901"):
            self.assertEqual(check("ASF GLOBAL LLC", goods, *self.NO_PORT), "ALERT", goods)
            self.assertEqual(check("", goods, *self.NO_PORT), "ALERT", goods)
        self.assertEqual(check("COSMIC EXPRESS CORP", "8 AM-5901", *self.NO_PORT), "ALERT")       # the exact form: an ALERT for each buyer
        # a second place in the text is found when the first place is a time
        self.assertEqual(check("COSMIC EXPRESS CORP", "OPEN 10 AM. 5901 CTNS OF AM-5901", *self.NO_PORT), "ALERT")
        self.assertEqual(check("", "9:15 AM:5901 PCS, ITEM AM_5901", *self.NO_PORT), "ALERT")

    def test_no_hit_for_other_texts(self):
        for goods in ("AM59050977-P", "PARTY CITY ITEM AM59050977-P BALLOON WEIGHT", "8 AM 5900 MAIN ST", "BOARD GAME PIECES", "AM-590", "AM-590 PARTS",
                      "PROGRAM-5901", "PROGRAM=5901", "TEAM 5901", "TEAM-5901", "SAM-5901", "DIAGRAM/5901", "FOAM,5901", "ROOM-5901", "AM-6901",
                      "AM-590100", "AM5901012", "AMP-5901", "AM-5.901 KG", "ITEMS AM 6901", "SYSTEMAM", "A M 5901 CTNS"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "", (buyer, goods))

    def test_fifth_digit_with_no_sign_is_a_note(self):
        for goods in ("AM 59010", "AM59010", "ITEM AM59012 40 CTNS", "AM–59010"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "NOTE", (buyer, goods))
        self.assertEqual(tracker.lane_hits("AM59010", PROF), [("weak", "AM-59 and a fifth digit ('AM59010')", 0)])
        self.assertEqual(check("", "8 AM 59010 MAIN ST", *self.NO_PORT), "")

    def test_the_source_has_no_dash_sign_of_unicode(self):
        src = (REPO / "tracker.py").read_text(encoding="utf-8")
        added = src[src.index("# AM-59 in an uncertain form"):src.index("KKAM59_RX = ")]
        self.assertTrue(added.isascii())
        self.assertNotIn("—", src[src.index("# Round 50, lane rules 1 to 4"):])

    def test_time_of_the_patterns_is_small(self):
        import time
        for text in ("AM " * 6000, "A M-" * 5000, "AM-5 " * 4000, "AM5 9" * 4000, "11AM-5901 " * 2000, "AM=59 " * 3000, "AM5 901" + "." * 15000 + "x",
                     "AM 5 901 " * 2000, "FM/AM 5901 " * 1800, "ITEMAM" * 3000):
            t = time.perf_counter()
            tracker.lane_hits(text[:tracker.LANE_CHECK_MAX], PROF)
            tracker.lane_row_check({"description": text, "consignee": "", "origin_port": "Kao Hsiung", "us_port": "x", "bol": "b"}, PROF)
            self.assertLess(time.perf_counter() - t, 1.0, repr(text[:10]))


class Round51Pass2HealthAfterAStop(Round51NetCase):
    """Pass 2, defect 6: a handler does not report the state "ok" when a request got no answer, or when the stop rule gave no request."""
    CD = "https://www.chiefdelphi.com"

    def test_new_topics_after_a_stop_of_the_host(self):
        src = self.src["cd_new_topics"]
        tracker._host_stopped["www.chiefdelphi.com"] = "HTTP 403"
        run, _ = self.run_sources(["cd_new_topics"])
        h = run.health["cd_new_topics"]
        self.assertEqual(self.log, [])                              # no request
        self.assertEqual(h["status"], "error")
        self.assertEqual(h["note"], f"{len(src['paths'])} of {len(src['paths'])} lists not read (/latest.json?order=created: no request: the run "
                                    "stopped for www.chiefdelphi.com (HTTP 403)); 0 new topics")

    def test_new_topics_timeout_on_the_second_list(self):
        src = self.src["cd_new_topics"]
        self.assertGreaterEqual(len(src["paths"]), 2)
        self.fault = {self.CD + src["paths"][1]: "timeout"}
        run, _ = self.run_sources(["cd_new_topics"])
        self.assertEqual(self.log, [self.CD + p for p in src["paths"][:2]])     # one try, then no more request to the host
        h = run.health["cd_new_topics"]
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith(f"{len(src['paths']) - 1} of {len(src['paths'])} lists not read ({src['paths'][1]}: curl exit 28"), h["note"])

    def test_new_topics_with_all_answers_and_with_http_500_is_ok(self):
        run, _ = self.run_sources(["cd_new_topics"])
        self.assertEqual(run.health["cd_new_topics"]["status"], "ok")
        self.fault = {self.CD + self.src["cd_new_topics"]["paths"][1]: 500}        # HTTP 500 is not a stop: the state stays as before pass 2
        tracker._host_stopped.clear()
        run, _ = self.run_sources(["cd_new_topics"])
        self.assertEqual(run.health["cd_new_topics"]["status"], "ok")
        self.assertNotIn("www.chiefdelphi.com", tracker._host_stopped)

    def test_onshape_timeout_on_the_first_term(self):
        src = self.src["onshape_public_field"]
        first = "https://cad.onshape.com/api/v6/documents?q=" + tracker.urllib.parse.quote(src["terms"][0]) + "&filter=4&limit=20"
        self.fault = {first: "timeout"}
        run, _ = self.run_sources(["onshape_public_field"])
        self.assertEqual(self.log, [first])                         # one request, then the stop rule
        h = run.health["onshape_public_field"]
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith(f"{len(src['terms'])} of {len(src['terms'])} search terms not read (term '{src['terms'][0]}': curl exit 28"), h["note"])
        self.assertTrue(h["note"].endswith("0 new documents"))

    def test_onshape_error_on_one_term_is_not_ok(self):
        src = self.src["onshape_public_field"]
        last = "https://cad.onshape.com/api/v6/documents?q=" + tracker.urllib.parse.quote(src["terms"][-1]) + "&filter=4&limit=20"
        self.fault = {last: 500}
        run, _ = self.run_sources(["onshape_public_field"])
        self.assertEqual(len(self.log), len(src["terms"]))          # tries=1 for this handler: one request for each term
        h = run.health["onshape_public_field"]
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith(f"1 of {len(src['terms'])} search terms not read (term '{src['terms'][-1]}': HTTP 500)"), h["note"])
        tracker._host_stopped.clear()
        self.fault = {}
        run, _ = self.run_sources(["onshape_public_field"])
        self.assertEqual(run.health["onshape_public_field"]["status"], "ok")

    def test_sitemap_child_with_no_answer(self):
        index = ("<sitemapindex><sitemap><loc>https://shop.example/sm1.xml</loc></sitemap><sitemap><loc>https://shop.example/sm2.xml</loc></sitemap>"
                 "<sitemap><loc>https://shop.example/sm3.xml</loc></sitemap></sitemapindex>")

        def curl(url, timeout, headers, follow):
            self.log.append(url)
            if url.endswith("sitemap.xml"):
                return tracker.Fetched(200, index.encode()), ""
            if url.endswith("sm2.xml"):
                return self.sm2, ""
            return tracker.Fetched(200, f"<urlset><url><loc>{url}/page</loc></url></urlset>".encode()), ""
        tracker._curl = curl
        src = {"id": "test_sitemap", "type": "sitemap", "name": "test", "url": "https://shop.example/sitemap.xml"}
        self.sm2 = tracker.Fetched(200, b"<urlset><url><loc>https://shop.example/sm2.xml/page</loc></url></urlset>")
        run = tracker.Run(self.cfg)
        tracker.h_sitemap(src, run)                                 # first read: all answers
        self.assertEqual((run.health["test_sitemap"]["status"], run.health["test_sitemap"]["note"]), ("ok", "3 URLs, 0 new"))
        self.sm2 = tracker.Fetched(0, b"", "curl exit 28: Operation timed out")
        self.log.clear()
        run = tracker.Run(self.cfg)
        tracker.h_sitemap(src, run)
        self.assertEqual(self.log, ["https://shop.example/sitemap.xml", "https://shop.example/sm1.xml", "https://shop.example/sm2.xml"])
        h = run.health["test_sitemap"]
        self.assertEqual(h["status"], "error")
        self.assertEqual(h["note"], "2 child sitemaps not read (https://shop.example/sm2.xml: curl exit 28: Operation timed out); 1 URLs, 0 new")
        self.assertEqual([e for e in run.events if e["kind"] == "new_url"], [])
        st = json.loads((tracker.STATE_DIR / "test_sitemap.json").read_text())
        self.assertEqual(len(st["urls"]), 3)                        # the stored addresses stay
        tracker._host_stopped.clear()
        self.sm2 = tracker.Fetched(500, b"<html>error</html>")      # HTTP 500 on a child: not a stop, the state stays as before pass 2
        run = tracker.Run(self.cfg)
        tracker.h_sitemap(src, run)
        self.assertEqual(run.health["test_sitemap"]["status"], "ok")

    def test_topic_posts_with_no_answer(self):
        topic = {"title": "Topic", "posts_count": 45, "post_stream": {"stream": list(range(1, 46))}}

        def curl(url, timeout, headers, follow):
            self.log.append(url)
            if url.endswith("/t/77.json"):
                return tracker.Fetched(200, json.dumps(topic).encode()), ""
            if len([u for u in self.log if "posts.json" in u]) >= 2:
                return tracker.Fetched(0, b"", "curl exit 56: Recv failure"), ""
            ids = [int(x) for x in re.findall(r"post_ids\[\]=(\d+)", url)]
            posts = [{"id": i, "post_number": i, "username": "u", "created_at": "2026-12-01", "cooked": "<p>text</p>"} for i in ids]
            return tracker.Fetched(200, json.dumps({"post_stream": {"posts": posts}}).encode()), ""
        tracker._curl = curl
        src = {"id": "test_topic", "type": "discourse_topic", "name": "test", "base": self.CD, "topic_id": 77}
        run = tracker.Run(self.cfg)
        tracker.h_discourse_topic(src, run)
        self.assertEqual(len(self.log), 3)                          # the topic, 20 posts, then a reset: no more request
        h = run.health["test_topic"]
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith("20 of 45 new posts read, then no answer (curl exit 56: Recv failure); topic has 45"), h["note"])

    def test_no_answer_function(self):
        ok = tracker.Fetched(500, b"x")
        self.assertEqual(tracker.no_answer(ok, "https://example.org/a"), "")
        self.assertEqual(tracker.no_answer(tracker.Fetched(0, b"", "curl exit 28: text"), "https://example.org/a"), "curl exit 28: text")
        tracker._host_stopped["example.org"] = "HTTP 429"
        self.assertEqual(tracker.no_answer(tracker.Fetched(0, b""), "https://example.org/a"), "the run stopped for example.org (HTTP 429)")
        self.assertEqual(tracker.no_answer(ok, "https://other.example/a"), "")


class Round51Pass2BotCheckPage(Round51NetCase):
    """Pass 2, defect 7: a real small page with the word "captcha" or "access denied" in its text, and a JSON answer, are not a
    bot check page. They do not stop the host."""
    REAL = (b'<html><body><form><div class="g-recaptcha" data-sitekey="k"></div></form></body></html>',
            b"<html><head><title>Sign in</title></head><body><p>If you see Access Denied, sign in again.</p></body></html>",
            b'{"cooked": "<html> captcha"}', b'{"a": "captcha", "b": "just a moment..."}', b'[{"title": "Access Denied"}]',
            b"captcha <html> just a moment...", b"", b"<rss><channel><title>Just a moment...</title></channel></rss>",
            b"<html><head><title>Shop</title></head><body><h2>Captcha</h2><p>text</p></body></html>",
            b"<html><body>captcha" + b" " * 25000 + b"</body></html>")
    CHECK = (b"<html><head><title>Just a moment...</title></head><body>Verifying your connection</body></html>",
             b"<!DOCTYPE html>\n<html><head><title>Attention Required! | Cloudflare</title></head><body>x</body></html>",
             b"\xef\xbb\xbf \n<HTML><HEAD>\n<TITLE>Access Denied</TITLE>\n</HEAD><BODY>\n<H1>Access Denied</H1>\nYou have no permission</BODY></HTML>",
             b"<html><head><title>Security check - CAPTCHA</title></head><body><form></form></body></html>",
             b"<html><body><h1 class='x'>Please complete the captcha</h1></body></html>",
             b"<html><head><title>shop</title></head><body><noscript>Enable JavaScript and cookies to continue</noscript></body></html>",
             b"<html><body><p>cf-mitigated</p></body></html>")

    def test_function(self):
        for body in self.REAL:
            self.assertFalse(tracker.bot_check_page(body), body[:60])
        for body in self.CHECK:
            self.assertTrue(tracker.bot_check_page(body), body[:60])

    def test_a_real_small_page_does_not_stop_the_host(self):
        for body in self.REAL[:6] + self.REAL[7:]:
            tracker._host_stopped.clear()
            self.log.clear()
            tracker._curl = lambda url, timeout, headers, follow, b=body: (self.log.append(url), (tracker.Fetched(200, b), ""))[1]
            r = tracker.fetch("https://www.gigarobotics.mx/a")
            self.assertEqual((r.bot_check, r.blocked, r.ok), (False, False, True), body[:60])
            self.assertEqual(tracker._host_stopped, {})
            self.assertTrue(tracker.fetch("https://www.gigarobotics.mx/b").ok)
            self.assertEqual(len(self.log), 2)

    def test_a_bot_check_page_stops_the_host(self):
        for host in ("www.gigarobotics.mx", "importkey.com", "andymark.com"):
            for body in self.CHECK:
                tracker._host_stopped.clear()
                self.log.clear()
                tracker._curl = lambda url, timeout, headers, follow, b=body: (self.log.append(url), (tracker.Fetched(200, b), ""))[1]
                r = tracker.fetch(f"https://{host}/a")
                self.assertEqual((r.bot_check, r.blocked), (True, True), body[:60])
                self.assertEqual(tracker._host_stopped, {host: "HTTP 200 bot check"})
                tracker.fetch(f"https://{host}/b")
                self.assertEqual(len(self.log), 1)                  # no second try and no more request

    def test_http_503_with_a_challenge_text_is_a_refusal_as_before(self):
        r = tracker.Fetched(503, b"<html><body>captcha</body></html>")
        self.assertTrue(r.blocked)
        self.assertFalse(tracker.Fetched(503, b"<html>Service Unavailable</html>").blocked)
        self.assertEqual(tracker.BLOCK_MARKERS[-2:], ("captcha", "access denied"))


class Round51AccessRules(unittest.TestCase):
    def test_no_new_request_host_or_header_in_the_code(self):
        src = (REPO / "tracker.py").read_text()
        old = (HERE / "tracker_before_round50.py.txt").read_text()
        # round 52 (task F1): the blast watch adds one request (fetch) and one address text (the email address of blast_address)
        for part in ("fetch(", "_curl(", "subprocess.", '"-H"', '"curl"', "http://", "https://"):
            self.assertEqual(src.count(part), old.count(part) + (1 if part in ("fetch(", "https://") else 0), part)
        self.assertEqual(tracker.ONE_TRY_HOSTS, {"importkey.com"})
        self.assertEqual(tracker.STRICT_HOSTS, {"www.firstinspires.org", "firstinspires.org", "community.firstinspires.org", "info.firstinspires.org"})
        scan = (REPO / "scan_suppliers.py").read_text()
        self.assertEqual(scan.count("tracker.fetch("), 1)
        self.assertEqual(sorted(set(re.findall(r"https?://([A-Za-z0-9.-]+)", scan))), ["importkey.com"])


class Round51Pass3BotCheckOnStrictHosts(Round51NetCase):
    """Pass 3, defect 1: the hosts with strict access rules (STRICT_HOSTS, ONE_TRY_HOSTS) keep the wide bot check test of
    round 42: each text of BLOCK_MARKERS counts in each part of a small HTML page. A fault answer must not give more requests
    than before. The other hosts keep the narrow test of pass 2."""
    WEAK = (b"<html><head><title>Security check</title></head><body><p>Please complete the security check to access the site.</p>"
            b"<div class='g-recaptcha' data-sitekey='x'></div></body></html>",
            b"<!DOCTYPE html><html><head><title>Are you a robot?</title></head><body><form><div class='h-captcha'></div></form></body></html>",
            b"<html><head><title>Error</title></head><body><h2>Access Denied</h2><p>You do not have permission.</p></body></html>",
            b"<html><head><title>Error</title></head><body><p>Access denied. Your address is on a block list.</p></body></html>")
    GOOD = b"<html><head><title>page</title></head><body><p>" + b"good text " * 3000 + b"</p></body></html>"
    WIDE_HOSTS = ("www.firstinspires.org", "firstinspires.org", "community.firstinspires.org", "importkey.com",
                  "info.firstinspires.org")         # round 52 (task F1): the host of the emails is a strict host

    def test_function(self):
        for body in self.WEAK:
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:60])
            self.assertFalse(tracker.bot_check_page(body), body[:60])                  # the narrow test of the other hosts
            self.assertFalse(tracker.bot_check_page(body + b" " * 20000, wide=True))    # a large answer is not a bot check page
        for body in (b"", b"captcha", b"<p>captcha</p>", b"<html><body>good page</body></html>", self.GOOD):
            self.assertFalse(tracker.bot_check_page(body, wide=True), body[:60])
        for body in Round51Pass2BotCheckPage.CHECK:                                     # a page of the narrow test is a page of the wide test
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:60])

    def test_wide_hosts_are_the_hosts_with_one_try(self):
        self.assertEqual(set(self.WIDE_HOSTS), tracker.STRICT_HOSTS | tracker.ONE_TRY_HOSTS)

    def test_one_request_then_the_host_stops(self):
        for host in self.WIDE_HOSTS:
            for body in self.WEAK:
                tracker._host_stopped.clear()
                tracker._last_hit.clear()
                self.log.clear()
                u = [f"https://{host}/a", f"https://{host}/b", f"https://{host}/c"]
                tracker._curl = lambda url, timeout, headers, follow, b=body, first=u[0]: (
                    self.log.append(url), (tracker.Fetched(200, b if url == first else self.GOOD), ""))[1]
                r = [tracker.fetch(x) for x in u]
                self.assertEqual((r[0].bot_check, r[0].blocked), (True, True), (host, body[:40]))
                self.assertEqual(self.log, [u[0]], (host, body[:40]))                   # 1 request: no second try, no more request
                self.assertEqual(tracker._host_stopped, {host: "HTTP 200 bot check"})
                self.assertEqual((r[1].status, r[2].status), (0, 0))
                self.assertIn("no request: the run stopped for " + host, r[1].err)

    def test_other_hosts_keep_the_narrow_test(self):
        for host in ("andymark.com", "www.gigarobotics.mx", "www.chiefdelphi.com"):
            for body in self.WEAK:
                tracker._host_stopped.clear()
                self.log.clear()
                tracker._curl = lambda url, timeout, headers, follow, b=body: (self.log.append(url), (tracker.Fetched(200, b), ""))[1]
                r = [tracker.fetch(f"https://{host}/{x}") for x in "abc"]
                self.assertEqual([(x.bot_check, x.blocked, x.ok) for x in r], [(False, False, True)] * 3, (host, body[:40]))
                self.assertEqual(len(self.log), 3)
                self.assertEqual(tracker._host_stopped, {})

    def test_the_sources_of_the_first_site_make_one_request(self):
        import urllib.parse
        ids = [s["id"] for s in self.cfg["sources"] if not s.get("disabled")
               and "www.firstinspires.org" in json.dumps({k: v for k, v in s.items() if k not in ("manual_url", "manual_steps", "note", "name")})]
        self.assertEqual(len(ids), 13)
        for body in self.WEAK:
            tracker._host_stopped.clear()
            tracker._last_hit.clear()
            self.log.clear()

            def stub(url, timeout, headers, follow, b=body):
                self.log.append(url)
                if urllib.parse.urlsplit(url).netloc == "www.firstinspires.org":
                    return tracker.Fetched(200, b), ""
                return tracker.Fetched(200, b"<html><head><title>x</title></head><body><p>page</p></body></html>"), ""
            tracker._curl = stub
            run, lines = self.run_sources(ids)
            first = [u for u in self.log if urllib.parse.urlsplit(u).netloc == "www.firstinspires.org"]
            self.assertEqual(len(first), 1, body[:40])                                  # as the code before round 50: 1 request
            status = [run.health[i]["status"] for i in ids]
            self.assertEqual((status.count("blocked"), status.count("error"), status.count("ok")), (1, 12, 0), body[:40])
            self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [])
            for i in ids[1:]:
                self.assertIn("no request: the run stopped for www.firstinspires.org (HTTP 200 bot check)", run.health[i]["note"])

    def test_the_supplier_scan_stops_after_one_request(self):
        import scan_suppliers
        self.assertIs(scan_suppliers.tracker, tracker)
        for body in self.WEAK:
            tracker._host_stopped.clear()
            self.log.clear()
            tracker._curl = lambda url, timeout, headers, follow, b=body: (self.log.append(url), (tracker.Fetched(200, b), ""))[1]
            res = scan_suppliers.scan_one({"name": "ASF Global LLC", "role": "forwarder", "importkey_slug": "asf-global-llc"}, PROF, "2026-12-10T12:00:00Z")
            self.assertEqual((res["found"], res.get("error")), (False, "blocked HTTP 200"))
            self.assertEqual(self.log, ["https://importkey.com/i/asf-global-llc"])
            res = scan_suppliers.scan_one({"name": "Andymark Inc", "role": "us_importer"}, PROF, "2026-12-10T12:00:00Z")
            self.assertIn("no more request to importkey.com in this run", res.get("error", ""))
            self.assertEqual(len(self.log), 1)


class Round51Pass3Am59AfterANumber(unittest.TestCase):
    """Pass 3, defect 2: an uncertain form of AM-59 after a number of 1 or 2 digits. A number of 1 to 12 with no minutes can
    be an hour: the hit is weak (a NOTE for each buyer), not nothing. A number above 12 is not an hour: the level of an
    uncertain form (an ALERT for a watched or hidden buyer, a NOTE for a different named buyer)."""
    NO_PORT = ("Shanghai, China", "Savannah, Georgia")             # lane rule 1 does not apply
    BUYERS = ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP")

    def level3(self, goods):
        return [check(b, goods, *self.NO_PORT) for b in self.BUYERS]

    def test_hour_before_an_uncertain_form_is_a_note(self):
        for goods in ("QTY 10AM-5901", "5AM-5901", "2 AM_5901", "LOT 7 AM/5901", "3 AM-5901PARTIAL", "QTY 2 AM-5901X2", "3 AM-5 901", "7 AM-590 1",
                      "11AM-5901 CTNS", "11 AM_5901", "9AM=5901", "7 AM,5901 CTNS", "12AM-5901KOP", "01 AM_5901", "CTN NO 1-12 AM:5901"):
            self.assertEqual(self.level3(goods), ["NOTE"] * 3, goods)
            hits = tracker.lane_hits(goods, PROF)
            self.assertEqual([h[0] for h in hits], ["weak"], goods)
            self.assertTrue(hits[0][1].startswith("AM-59 in an uncertain form after a number that can be an hour ('"), hits)
        c = tracker.lane_row_check({"consignee": "", "description": "QTY 10AM-5901", "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}, PROF)
        self.assertEqual(c["why"], ["the goods text has AM-59 in an uncertain form after a number that can be an hour ('10AM-5901')"])
        self.assertEqual(c["words"], [])                            # a weak hit is not a watch word of the bill
        self.assertEqual(tracker.lane_hits("LOT 7 AM/5901", PROF)[0][1], "AM-59 in an uncertain form after a number that can be an hour ('7 AM/5901')")

    def test_number_above_12_is_not_an_hour(self):
        for goods in ("CTN NO 1-20 AM:5901", "20 AM-5901KOP", "99 AM-5901KOP", "13AM-5901", "0 AM_5901", "00AM-5901", "40 AM/5901", "QTY 24AM-5901X2"):
            self.assertEqual(self.level3(goods), ["ALERT", "ALERT", "NOTE"], goods)
            hits = tracker.lane_hits(goods, PROF)
            self.assertEqual([h[0] for h in hits], ["part"], goods)
            self.assertTrue(hits[0][1].startswith("AM-59 in an uncertain form ('"), hits)

    def test_fifth_digit_after_a_number_is_a_note(self):
        for goods in ("10 AM-59010", "3 AM_59010", "20 AM-59010"):
            self.assertEqual(self.level3(goods), ["NOTE"] * 3, goods)
            self.assertTrue(tracker.lane_hits(goods, PROF)[0][1].startswith("AM-59 and a fifth digit"))

    def test_exact_form_after_a_number_stays_an_alert(self):
        for goods in ("12 AM-5901 BALLS", "8 AM-5901", "QTY 2 AM-5901 BALL", "13.50 AM-5901", "9.75 AM-5901", "20 AM-5901"):
            self.assertEqual(self.level3(goods), ["ALERT"] * 3, goods)

    def test_time_with_minutes_radio_band_and_sentence_end_give_nothing(self):
        for goods in ("9:15 AM:5901 PCS", "10 AM. 5901 CTNS", "10AM. 5901 CTNS", "FM/AM 5901 RADIO", "8 AM 5900 MAIN ST", "8 AM 5901 MAIN ST", "8 AM 5 901",
                      "9:15 AM-5901", "12:30 AM_5901", "09:05AM-5901KOP", "FM-AM_5901", "10 AM-5 PM", "OPEN 9AM-5PM", "9:15 AM-59010"):       # round 52 (L1): not "9.15 AM-5901"
            self.assertEqual(self.level3(goods), [""] * 3, goods)
            self.assertEqual(tracker.lane_hits(goods, PROF), [], goods)

    def test_a_form_with_no_hour_before_it_comes_first(self):
        goods = "OPEN 10AM-5901KOP, ITEM AM_5901"
        self.assertEqual(self.level3(goods), ["ALERT", "ALERT", "NOTE"])
        self.assertEqual(tracker.lane_hits(goods, PROF), [("part", "AM-59 in an uncertain form ('AM_5901')", goods.index("AM_"))])

    def test_patterns_of_the_hour_and_of_the_time(self):
        for text, hour in (("10", True), ("7 ", True), ("12", True), ("01 ", True), ("QTY 2 ", True), ("13", False), ("0 ", False), ("99 ", False),
                           ("123", False), ("A1", False), ("1-20 ", False), ("1-12 ", True), ("", False)):
            self.assertEqual(bool(tracker.AM_HOUR_RX.search(text)), hour, text)
        # round 52 (L1): only a colon makes a time with minutes. "12.30" is a decimal number.
        for text, clock in (("9:15 ", True), ("12:30", True), ("12.30", False), ("9.15 ", False), ("09:05", True), ("13.50 ", False), ("9.75 ", False),
                            ("9:5 ", False), ("10 ", False)):
            self.assertEqual(bool(tracker.AM_CLOCK_RX.search(text)), clock, text)


class Round51Pass3WeakFormsOfAm59(unittest.TestCase):
    """Pass 3, defect 3: more forms of AM-59 that gave nothing. They are weak forms: a NOTE for each buyer."""
    NO_PORT = ("Shanghai, China", "Savannah, Georgia")             # lane rule 1 does not apply
    FORMS = ("AM---5901", "NOAM-5901", "P/NAM-5901", "PNAM5901", "AM-5 9 0 1", "AM NO 5901", "AM NO. 5901", "AM(5901)", "AM;5901", "AM 5 901 CTNS",
             "AM5 901 CTNS", "AM5 901 2 PLTS", "AM NO.5901", "AM NO:5901", "AMNO5901", "NOAM 5901", "NRAM-5901", "AM (5901)", "AM: 5 9 0 1",
             "AM-/-5901", "am;5901 ball", "AM(5901) 40 CTNS", "3 AM---5901", "FIRST FRC AM---5902 - ITEM")

    def test_weak_forms_give_a_note_for_each_buyer(self):
        for goods in self.FORMS:
            for buyer in ("ASF GLOBAL LLC", "ANDYMARK INC", "", "No Record", "COSMIC EXPRESS CORP", "ANE GLOBAL LOGISTICS"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "NOTE", (buyer, goods))
            hits = tracker.lane_hits(goods, PROF)
            self.assertEqual([h[0] for h in hits], ["weak"], goods)
            self.assertTrue(hits[0][1].startswith("AM-59 in a weak form ('"), hits)
        c = tracker.lane_row_check({"consignee": "", "description": "940 CTNS AM NO. 5901", "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}, PROF)
        self.assertEqual(c["why"], ["the goods text has AM-59 in a weak form ('AM NO. 5901')"])
        self.assertEqual((c["words"], c["pos"]), ([], 9))
        self.assertEqual(tracker.lane_hits("AM(5901)", PROF), [("weak", "AM-59 in a weak form ('AM(5901)')", 0)])
        self.assertEqual(tracker.lane_hits("P/NAM-5901", PROF), [("weak", "AM-59 in a weak form ('P/NAM-5901')", 0)])

    def test_lane_rule_1_keeps_its_alert(self):
        self.assertEqual(check("ASF GLOBAL LLC", "AM---5901"), "ALERT")                 # Taiwan port and a watched buyer
        self.assertEqual(check("COSMIC EXPRESS CORP", "AM---5901"), "NOTE")

    def test_no_hit(self):
        for goods in ("AM59050977-P", "8 AM 5900 MAIN ST", "BOARD GAME PIECES", "AM-590", "AM-590 PARTS", "DELIVERY 8 AM NO 5901 MAIN ST", "(8 AM) 5901 MAIN ST",
                      "OPEN (9 AM) 5901", "AM) 5901", "AM:59:01", "10 AM-5 PM", "AM/FM 5901", "RAM/5901", "TEAM_5901", "PROGRAM-5901", "PROGRAM NO 5901",
                      "DIAGRAM(5901)", "FOAM;5901", "AM-5 90 10", "AM-590100", "AM5901012", "AM-5.901 KG", "AMP-5901", "AM-6901", "AM NO 6901", "AM NORTH 5901",
                      "AM NO 59010", "VIETNAM-5901", "NAM-5901", "PIANOAM-5901", "KENOAM5901", "SPNAM-5901", "AM---6901", "AM(6901)", "AM;590", "AM 5 9 0 1",
                      "AM NO 590", "A M 5901 CTNS", "AM 6 901 CTNS", "AM5 90 1 CTNS", "AM ; ; ; ; 5901", "AM----5901", "9:15 AM---5901", "FM/AM(5901)",
                      "10:30 AM(5901)", "CREAM (5901)", "EXAM NO 5901", "TEAM NO. 5901", "DAM;5901", "8 AM 59010 MAIN ST", "AM0-5901", "AMS-5901", "AM-S5901"):
            for buyer in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP"):
                self.assertEqual(check(buyer, goods, *self.NO_PORT), "", (buyer, goods))
            self.assertEqual(tracker.lane_hits(goods, PROF), [], goods)

    def test_the_forms_of_n4_keep_their_level(self):
        for goods in Round51N4UncertainFormsOfAm59.FORMS:
            self.assertEqual([check(b, goods, *self.NO_PORT) for b in ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP")], ["ALERT", "ALERT", "NOTE"], goods)
        self.assertEqual(check("", "AM-59010", *self.NO_PORT), "NOTE")
        for goods in ("AM-5901", "AM - - 5901", "AM -- 5902", "AM 59 01"):               # the exact form stays an ALERT for each buyer
            self.assertEqual(check("COSMIC EXPRESS CORP", goods, *self.NO_PORT), "ALERT", goods)

    def test_an_uncertain_form_comes_before_a_weak_form(self):
        self.assertEqual([h[:2] for h in tracker.lane_hits("AM---5901 AND AM_5901", PROF)], [("part", "AM-59 in an uncertain form ('AM_5901')")])
        self.assertEqual([h[1] for h in tracker.lane_hits("AM---5901 AND AM-5901", PROF)], ["AM-5901"])
        self.assertEqual([h[0] for h in tracker.lane_hits("AM-59010 AND AM;5901", PROF)], ["weak"])

    def test_stored_rows_have_no_weak_form(self):
        rows = [json.loads(l) for l in (REPO / "data" / "shipments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertGreater(len(rows), 10000)
        found = [r.get("description") for r in rows for h in tracker.lane_hits(tracker.one_line(str(r.get("description") or ""))[:tracker.LANE_CHECK_MAX], PROF)
                 if "weak form" in h[1] or "can be an hour" in h[1]]
        self.assertEqual(found, [])

    def test_time_of_the_patterns_is_small(self):
        import time
        for text in ("AM---" * 4000, "AM NO " * 3000, "NOAM" * 5000, "AM-5 9 0 " * 2000, "AM(((" * 4000, "AM ; ; ; " * 2000, "10AM-5901 " * 2000,
                     "P/NAM-590 " * 2000, "AM 5 90" * 2500, "12 AM;59 " * 2000):
            t = time.perf_counter()
            tracker.lane_hits(text[:tracker.LANE_CHECK_MAX], PROF)
            tracker.lane_row_check({"description": text, "consignee": "", "origin_port": "Kao Hsiung", "us_port": "x", "bol": "b"}, PROF)
            self.assertLess(time.perf_counter() - t, 1.0, repr(text[:10]))

    def test_the_source_text_is_ascii(self):
        src = (REPO / "tracker.py").read_text(encoding="utf-8")
        added = src[src.index("# AM-59 in an uncertain form"):src.index("KKAM59_RX = ")]
        self.assertTrue(added.isascii())
        self.assertIn("AM59_WEAK_RX", added)


NO_BILL = NEW_BILL[:6] + ("",)          # the row of NEW_BILL, as a page shows it with no bill number


class Round51Pass3OneRowWithABillNumberOnOnePage(HandlerCase):
    """Pass 3, defect 4: one row that page A shows with its bill number and page B shows with no bill number is one row.
    One poll: one line that names the 2 pages. A later poll: one NOTE, not a second ALERT."""
    ONE_LINE = ("ALERT lane watch asf-global-llc and international-freight-services: new row 2026-12-09 INTERNATIONAL FREIGHT SERVICES "
                "> ASF GLOBAL LLC: AM-5901 OVAL BALL 280MM; Kao Hsiung, China > Los Angeles, California; bill EGLV003601399999. "
                "Cause: lane rule 2: the goods text has AM-5901; lane rule 1: Taiwan port of loading and US west coast port of "
                "unlading, and the consignee is ASF GLOBAL. 2 pages show this bill in this poll: it is one bill. "
                "Page international-freight-services shows the row with no bill number.")

    def lane_flags(self, slug, row, **k):
        return tracker.lane_check(slug, tracker.lane_parse(add_row(page(slug), *row)), first_state(slug), PROF, "2026-12-11T10:00:00Z", **k)[1]

    def test_join_in_one_poll(self):
        a, b = self.lane_flags(ASF, NEW_BILL), self.lane_flags(IFS, NO_BILL)
        self.assertEqual((levels(a), levels(b)), (["ALERT"], ["ALERT"]))
        for reads in ([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}],
                      [{"slug": IFS, "url": url_of(IFS), "flags": b}, {"slug": ASF, "url": url_of(ASF), "flags": a}]):
            out = tracker.lane_join(reads)
            self.assertEqual(len(out), 1)
            url, f = out[0]
            self.assertEqual((url, f["level"], f["kind"]), (url_of(ASF), "ALERT", "lane_row"))      # the text of the page with the bill number
            self.assertIn("bill EGLV003601399999. Cause:", f["title"])
            self.assertTrue(f["title"].endswith("2 pages show this bill in this poll: it is one bill. "
                                                "Page international-freight-services shows the row with no bill number."))
            self.assertIn("\nbill: EGLV003601399999\n", f["detail"])
            self.assertEqual(f["row"]["group"], "EGLV003601399999")
        self.assertEqual("ALERT " + tracker.lane_join([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}])[0][1]["title"],
                         self.ONE_LINE)

    def test_join_takes_the_bill_number_if_the_text_is_of_the_page_with_no_bill_number(self):
        row = ("2026-12-09", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC", "FURNITURE PARTS", "Yantian, China", "Los Angeles, California")
        a = self.lane_flags(ASF, row + ("EGLV003601399999",), west_level="NOTE")        # a NOTE on the page with the bill number
        b = self.lane_flags(IFS, row + ("",))                                           # an ALERT on the page with no bill number
        self.assertEqual((levels(a), levels(b)), (["NOTE"], ["ALERT"]))
        out = tracker.lane_join([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}])
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0][0], out[0][1]["level"]), (url_of(IFS), "ALERT"))
        self.assertIn("Los Angeles, California; bill EGLV003601399999. Cause:", out[0][1]["title"])
        self.assertNotIn("bill (none)", out[0][1]["title"])
        self.assertIn("\nbill: EGLV003601399999\n", out[0][1]["detail"])

    def test_no_join_for_2_bill_numbers_or_for_a_different_row(self):
        a = self.lane_flags(ASF, NEW_BILL)
        other_bill = self.lane_flags(IFS, NEW_BILL[:6] + ("ONEYTPEG00000001",))          # the same content with a different bill number: 2 bills
        self.assertEqual(len(tracker.lane_join([{"slug": ASF, "url": "a", "flags": a}, {"slug": IFS, "url": "b", "flags": other_bill}])), 2)
        other_row = self.lane_flags(IFS, NEW_BILL[:3] + ("AM-5901 OVAL BALL 300MM",) + NEW_BILL[4:6] + ("",))
        self.assertEqual(len(tracker.lane_join([{"slug": ASF, "url": "a", "flags": a}, {"slug": IFS, "url": "b", "flags": other_row}])), 2)
        # round 52 (L3): a row with no bill number that has the content key of a row of a bill is a row of that bill, also on one page
        same_page = self.lane_flags(ASF, NO_BILL)
        self.assertEqual(len(tracker.lane_join([{"slug": ASF, "url": "a", "flags": a + same_page}])), 1)

    def test_handler_one_line_in_one_poll(self):
        self.run_source(self.ik)                                    # poll 1: first read
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        self.answers[url_of(IFS)] = add_row(page(IFS), *NO_BILL)
        run, lines = self.run_source(self.ik)                       # poll 2
        self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [self.ONE_LINE])
        lane = [e for e in run.events if e["kind"].startswith("lane_")]
        self.assertEqual([e["kind"] for e in lane], ["lane_row"])
        self.assertTrue(lane[0]["detail"].startswith("pages: asf-global-llc, international-freight-services\n"))
        self.assertEqual(len([e for e in run.events if e["kind"] == "shipment" and "AM-5901 OVAL" in e["title"]]), 2)     # the old events stay
        run, lines = self.run_source(self.ik)                       # poll 3: the same pages
        self.assertEqual(lines, [])
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 4: page B shows the bill number now
        self.assertEqual(lines, [])
        self.assertEqual([e for e in run.events if e["kind"].startswith("lane_")], [])

    def test_handler_page_b_with_no_bill_number_in_a_later_poll(self):
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 2: page A with the bill number
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row")]), 1, lines)
        self.answers[url_of(IFS)] = add_row(page(IFS), *NO_BILL)
        run, lines = self.run_source(self.ik)                       # poll 3: page B with no bill number
        self.assertEqual([l for l in lines if l.startswith("ALERT")], [], lines)
        self.assertEqual([l for l in lines if l.startswith("NOTE")], [
            "NOTE lane watch international-freight-services: a row with no bill number is now on this page also. The tracker saw this row in an "
            "earlier poll on page asf-global-llc (level ALERT). The level is not higher and the row has no new watch word: this line is information "
            "only. Row: 2026-12-09 INTERNATIONAL FREIGHT SERVICES > ASF GLOBAL LLC: AM-5901 OVAL BALL 280MM; Kao Hsiung, China > "
            "Los Angeles, California; bill (none)."])
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row_note"])
        run, lines = self.run_source(self.ik)                       # poll 4: the same pages
        self.assertEqual(lines, [])
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 5: page B shows the bill number now
        self.assertEqual(lines, [])

    def test_handler_page_a_with_no_bill_number_then_page_b_with_the_bill_number(self):
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NO_BILL)
        run, lines = self.run_source(self.ik)
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row")]), 1, lines)
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)
        shown = [l for l in lines if l.startswith(("ALERT", "NOTE"))]
        self.assertEqual(len(shown), 1, lines)
        self.assertTrue(shown[0].startswith("NOTE lane watch international-freight-services: bill EGLV003601399999 is now on this page also. "
                                            "The tracker saw this bill in an earlier poll on page asf-global-llc (level ALERT)."), shown)

    def test_one_page_bill_number_then_the_same_row_with_no_bill_number(self):
        st, flags = tracker.lane_check(IFS, tracker.lane_parse(add_row(page(IFS), *NEW_BILL)), first_state(IFS), PROF, "2026-12-11T10:00:00Z")
        self.assertEqual(levels(flags), ["ALERT"])
        mark = [b for b in st["bills"] if b["bol"] == "EGLV003601399999"][0]
        self.assertEqual((mark["level"], mark["words"], mark["line"], len(mark["keys"])), ("ALERT", ["AM-5901"], True, 1))
        self.assertEqual(mark["keys"], [tracker.lane_content_key(dict(zip(("arrival_date", "shipper", "consignee", "description"), NEW_BILL[:4])))])
        st, flags = tracker.lane_check(IFS, tracker.lane_parse(add_row(page(IFS), *NO_BILL)), st, PROF, "2026-12-11T22:00:00Z")
        self.assertEqual(flags, [])                                 # the site removed the bill number: the same row, no second line
        self.assertEqual(tracker.lane_state_clean(json.loads(json.dumps(st)))[1], [])

    def test_marks_of_the_other_pages_have_the_content_keys(self):
        st = tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), *NEW_BILL)), first_state(ASF), PROF, "2026-12-11T10:00:00Z")[0]
        tracker.save_state(tracker.lane_state_id(ASF), st)
        m = tracker.lane_other_marks([ASF])
        key = tracker.lane_content_key(dict(zip(("arrival_date", "shipper", "consignee", "description"), NEW_BILL[:4])))
        self.assertEqual(m["keys"][key], "EGLV003601399999")
        row = dict(zip(("arrival_date", "shipper", "consignee", "description", "origin_port", "us_port", "bol"), NO_BILL))
        self.assertEqual(tracker.lane_other_mark(m, "", [(row, {})]), {"level": "ALERT", "words": ["AM-5901"], "pages": [ASF], "line": True})
        self.assertIsNone(tracker.lane_other_mark(m, "", [(dict(row, description="AM-5901 OVAL BALL 300MM"), {})]))
        self.assertIsNone(tracker.lane_other_mark(m, "OTHERBILL0001", [(row, {})]))      # a different bill number: a different bill
        for b in st["bills"]:
            self.assertLessEqual(len(b["keys"]), tracker.LANE_BILL_KEYS)


class Round51Pass3BillOfAFirstRead(HandlerCase):
    """Pass 3, defect 5: page A stored a bill at its first read (no line, by design). Page B shows the bill in a later poll.
    Page B gives the full line (no line exists for the bill), and the text says why. The text does not say that a line of
    level ALERT came before."""
    CAUSE = "page asf-global-llc stored this bill at its first read and printed no line for it: this is the first line for it"

    def setUp(self):
        super().setUp()
        for slug in (IFS, IFSTW):                                   # page B and page C have a stored read
            tracker.save_state(tracker.lane_state_id(slug), first_state(slug))
        # page A: the first read has the row
        st, flags = tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), *NEW_BILL)), {}, PROF, "2026-12-11T10:00:00Z")
        self.first_flags = flags
        tracker.save_state(tracker.lane_state_id(ASF), st)

    def later(self, slug, others, row=NEW_BILL):
        st, flags = tracker.lane_check(slug, tracker.lane_parse(add_row(page(slug), *row)), tracker.load_state(tracker.lane_state_id(slug)), PROF,
                                       "2026-12-11T22:00:00Z", other=tracker.lane_other_marks(others))
        tracker.save_state(tracker.lane_state_id(slug), st)
        return flags

    def test_first_read_stores_the_bill_with_no_line(self):
        self.assertEqual([f["kind"] for f in self.first_flags], ["lane_first_read"])
        st = tracker.load_state(tracker.lane_state_id(ASF))
        mark = [b for b in st["bills"] if b["bol"] == "EGLV003601399999"][0]
        self.assertEqual((mark["level"], mark["line"]), ("ALERT", False))
        self.assertEqual(tracker.lane_other_marks([ASF])["bills"]["EGLV003601399999"],
                         {"level": "ALERT", "words": ["AM-5901"], "pages": [ASF], "line": False})

    def test_page_b_gives_the_full_line(self):
        flags = self.later(IFS, [ASF, IFSTW])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_row")])
        self.assertEqual(flags[0]["title"],
                         "lane watch international-freight-services: new row 2026-12-09 INTERNATIONAL FREIGHT SERVICES > ASF GLOBAL LLC: "
                         "AM-5901 OVAL BALL 280MM; Kao Hsiung, China > Los Angeles, California; bill EGLV003601399999. Cause: lane rule 2: the goods "
                         "text has AM-5901; lane rule 1: Taiwan port of loading and US west coast port of unlading, and the consignee is ASF GLOBAL; "
                         + self.CAUSE + ".")
        self.assertNotIn("(level ALERT)", flags[0]["title"])
        self.assertNotIn("is now on this page also", flags[0]["title"])
        self.assertIn("\n" + self.CAUSE, flags[0]["detail"])
        mark = [b for b in tracker.load_state(tracker.lane_state_id(IFS))["bills"] if b["bol"] == "EGLV003601399999"][0]
        self.assertTrue(mark["line"])
        self.assertEqual(self.later(IFS, [ASF, IFSTW]), [])         # the next poll: nothing
        # page C in a later poll: one NOTE, because page B printed the line
        flags = self.later(IFSTW, [ASF, IFS])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertIn("The tracker saw this bill in an earlier poll on page asf-global-llc and international-freight-services (level ALERT).", flags[0]["title"])

    def test_page_b_with_no_bill_number_gives_the_full_line(self):
        flags = self.later(IFS, [ASF], NO_BILL)
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("ALERT", "lane_row")])
        self.assertIn("page asf-global-llc stored this row at its first read and printed no line for it: this is the first line for it", flags[0]["title"])

    def test_a_note_row_of_a_first_read_gives_the_full_note(self):
        row = ("2026-12-09", "IFS", "COSMIC EXPRESS CORP", "KK-AM6100 PARTS", "Yantian, China", "Savannah, Georgia", "ONEYTPEG00000077")
        st = tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), *row)), {}, PROF, "2026-12-11T10:00:00Z")[0]
        tracker.save_state(tracker.lane_state_id(ASF), st)
        flags = self.later(IFS, [ASF], row)
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertIn("new row 2026-12-09 IFS > COSMIC EXPRESS CORP", flags[0]["title"])
        self.assertIn("stored this bill at its first read and printed no line for it", flags[0]["title"])

    def test_a_row_with_no_level_gives_no_line(self):
        row = ("2026-12-09", "IFS", "COSMIC EXPRESS CORP", "SOCKETS 40 CTNS", "Yantian, China", "Savannah, Georgia", "ONEYTPEG00000078")
        st = tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), *row)), {}, PROF, "2026-12-11T10:00:00Z")[0]
        tracker.save_state(tracker.lane_state_id(ASF), st)
        self.assertEqual(self.later(IFS, [ASF], row), [])

    def test_a_mark_of_an_older_state_file_has_a_line(self):
        f = tracker.STATE_DIR / (tracker.lane_state_id(ASF) + ".json")
        st = json.loads(f.read_text())
        for b in st["bills"]:
            b.pop("line", None)
            b.pop("keys", None)
        f.write_text(json.dumps(st))
        self.assertTrue(tracker.lane_other_marks([ASF])["bills"]["EGLV003601399999"]["line"])
        flags = self.later(IFS, [ASF])
        self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_row_note")])
        self.assertIn("(level ALERT)", flags[0]["title"])

    def test_handler(self):
        for slug in (ASF, IFS, IFSTW):
            (tracker.STATE_DIR / (tracker.lane_state_id(slug) + ".json")).unlink()
        self.run_source(self.ik)                                    # poll 1: first read of the 3 pages
        self.run_source(self.ik)                                    # poll 2
        (tracker.STATE_DIR / (tracker.lane_state_id(ASF) + ".json")).unlink()        # page A has a first read again in poll 3
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 3: page A stores the bill with no line
        self.assertEqual([l[:40] for l in lines if l.startswith(("ALERT", "NOTE"))], ["NOTE lane watch asf-global-llc: first re"])
        self.answers[url_of(IFS)] = add_row(page(IFS), *NEW_BILL)
        run, lines = self.run_source(self.ik)                       # poll 4: page B shows the bill
        alerts = [l for l in lines if l.startswith("ALERT")]
        self.assertEqual(len(alerts), 1, lines)
        self.assertTrue(alerts[0].startswith("ALERT lane watch international-freight-services: new row 2026-12-09"))
        self.assertTrue(alerts[0].endswith(self.CAUSE + "."))
        self.assertEqual([l for l in lines if l.startswith("NOTE")], [])
        self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("lane_")], ["lane_row"])
        run, lines = self.run_source(self.ik)                       # poll 5: nothing
        self.assertEqual(lines, [])


class Round51Pass3StateMarks(HandlerCase):
    """Pass 3, defect 6: a mark of a bill in the state file with an entry that is not text ("words", "keys"). The tracker
    drops the mark, gives one NOTE for the repair, and the new row of the bill gives its line in the same poll."""
    BAD_WORDS = ([{"a": 2}], [1, None], [["x"]], ["AM-5901", 5], "AM-5901", {"AM-5901": 1}, None)

    def damaged(self, field, value):
        st = json.loads(json.dumps(first_state(ASF)))
        self.bol = st["bills"][0]["bol"]
        st["bills"][0][field] = value
        return st

    def new_doc(self):
        return add_row(page(ASF), "2026-12-09", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC", "AM-5901 OVAL BALL 280MM", "Kao Hsiung, China",
                       "Los Angeles, California", self.bol)

    def test_no_exception_one_repair_note_and_the_alert(self):
        for field in ("words", "keys"):
            for value in self.BAD_WORDS:
                st = self.damaged(field, value)
                n = len(st["bills"])
                for other in (None, {"bills": {self.bol: {"level": "", "words": [], "pages": [IFS], "line": False}}, "nobill": {}, "keys": {}}):
                    st2, flags = tracker.lane_check(ASF, tracker.lane_parse(self.new_doc()), copy.deepcopy(st), PROF, "2026-12-11T22:00:00Z", ("Kaohsiung",), other=other)
                    self.assertEqual([(f["level"], f["kind"]) for f in flags], [("NOTE", "lane_state"), ("ALERT", "lane_row")], (field, value))
                    self.assertEqual(flags[0]["title"], "lane watch asf-global-llc: the stored state had a wrong form (bills). The tracker repaired it.")
                    self.assertIn("AM-5901 OVAL BALL 280MM", flags[1]["title"])
                    self.assertEqual(len(st2["bills"]), n)          # the other marks stay, and the bill has a new mark
                    self.assertEqual(tracker.lane_state_clean(json.loads(json.dumps(st2)))[1], [])
                    st3, flags = tracker.lane_check(ASF, tracker.lane_parse(self.new_doc()), st2, PROF, "2026-12-12T10:00:00Z", ("Kaohsiung",))
                    self.assertEqual(flags, [])                     # the state is good again

    def test_marks_with_a_wrong_form(self):
        good = {"bol": "B1", "level": "ALERT", "words": ["AM-5901"], "keys": ["k"], "line": True}
        bad = ({"bol": "B2", "level": "ALERT", "words": [5]}, {"bol": "B3", "level": "HIGH", "words": []}, {"bol": 4, "level": "", "words": []},
               {"bol": "B5", "level": [], "words": []}, {"bol": "B6", "level": "NOTE", "words": [], "keys": [1]}, "text", None, 7, ["B8"])
        for x in bad:
            st, names = tracker.lane_state_clean({"rows_init": True, "seen": ["a"], "bills": [good, x], "nobill": [], "history": []})
            self.assertEqual((names, st["bills"], st["rows_init"]), (["bills"], [good], True), x)
        st, names = tracker.lane_state_clean({"rows_init": True, "seen": ["a"], "bills": [good], "nobill": [{"key": "k", "level": "NOTE", "words": [None]}],
                                              "history": []})
        self.assertEqual((names, st["nobill"], st["rows_init"]), (["nobill"], [], True))
        # a part that is not a list is lost in full: the next read is a first read, as before
        for part in ("bills", "nobill"):
            st, names = tracker.lane_state_clean({"rows_init": True, "seen": ["a"], part: {"B1": 1}, "history": []})
            self.assertEqual((names, st[part], st["rows_init"]), ([part], [], False))

    def test_marks_of_the_other_pages_with_a_damaged_file(self):
        st = self.damaged("words", [{"a": 2}])
        tracker.save_state(tracker.lane_state_id(ASF), st)
        m = tracker.lane_other_marks([ASF])
        self.assertNotIn(self.bol, m["bills"])                      # the damaged mark is dropped
        self.assertEqual(len(m["bills"]), len(st["bills"]) - 1)

    def test_handler(self):
        self.run_source(self.ik)
        self.run_source(self.ik)
        f = tracker.STATE_DIR / (tracker.lane_state_id(ASF) + ".json")
        st = json.loads(f.read_text())
        self.bol = st["bills"][0]["bol"]
        st["bills"][0]["words"] = [{"a": 2}]
        f.write_text(json.dumps(st))
        self.answers[url_of(ASF)] = self.new_doc()
        run, lines = self.run_source(self.ik)
        self.assertEqual([l for l in lines if l.startswith("NOTE")],
                         ["NOTE lane watch asf-global-llc: the stored state had a wrong form (bills). The tracker repaired it."])
        self.assertEqual(len([l for l in lines if l.startswith("ALERT lane watch asf-global-llc: new row") and "AM-5901 OVAL BALL 280MM" in l]), 1, lines)
        h = run.health["importkey_companies"]
        self.assertEqual(h["status"], "error")
        self.assertIn("LANE STATE REPAIRED: asf-global-llc", h["note"])
        self.assertNotIn("LANE WATCH FAULT", h["note"])
        run, lines = self.run_source(self.ik)
        self.assertEqual(lines, [])
        self.assertEqual(run.health["importkey_companies"]["status"], "ok")


class Round51Pass3LongIntegerAsText(unittest.TestCase):
    """Pass 3, defect 7: a direct call with a Python integer of more than 4,300 digits gives no exception."""
    BIG = 10 ** 5000
    KEYS = ("product.variants[0].id", "product.variants[0].sku", "product.variants[0].title", "product.variants[0].image_id", "product.variants[0].barcode",
            "product.variants[0].option1", "product.images[0].src", "product.images[0].id", "product.options[0].values[0]", "product.options[0].name",
            "product.body_html", "product.variants[0].weight", "product.variants[0].weight_unit", "product.variants[0].grams")

    def test_helper(self):
        self.assertEqual(tracker.as_text(self.BIG), "number too long")
        self.assertEqual(tracker.as_text(-self.BIG), "number too long")
        self.assertEqual(tracker.as_text(10 ** 4000), "1" + "0" * 4000)
        self.assertEqual([tracker.as_text(v) for v in (None, 5, 4.5, "x", True)], ["None", "5", "4.5", "x", "True"])
        self.assertEqual(tracker.cut("x" * 300), "x" * 197 + "...")
        self.assertEqual(tracker.cut("x" * 200), "x" * 200)
        self.assertEqual(tracker.cut("abcdef", 5), "ab...")
        self.assertEqual(tracker.cut(self.BIG, 10), "number ...")
        self.assertEqual(tracker.cut(None), "None")

    def test_product_functions(self):
        flat = flat_now()
        for k in self.KEYS:
            for big in (self.BIG, -self.BIG):
                new = dict(flat, **{k: big})
                parts = tracker.product_parts(new)
                json.dumps([f for f in (tracker.product_check(flat, new), tracker.product_check(new, flat), tracker.product_check(new, new))])
                for out in (tracker.product_check(flat, new), tracker.product_check(new, flat)):
                    for f in out:
                        self.assertLess(len(f["title"]), 1000, k)
                self.assertEqual(tracker.product_check(new, new), [], k)
                self.assertTrue(parts["variants"])
        new = dict(flat, **{"product.variants[0].title": self.BIG})
        out = tracker.product_check(flat, new)
        self.assertEqual([(f["level"], f["kind"]) for f in out], [("ALERT", "product_variant")])
        self.assertIn("new value 'number too long'", out[0]["title"])
        new = dict(flat, **{"product.images[0].src": self.BIG})
        self.assertIn("new value number too long", tracker.product_check(flat, new)[0]["title"])
        new = dict(flat, **{k: self.BIG for k in self.KEYS})                          # all at the same time
        self.assertTrue(tracker.product_check(flat, new))
        self.assertTrue(tracker.product_check(new, flat))

    def test_weight_text_and_title_count(self):
        self.assertEqual(tracker.weight_text(self.BIG, "10 pieces", ""), "")
        self.assertEqual(tracker.weight_text(None, "", ""), "")
        self.assertEqual(tracker.weight_text("x", "", ""), "")
        self.assertTrue(tracker.weight_text(4990, "10 (Qty in Kit of Parts)", "").startswith("The weight is 4.99 kg;"))
        self.assertIn("499 g for each piece", tracker.weight_text(4990, "10 (Qty in Kit of Parts)", ""))
        self.assertEqual(tracker.weight_text("4990", "", "")[:22], "The weight is 4.99 kg;")
        self.assertIsNone(tracker.title_count(self.BIG))
        self.assertEqual(tracker.title_count("10 (Qty in Kit of Parts)"), 10)
        self.assertEqual(tracker.grams_text(self.BIG), "a number of more than 12 digits")

    def test_a_long_id_that_has_a_text_form_stays_a_number(self):
        flat = flat_now()
        vid = flat["product.variants[0].id"]
        self.assertIsInstance(vid, int)
        self.assertIs(tracker.product_parts(flat)["variants"][str(vid)]["id"], vid)
        self.assertEqual(tracker.product_check(flat, dict(flat)), [])


class Round51Pass3LineLength(HandlerCase):
    """Pass 3, defect 8: a line that the tracker prints has LINE_MAX characters at most, and each value in it has a length limit."""
    LONG = "W" * 5000

    def printed(self, flags):
        run = tracker.Run(self.cfg)
        out = io.StringIO()
        with redirect_stdout(out):
            for f in flags:
                run.flag(self.ik, f["level"], f["kind"], f["title"], "u", f["detail"])
        return out.getvalue().splitlines(), run

    def test_limits(self):
        self.assertEqual((tracker.VALUE_MAX, tracker.LINE_MAX), (200, 1000))

    def test_product_lines(self):
        flat = flat_now()
        new = dict(flat, **{"product.variants[0].title": self.LONG, "product.variants[0].grams": 4990, "product.variants[0].barcode": self.LONG,
                            "product.variants[0].sku": self.LONG, "product.variants[0].image_id": self.LONG, "product.options[0].values[0]": self.LONG,
                            "product.images[0].src": "https://" + self.LONG, "product.variants[0].option1": self.LONG})
        for flags in (tracker.product_check(flat, new), tracker.product_check(new, flat),
                      tracker.product_check(flat, dict(new, **{"product.variants[0].id": 1})), tracker.product_check(dict(new, **{"product.variants[0].id": 1}), flat)):
            self.assertTrue(flags)
            lines, run = self.printed(flags)
            for l in lines:
                self.assertLessEqual(len(l), tracker.LINE_MAX, l[:80])
                self.assertIsNone(re.search(r"W{%d}" % (tracker.VALUE_MAX + 1), l), l[:80])        # no value above the limit
            self.assertTrue(all(len(e["title"]) <= 300 and len(e["detail"]) <= 1500 for e in run.events))
        typed = [f for f in tracker.product_check(flat, new) if f["kind"] == "product_weight"]
        self.assertEqual(len(typed), 1)
        line = self.printed(typed)[0][0]
        self.assertIn("The weight is 4.99 kg", line)                                  # the reading stays in the line
        self.assertIn("the true mass can be approximately 3.37 kg", line)

    def test_lane_lines(self):
        st = first_state(IFS)
        doc = add_row(page(IFS), "2026-12-09", "S" + self.LONG, "ASF GLOBAL LLC " + self.LONG, "AM-5901 BALL " + self.LONG, "Kao Hsiung " + self.LONG,
                      "Los Angeles " + self.LONG, "B" + self.LONG)
        flags = tracker.lane_check(IFS, tracker.lane_parse(doc), st, PROF, "2026-12-11T22:00:00Z")[1]
        self.assertEqual(levels(flags), ["ALERT"])
        lines, run = self.printed(flags)
        self.assertLessEqual(len(lines[0]), 800)
        self.assertIsNone(re.search(r"W{%d}" % (tracker.VALUE_MAX + 1), lines[0]))
        self.assertIn("Cause: lane rule 2: the goods text has AM-5901; lane rule 1: Taiwan port of loading", lines[0])      # the cause stays in the line
        self.assertIn("goods text (5013 characters, the start): AM-5901 BALL W", run.events[0]["detail"])
        # 2 rows of one bill, and the line for a later poll on a second page
        doc2 = add_row(doc, "2026-12-09", "S" + self.LONG, "ASF GLOBAL LLC " + self.LONG, "AM-5901 BALL 2 " + self.LONG, "Kao Hsiung", "Los Angeles", "B" + self.LONG)
        st2, flags = tracker.lane_check(IFS, tracker.lane_parse(doc2), st, PROF, "2026-12-11T22:00:00Z")
        lines, run = self.printed(flags)
        self.assertEqual(len(lines), 1)
        self.assertLessEqual(len(lines[0]), tracker.LINE_MAX)
        self.assertIn("2 new rows of bill BWWW", lines[0])
        tracker.save_state(tracker.lane_state_id(IFS), st2)
        flags = tracker.lane_check(ASF, tracker.lane_parse(add_row(page(ASF), "2026-12-09", "S" + self.LONG, "ASF GLOBAL LLC " + self.LONG,
                                   "AM-5901 BALL " + self.LONG, "Kao Hsiung", "Los Angeles", "B" + self.LONG)), first_state(ASF), PROF,
                                   "2026-12-12T10:00:00Z", other=tracker.lane_other_marks([IFS]))[1]
        self.assertEqual(levels(flags), ["NOTE"])
        lines, run = self.printed(flags)
        self.assertLessEqual(len(lines[0]), 800)
        self.assertIsNone(re.search(r"W{%d}" % (tracker.VALUE_MAX + 1), lines[0]))

    def test_first_read_line(self):
        doc = page(IFS)
        for i in range(8):
            doc = add_row(doc, "2026-12-09", "S" + self.LONG, "ASF GLOBAL LLC", f"AM-5901 BALL {i}", "Kao Hsiung", "Los Angeles", f"B{i}" + self.LONG)
        flags = tracker.lane_check(IFS, tracker.lane_parse(doc), {}, PROF, "2026-12-11T10:00:00Z")[1]
        lines, run = self.printed(flags)
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(lines[0]), tracker.LINE_MAX)
        self.assertTrue(lines[0].startswith("NOTE lane watch international-freight-services: first read. The tracker stored "))
        self.assertTrue(lines[0].endswith("..."))

    def test_handler_lines(self):
        self.run_source(self.ik)
        self.answers[url_of(IFS)] = add_row(page(IFS), "2026-12-09", "S" + self.LONG, "ASF GLOBAL LLC " + self.LONG, "AM-5901 BALL " + self.LONG,
                                            "Kao Hsiung " + self.LONG, "Los Angeles " + self.LONG, "B" + self.LONG)
        run, lines = self.run_source(self.ik)
        shown = [l for l in lines if l.startswith(("ALERT", "NOTE"))]
        self.assertEqual(len(shown), 1)
        self.assertLessEqual(max(len(l) for l in lines), tracker.LINE_MAX)
        self.assertTrue(shown[0].startswith("ALERT lane watch international-freight-services: new row 2026-12-09 SWWW"))

    def test_a_short_line_is_not_changed(self):
        text = "lane watch x: " + "a" * 900
        lines, run = self.printed([{"level": "NOTE", "kind": "k", "title": text, "detail": text}])
        self.assertEqual(lines, ["NOTE " + text])
        text = "lane watch x: " + "a" * 2000
        lines, run = self.printed([{"level": "ALERT", "kind": "k", "title": text, "detail": text}])
        self.assertEqual((len(lines[0]), lines[0][-3:], lines[0][:22]), (1000, "...", "ALERT lane watch x: aa"))

    def test_layout_note_has_the_limit(self):
        out = io.StringIO()
        run = tracker.Run(self.cfg)
        with redirect_stdout(out):
            tracker.lane_finish(self.ik, run, [{"slug": ASF, "url": url_of(ASF), "state": first_state(ASF), "flags": [],
                                               "problems": ["month chart entry not read: " + "x" * 3000]}])
        lines = out.getvalue().splitlines()
        self.assertEqual((len(lines), len(lines[0])), (1, tracker.LINE_MAX))
        self.assertTrue(lines[0].startswith("NOTE lane watch asf-global-llc: the page layout is not as expected (month chart entry not read: xxx"))


class Round51Pass3Texts(unittest.TestCase):
    def test_the_new_code_has_no_forbidden_text(self):
        src = (REPO / "tracker.py").read_text(encoding="utf-8")
        old = (HERE / "tracker_before_round50.py.txt").read_text(encoding="utf-8")
        added = "\n".join(l for l in src.splitlines() if l not in set(old.splitlines()))
        self.assertNotIn("—", added)
        self.assertIsNone(re.search(r"\babout\b", added))
        # round 52 (task F1): the blast watch adds one request (fetch) and one address text (the email address of blast_address)
        for part in ("fetch(", "_curl(", "subprocess.", '"-H"', '"curl"', "http://", "https://"):
            self.assertEqual(src.count(part), old.count(part) + (1 if part in ("fetch(", "https://") else 0), part)


# ---------------------------------------------------------------- round 52: blast watch (task F1)
# The saved archive page and the saved emails are untrusted data: the tests read them as bytes and text only.
BLAST_DIR = Path(os.environ.get("ROUND52_BLASTS") or HERE.parent.parent / "round51" / "critic")
WWW, INFO = "www.firstinspires.org", "info.firstinspires.org"
ARCHIVE_URL = f"https://{WWW}/resources/library/frc/team-blast-archive"
NEWEST = "frc-blast-12-3-26"
TOP5 = ("frc-blast-12-3-26", "frc-blast-11-19-26", "frc-blast-11-12-26", "frc-blast-11-5-26", "frc-blast-10-28-26")
NEW_NAME = "frc-blast-12-10-26"            # an email that is not in the saved archive page


def blast_archive() -> str:
    return (BLAST_DIR / "blast_archive.html").read_text(encoding="utf-8", errors="replace")


def blast_email(name: str) -> bytes:
    return (BLAST_DIR / "blasts" / f"{name}.html").read_bytes()


def email_url(name: str) -> str:
    return f"https://{INFO}/{name}"


def archive_without(doc: str, names) -> str:
    """The archive page with no link to these emails (the link goes to a page of the FIRST site)."""
    for n in names:
        old = f'href="https://{INFO}/{n}?hsLang=en"'
        assert doc.count(old) == 1, n
        doc = doc.replace(old, f'href="https://{WWW}/robotics/frc"')
    return doc


def archive_with(doc: str, hrefs) -> str:
    """The archive page with more links before the first email link (the first address of `hrefs` is the first link)."""
    i = doc.index(f'<p><a href="https://{INFO}/')
    return doc[:i] + "".join(f'<p><a href="{h}" rel="noopener" target="_blank"><u>Team Blast:</u></a></p>\n' for h in hrefs) + doc[i:]


def email_with(text: str, name: str = NEWEST) -> bytes:
    """A saved email with one more paragraph at the end of the body."""
    doc = blast_email(name)
    i = doc.rindex(b"</body>")
    return doc[:i] + b"<p>" + text.encode("utf-8") + b"</p>" + doc[i:]


class Round52BlastCase(Round51NetCase):
    """The blast watch with the saved archive page and the saved emails as the answers of a fake subprocess.run (it starts
    no program). tracker.fetch and tracker._curl are the real functions. time.sleep is a stub that stores each wait."""

    def setUp(self):
        import time
        super().setUp()
        tracker._curl = self.keep[(tracker, "_curl")]
        self.cmds, self.sleeps = [], []
        time.sleep = self.sleeps.append
        self.archive = blast_archive()
        self.site = {}              # address -> bytes (HTTP 200), an HTTP status, (status, redirect address) or "timeout"

        def fake_run(cmd, capture_output=False, timeout=None):
            self.cmds.append(list(cmd))
            url = cmd[-1]
            ans = self.site.get(url)
            if ans is None and url == ARCHIVE_URL:
                ans = self.archive.encode("utf-8")
            if ans is None and url.startswith(f"https://{INFO}/") and (BLAST_DIR / "blasts" / (url.rsplit("/", 1)[1] + ".html")).exists():
                ans = blast_email(url.rsplit("/", 1)[1])
            if ans is None:
                raise AssertionError("a request that the test does not expect: " + url)
            if ans == "timeout":
                return type("P", (), {"returncode": 28, "stdout": b"", "stderr": b"curl: (28) Operation timed out after 40001 milliseconds"})()
            code, body, target = 200, b"<html><body>answer</body></html>", ""
            if isinstance(ans, bytes):
                body = ans
            elif isinstance(ans, tuple):
                code, target = ans
            else:
                code = ans
            fmt = cmd[cmd.index("-w") + 1]
            tail = b"\n" + target.encode() + b"\n" if "redirect_url" in fmt else b"\n"
            return type("P", (), {"returncode": 0, "stdout": body + tail + str(code).encode(), "stderr": b""})()
        subprocess.run = fake_run

    def poll(self, src=None):
        """One run of the archive source. The stop list is empty at the start, as in a new run.
        Returns (run, the lines that start with ALERT or NOTE, the addresses of the requests of this run)."""
        tracker._host_stopped.clear()
        n = len(self.cmds)
        src = src or self.src["first_team_blast_page"]
        run = tracker.Run(self.cfg)
        out = io.StringIO()
        with redirect_stdout(out):
            tracker.HANDLERS[src["type"]](src, run)
        return run, [l for l in out.getvalue().splitlines() if l.startswith(("ALERT", "NOTE"))], [c[-1] for c in self.cmds[n:]]

    @staticmethod
    def info(requests):
        return [u for u in requests if u.startswith(f"https://{INFO}/")]

    def state(self):
        return json.loads((tracker.STATE_DIR / "blast_watch.json").read_text())

    def health(self, run):
        h = run.health["first_team_blast_page"]
        return h["status"], h["note"]


class Round52BlastWatch(Round52BlastCase):
    FIRST_LINE = ("NOTE blast watch: the tracker read the email 'Team Blast: December 3, 2027' (https://info.firstinspires.org/frc-blast-12-3-26). "
                  "It has no alert word. 1 sentence has a note word: All will receive a 4 GB Systemcore in the 2027 Season Specific Box of the "
                  "Kickoff Kit. First read: the tracker stored 40 links of the archive page and read the newest email only.")

    def test_switch_hosts_and_limits(self):
        self.assertIs(self.src["first_team_blast_page"].get("blast_watch"), True)
        self.assertEqual([s["id"] for s in self.cfg["sources"] if s.get("blast_watch")], ["first_team_blast_page"])
        self.assertEqual(self.src["first_team_blast_page"]["url"], ARCHIVE_URL)
        self.assertEqual((tracker.BLAST_MAX_READS, tracker.BLAST_MAX_TRIES, tracker.BLAST_TEXT_MAX, tracker.BLAST_HOST), (2, 4, 200000, INFO))
        self.assertIn(INFO, tracker.STRICT_HOSTS)
        self.assertEqual(tracker.HOST_DELAYS[INFO], 7.0)
        self.assertEqual(tracker.UA, "biocore-tracker/1.0 (automated hobby script; two polls per day)")

    def test_links_of_the_saved_archive_page(self):
        links = tracker.blast_links(self.archive)
        self.assertEqual(len(links), 40)
        self.assertEqual(links[:3], [email_url(n) for n in TOP5[:3]])           # the newest email first
        self.assertEqual(links[-1], email_url("frc-12-4-25"))
        for u in links:
            self.assertRegex(u, r"^https://info\.firstinspires\.org/[a-z0-9-]{3,80}$")      # no query, one segment
            self.assertIn(u + "?hsLang=en", self.archive)                       # each address is on the page: no built address
        self.assertEqual(len([u for u in links if (BLAST_DIR / "blasts" / (u.rsplit("/", 1)[1] + ".html")).exists()]), 18)

    def test_first_read(self):
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])                # 1 request for the archive page, 1 request for the newest email
        self.assertEqual(lines, [self.FIRST_LINE])
        st = self.state()
        self.assertEqual(len(st["links"]), 40)
        self.assertEqual(st["order"][0], email_url(NEWEST))
        self.assertEqual(len(st["order"]), 40)
        newest = st["links"][email_url(NEWEST)]
        self.assertEqual((newest["status"], newest["first_seen"], newest["read_ts"], newest["words"], newest["notes"], newest["title"]),
                         ("read", run.ts, run.ts, [], 1, "Team Blast: December 3, 2027"))
        self.assertEqual([e["status"] for u, e in st["links"].items() if u != email_url(NEWEST)], ["stored"] * 39)
        self.assertEqual({e["first_seen"] for e in st["links"].values()}, {run.ts})
        ev = [e for e in run.events if e["kind"].startswith("blast")]
        self.assertEqual([(e["kind"], e["url"], e["baseline"]) for e in ev], [("blast_email", email_url(NEWEST), True)])
        self.assertLess(ev[0]["score"], self.cfg["alert_score"])
        self.assertEqual(ev[0]["title"], self.FIRST_LINE[len("NOTE "):][:300])
        self.assertIn("alert words: none", ev[0]["detail"])
        status, note = self.health(run)
        self.assertEqual(status, "ok")
        self.assertRegex(note, r"^\d+ lines; blast watch: first read, 40 links stored; 1 new email read, 0 wait$")
        snap = (tracker.SNAP_DIR / "blast_watch" / (NEWEST + ".txt")).read_text(encoding="utf-8")
        self.assertIn("All will receive a 4 GB Systemcore in the 2027 Season Specific Box of the Kickoff Kit.", snap)
        self.assertNotIn("<", snap)
        self.assertEqual(sorted(p.name for p in (tracker.SNAP_DIR / "blast_watch").iterdir()), [NEWEST + ".txt"])

    def test_the_request_for_an_email_is_an_ordinary_request(self):
        self.poll()
        archive_cmd, email_cmd = self.cmds
        for cmd in (archive_cmd, email_cmd):
            self.assertEqual(cmd[0], "curl")
            self.assertNotIn("-L", cmd)                                         # a strict host: curl follows no redirect
            self.assertEqual(cmd[cmd.index("-A") + 1], tracker.UA)              # the honest user agent
            self.assertEqual([cmd[i + 1] for i, x in enumerate(cmd) if x == "-H"], ["Accept-Language: en-US,en;q=0.9"])     # no new header
            self.assertNotIn("-X", cmd)
            self.assertNotIn("-d", cmd)
            self.assertNotIn("-b", cmd)
        self.assertEqual([x for x in archive_cmd if x != ARCHIVE_URL], [x for x in email_cmd if x != email_url(NEWEST)])     # the same command form

    def test_poll_with_no_change_makes_no_request_to_the_email_host(self):
        self.poll()
        before = self.state()
        for _ in range(3):
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL])
            self.assertEqual(lines, [])
            self.assertEqual([e for e in run.events if e["kind"].startswith("blast")], [])
            status, note = self.health(run)
            self.assertEqual(status, "ok")
            self.assertRegex(note, r"^\d+ lines; blast watch: 0 new emails read, 0 wait$")
        after = self.state()
        self.assertEqual(after["links"], before["links"])
        self.assertEqual(after["order"], before["order"])

    def test_poll_with_1_new_link(self):
        self.archive = archive_without(blast_archive(), [NEWEST])
        run, lines, reqs = self.poll()                                          # first read: 39 links, the newest is the email of 11-19
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[1])])
        self.assertEqual(len(lines), 1)
        self.assertIn("First read: the tracker stored 39 links of the archive page and read the newest email only.", lines[0])
        self.archive = blast_archive()
        run, lines, reqs = self.poll()                                          # the archive page has 1 new link
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])
        self.assertEqual(lines, [self.FIRST_LINE.split(" First read:")[0]])    # exactly one line for the email
        ev = [e for e in run.events if e["kind"].startswith("blast")]
        self.assertEqual([(e["kind"], e["url"], e["baseline"]) for e in ev], [("blast_email", email_url(NEWEST), False)])
        self.assertLess(ev[0]["score"], self.cfg["alert_score"])                # a NOTE stays below the alert score
        status, note = self.health(run)
        self.assertEqual(status, "ok")
        self.assertRegex(note, r"^\d+ lines; blast watch: 1 new email read, 0 wait$")
        st = self.state()
        self.assertEqual((len(st["links"]), st["order"][0], st["links"][email_url(NEWEST)]["status"]), (40, email_url(NEWEST), "read"))
        run, lines, reqs = self.poll()                                          # the next poll: nothing
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_poll_with_5_new_links(self):
        self.archive = archive_without(blast_archive(), TOP5)
        run, lines, reqs = self.poll()                                          # first read: 35 links
        self.assertEqual(self.info(reqs), [email_url("frc-blast-10-22-26")])
        self.archive = blast_archive()
        self.sleeps.clear()
        run, lines, reqs = self.poll()                                          # 5 new links: 2 emails, 3 wait
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[0]), email_url(TOP5[1])])      # the newest first, 2 at most
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("NOTE blast watch: the tracker read the email 'Team Blast: December 3, 2027' (https://info.firstinspires.org/frc-blast-12-3-26)."))
        self.assertTrue(lines[1].startswith("NOTE blast watch: the tracker read the email 'Team Blast: November 19, 2026' (https://info.firstinspires.org/frc-blast-11-19-26)."))
        self.assertEqual(lines[2], "NOTE blast watch: 3 links wait for a read in a later poll (the limit is 2 emails for each poll): "
                                   "frc-blast-11-12-26, frc-blast-11-5-26, frc-blast-10-28-26.")
        self.assertTrue(any(6.0 < s <= 7.0 for s in self.sleeps), self.sleeps)  # 7 seconds between 2 requests to the email host
        self.assertEqual(self.health(run)[0], "ok")
        self.assertRegex(self.health(run)[1], r"^\d+ lines; blast watch: 2 new emails read, 3 wait$")
        st = self.state()
        self.assertEqual([st["links"][email_url(n)]["status"] for n in TOP5], ["read", "read", "not read", "not read", "not read"])
        self.assertEqual(st["order"][:5], [email_url(n) for n in TOP5])
        run, lines, reqs = self.poll()                                          # the next poll: 2 emails, 1 waits
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[2]), email_url(TOP5[3])])
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[2], "NOTE blast watch: 1 link waits for a read in a later poll (the limit is 2 emails for each poll): frc-blast-10-28-26.")
        self.assertRegex(self.health(run)[1], r"blast watch: 2 new emails read, 1 wait$")
        run, lines, reqs = self.poll()                                          # the next poll: the last email
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[4])])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("NOTE blast watch: the tracker read the email 'Team Blast: October 29, 2026' (https://info.firstinspires.org/frc-blast-10-28-26)."))
        self.assertRegex(self.health(run)[1], r"blast watch: 1 new email read, 0 wait$")
        run, lines, reqs = self.poll()                                          # the next poll: nothing
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        self.assertEqual(len(self.info([c[-1] for c in self.cmds])), 1 + 2 + 2 + 1)
        self.assertEqual({e["status"] for e in self.state()["links"].values()}, {"read", "stored"})
        self.assertEqual(sum(e["status"] == "read" for e in self.state()["links"].values()), 6)

    def test_refusal_on_the_email_host(self):
        url = email_url(NEWEST)
        self.site[url] = 403
        run, lines, reqs = self.poll()                                          # first read: HTTP 403 for the newest email
        self.assertEqual(reqs, [ARCHIVE_URL, url])                              # one try
        self.assertEqual(lines, ["NOTE blast watch: first read. The tracker stored 40 links of the archive page. It did not read the newest email "
                                 "(frc-blast-12-3-26: HTTP 403). The next run tries again."])
        self.assertEqual(tracker._host_stopped, {INFO: "HTTP 403"})             # the stop is for the email host only
        status, note = self.health(run)
        self.assertEqual(status, "error")                                       # not "ok": the email was not read
        self.assertRegex(note, r"^\d+ lines; blast watch: first read, 40 links stored; 0 new emails read, 1 wait; EMAIL NOT READ: frc-blast-12-3-26: HTTP 403$")
        self.assertEqual((self.state()["links"][url]["status"], self.state()["links"][url]["tries"]), ("not read", 1))
        self.assertFalse((tracker.SNAP_DIR / "blast_watch").exists())
        for tries in (2, 3):                                                    # the next runs try one time each
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL, url])
            self.assertEqual(lines, ["NOTE blast watch: 1 link waits for a read in a later poll (the limit is 2 emails for each poll): frc-blast-12-3-26. "
                                     "1 read gave no answer in this poll (frc-blast-12-3-26: HTTP 403)."])
            self.assertEqual(self.health(run)[0], "error")
            self.assertEqual(self.state()["links"][url]["tries"], tries)
        run, lines, reqs = self.poll()                                          # run 4: the last try
        self.assertEqual(reqs, [ARCHIVE_URL, url])
        self.assertEqual(lines, ["NOTE blast watch: the tracker did not read https://info.firstinspires.org/frc-blast-12-3-26 in 4 runs. "
                                 "It stops the tries for this link. A person must read the email. Last cause: HTTP 403."])
        self.assertEqual((self.state()["links"][url]["status"], self.state()["links"][url]["tries"]), ("stopped", 4))
        self.assertEqual(self.health(run)[0], "error")
        for _ in range(2):                                                      # then no more request for this link, and no second NOTE
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
            self.assertEqual(self.health(run)[0], "ok")
        self.assertEqual(len(self.info([c[-1] for c in self.cmds])), 4)

    def test_refusal_stops_the_second_read_of_the_poll(self):
        self.archive = archive_without(blast_archive(), TOP5[:2])
        self.poll()
        self.archive = blast_archive()
        self.site[email_url(TOP5[0])] = 429
        run, lines, reqs = self.poll()                                          # 2 new links, the first read gets HTTP 429
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[0])])               # no request for the second email: the stop rule
        self.assertEqual(lines, ["NOTE blast watch: 2 links wait for a read in a later poll (the limit is 2 emails for each poll): frc-blast-12-3-26, "
                                 "frc-blast-11-19-26. 1 read gave no answer in this poll (frc-blast-12-3-26: HTTP 429)."])
        st = self.state()["links"]
        self.assertEqual([(st[email_url(n)]["status"], st[email_url(n)]["tries"]) for n in TOP5[:2]], [("not read", 1), ("not read", 0)])
        self.assertEqual(self.health(run)[0], "error")
        del self.site[email_url(TOP5[0])]
        run, lines, reqs = self.poll()                                          # the next run reads the 2 emails
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[0]), email_url(TOP5[1])])
        self.assertEqual(len(lines), 2)
        self.assertEqual(self.health(run)[0], "ok")

    def test_http_404_and_timeout_for_an_email(self):
        self.archive = archive_without(blast_archive(), TOP5[:2])
        self.poll()
        self.archive = blast_archive()
        self.site[email_url(TOP5[0])] = 404                                     # HTTP 404 is not a stop: the second email gets its request
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[0]), email_url(TOP5[1])])
        self.assertEqual(tracker._host_stopped, {})
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("NOTE blast watch: the tracker read the email 'Team Blast: November 19, 2026'"))
        self.assertEqual(lines[1], "NOTE blast watch: 1 link waits for a read in a later poll (the limit is 2 emails for each poll): frc-blast-12-3-26. "
                                   "1 read gave no answer in this poll (frc-blast-12-3-26: HTTP 404).")
        self.assertEqual(self.health(run)[0], "error")
        self.site[email_url(TOP5[0])] = "timeout"
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[0])])               # one try
        self.assertIn(INFO, tracker._host_stopped)
        self.assertNotIn(WWW, tracker._host_stopped)
        self.assertIn("(frc-blast-12-3-26: curl exit 28: curl: (28) Operation timed out", lines[0])
        self.assertEqual(self.state()["links"][email_url(TOP5[0])]["tries"], 2)

    def test_no_redirect_for_an_email(self):
        self.poll()
        new = email_url(NEW_NAME)
        self.archive = archive_with(blast_archive(), [new + "?hsLang=en"])
        self.site[new] = (301, f"https://{INFO}/hs/manage-preferences/unsubscribe")
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, new])                              # 1 request: the tracker does not request the redirect address
        self.assertEqual(self.health(run)[0], "error")
        # round 53 (M4): the health text has 60 characters of a cause at most. The state file keeps the longer text.
        self.assertIn("EMAIL NOT READ: frc-blast-12-10-26: HTTP 301 redirect not followed (rule: no redirect for thi...", self.health(run)[1])
        self.assertTrue(self.state()["links"][new]["last"].startswith("HTTP 301 redirect not followed (rule: no redirect for this address): https://info.firstinspires.org/hs/"))
        self.assertEqual(tracker._host_stopped, {})
        self.assertEqual(self.state()["links"][new]["status"], "not read")

    def test_timeout_on_the_archive_page(self):
        self.site[ARCHIVE_URL] = "timeout"
        run, lines, reqs = self.poll()                                          # no state: the archive page gives no answer
        self.assertEqual(reqs, [ARCHIVE_URL])                                   # no request to the email host
        self.assertEqual(lines, [])
        self.assertEqual(self.health(run)[0], "error")
        self.assertNotIn("blast watch", self.health(run)[1])
        self.assertEqual(list(tracker._host_stopped), [WWW])
        self.assertFalse((tracker.STATE_DIR / "blast_watch.json").exists())
        del self.site[ARCHIVE_URL]
        self.archive = archive_without(blast_archive(), [NEWEST])
        self.poll()                                                             # first read
        before = self.state()
        self.archive = blast_archive()                                          # 1 new link, but the archive page gives no answer
        for kind, status in (("timeout", "error"), (403, "blocked"), (429, "blocked"), (500, "error")):
            self.site[ARCHIVE_URL] = kind
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []), kind)
            self.assertEqual(self.health(run)[0], status, kind)
            self.assertEqual(self.state(), before, kind)
        del self.site[ARCHIVE_URL]
        run, lines, reqs = self.poll()                                          # the next run reads the new email
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])

    def test_a_refusal_on_one_host_does_not_stop_the_other_host(self):
        self.site[f"https://{WWW}/a"] = 403
        self.assertTrue(tracker.fetch(f"https://{WWW}/a").blocked)
        self.assertEqual(list(tracker._host_stopped), [WWW])
        self.assertTrue(tracker.fetch(email_url(NEWEST), redirect=False).ok)    # the email host is open
        tracker._host_stopped.clear()
        self.site[email_url(NEWEST)] = 403
        self.assertTrue(tracker.fetch(email_url(NEWEST), redirect=False).blocked)
        self.assertEqual(list(tracker._host_stopped), [INFO])
        self.site[f"https://{WWW}/a"] = b"<html><body>page</body></html>"
        self.assertTrue(tracker.fetch(f"https://{WWW}/a").ok)                   # the site of the archive page is open

    def test_damaged_state_file_that_is_not_json(self):
        tracker.STATE_DIR.mkdir(parents=True, exist_ok=True)
        (tracker.STATE_DIR / "blast_watch.json").write_text('{"links": {"https://info.firstinspires.org/frc-blast-12-3-26": {"status": "re')
        run, lines, reqs = self.poll()
        self.assertEqual(lines, ["NOTE blast watch: the stored state had a wrong form (file). The tracker repaired it. The next read is a first read.",
                                 Round52BlastWatch.FIRST_LINE])
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])                # a first read: 1 request
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; BLAST STATE REPAIRED; blast watch: first read, 40 links stored; 1 new email read, 0 wait$")
        self.assertEqual(len(self.state()["links"]), 40)
        run, lines, reqs = self.poll()                                          # the next poll: the state is good
        self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL], [], "ok"))

    def test_damaged_state_file_with_a_wrong_form(self):
        self.poll()
        good = self.state()
        a, b, c = (email_url(n) for n in TOP5[1:4])
        bad = json.loads(json.dumps(good))
        bad["links"][a] = "text"
        bad["links"][b] = {"status": "not a status", "tries": "x", "words": [1, None]}
        bad["links"][c] = {"status": "not read", "tries": True, "words": "pump"}
        bad["links"]["https://other.example/frc-blast-1-1-27"] = {"status": "not read", "first_seen": "t"}        # a different host
        bad["links"][f"https://{INFO}/hs/manage-preferences"] = {"status": "not read"}                          # a path that robots.txt disallows
        bad["links"][f"https://{INFO}/frc-blast-1-1-27?hs_preview=x"] = {"status": "not read"}
        bad["order"] = "frc"
        (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(bad))
        run, lines, reqs = self.poll()
        self.assertEqual(lines, ["NOTE blast watch: the stored state had a wrong form (links, order). The tracker repaired it."])
        self.assertEqual(reqs, [ARCHIVE_URL])                                   # no request: a repaired link is a known link
        self.assertEqual(self.health(run)[0], "error")
        self.assertIn("BLAST STATE REPAIRED", self.health(run)[1])
        st = self.state()
        self.assertEqual(sorted(st["links"]), sorted(good["links"]))            # the 3 addresses that the tracker must not request are gone
        self.assertEqual([st["links"][u]["status"] for u in (a, b, c)], ["stored"] * 3)
        self.assertEqual(st["order"], good["order"])                            # the sequence of the archive page
        self.assertEqual(st["links"][email_url(NEWEST)], good["links"][email_url(NEWEST)])
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL], [], "ok"))

    def test_state_file_that_is_a_list_or_has_no_link(self):
        tracker.STATE_DIR.mkdir(parents=True, exist_ok=True)
        for text in ("[1, 2]", '{"links": []}', '{"links": {"x": 1}}', "{}", "null", '"text"', '{"links": {}, "order": [1]}'):
            (tracker.STATE_DIR / "blast_watch.json").write_text(text)
            run, lines, reqs = self.poll()
            self.assertEqual(len(lines), 2, text)
            self.assertTrue(lines[0].startswith("NOTE blast watch: the stored state had a wrong form ("), text)
            self.assertTrue(lines[0].endswith("The tracker repaired it. The next read is a first read."), text)
            self.assertEqual(lines[1], Round52BlastWatch.FIRST_LINE, text)
            self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)], text)
            self.assertEqual(len(self.state()["links"]), 40, text)

    def test_state_clean_function_raises_no_exception(self):
        deep = {}
        for _ in range(50):
            deep = {"links": deep}
        for st in (None, 5, "x", [], {}, {"links": 5}, {"links": {"u": None}}, {"links": {email_url("abc"): []}}, {"order": {"a": 1}}, deep,
                   {"links": {email_url("abc"): {"status": "read", "tries": 10 ** 30, "notes": -1, "words": ["w"] * 500, "title": "t" * 5000}}},
                   {"links": {email_url("abc"): {"status": "read", "first_seen": 5}}, "first_ok": 5, "last_ok": []}):
            clean, bad = tracker.blast_state_clean(st)
            self.assertEqual(sorted(clean), ["first_ok", "last_ok", "links", "order"], st)
            self.assertEqual(sorted(clean["links"]), clean["order"] and sorted(clean["order"]), st)
            for e in clean["links"].values():
                self.assertIn(e["status"], tracker.BLAST_STATUS)
                self.assertLessEqual(len(e["title"]), tracker.VALUE_MAX)
                self.assertLessEqual(len(e["words"]), 20)
        clean, bad = tracker.blast_state_clean({"links": {email_url("abc"): {"status": "read", "tries": 0, "words": ["pump"], "notes": 2, "title": "T",
                                                                                  "first_seen": "a", "read_ts": "b", "last": ""}}, "order": [email_url("abc")]})
        self.assertEqual(bad, [])
        self.assertEqual(clean["links"][email_url("abc")]["words"], ["pump"])

    def test_email_with_inflation_needle_is_an_alert(self):
        self.poll()
        new = email_url(NEW_NAME)
        self.archive = archive_with(blast_archive(), [new + "?hsLang=en"])
        self.site[new] = email_with("Each Kickoff Kit has an inflation needle and a hand pump for the game piece.")
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, new])
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: December 3, 2027' (https://info.firstinspires.org/frc-blast-12-10-26) has 3 alert "
                                 "words: inflation, needle, pump. Sentence: [inflation, needle, pump] Each Kickoff Kit has an inflation needle and a hand "
                                 "pump for the game piece."])
        ev = [e for e in run.events if e["kind"].startswith("blast")]
        self.assertEqual([(e["kind"], e["url"], e["baseline"]) for e in ev], [("blast_email", new, False)])
        self.assertGreaterEqual(ev[0]["score"], self.cfg["alert_score"] + 20)   # the high bonus: the event is in the alert list of the report
        self.assertIn("alert words: inflation, needle, pump\nsentence with an alert word [inflation, needle, pump]: Each Kickoff Kit has", ev[0]["detail"])
        e = self.state()["links"][new]
        self.assertEqual((e["status"], e["words"], e["notes"]), ("read", ["inflation", "needle", "pump"], 2))
        self.assertRegex(self.health(run)[1], r"blast watch: 1 new email read, 0 wait$")
        self.assertEqual(self.health(run)[0], "ok")
        self.assertIn("inflation needle", (tracker.SNAP_DIR / "blast_watch" / (NEW_NAME + ".txt")).read_text(encoding="utf-8"))
        run, lines, reqs = self.poll()                                          # an email is read one time
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_first_read_with_an_alert_word_is_an_alert(self):
        self.site[email_url(NEWEST)] = email_with("The kit has an inflation needle.")
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: December 3, 2027' (https://info.firstinspires.org/frc-blast-12-3-26) has 2 alert "
                                 "words: inflation, needle. Sentence: [inflation, needle] The kit has an inflation needle. First read: the tracker stored "
                                 "40 links of the archive page and read the newest email only."])
        ev = [e for e in run.events if e["kind"] == "blast_email"]
        self.assertEqual((len(ev), ev[0]["baseline"]), (1, False))
        self.assertGreaterEqual(ev[0]["score"], self.cfg["alert_score"])

    def test_email_with_we_are_pumped_is_a_note(self):
        self.poll()
        new = email_url(NEW_NAME)
        self.archive = archive_with(blast_archive(), [new + "?hsLang=en"])
        self.site[new] = email_with("We are pumped for Kickoff! The pumpkin contest is open. PUMPED!")
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, new])
        self.assertEqual(lines, ["NOTE blast watch: the tracker read the email 'Team Blast: December 3, 2027' (https://info.firstinspires.org/frc-blast-12-10-26). "
                                 "It has no alert word. 1 sentence has a note word: All will receive a 4 GB Systemcore in the 2027 Season Specific Box of the "
                                 "Kickoff Kit."])
        self.assertEqual(self.state()["links"][new]["words"], [])
        ev = [e for e in run.events if e["kind"] == "blast_email"]
        self.assertLess(ev[0]["score"], self.cfg["alert_score"])

    def test_email_with_odd_html(self):
        self.poll()
        odd = {"frc-odd-1": b"<html><head><title>Odd &amp; cut</title><body><p>Kit of Parts news: the box has a new valve<b>bold <td><<< >>> &#xZZ; &bogus; "
                            b"\xff\xfe\x00 <i <a href='x' <script>var a = 'pump needle';",
               "frc-odd-2": b"\xef\xbb\xbf<p>The game piece is inflatable</p><!-- a comment with no end <p>needle</p>",
               "frc-odd-3": b"<<<>>><p <div><table><tr><td>pump" + b"<div>" * 20000 + b"</html>",
               "frc-odd-4": b"plain text with no tag: scoring element",
               "frc-odd-5": b'{"json": "the pump"}',
               "frc-odd-6": b"<html><body>" + b"<p>word " * 100000 + b"needle</p></body></html>"}
        names = list(odd)
        self.archive = archive_with(blast_archive(), [email_url(n) for n in names])
        for n in names:
            self.site[email_url(n)] = odd[n]
        got, second, order = {}, {}, []
        for _ in range(5):          # 6 new links, 2 for each poll. Pass 2: 4 of the pages have no end mark and get a second read (10 reads)
            run, lines, reqs = self.poll()
            self.assertEqual(len(self.info(reqs)), 2)
            order += [u.rsplit("/", 1)[1] for u in self.info(reqs)]
            for l in lines:
                for n in names:
                    if f"/{n})" in l:
                        (second if n in got else got)[n] = l
        self.assertEqual(sorted(got), names)                                    # one line for each read of an email, no exception
        self.assertEqual(order, names + ["frc-odd-1", "frc-odd-2", "frc-odd-4", "frc-odd-5"])      # the first reads, then the second reads
        self.assertEqual(sorted(second), ["frc-odd-1", "frc-odd-2", "frc-odd-4", "frc-odd-5"])
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))                    # no third read
        self.assertEqual(got["frc-odd-1"], "NOTE blast watch: the tracker read the email 'Odd & cut' (https://info.firstinspires.org/frc-odd-1). It has no "
                                           "alert word. 1 sentence has a note word: Kit of Parts news: the box has a new valvebold The page has no end mark "
                                           "(</html>): the text can be a part of the email. The next run reads the email again.")     # a tag in a word makes no space, as in a browser
        self.assertTrue(second["frc-odd-1"].endswith("The page has no end mark (</html>) in 2 reads: the text can be a part of the email. "
                                                     "The tracker does not read it again. A person must read the email."), second["frc-odd-1"])
        self.assertEqual({n: self.state()["links"][email_url(n)]["part"] for n in names},
                         {"frc-odd-1": 2, "frc-odd-2": 2, "frc-odd-3": 0, "frc-odd-4": 2, "frc-odd-5": 2, "frc-odd-6": 0})
        self.assertTrue(got["frc-odd-2"].startswith("ALERT blast watch: the email '(no title)' (https://info.firstinspires.org/frc-odd-2) has 1 alert word: "
                                                    "inflatable. Sentence: [inflatable] The game piece is inflatable"), got["frc-odd-2"])
        self.assertTrue(got["frc-odd-3"].startswith("ALERT blast watch: the email '(no title)' (https://info.firstinspires.org/frc-odd-3) has 1 alert word: pump."))
        self.assertTrue(got["frc-odd-4"].startswith("NOTE blast watch: the tracker read the email '(no title)' (https://info.firstinspires.org/frc-odd-4). It has "
                                                    "no alert word. 1 sentence has a note word: plain text with no tag: scoring element"))
        self.assertTrue(got["frc-odd-5"].startswith("ALERT blast watch: the email '(no title)' (https://info.firstinspires.org/frc-odd-5) has 1 alert word: pump."))
        self.assertTrue(got["frc-odd-6"].startswith("NOTE "), got["frc-odd-6"][:200])    # the text is cut at 200,000 characters: the last word is not read
        self.assertTrue(got["frc-odd-6"].endswith(" The tracker read only the first 200,000 characters."), got["frc-odd-6"][-200:])      # pass 2: the line says it
        self.assertEqual({self.state()["links"][email_url(n)]["status"] for n in names}, {"read"})
        for n in names:
            self.assertLessEqual(len((tracker.SNAP_DIR / "blast_watch" / (n + ".txt")).read_text(encoding="utf-8")), tracker.BLAST_TEXT_MAX)

    BAD_LINKS = (f"https://{INFO}/hs/manage-preferences/unsubscribe", f"https://{INFO}/_hcms/preview/template", f"https://{INFO}/hs/preferences-center/en/page",
                 f"https://{INFO}/frc-blast-12-17-26?hs_preview=abc-123", f"https://{INFO}/frc-blast-12-24-26?hsLang=en&amp;hsCacheBuster=5",
                 f"https://{INFO}/frc-blast-12-24-26?HSCACHEBUSTER=5", f"https://{INFO}/_hcms", f"https://{INFO}/hs",
                 "https://other.example/frc-blast-12-10-26", f"https://{INFO}.other.example/frc-blast-12-10-26", f"https://www.{INFO}/frc-blast-12-10-26",
                 f"https://{WWW}/frc-blast-12-10-26", f"http://{INFO}/frc-blast-12-10-26", f"//{INFO}/frc-blast-12-10-26", "/frc-blast-12-10-26",
                 f"https://user@{INFO}/frc-blast-12-10-26", f"https://{INFO}:8443/frc-blast-12-10-26", f"https://{INFO.upper()}/frc-blast-12-10-26",
                 f"https://{INFO}/Frc-Blast-12-10-26", f"https://{INFO}/frc/blast-12-10-26", f"https://{INFO}/frc-blast-12-10-26/", f"https://{INFO}/frc_blast",
                 f"https://{INFO}/ab", f"https://{INFO}/" + "a" * 81, f"https://{INFO}/frc-blast%2F12", f"https://{INFO}/frc-blast.html", f"https://{INFO}/",
                 f"https://{INFO}", f"https://{INFO}/..", f"https://{INFO}/hubfs/web/logo.svg", "javascript:void(0)", "mailto:teams@example.org", "")

    def test_link_with_a_forbidden_path_or_a_different_host(self):
        for h in self.BAD_LINKS:
            self.assertEqual(tracker.blast_address(h), "", h)
        for h, want in ((email_url(NEW_NAME) + "?hsLang=en", email_url(NEW_NAME)), (email_url(NEW_NAME) + "#top", email_url(NEW_NAME)),
                        (email_url(NEW_NAME) + "?hsLang=en&amp;utm_source=x#a", email_url(NEW_NAME)), ("  " + email_url("abc") + " ", email_url("abc")),
                        (email_url("a" * 80), email_url("a" * 80))):
            self.assertEqual(tracker.blast_address(h), want, h)
        self.poll()                                                             # first read with the saved page
        good = email_url(NEW_NAME)
        self.archive = archive_with(blast_archive(), list(self.BAD_LINKS) + [good + "?hsLang=en"])
        self.assertEqual(tracker.blast_links(self.archive), [good] + tracker.blast_links(blast_archive()))
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, good])                             # one request, for the good link only
        self.assertEqual(len(lines), 1)
        st = self.state()
        self.assertEqual(len(st["links"]), 41)
        for c in self.cmds:
            self.assertIn(c[-1].split("/")[2], (WWW, INFO))
            for part in ("_hcms", "/hs/", "hs_preview", "hsCacheBuster", "?"):
                self.assertNotIn(part, c[-1])

    def test_first_read_with_forbidden_links_at_the_top(self):
        self.archive = archive_with(blast_archive(), self.BAD_LINKS)
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])
        self.assertEqual(lines, [Round52BlastWatch.FIRST_LINE])

    def test_links_in_a_script_or_in_a_text_are_not_links(self):
        doc = ("<html><body><script>var a = '<a href=\"https://info.firstinspires.org/frc-in-script\">x</a>';</script>"
               "<p>https://info.firstinspires.org/frc-in-text</p><link rel='canonical' href='https://info.firstinspires.org/frc-in-link'>"
               "<img src='https://info.firstinspires.org/frc-image'><a href='https://info.firstinspires.org/frc-good-1'>a</a>"
               "<A HREF=\"https://info.firstinspires.org/frc-good-2?x=1\">b</A><a class='x' href='https://info.firstinspires.org/frc-good-1#again'>c</a></body></html>")
        self.assertEqual(tracker.blast_links(doc), [email_url("frc-good-1"), email_url("frc-good-2")])
        many = "".join(f"<a href='https://info.firstinspires.org/frc-{i}-x'>a</a>" for i in range(1000))
        self.assertEqual(len(tracker.blast_links(many)), tracker.BLAST_PAGE_LINKS)
        for odd in (None, "", 5, "<a href=", "<a href='", "<a " * 10000, "<a href='https://[bad/x'>a</a>"):
            self.assertEqual(tracker.blast_links(odd), [])

    def test_archive_page_with_no_email_link(self):
        self.archive = "<html><head><title>Team Blast Archive</title></head><body><p>The page moved.</p>" + "<p>text</p>" * 3000 + "</body></html>"
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL])
        self.assertEqual(lines, ["NOTE blast watch: the archive page has no email link of the expected form. The tracker made no request for an email."])
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; blast watch: NO EMAIL LINK on the archive page \(0 stored links\), no request$")
        self.assertFalse((tracker.STATE_DIR / "blast_watch.json").exists())    # the next read with links is a first read
        good = self.archive
        self.archive = blast_archive()
        self.poll()
        before = self.state()
        self.archive = good
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, self.health(run)[0]), ([ARCHIVE_URL], "error"))
        self.assertIn("NO EMAIL LINK on the archive page (40 stored links)", self.health(run)[1])
        self.assertEqual(self.state(), before)

    def test_link_that_leaves_the_page_before_a_read(self):
        self.archive = archive_without(blast_archive(), TOP5[:3])
        self.poll()
        self.archive = blast_archive()
        run, lines, reqs = self.poll()                                          # 3 new links: 2 emails, 1 waits (11-12)
        self.assertEqual(self.state()["links"][email_url(TOP5[2])]["status"], "not read")
        self.archive = archive_without(blast_archive(), [TOP5[2]])             # the link is not on the page now
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))                    # the tracker requests only an address that is on the page now
        self.assertEqual(self.state()["links"][email_url(TOP5[2])]["status"], "gone")
        self.assertRegex(self.health(run)[1], r"blast watch: 0 new emails read, 0 wait; 1 link left the archive page before a read$")
        run, lines, reqs = self.poll()                                          # the link stays away: no request, no second remark
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        self.assertRegex(self.health(run)[1], r"blast watch: 0 new emails read, 0 wait$")
        self.archive = blast_archive()                                          # the link is on the page again: the tracker reads the email
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(TOP5[2])])
        self.assertEqual(len(lines), 1)
        self.assertEqual(self.state()["links"][email_url(TOP5[2])]["status"], "read")

    def test_without_the_switch_the_source_does_what_it_did(self):
        src = {k: v for k, v in self.src["first_team_blast_page"].items() if k != "blast_watch"}
        for _ in range(2):
            run, lines, reqs = self.poll(src)
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
            self.assertRegex(self.health(run)[1], r"^\d+ lines$")
            self.assertEqual(self.health(run)[0], "ok")
        self.assertFalse((tracker.STATE_DIR / "blast_watch.json").exists())
        self.assertFalse((tracker.SNAP_DIR / "blast_watch").exists())
        self.assertEqual(tracker.blast_lines({"sources": [src]}), [])

    def test_request_budget_against_the_source_with_no_switch(self):
        """Task F1, point j: +1 request at the first read, +2 at most in a later poll with new links, +0 with no new link."""
        off = {k: v for k, v in self.src["first_team_blast_page"].items() if k != "blast_watch"}
        counts = []
        for archive in (archive_without(blast_archive(), TOP5), archive_without(blast_archive(), TOP5), blast_archive(), blast_archive(),
                        blast_archive(), blast_archive(), archive_with(blast_archive(), [email_url(NEW_NAME)]), blast_archive()):
            self.archive = archive
            self.site[email_url(NEW_NAME)] = blast_email(NEWEST)
            base = len(self.poll(off)[2])
            _, _, reqs = self.poll()
            counts.append(len(reqs) - base)
            self.assertEqual({u.split("/")[2] for u in reqs}, {WWW, INFO} if len(reqs) > 1 else {WWW})      # no other host
            self.assertEqual(reqs.count(ARCHIVE_URL), 1)                        # no second request for the archive page
        self.assertEqual(counts, [1, 0, 2, 2, 1, 0, 1, 0])

    def test_report_section(self):
        self.archive = archive_without(blast_archive(), TOP5[:4])
        self.poll()
        self.archive = blast_archive()
        self.site[email_url(TOP5[0])] = email_with("The hand pump has a needle.", TOP5[0])
        run, lines, reqs = self.poll()                                          # 4 new links: 2 emails, 2 wait
        L = tracker.blast_lines(self.cfg)
        text = "\n".join(L)
        self.assertEqual(L[1], "## 8. Team Blast emails")
        self.assertIn(f"Known links: 40. Read: 3. Stored at the first read and not read: 35. Last read of the archive page: {run.ts}.", text)
        rows = [l for l in L if l.startswith("| [")]
        self.assertEqual(len(rows), 3)                                          # the newest 3
        self.assertEqual(rows[0], f"| [Team Blast: December 3, 2027](https://info.firstinspires.org/frc-blast-12-3-26) | {run.ts} | read | pump, needle | 1 |")
        self.assertEqual(rows[1], f"| [Team Blast: November 19, 2026](https://info.firstinspires.org/frc-blast-11-19-26) | {run.ts} | read | none | 2 |")
        self.assertEqual(rows[2], f"| [frc-blast-11-12-26](https://info.firstinspires.org/frc-blast-11-12-26) | {run.ts} | not read, waits | - | - |")
        self.assertIn("Links that wait for a read: <https://info.firstinspires.org/frc-blast-11-12-26>, <https://info.firstinspires.org/frc-blast-11-5-26>.", L)
        tracker.EVENTS.write_text("".join(json.dumps(e) + "\n" for e in run.events))
        tracker.write_report(self.cfg, run.ts, run.health)
        report = tracker.REPORT.read_text()
        self.assertLess(report.index("## 7. Round 50 watch rules"), report.index("## 8. Team Blast emails"))
        self.assertIn(rows[0], report)
        self.assertIn("ALERT".lower(), report.lower())
        self.assertRegex(report, r"## 1\. Alerts from this run \(score 40 or more\): 1\n\n- \*\*\[\d+\]\*\* `first_team_blast_page` blast watch: the email "
                                 r"'Team Blast: December 3, 2027' \(https://info\.firstinspires\.org/frc-blast-12-3-26\) has 2 alert words: pump, needle\.")
        off = dict(self.cfg, sources=[{k: v for k, v in s.items() if k != "blast_watch"} for s in self.cfg["sources"]])
        tracker.write_report(off, run.ts, run.health)
        self.assertNotIn("Team Blast emails", tracker.REPORT.read_text())      # no switch: the report is as before
        self.assertEqual(tracker.blast_lines({"sources": [dict(self.src["first_team_blast_page"], disabled=True)]}), [])

    def test_report_section_with_no_state_and_with_a_stopped_link(self):
        self.assertEqual(tracker.blast_lines(self.cfg)[-2:], ["No stored read.", ""])
        self.site[email_url(NEWEST)] = 403
        for _ in range(4):
            self.poll()
        text = "\n".join(tracker.blast_lines(self.cfg))
        self.assertIn("| [frc-blast-12-3-26](https://info.firstinspires.org/frc-blast-12-3-26) |", text)
        self.assertIn("| not read, the tracker stopped the tries (4 failed runs, last cause: HTTP 403) | - | - |", text)
        self.assertIn("Links that wait for a read: none.", text)
        self.assertIn("Links that the tracker did not read and does not try again (a person must read them): <https://info.firstinspires.org/frc-blast-12-3-26>.", text)

    def test_a_fault_of_the_blast_watch_does_not_stop_the_page_check(self):
        keep = tracker.blast_links
        tracker.blast_links = lambda doc: 1 / 0
        try:
            run, lines, reqs = self.poll()
        finally:
            tracker.blast_links = keep
        self.assertEqual(reqs, [ARCHIVE_URL])
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; BLAST WATCH FAULT: ZeroDivisionError: division by zero$")
        self.assertTrue((tracker.STATE_DIR / "first_team_blast_page.json").exists())       # the line check of the page stored its state


class Round52BlastWords(unittest.TestCase):
    """The text function and the word function of the blast watch. They make no request."""

    def words(self, text):
        return tracker.blast_words(text, PROF)["words"]

    def test_alert_words(self):
        for w in ("pump", "pumps", "needle", "needles", "inflate", "inflated", "inflation", "inflatable", "inflator", "deflate", "deflated",
                  "bladder", "bladders"):
            for form in (w, w.upper(), w.capitalize()):
                self.assertEqual(self.words(f"The kit has one {form}."), [w], form)
                self.assertEqual(self.words(f"{form}: see the manual"), [w], form)
                self.assertEqual(self.words(f"(the {form})"), [w], form)
        self.assertEqual(self.words("Use the pump, then the Pump and the PUMPS. A needle is in the box."), ["pump", "pumps", "needle"])

    def test_words_that_are_not_alert_words(self):
        for text in ("We are pumped for the new season!", "PUMPED", "The pumpkin contest is open.", "Pumping is fun.", "A pumper truck.", "needlework and needled",
                     "inflationary cost", "deflation of prices", "inflating", "the bladderwort plant", "2027 Kickoff of BIOCORE presented by Haas",
                     "BIOCORE", "bio-core", "The game piece is a ball.", "10 AM - 5 PM", "Opens at 9:15 AM. 5901 teams", "", "systemcore"):
            self.assertEqual(self.words(text), [], text)

    def test_watch_words_of_the_lane_rules(self):
        self.assertEqual(self.words("KK-AM59 is the code"), ["AM59", "KK-AM59"])
        for text, word in (("The game piece is AM-5901.", "AM-5901"), ("part am5901 ships", "AM5901"),
                           ("a rugby ball", "RUGBY"), ("one ROUNDBALL each", "ROUNDBALL"), ("BIOCORE rugby", "RUGBY"), ("part KK-AM6100", "KK-AM6100"),
                           ("item AM-XXXX", "AM-XXXX (the digits are hidden)"), ("item AM_5901", "AM-59 in an uncertain form ('AM_5901')")):
            self.assertEqual(self.words(text), [word], text)
        res = tracker.blast_words("Line one.\nThe piece is AM-5901 and a pump is in the kit. Line three.", PROF)
        self.assertEqual(res["words"], ["pump", "AM-5901"])
        self.assertEqual(res["alert"], [(["pump", "AM-5901"], "The piece is AM-5901 and a pump is in the kit.")])
        self.assertEqual(tracker.blast_words("a pump and a round ball", {})["words"], ["pump"])        # a plain word of the lane rules is not an alert word
        self.assertEqual(tracker.blast_words("a pump", None)["words"], ["pump"])                       # no profile: no exception

    def test_note_sentences(self):
        for text in ("The scoring element is new.", "10 Scoring Elements", "Each GAME PIECE counts.", "The Kit of Parts page", "Your Kickoff Kit ships.",
                     "the Season Specific box", "the season-specific box", "Black Tote opt out", "Pressure: 8 psi.", "Close the valve.", "2 valves",
                     "The Systemcore weight is 0.5 lbs.", "Systemcore: 5lbs", "Systemcore dimensions", "The size of the Systemcore", "Systemcore, 2 kg",
                     "systemcore 4 inches", "a Systemcore of 3 pounds"):
            self.assertEqual(tracker.blast_words(text, PROF)["notes"], [text], text)
        for text in ("Systemcore now on sale", "The weight of the robot", "epsilon", "valved", "a kit for parts", "the season", "board games"):
            self.assertEqual(tracker.blast_words(text, PROF)["notes"], [], text)
        res = tracker.blast_words("Systemcore now on sale.\nThe weight limit is 115 lbs. One. Two!", PROF)
        self.assertEqual(res["notes"], [])                                      # the 2 words must be in one sentence
        res = tracker.blast_words("Black Tote\nBlack Tote\nThe Kickoff Kit. The Kickoff Kit.", PROF)
        self.assertEqual(res["notes"], ["Black Tote", "The Kickoff Kit."])     # each sentence one time

    def test_line_shows_3_sentences_of_300_characters_at_most(self):
        long_one = "The valve " + "x" * 1000 + "."
        text = "\n".join([long_one] + [f"Kickoff Kit note {i}." for i in range(6)])
        res = tracker.blast_check("<html><title>T</title><body>" + "".join(f"<p>{l}</p>" for l in text.split("\n")) + "</body></html>", PROF)
        self.assertEqual(len(res["notes"]), 7)
        self.assertEqual({len(n) <= 300 for n in res["notes"]}, {True})
        self.assertEqual(len(res["notes"][0]), 300)
        level, line, detail = tracker.blast_line(email_url("abc"), res)
        self.assertEqual(level, "NOTE")
        self.assertIn("7 sentences have a note word: The valve xxx", line)
        self.assertTrue(line.endswith("... // Kickoff Kit note 0. // Kickoff Kit note 1. // 4 more (see the snapshot)."), line[-120:])
        self.assertEqual(line.count(" // "), 3)
        deep = "y" * 2000 + " the needle is here " + "z" * 2000 + "."
        res = tracker.blast_words(deep, PROF)
        self.assertEqual(res["words"], ["needle"])
        self.assertEqual(len(res["alert"][0][1]), 300)
        self.assertIn("the needle is here", res["alert"][0][1])                 # a long sentence: the part near the word
        self.assertTrue(res["alert"][0][1].startswith("...") and res["alert"][0][1].endswith("..."))
        many = "".join(f"<p>Sentence {i} has a pump{i % 2 and 's' or ''} and needle number {i}.</p>" for i in range(9)) + "<p>An inflator.</p><p>A bladder.</p>"
        res = tracker.blast_check("<html><title>" + "T" * 500 + "</title><body>" + many + "</body></html>", PROF)
        level, line, detail = tracker.blast_line(email_url("abc"), res)
        self.assertEqual((level, res["words"]), ("ALERT", ["pump", "needle", "pumps", "inflator", "bladder"]))
        self.assertEqual(len(res["alert"]), 4)                                  # one entry for each sentence that has the first use of a word
        self.assertIn("has 5 alert words: pump, needle, pumps, inflator, bladder. Sentences: [pump, needle] Sentence 0 has a pump and needle number 0. // "
                      "[pumps] Sentence 1 has a pumps and needle number 1. // [inflator] An inflator. // 1 more (see the snapshot).", line)
        self.assertIn("'" + "T" * 117 + "...' (", line)                         # the title has a length limit
        self.assertLessEqual(len(res["title"]), tracker.VALUE_MAX)

    def test_printed_line_has_the_line_limit(self):
        cfg = {"alert_score": 40, "keywords": {}, "sources": []}
        run = tracker.Run(cfg)
        res = tracker.blast_check("<html><title>" + "T" * 500 + "</title><body>" + "".join(f"<p>The {w} " + "w" * 400 + ".</p>" for w in ("pump", "needle", "bladder", "inflator", "deflate"))
                                  + "</body></html>", PROF)
        level, line, detail = tracker.blast_line(email_url("a" * 80), res)
        out = io.StringIO()
        with redirect_stdout(out):
            run.flag({"id": "x"}, level, "blast_email", "blast watch: " + line, email_url("a" * 80), detail)
        printed = out.getvalue().splitlines()
        self.assertEqual((len(printed), len(printed[0])), (1, tracker.LINE_MAX))
        self.assertTrue(printed[0].startswith("ALERT blast watch: the email 'TTT"))
        self.assertEqual((len(run.events[0]["title"]), len(run.events[0]["detail"]) <= 1500), (300, True))

    def test_text_function(self):
        doc = ("<html><head><title>Team&nbsp;Blast</title><style>p {color: red}</style><script>var pump = 1;</script></head><body>"
               "<!-- needle --><!--[if mso]><p>bladder</p><![endif]--><p>First&nbsp;line &amp; more.</p><div>Second <b>bold</b> line<br>third line</div>"
               "<p>in&shy;fla&#173;tion and a pu\u200bmp</p><p><span>V</span>eteran teams and <strong>S</strong>ystemcore, FIRST<sup>&reg;</sup> Robotics</p>"
               "<p>one</p><p>\u034f \u034f \xad</p><p>two</p><svg><text>deflate</text></svg><noscript>inflator</noscript></body></html>")
        self.assertEqual(tracker.blast_text(doc), "Team Blast\nFirst line & more.\nSecond bold line\nthird line\ninflation and a pump\n"
                                                  "Veteran teams and Systemcore, FIRST \xae Robotics\none\ntwo")
        self.assertEqual(tracker.blast_words(tracker.blast_text(doc), PROF)["words"], ["inflation", "pump"])

    def test_text_function_with_odd_input_raises_no_exception(self):
        for doc in (None, "", 0, 12345, b"<p>bytes</p>", [], "<", ">", "<<<<<", ">>>>", "<p", "</", "<script", "<script>", "<style>x", "<!--", "<!-- x",
                    "a < b > c", "1 < 2 and 3 > 2", "&#99999999999;", "&#xFFFFFFFF;", "&;", "&#;", "\x00\x01", "\ud800", "<p>" * 100000, "<" * 100000,
                    "<script " * 50000, "<!--" * 50000, "<a href='" * 50000, "<p>" + "x" * 3000000, "<title>" * 1000, "&amp;" * 100000,
                    "<svg>" * 30000, "<p>text</p><script>cut", "\n" * 100000, "." * 300000, ". A" * 100000):
            text = tracker.blast_text(doc)
            self.assertIsInstance(text, str)
            self.assertLessEqual(len(text), tracker.BLAST_TEXT_MAX)
            res = tracker.blast_check(doc, PROF)
            self.assertEqual(sorted(res), ["alert", "complete", "cut", "fault", "notes", "text", "title", "words"])
            self.assertIs(res["fault"], False)
            level, line, detail = tracker.blast_line(email_url("abc"), res)
            self.assertIn(level, ("ALERT", "NOTE"))
        self.assertEqual(tracker.blast_text("a < b > c"), "a < b > c")
        self.assertEqual(tracker.blast_text("<p>text</p><script>cut pump"), "text")
        self.assertEqual(len(tracker.blast_text("<p>" + "word " * 100000)), tracker.BLAST_TEXT_MAX)
        self.assertEqual(tracker.blast_check("<p>pump</p>", PROF)["complete"], False)

    def test_time_of_the_text_and_word_functions(self):
        import time
        for doc in ("<p>The team has a robot. " * 20000 + "</p>", "AM-59 KK-AM 10 AM 5901 pump " * 40000, "<td>" * 200000, "x " * 500000 + "needle"):
            t0 = time.perf_counter()
            tracker.blast_check(doc, PROF)
            self.assertLess(time.perf_counter() - t0, 5.0, doc[:30])

    def test_the_18_saved_emails_have_no_alert_word(self):
        files = sorted((BLAST_DIR / "blasts").glob("*.html"))
        self.assertEqual(len(files), 18)
        notes = 0
        for f in files:
            raw = f.read_bytes()
            res = tracker.blast_check(raw.decode("utf-8", errors="replace"), PROF)
            self.assertEqual(res["words"], [], f.name)
            self.assertEqual(res["alert"], [], f.name)
            self.assertTrue(res["complete"], f.name)
            self.assertTrue(res["title"].startswith("Team Blast:"), f.name)
            self.assertTrue(1500 < len(res["text"]) < 6000, (f.name, len(res["text"])))
            self.assertNotRegex(res["text"], "[\xad\u034f\u200b-\u200f]")
            self.assertFalse(tracker.bot_check_page(raw, wide=True), f.name)   # a saved email is not a bot check page
            self.assertEqual(tracker.blast_line(email_url(f.stem), res)[0], "NOTE")
            notes += len(res["notes"])
        self.assertEqual(notes, 41)
        res = tracker.blast_check(blast_email(NEWEST).decode("utf-8", errors="replace"), PROF)
        self.assertEqual(res["notes"], ["All will receive a 4 GB Systemcore in the 2027 Season Specific Box of the Kickoff Kit."])
        self.assertFalse(tracker.bot_check_page(blast_archive().encode("utf-8"), wide=True))


# ---------------------------------------------------------------- round 52: the low defects L1 to L6
class Round52L1DecimalNumberBeforeAm59(unittest.TestCase):
    """L1: a decimal number with a full stop is not a time of day (a weight, a volume, a count). Only a colon makes a time
    with minutes. The form after a decimal number gets the level of the same form with no number before it."""
    NO_PORT = ("Shanghai, China", "Savannah, Georgia")             # lane rule 1 does not apply
    BUYERS = ("ASF GLOBAL LLC", "", "COSMIC EXPRESS CORP")

    def level3(self, goods):
        return [check(b, goods, *self.NO_PORT) for b in self.BUYERS]

    def test_exact_form_after_a_decimal_number_is_the_strong_hit(self):
        self.assertEqual(self.level3("AM-5901"), ["ALERT"] * 3)
        for goods in ("2.50 AM-5901 OVAL BALL", "9.15 AM-5901", "NW 12.50 AM-5901 BALL", "NO.7.10 AM-5901", "1.05 AM-5901", "12.59 AM-5901",
                      "GW 0.45 AM-5901", "10.00 AM-5901 X 24"):
            self.assertEqual(self.level3(goods), self.level3("AM-5901"), goods)
            hits = tracker.lane_hits(goods, PROF)
            self.assertEqual([(h[0], h[1]) for h in hits if h[0] in ("strong", "part", "weak")], [("strong", "AM-5901")], goods)
            c = tracker.lane_row_check({"consignee": "COSMIC EXPRESS CORP", "description": goods, "origin_port": "Busan", "us_port": "Mobile",
                                        "bol": "B1"}, PROF)
            self.assertEqual((c["level"], c["words"]), ("ALERT", ["AM-5901"]), goods)

    def test_uncertain_form_after_a_decimal_number_has_the_level_of_the_form(self):
        for goods, form in (("G.W. 3.20 AM5901", "AM5901"), ("CBM 1.25 AM 5901", "AM 5901"), ("PKG 1.20 AM_5901", "AM_5901"), ("PKG 1.10 AM_5901", "AM_5901"),
                            ("9.15 AM_5901", "AM_5901"), ("1.20 AM/5901", "AM/5901"), ("9.15AM-5901", "AM-5901"), ("12.59 AM5901KOP", "AM5901KOP"),
                            ("NW 2.5 AM:5901", "AM:5901"), ("0.125 AM_5901", "AM_5901")):
            self.assertEqual(self.level3(goods), self.level3(form), goods)
            self.assertNotEqual(self.level3(goods), [""] * 3, goods)
            self.assertEqual([h[:2] for h in tracker.lane_hits(goods, PROF) if h[0] != "plain"][0][0],
                             [h[:2] for h in tracker.lane_hits(form, PROF) if h[0] != "plain"][0][0], goods)
        self.assertEqual(self.level3("PKG 1.20 AM_5901"), ["ALERT", "ALERT", "NOTE"])
        self.assertEqual(self.level3("G.W. 3.20 AM5901"), self.level3("AM5901"))
        self.assertEqual(tracker.lane_hits("PKG 1.20 AM_5901", PROF), [("part", "AM-59 in an uncertain form ('AM_5901')", 9)])

    def test_weak_form_after_a_decimal_number_is_a_note(self):
        self.assertEqual(self.level3("10.30 AM(5901)"), ["NOTE"] * 3)
        self.assertEqual(self.level3("10.30 AM(5901)"), self.level3("AM(5901)"))
        self.assertEqual(self.level3("2.50 AM NO 5901"), self.level3("AM NO 5901"))

    def test_time_with_a_colon_radio_band_and_sentence_end_still_give_nothing(self):
        for goods in ("9:15 AM-5901", "9:15 AM:5901 PCS", "FM/AM 5901 RADIO", "8 AM 5900 MAIN ST", "10 AM. 5901 CTNS", "12:30 AM_5901", "10:30 AM(5901)",
                      "09:05AM-5901KOP", "10 AM-5 PM", "OPEN 9AM-5PM"):
            self.assertEqual(self.level3(goods), [""] * 3, goods)
            self.assertEqual(tracker.lane_hits(goods, PROF), [], goods)

    def test_hour_with_no_minutes_stays_a_note(self):
        for goods in ("9 AM_5901", "QTY 10AM-5901", "LOT 7 AM/5901"):
            self.assertEqual(self.level3(goods), ["NOTE"] * 3, goods)

    def test_stored_rows_and_saved_pages_give_the_same_levels_as_before(self):
        """No saved row has the text AM before a number: the change of L1 gives no new line for the saved pages."""
        for slug in (ASF, IFS, IFSTW):
            for r in tracker.lane_parse(page(slug))["rows"]:
                hits = tracker.lane_hits(r.get("description", ""), PROF)
                self.assertEqual([h for h in hits if h[0] in ("strong", "part", "weak")], [], r.get("description", "")[:80])


class Round52L2HeadRequestsObeyTheStopRule(Round51NetCase):
    """L2: h_head makes no request to a host that the stop rule stopped. After HTTP 401, 403 or 429, a timeout, a reset or a
    curl exit code other than 0 it stops the host. HTTP 404 is the normal answer. subprocess.run is a fake: no program starts."""
    HOST = "firstfrc.blob.core.windows.net"
    IDS = ("first_blob_prekickoff", "first_blob_kop_checklists")

    def setUp(self):
        super().setUp()
        self.keep[(tracker, "now")] = tracker.now
        tracker.now = lambda: "2027-01-06T10:00:00Z"               # the 2 sources are active
        self.cmds, self.site = [], {}
        self.urls = [u for i in self.IDS for u in self.src[i]["urls"]]
        self.zip_url = next(u for u in self.urls if u.endswith(".zip"))

        def fake_run(cmd, capture_output=False, timeout=None):
            self.cmds.append(list(cmd))
            url = cmd[-1]
            download = "-o" in cmd
            kind = self.site.get((url, "download") if download else url, self.site.get("*", 404))
            if callable(kind):
                kind = kind(len(self.cmds))
            if kind == "timeout":
                raise self.keep_timeout(cmd, timeout)
            if isinstance(kind, tuple):                              # a curl exit code other than 0
                return type("P", (), {"returncode": kind[0], "stdout": b"", "stderr": b"curl: (%d) error" % kind[0]})()
            if download:
                if kind == 200:
                    import zipfile
                    with zipfile.ZipFile(cmd[cmd.index("-o") + 1], "w") as z:
                        z.writestr("2027ScoringElement.STEP", "x" * 10)
                return type("P", (), {"returncode": 0, "stdout": str(kind).encode(), "stderr": b""})()
            head = f"HTTP/1.1 {kind} X\r\nContent-Length: 1000\r\nLast-Modified: Mon, 04 Jan 2027 15:00:00 GMT\r\n\r\n"
            return type("P", (), {"returncode": 0, "stdout": head.encode(), "stderr": b""})()
        self.keep_timeout = subprocess.TimeoutExpired
        subprocess.run = fake_run

    def go(self, ids=None):
        tracker._host_stopped.clear()
        n = len(self.cmds)
        run, lines = self.run_sources(ids or self.IDS)
        return run, [c[-1] for c in self.cmds[n:]], [(run.health[i]["status"], run.health[i]["note"]) for i in (ids or self.IDS)]

    def test_the_sources(self):
        self.assertEqual([len(self.src[i]["urls"]) for i in self.IDS], [4, 2])
        self.assertEqual({u.split("/")[2] for u in self.urls}, {self.HOST})

    def test_http_404_is_the_normal_answer(self):
        run, reqs, health = self.go()
        self.assertEqual(reqs, self.urls)                                       # 6 requests, as before the change
        self.assertEqual(health, [("ok", "4 URLs, 0 exist"), ("ok", "2 URLs, 0 exist")])
        self.assertEqual(tracker._host_stopped, {})
        self.assertEqual(run.events, [])
        for cmd in self.cmds:                                                   # the command is the command of the code before
            self.assertEqual(cmd, ["curl", "-sS", "-I", "-L", "-m", "30", "-A", tracker.UA, cmd[-1]])
        st = json.loads((tracker.STATE_DIR / "first_blob_prekickoff.json").read_text())
        self.assertEqual({v["code"] for v in st["urls"].values()}, {404})

    def test_http_200_and_the_file_list_of_a_small_zip_file(self):
        self.site["*"] = 200
        run, reqs, health = self.go()
        self.assertEqual(reqs, self.urls[:4] + [self.zip_url] + self.urls[4:])  # 6 HEAD requests and 1 download, as before the change
        self.assertEqual(health, [("ok", "4 URLs, 4 exist"), ("ok", "2 URLs, 2 exist")])
        ev = [e for e in run.events if e["url"] == self.zip_url]
        self.assertEqual(len(ev), 1)
        self.assertIn("files in the ZIP (names only; no password was tried):\n2027ScoringElement.STEP (10 bytes, ", ev[0]["detail"])
        download = self.cmds[4]
        self.assertEqual(download[:7] + download[-3:], ["curl", "-sS", "-L", "-m", "120", "-A", tracker.UA, "-w", "%{http_code}", self.zip_url])
        self.assertNotIn("-H", download)
        run, reqs, health = self.go()                                           # the next poll: no new event, no download
        self.assertEqual((reqs, run.events), (self.urls, []))

    def test_http_500_does_not_stop_the_host(self):
        self.site["*"] = 500
        run, reqs, health = self.go()
        self.assertEqual(reqs, self.urls)
        self.assertEqual([h[0] for h in health], ["ok", "ok"])
        self.assertEqual(tracker._host_stopped, {})

    def test_refusal_on_the_first_address(self):
        for code in (401, 403, 429):
            self.cmds.clear()
            self.site["*"] = code
            run, reqs, health = self.go()
            self.assertEqual(reqs, self.urls[:1], code)                         # 1 request, not 6
            self.assertEqual(tracker._host_stopped, {self.HOST: f"HTTP {code}"})
            self.assertEqual(health[0], ("blocked", f"0 of 4 URLs read, 0 exist; 4 not read (2027GameManual.pdf: HTTP {code}); "
                                                    "no more request to the host in this run"))
            self.assertEqual(health[1], ("blocked", "0 of 2 URLs read, 0 exist; 2 not read (2027-checklist-season-specific-box.pdf: no request: "
                                                    f"the run stopped for {self.HOST} (HTTP {code})); no more request to the host in this run"))
            self.assertEqual(run.events, [])

    def test_refusal_on_the_third_address(self):
        self.site[self.urls[2]] = 403
        run, reqs, health = self.go()
        self.assertEqual(reqs, self.urls[:3])
        self.assertEqual(health[0], ("blocked", "2 of 4 URLs read, 0 exist; 2 not read (TeamUpdate00.pdf: HTTP 403); no more request to the host in this run"))
        self.assertEqual(health[1][0], "blocked")                               # no request for this source: the host refused in this run, and the note names the cause
        self.assertIn(f"no request: the run stopped for {self.HOST} (HTTP 403)", health[1][1])
        st = json.loads((tracker.STATE_DIR / "first_blob_prekickoff.json").read_text())
        self.assertEqual(sorted(st["urls"]), sorted(self.urls[:2]))             # the answers before the stop are stored

    def test_timeout_reset_and_curl_exit_codes(self):
        for kind, cause in (("timeout", "no answer, timeout or reset: TimeoutExpired"), ((28, 0), "no answer, timeout or reset: curl exit 28"),
                            ((56, 0), "no answer, timeout or reset: curl exit 56"), ((6, 0), "no answer, timeout or reset: curl exit 6"),
                            ((18, 0), "no answer, timeout or reset: curl exit 18")):
            self.cmds.clear()
            self.site["*"] = kind
            run, reqs, health = self.go()
            self.assertEqual(reqs, self.urls[:1], kind)                         # no second try, no more request
            self.assertEqual(tracker._host_stopped, {self.HOST: cause})
            self.assertEqual(health[0], ("error", f"0 of 4 URLs read, 0 exist; 4 not read (2027GameManual.pdf: {cause}); no more request to the host in this run"))
            self.assertEqual(health[1][0], "error")
            self.assertIn("no request: the run stopped for " + self.HOST, health[1][1])

    def test_host_that_a_different_source_stopped_gets_no_request(self):
        tracker._host_stopped.clear()
        tracker._host_stopped[self.HOST] = "HTTP 429"
        run, lines = self.run_sources(self.IDS)
        self.assertEqual(self.cmds, [])
        # pass 3, defect 6 (d): a refusal of the host gives "blocked" also for a source with no request. The note names the cause.
        self.assertEqual([run.health[i]["status"] for i in self.IDS], ["blocked", "blocked"])
        self.assertIn(f"no request: the run stopped for {self.HOST} (HTTP 429)", run.health[self.IDS[0]]["note"])
        for cause in ("HTTP 403", "HTTP 401", "HTTP 403 bot check", "HTTP 200 bot check"):          # the causes that the fetch function stores for a refusal
            tracker._host_stopped[self.HOST] = cause
            run, lines = self.run_sources(self.IDS)
            self.assertEqual([run.health[i]["status"] for i in self.IDS], ["blocked", "blocked"], cause)
        self.assertEqual(self.cmds, [])
        tracker._host_stopped[self.HOST] = "no answer, timeout or reset: curl exit 28: Operation timed out"
        run, lines = self.run_sources(self.IDS)
        self.assertEqual(self.cmds, [])
        self.assertEqual([run.health[i]["status"] for i in self.IDS], ["error", "error"])
        self.assertFalse((tracker.STATE_DIR / "first_blob_prekickoff.json").exists() and
                         json.loads((tracker.STATE_DIR / "first_blob_prekickoff.json").read_text()).get("urls"))

    def test_the_stored_state_of_an_address_stays_after_a_refusal(self):
        self.site[self.urls[0]] = 200
        run, reqs, health = self.go()
        self.assertEqual([e["kind"] for e in run.events], ["file_posted"])
        self.site[self.urls[0]] = 403
        run, reqs, health = self.go()
        self.assertEqual((reqs, run.events, health[0][0]), (self.urls[:1], [], "blocked"))
        st = json.loads((tracker.STATE_DIR / "first_blob_prekickoff.json").read_text())
        self.assertEqual(st["urls"][self.urls[0]]["code"], 200)                 # the refusal does not change the stored answer
        self.site[self.urls[0]] = 200
        run, reqs, health = self.go()
        self.assertEqual((reqs, run.events), (self.urls, []))                   # the file is not a new file

    def test_refusal_or_timeout_of_the_zip_download(self):
        for kind, cause, status in ((403, "HTTP 403", "blocked"), (429, "HTTP 429", "blocked"), ((28, 0), "no answer, timeout or reset: curl exit 28", "error"),
                                    ("timeout", "no answer, timeout or reset: TimeoutExpired", "error")):
            self.cmds.clear()
            shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
            self.site = {self.zip_url: 200, (self.zip_url, "download"): kind}
            run, reqs, health = self.go()
            self.assertEqual(reqs, self.urls[:4] + [self.zip_url], kind)        # 4 HEAD requests, 1 download, then no request
            self.assertEqual(tracker._host_stopped, {self.HOST: cause})
            self.assertEqual(health[0], (status, f"4 of 4 URLs read, 1 exist; 1 not read (2027ScoringElements.zip (download): {cause}); "
                                                 "no more request to the host in this run"))
            self.assertEqual(health[1][0], status)                              # pass 3, defect 6 (d): "blocked" after a refusal, "error" after a timeout
            self.assertIn(f"no request: the run stopped for {self.HOST} ({cause})", health[1][1])
            ev = [e for e in run.events if e["kind"] == "file_posted"]
            self.assertEqual(len(ev), 1)                                        # the event for the file is there
            self.assertTrue(ev[0]["detail"].endswith(f"the tracker did not read the file list: {cause}"), ev[0]["detail"])

    def test_not_active_period_makes_no_request(self):
        tracker.now = lambda: "2026-12-10T10:00:00Z"
        run, reqs, health = self.go()
        self.assertEqual(reqs, [])
        self.assertEqual([h[0] for h in health], ["ok", "ok"])
        self.assertTrue(health[0][1].startswith("not active (active 2026-12-28 to 2027-01-12)"))

    def test_code_of_the_handler(self):
        import inspect
        code = inspect.getsource(tracker.h_head)
        self.assertEqual(code.count("subprocess.run("), 2)                      # the HEAD request and the download, as before
        self.assertIn("if host in _host_stopped:", code)


class Round52L3RowsWithNoBillNumber(HandlerCase):
    """L3: one bill has more than one row, and a page shows the same rows with no bill number. One poll gives one line for
    the bill. Case (a): a different page shows the copies. Case (b): the same page shows the row and its copy."""

    @staticmethod
    def rows(n, bol):
        return [NEW_BILL[:3] + (f"AM-5901 OVAL BALL 280MM LOT {i}",) + NEW_BILL[4:6] + (bol,) for i in range(n)]

    def with_rows(self, slug, rows):
        doc = page(slug)
        for r in rows:
            doc = add_row(doc, *r)
        return doc

    def alerts(self, lines):
        return [l for l in lines if l.startswith("ALERT")]

    def test_case_a_a_second_page_shows_the_rows_with_no_bill_number(self):
        for n in (2, 5, 30):
            shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
            for slug in (ASF, IFS, IFSTW):
                self.answers[url_of(slug)] = page(slug)
            self.run_source(self.ik)
            self.run_source(self.ik)
            self.answers[url_of(ASF)] = self.with_rows(ASF, self.rows(n, NEW_BILL[6]))
            self.answers[url_of(IFS)] = self.with_rows(IFS, self.rows(n, ""))
            run, lines = self.run_source(self.ik)
            self.assertEqual(len(self.alerts(lines)), 1, (n, lines))            # one line for the bill, not n lines
            self.assertEqual([l for l in lines if l.startswith("NOTE")], [], n)
            self.assertIn("bill EGLV003601399999", self.alerts(lines)[0])
            self.assertIn("lane watch asf-global-llc and international-freight-services:", self.alerts(lines)[0])
            self.assertLessEqual(len(self.alerts(lines)[0]), tracker.LINE_MAX)
            self.assertEqual(len([e for e in run.events if e["kind"] == "lane_row"]), 1, n)
            run, lines = self.run_source(self.ik)                               # the next poll: nothing
            self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [], n)

    def test_case_b_one_page_shows_the_row_and_a_copy_with_no_bill_number(self):
        for first, second in ((NO_BILL, NEW_BILL), (NEW_BILL, NO_BILL)):        # the 2 sequences on the page
            shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
            for slug in (ASF, IFS, IFSTW):
                self.answers[url_of(slug)] = page(slug)
            self.run_source(self.ik)
            self.run_source(self.ik)
            self.answers[url_of(ASF)] = add_row(add_row(page(ASF), *first), *second)
            run, lines = self.run_source(self.ik)
            self.assertEqual(len(self.alerts(lines)), 1, lines)
            self.assertIn("bill EGLV003601399999", self.alerts(lines)[0])
            self.assertNotIn("bill (none)", self.alerts(lines)[0])
            run, lines = self.run_source(self.ik)
            self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [])

    def lane_flags(self, slug, rows, **k):
        return tracker.lane_check(slug, tracker.lane_parse(self.with_rows(slug, rows)), first_state(slug), PROF, "2026-12-11T10:00:00Z", **k)[1]

    def test_join_function(self):
        a = self.lane_flags(ASF, self.rows(5, NEW_BILL[6]))
        b = self.lane_flags(IFS, self.rows(5, ""))
        self.assertEqual((levels(a), levels(b)), (["ALERT"], ["ALERT"] * 5))    # a page with no bill number gives one line for each row
        for reads in ([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}],
                      [{"slug": IFS, "url": url_of(IFS), "flags": b}, {"slug": ASF, "url": url_of(ASF), "flags": a}]):
            out = tracker.lane_join(reads)
            self.assertEqual(len(out), 1)
            self.assertIn("bill EGLV003601399999", out[0][1]["title"])
            self.assertEqual(out[0][1]["level"], "ALERT")

    def test_rows_that_are_not_rows_of_the_bill_keep_their_lines(self):
        a = self.lane_flags(ASF, self.rows(3, NEW_BILL[6]))
        other = [NEW_BILL[:3] + ("AM-5901 OVAL BALL 300MM",) + NEW_BILL[4:6] + ("",), NEW_BILL[:3] + ("KK-AM6100 BALL",) + NEW_BILL[4:6] + ("",)]
        b = self.lane_flags(IFS, self.rows(3, "") + other)
        out = tracker.lane_join([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}])
        self.assertEqual(len(out), 3)                                           # the bill, and the 2 rows with a different content
        self.assertEqual(sorted("bill EGLV003601399999" in f["title"] for u, f in out), [False, False, True])
        # a second bill with the same rows is a second bill
        c = self.lane_flags(IFS, self.rows(3, "ONEYTPEG00000001"))
        out = tracker.lane_join([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": c}])
        self.assertEqual(len(out), 2)
        # rows with no bill number and no bill with their content: the lines stay as before
        out = tracker.lane_join([{"slug": IFS, "url": url_of(IFS), "flags": self.lane_flags(IFS, self.rows(3, ""))}])
        self.assertEqual(len(out), 3)
        self.assertEqual(tracker.lane_join([]), [])

    def test_join_of_30_rows_is_fast(self):
        import time
        a = self.lane_flags(ASF, self.rows(30, NEW_BILL[6]))
        b = self.lane_flags(IFS, self.rows(30, ""))
        t0 = time.perf_counter()
        out = tracker.lane_join([{"slug": ASF, "url": url_of(ASF), "flags": a}, {"slug": IFS, "url": url_of(IFS), "flags": b}])
        self.assertLess(time.perf_counter() - t0, 2.0)
        self.assertEqual(len(out), 1)


class Round52L4L5Texts(unittest.TestCase):
    def test_l4_one_row_agrees_and_2_rows_agree(self):
        row = ("2026-12-08", "INTERNATIONAL FREIGHT SERVICES", "ASF GLOBAL LLC", "AM-5901 BIOCORE 150MM", "Kao Hsiung, China", "Los Angeles, California")
        st, flags = poll(IFS, add_row(page(IFS), *row, "ONEYTPEG90000001"), {})
        self.assertIn("1 row agrees with lane rule 1 or lane rule 2", flags[0]["title"])
        self.assertNotIn("1 rows", flags[0]["title"])
        st, flags = poll(IFS, add_row(add_row(page(IFS), *row, "ONEYTPEG90000001"), *row, "ONEYTPEG90000002"), {})
        self.assertIn("2 rows agree with lane rule 1 or lane rule 2", flags[0]["title"])
        self.assertNotIn("rows agrees", flags[0]["title"])
        self.assertNotIn("1 rows agree", (REPO / "tracker.py").read_text(encoding="utf-8"))

    def test_l5_a_long_old_value_gives_a_short_line(self):
        for field, val in (("grams", "A" * 20000), ("grams", "9" * 5000), ("grams", 10 ** 4000), ("barcode", "B" * 20000), ("title", "T" * 20000),
                           ("image_id", "I" * 20000), ("sku", "S" * 20000), ("price", "P" * 20000), ("weight", "W" * 20000), ("option1", "O" * 20000)):
            new = flat_now()
            old = dict(new)
            old[f"product.variants[0].{field}"] = val
            for a, b in ((old, new), (new, old)):                               # the long value is the old value, then the new value
                flags = tracker.product_check(a, b)
                for f in flags:
                    self.assertLessEqual(len(f["title"]), 600, (field, f["title"][:200]))
                    self.assertLessEqual(len(f["detail"]), 1500, (field, f["detail"][:200]))
                    self.assertNotIn(str(val)[:200], f["title"])
                    self.assertNotIn(str(val)[:200], f["detail"])
        new = flat_now()
        old = dict(new)
        old["product.variants[0].grams"] = "A" * 20000
        flags = tracker.product_check(old, new)
        self.assertEqual([f["kind"] for f in flags], ["product_weight"])
        self.assertIn("old value " + "A" * 57 + "... g, new value", flags[0]["title"])      # the old value is cut to 60 characters
        old["product.variants[0].grams"] = 4990                                 # a normal value stays as it is
        self.assertIn("old value 4990 g, new value", tracker.product_check(old, new)[0]["title"])
        self.assertIn("new value 4990 g.", tracker.product_check(new, old)[0]["title"])


class Round52L6BotCheckTest(unittest.TestCase):
    """L6: the bot check test collapses white space before the marker test. In the wide test the word "captcha" does not
    count if it is only in the address of a src or href attribute."""

    @staticmethod
    def both(body):
        return tracker.bot_check_page(body), tracker.bot_check_page(body, wide=True)

    def test_marker_with_a_line_break_or_more_spaces(self):
        for body in (b"<html><head><title>Access\nDenied</title></head><body><p>x</p></body></html>",
                     b"<html><head><title>Access \t  Denied</title></head><body><p>x</p></body></html>",
                     b"<html><head><title>Access\r\nDenied</title></head><body><p>x</p></body></html>",
                     b"<html><head><title>Just a\nmoment...</title></head><body></body></html>",
                     b"<html><head><title>Attention\n   Required! | Cloudflare</title></head><body></body></html>"):
            self.assertEqual(self.both(body), (True, True), body[:60])
            self.assertEqual(self.both(re.sub(rb"\s+", b" ", body)), (True, True), body[:60])      # the form with one space gives the same answer
        for body in (b"<html><body><h1>Access\r\nDenied</h1></body></html>", b"<html><body><p>Access\ndenied. Block list.</p></body></html>",
                     b"<html><body><p>Access   denied.</p></body></html>"):
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:60])
            self.assertEqual(tracker.bot_check_page(body), tracker.bot_check_page(re.sub(rb"\s+", b" ", body)), body[:60])

    def test_captcha_only_in_an_address_does_not_count_in_the_wide_test(self):
        for body in (b"<html><head><title>Contact</title><script src='https://www.google.com/recaptcha/api.js'></script></head><body><p>Write to us.</p></body></html>",
                     b'<html><head><title>Contact</title><script src="https://js.hcaptcha.com/1/api.js" async defer></script></head><body><p>Write to us.</p></body></html>',
                     b'<html><head><link rel="preconnect" href="https://www.recaptcha.net"></head><body><p>Write to us.</p></body></html>',
                     b"<html><body><img src='/captcha/image.png'><p>x</p></body></html>",
                     b"<html><body><a href=/captcha/help>help</a><script SRC = 'https://x.example/captcha.js'></script><p>x</p></body></html>",
                     b"<html><body><script\nsrc=\"https://www.gstatic.com/recaptcha/releases/x/recaptcha__en.js\"></script><p>x</p></body></html>"):
            self.assertEqual(self.both(body), (False, False), body[:80])

    def test_captcha_in_a_different_part_counts_in_the_wide_test(self):
        for body in (b"<html><head><title>Security check</title></head><body><div class='g-recaptcha' data-sitekey='x'></div></body></html>",
                     b"<html><body><div id='captcha-box'></div></body></html>",
                     b"<html><body><p>Solve the CAPTCHA to continue.</p></body></html>",
                     b"<html><head><title>Captcha</title></head><body></body></html>",
                     b"<html><body><script>var captcha = 1;</script><p>x</p></body></html>",
                     b"<html><body><script src='https://www.google.com/recaptcha/api.js'></script><div class='g-recaptcha'></div></body></html>",
                     b"<html><body><form action='/captcha/check'><p>x</p></form></body></html>",
                     b"<html><body><iframe data-src='https://x.example/captcha'></iframe></body></html>",       # not a src attribute
                     b"<html><body><div data-href='/captcha'></div></body></html>"):
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:80])
        for body in Round51Pass3BotCheckOnStrictHosts.WEAK + tuple(Round51Pass2BotCheckPage.CHECK):
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:60])                    # the pages of the tests of round 51 stay
        for body in (b"", b"captcha", b"<p>captcha</p>", b"<html><body>good page</body></html>", b"<html><body><p>captcha</p></body></html>" + b" " * 20000):
            self.assertFalse(tracker.bot_check_page(body, wide=True), body[:60])

    def test_other_markers_in_an_address_count_as_before(self):
        for m in tracker.BLOCK_MARKERS:
            if m != "captcha":
                body = b"<html><body><p>" + m.encode() + b"</p></body></html>"
                self.assertTrue(tracker.bot_check_page(body, wide=True), m)

    def test_no_saved_page_is_a_bot_check_page(self):
        files = sorted(PAGES.glob("*.html")) + sorted(BLAST_DIR.glob("*.html")) + sorted((BLAST_DIR / "blasts").glob("*.html"))
        self.assertGreaterEqual(len(files), 14 + 1 + 18)
        for f in files:
            raw = f.read_bytes()
            self.assertEqual(self.both(raw), (False, False), f.name)
            self.assertEqual(self.both(raw[:19000] + b"</body></html>" if b"<html" in raw[:19000].lower() else raw), (False, False), f.name)

    def test_time_of_the_test(self):
        import time
        for body in (b"<html>" + b"<a href='" * 2000, b"<html>" + b"src=" * 4000, b"<html>" + b" \n" * 9000, b"<html>" + b"href = \"" * 2000 + b"captcha"):
            t0 = time.perf_counter()
            for wide in (False, True):
                tracker.bot_check_page(body[:19999], wide=wide)
            self.assertLess(time.perf_counter() - t0, 1.0, body[:30])


# ---------------------------------------------------------------- round 52, pass 2: the defects of the verifier
def archive_raw(doc: str, html_text: str) -> str:
    """The archive page with this HTML text before the first email link."""
    i = doc.index(f'<p><a href="https://{INFO}/')
    return doc[:i] + html_text + doc[i:]


def page_of(body: str, title: str = "Team Blast: test", end: bool = True) -> bytes:
    """A built email page of more than 20,000 bytes (it is not a bot check page)."""
    return (f"<!doctype html><html><head><title>{title}</title><style>.x{{color:red}}</style></head><body>{body}<div>"
            + "<p>Filler line of the email.</p>" * 900 + "</div>" + ("</body></html>" if end else "")).encode("utf-8")


class Round52Pass2Links(Round52BlastCase):
    """Defects 1 and 3: the address is the full value of the href attribute of a link. The tracker cuts no value, and it
    reads no address from a comment, a text field, a different attribute or the value of a different attribute."""
    CUT = ('<a href="https://info.firstinspires.org/frc-blast-x\'s-extra/deep/path">x</a>',
           "<a href='https://info.firstinspires.org/frc-blast-y\"evil/deep?a=b'>x</a>",
           '<a href="https://info.firstinspires.org/frc-blast-z\'">x</a>')
    NOT_A_LINK = ('<!-- <a href="https://info.firstinspires.org/in-a-comment">x</a> -->',
                  '<!--> --><!-- <a href="https://info.firstinspires.org/in-comment-2">x</a> -->',
                  '<textarea><a href="https://info.firstinspires.org/in-a-textarea">x</a></textarea>',
                  '<TEXTAREA rows="2"><a href="https://info.firstinspires.org/in-textarea-2">x</a>',
                  '<a data-href="https://info.firstinspires.org/in-data-href" href="https://www.firstinspires.org/x">x</a>',
                  '<a data-href="https://info.firstinspires.org/in-data-href-2">x</a>',
                  '<a xhref="https://info.firstinspires.org/in-xhref">x</a>',
                  '<a title="href=\'https://info.firstinspires.org/in-a-title\'" href="/x">x</a>',
                  '<a title=x"href=\'https://info.firstinspires.org/in-a-value\'">x</a>',
                  '<a href="/first" href="https://info.firstinspires.org/second-href">x</a>',
                  '<script>var a = \'<a href="https://info.firstinspires.org/in-a-script">\';</script>',
                  '<title><a href="https://info.firstinspires.org/in-the-title">x</a></title>',
                  '<p>href="https://info.firstinspires.org/in-a-text"</p>',
                  '<span href="https://info.firstinspires.org/in-a-span">x</span>',
                  '<area href="https://info.firstinspires.org/in-an-area">',
                  '<a href=https://info.firstinspires.org/no-quotes>x</a>',
                  '<a href="https://info.firstinspires.org/frc- blast">x</a>',
                  '<a href="https://info.firstinspires.org/frc-\nblast">x</a>',
                  '<a href="https://info.firstinspires.org/frc-\tblast">x</a>',
                  '<a href="https://info.firstinspires.org/frc-&#10;blast">x</a>',
                  '<a href="https://info.firstinspires.org\\frc-blast">x</a>',
                  '<a href="https://info.firstinspires.org/frc-blast/">x</a>',
                  '<a "x href="https://info.firstinspires.org/odd-quote">x</a>',
                  '<a href="HTTPS://info.firstinspires.org/upper-case">x</a>',
                  '<a href="https:&#47;&#47;info.firstinspires.org/with-references">x</a>',
                  '<a href="https://info.firstinspires.org/frc&#45;blast">x</a>',
                  '<a href="https://INFO.firstinspires.org/upper-host">x</a>')

    def test_a_value_with_a_second_quote_sign_gives_no_address(self):
        for h in self.CUT:
            self.assertEqual(tracker.blast_links(h), [], h)
            self.assertEqual(tracker.blast_links("<html><body><p>" + h + "</p></body></html>"), [], h)

    def test_a_cut_value_gives_no_request(self):
        self.poll()
        self.archive = archive_raw(blast_archive(), "".join(f"<p>{h}</p>\n" for h in self.CUT))
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL])                               # no request for a part of a value
            self.assertEqual(lines, [])
            self.assertEqual(self.health(run)[0], "ok")
        self.assertEqual(len(self.state()["links"]), 40)

    def test_an_address_that_is_not_a_link_gives_no_address(self):
        for h in self.NOT_A_LINK:
            self.assertEqual(tracker.blast_links("<html><body>" + h + "</body></html>"), [], h)
        doc = ("<html><body>" + "\n".join(h for h in self.NOT_A_LINK if "TEXTAREA" not in h)       # that text field has no end: it takes the rest of the page
               + '\n<a class="b" href="https://info.firstinspires.org/real-link?hsLang=en" rel="noopener">x</a></body></html>')
        self.assertEqual(tracker.blast_links(doc), [email_url("real-link")])

    def test_an_address_that_is_not_a_link_gives_no_request(self):
        self.poll()
        self.archive = archive_raw(blast_archive(), "".join(f"<p>{h}</p>\n" for h in self.NOT_A_LINK if "TEXTAREA" not in h))
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        self.assertEqual(len(self.state()["links"]), 40)

    def test_forms_of_a_real_link(self):
        for h, name in (('<a href="https://info.firstinspires.org/frc-blast-1">x</a>', "frc-blast-1"),
                        ("<a href='https://info.firstinspires.org/frc-blast-2?hsLang=en'>x</a>", "frc-blast-2"),
                        ('<A CLASS="c" HREF = "https://info.firstinspires.org/frc-blast-3#top" target="_blank">x</A>', "frc-blast-3"),
                        ('<a\n  rel="noopener"\n  href="https://info.firstinspires.org/frc-blast-4?a=1&amp;b=2"\n>x</a>', "frc-blast-4"),
                        ('<a title="a b" data-href="/x" href="https://info.firstinspires.org/frc-blast-5">x</a>', "frc-blast-5"),
                        ('<a href=" https://info.firstinspires.org/frc-blast-6 ">x</a>', "frc-blast-6")):
            self.assertEqual(tracker.blast_links("<p>" + h + "</p>"), [email_url(name)], h)
        self.assertEqual(len(tracker.blast_links(blast_archive())), 40)         # the saved page gives the same 40 links

    def test_address_function_removes_nothing_from_the_middle_of_a_value(self):
        for h in ("https://info.firstinspires.org/frc-\nblast", "https://info.firstinspires.org/frc-\tblast", "https://info.firstinspires.org/frc-\rblast",
                  "https://info.firstinspires.org/frc blast", "https://info.firstinspires.org/frc-blast\x00", "https://info.firstinspires.org/frc-&#9;blast",
                  "https://info.firstinspires.org\\frc-blast", "https://info.firstinspires.org/frc-blast'", 'https://info.firstinspires.org/frc-blast"',
                  "https://info.firstinspires.org/frc-blast's-extra/deep/path", "ht\ntps://info.firstinspires.org/frc-blast"):
            self.assertEqual(tracker.blast_address(h), "", repr(h))
        self.assertEqual(tracker.blast_address(" https://info.firstinspires.org/frc-blast-12-3-26?hsLang=en\n"), email_url("frc-blast-12-3-26"))
        self.assertEqual(tracker.blast_address("https://info.firstinspires.org/frc-blast-12-3-26?a=1&amp;b=2#top"), email_url("frc-blast-12-3-26"))
        for u in tracker.blast_links(blast_archive()):                          # each result is the start of a value of the page, as the page has it
            self.assertIn(f'href="{u}?', blast_archive())


class Round52Pass2Time(Round52BlastCase):
    """Defect 2: the time of the link search and of the text functions is linear in the length of the page."""
    N = 200000
    LIMIT = 5.0             # seconds. The patterns of pass 1 used 30 seconds or more for these inputs.

    def rep(self, part):
        return (part * (self.N // len(part) + 1))[:self.N]

    def timed(self, fn, *a):
        import time
        t0 = time.perf_counter()
        fn(*a)
        return time.perf_counter() - t0

    def test_link_search_on_a_run_of_script_or_style_tags(self):
        for part in ("<script>", "<style>", "<svg ", "<script", "<textarea>", "<!--", "<a ", '<a href="', "<a x=", '<a "x" '):
            self.assertLess(self.timed(tracker.blast_links, self.rep(part)), self.LIMIT, part)

    def test_email_check_on_a_run_of_title_tags(self):
        for part in ("<title>", "<title", "<title>x</title", '<b a="', "<b a ", "a<b>", "<p x='"):
            doc = "<html><head>" + self.rep(part) + "</head><body><p>text</p></body></html>"
            self.assertLess(self.timed(tracker.blast_check, doc, PROF), self.LIMIT, part)
        self.assertEqual(tracker.blast_check("<html><head>" + self.rep("<title>") + "</head><body><p>text</p></body></html>", PROF)["title"], "(no title)")

    def test_many_different_note_sentences(self):
        doc = " ".join(f"Valve {i}." for i in range(self.N // 12))
        self.assertLess(self.timed(tracker.blast_check, doc, PROF), self.LIMIT)
        self.assertGreater(len(tracker.blast_check(doc, PROF)["notes"]), 16000)             # each sentence one time

    def test_handler_with_a_hostile_archive_page_and_a_hostile_email(self):
        import time
        self.poll()
        for part in ("<script>", "<style>"):
            self.archive = "<html><head><title>Team Blast archive</title></head><body>" + self.rep(part) + "</body></html>"
            t0 = time.perf_counter()
            run, lines, reqs = self.poll()
            self.assertLess(time.perf_counter() - t0, self.LIMIT, part)
            self.assertEqual(reqs, [ARCHIVE_URL])
            self.assertEqual(self.health(run)[0], "error")                      # no email link on the page
        self.archive = archive_with(blast_archive(), [email_url("slow-mail")])
        self.site[email_url("slow-mail")] = ("<html><head>" + self.rep("<title>") + "</head><body><p>text</p></body></html>").encode()
        t0 = time.perf_counter()
        run, lines, reqs = self.poll()
        self.assertLess(time.perf_counter() - t0, self.LIMIT)
        self.assertEqual(self.info(reqs), [email_url("slow-mail")])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("NOTE blast watch: the tracker read the email '(no title)' (https://info.firstinspires.org/slow-mail)."))

    def test_title_function(self):
        self.assertEqual(tracker.blast_title("<html><head><title>Team Blast: December 3, 2027</title></head>"), "Team Blast: December 3, 2027")
        self.assertEqual(tracker.blast_title("<HTML><TITLE lang='en'>\n A &amp; B \n</TITLE>"), "A & B")
        self.assertEqual(tracker.blast_title("<title>no end"), "")
        self.assertEqual(tracker.blast_title("<title>" + "x" * 3000 + "</title>"), "x" * tracker.VALUE_MAX)
        self.assertEqual(tracker.blast_title("x" * 60000 + "<title>late</title>"), "")
        self.assertEqual(len(tracker.blast_title("<title>" + "T" * 1500 + "</title>")), tracker.VALUE_MAX)
        for doc in (None, "", 0, "<title", "<title>", "</title>"):
            self.assertEqual(tracker.blast_title(doc), "")
        for name in TOP5:                                                       # the same title as the title function of the other checks
            doc = blast_email(name).decode("utf-8", "replace")
            self.assertEqual(tracker.blast_title(doc), tracker.page_title(doc))


class Round52Pass2Words(Round52BlastCase):
    """Defect 4: tags in a word, tags between 2 words with no space, an attribute value with a ">" sign, and a cut text."""

    def words(self, body):
        return tracker.blast_check(page_of(body).decode("utf-8"), PROF)

    def test_a_tag_between_2_words_with_no_space(self):
        res = self.words("<p>Use the hand<b>pump</b> now.</p>")
        self.assertEqual((res["words"], res["alert"]), (["pump"], [(["pump"], "Use the hand pump now.")]))
        res = self.words("<p>one <span>needle</span><span>pump</span> two</p>")
        self.assertEqual((res["words"], res["alert"]), (["needle", "pump"], [(["needle", "pump"], "one needle pump two")]))
        self.assertIn("Use the handpump now.", self.words("<p>Use the hand<b>pump</b> now.</p>")["text"])     # the stored text is the text of a browser

    def test_a_tag_or_a_comment_in_a_word(self):
        for body, word, sentence in (("<p>A PU<b>MP</b> is in the kit.</p>", "pump", "A PUMP is in the kit."),
                                     ("<p>A p<b>UMP</b> is in the kit.</p>", "pump", "A pUMP is in the kit."),
                                     ("<p>A pu<!-- x -->mp is in the kit.</p>", "pump", "A pump is in the kit."),
                                     ("<p>A pu<!---->mp is in the kit.</p>", "pump", "A pump is in the kit."),
                                     ("<p>Check the in<b>flation</b> now.</p>", "inflation", "Check the inflation now."),
                                     ("<p>Check the IN<span>FLAT</span><i>ION</i> now.</p>", "inflation", "Check the INFLATION now."),
                                     ("<p>An in<span style='x'>flat</span>able element.</p>", "inflatable", "An inflatable element."),
                                     ("<p>Check the infla&shy;<b>tion</b> now.</p>", "inflation", "Check the inflation now."),
                                     ("<p>The N<b>EEDLE</b> is new.</p>", "needle", "The NEEDLE is new.")):
            res = self.words(body)
            self.assertEqual((res["words"], res["alert"]), ([word], [([word], sentence)]), body)

    def test_part_number_with_a_tag_in_it(self):
        self.assertEqual(self.words("<p>The part is AM<b>5901</b> now.</p>")["words"], ["AM 5901"])       # one word: not "AM 5901" and "AM5901"
        self.assertEqual(self.words("<p>The part is AM-<b>5901</b> now.</p>")["words"], ["AM- 5901"])
        self.assertEqual(self.words("<p>The part is A<b>M</b>5901 now.</p>")["words"], ["AM5901"])       # only the joined form has the number
        self.assertEqual(self.words("<p>The game piece is a RUG<i>BY</i> ball.</p>")["words"], ["RUGBY"])
        self.assertEqual(self.words("<p>The game is BIO<b>CORE</b> now.</p>")["words"], [])        # the game name alone is not an alert word

    def test_words_that_are_not_alert_words(self):
        for body in ("<p>We are pumped for the season.</p>", "<p>Bring a pumpkin.</p>", "<p>Use the handpump now.</p>", "<p>Needless to say.</p>",
                     "<p>We are <b>pumped</b> for the season.</p>", "<p>We are <b>pumped</b><i>!</i></p>",
                     "<p><a href='/x' title='more > pump'>link</a> Nothing.</p>", '<p><img src="/a.png" alt="a > needle"> Nothing.</p>',
                     "<p><a title=\"pump\" href='/inflation'>link</a> Nothing.</p>", "<p>Nothing.<!-- pump --></p>", "<p>Nothing.</p><script>var pump = 1;</script>"):
            self.assertEqual(self.words(body)["words"], [], body)

    def test_a_quote_with_no_end_takes_no_visible_word(self):
        self.assertEqual(self.words('<p><a href="/x>link</a> The pump is here.</p><p class="a">end</p>')["words"], ["pump"])
        self.assertEqual(self.words("<p>If a<b then use the pump now.</p>")["words"], ["pump"])
        self.assertEqual(self.words("<p>Use a size < 5 needle now.</p>")["words"], ["needle"])
        self.assertEqual(self.words("<p>one <!-->pump<p>two</p>")["words"], ["pump"])             # "<!-->" is an empty comment

    def test_a_word_with_a_hyphen_is_a_full_word(self):
        """Decision of pass 2: a hyphen before or after an alert word keeps the ALERT. A wrong ALERT is better than no ALERT."""
        for body, word in (("<p>Use the hand-pump now.</p>", "pump"), ("<p>Please re-inflate the ball.</p>", "inflate"),
                           ("<p>A needle-less valve.</p>", "needle"), ("<p>The fee is inflation-adjusted.</p>", "inflation")):
            self.assertEqual(self.words(body)["words"], [word], body)

    def test_a_tag_after_an_alert_word_and_letters_after_the_tag_give_an_alert(self):
        """The form with a space between the 2 parts has the word. The owner sees the sentence in that form."""
        res = self.words("<p>We are <b>pump</b>ed.</p>")
        self.assertEqual((res["words"], res["alert"]), (["pump"], [(["pump"], "We are pump ed.")]))

    def test_cut_text_is_named_in_the_line(self):
        doc = page_of("<p>" + "word " * 60000 + "</p><p>The needle is after 200,000 characters.</p>").decode()
        res = tracker.blast_check(doc, PROF)
        self.assertEqual((res["words"], res["cut"], len(res["text"])), ([], True, tracker.BLAST_TEXT_MAX))
        level, text, detail = tracker.blast_line(email_url("abc"), res)
        self.assertEqual(level, "NOTE")
        self.assertTrue(text.endswith("It has no alert word. No sentence has a note word. The tracker read only the first 200,000 characters."), text[-200:])
        res = tracker.blast_check("<html><body><p>The pump.</p>" + "x" * tracker.BLAST_DOC_MAX + "</body></html>", PROF)
        self.assertEqual((res["words"], res["cut"]), (["pump"], True))
        self.assertIn(" The tracker read only the first 200,000 characters.", tracker.blast_line(email_url("abc"), res)[1])
        res = tracker.blast_check(blast_email(NEWEST).decode("utf-8", "replace"), PROF)
        self.assertIs(res["cut"], False)
        self.assertNotIn("read only the first", tracker.blast_line(email_url(NEWEST), res)[1])

    def test_handler_line_for_a_joined_word_and_for_a_cut_text(self):
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url("frc-joined"), email_url("frc-long")])
        self.site[email_url("frc-joined")] = page_of("<p>The kit has a hand<b>pump</b> and an IN<b>FLATION</b> needle.</p>")
        self.site[email_url("frc-long")] = page_of("<p>" + "word " * 60000 + "</p><p>The needle is late.</p>")
        run, lines, reqs = self.poll()
        self.assertEqual(len(self.info(reqs)), 2)
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-joined) has 3 alert words: needle, inflation, pump. "
                                 "Sentence: [needle, inflation, pump] The kit has a handpump and an IN FLATION needle.",
                                 "NOTE blast watch: the tracker read the email 'Team Blast: test' (https://info.firstinspires.org/frc-long). It has no alert word. "
                                 "No sentence has a note word. The tracker read only the first 200,000 characters."])

    def test_marks_of_the_text_function_are_not_in_the_text(self):
        for doc in ("<p>pu\x01mp and \x02 hand<b>pump</b></p>", "<p>pu&#1;mp &#2; &#x01; a<b>b</b>c</p>", "a\x01b\x02c"):
            for text in (tracker.blast_text(doc), tracker.blast_check(doc, PROF)["text"], tracker.blast_plain(tracker.blast_marked(doc)[0])):
                self.assertNotIn("\x01", text)
                self.assertNotIn("\x02", text)
        self.assertEqual(tracker.blast_text("<p>pu\x01mp</p>"), "pump")         # a control character in a word is not a space
        self.assertEqual(tracker.blast_text("<p>V<span>eteran</span> and FIRST<sup>&reg;</sup> Robotics, <b>S</b>ystemcore, A<i>B</i></p>"),
                         "Veteran and FIRST \xae Robotics, Systemcore, A B")


class Round52Pass2PartReadAndStoppedLink(Round52BlastCase):
    """Defect 7: an email page with no end mark is read one more time in the next run. A stopped link is in the health text."""
    NAME = "frc-cut-mail"

    def start(self, page_bytes):
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url(self.NAME)])
        self.site[email_url(self.NAME)] = page_bytes

    def test_page_with_no_end_mark_then_the_full_page(self):
        self.start(page_of("<p>Start of the email.</p>", end=False))
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(self.NAME)])
        self.assertEqual(lines, ["NOTE blast watch: the tracker read the email 'Team Blast: test' (https://info.firstinspires.org/frc-cut-mail). It has no alert word. "
                                 "No sentence has a note word. The page has no end mark (</html>): the text can be a part of the email. "
                                 "The next run reads the email again."])
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["part"], e["tries"], e["last"]), ("part", 1, 0, "the page had no end mark (</html>)"))
        self.assertEqual(self.health(run)[0], "ok")
        self.assertRegex(self.health(run)[1], r"blast watch: 1 new email read, 0 wait; PAGE WITH NO END MARK \(the text can be a part of the email\): frc-cut-mail$")
        report = "\n".join(tracker.blast_lines(self.cfg))
        self.assertIn("read in part (the page had no end mark), the next run reads it again", report)
        self.assertIn("Links that wait for a read: <https://info.firstinspires.org/frc-cut-mail>.", report)
        self.site[email_url(self.NAME)] = page_of("<p>Start of the email.</p><p>The pump is at the end.</p>")
        run, lines, reqs = self.poll()                                          # the second read: 1 request, 1 line
        self.assertEqual(reqs, [ARCHIVE_URL, email_url(self.NAME)])
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-cut-mail) has 1 alert word: pump. "
                                 "Sentence: [pump] The pump is at the end. This is the second read of the email: the page of the first read had no end mark."])
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["part"], e["words"], e["last"]), ("read", 0, ["pump"], ""))
        self.assertNotIn("no end mark", "\n".join(tracker.blast_lines(self.cfg)))   # the second read had the full page
        self.assertRegex(self.health(run)[1], r"blast watch: 1 new email read, 0 wait$")
        for _ in range(2):                                                      # no third read
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_page_with_no_end_mark_in_2_reads(self):
        self.start(page_of("<p>The needle is in the kit.</p>", end=False))
        run, lines, reqs = self.poll()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-cut-mail) has 1 alert word: needle."))
        self.assertTrue(lines[0].endswith("The page has no end mark (</html>): the text can be a part of the email. The next run reads the email again."))
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(self.NAME)])
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].endswith("The page has no end mark (</html>) in 2 reads: the text can be a part of the email. The tracker does not read it again. "
                                          "A person must read the email."), lines[0])
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["part"], e["last"]), ("read", 2, "the page had no end mark (</html>) in 2 reads"))
        self.assertRegex(self.health(run)[1], r"PAGE WITH NO END MARK \(the text can be a part of the email\): frc-cut-mail \(2 reads, no more read\)$")
        self.assertIn("read (the page had no end mark: the text can be a part of the email)", "\n".join(tracker.blast_lines(self.cfg)))
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
            self.assertRegex(self.health(run)[1], r"blast watch: 0 new emails read, 0 wait$")

    def test_new_links_come_before_a_second_read_and_the_limit_stays(self):
        self.start(page_of("<p>Start.</p>", end=False))
        self.poll()                                                             # the first read of the page with no end mark
        names = ["frc-new-a", "frc-new-b", "frc-new-c"]
        self.archive = archive_with(self.archive, [email_url(n) for n in names])
        for n in names:
            self.site[email_url(n)] = page_of(f"<p>Email {n}.</p>")
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-new-a"), email_url("frc-new-b")])       # 2 requests at most
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-new-c"), email_url(self.NAME)])
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL])
        self.assertEqual({self.state()["links"][email_url(n)]["status"] for n in names + [self.NAME]}, {"read"})

    def test_second_read_fails_and_the_link_leaves_the_page(self):
        self.start(page_of("<p>The bladder is new.</p>", end=False))
        self.poll()
        self.site[email_url(self.NAME)] = 403
        run, lines, reqs = self.poll()                                          # the second read gets HTTP 403: one try
        self.assertEqual(self.info(reqs), [email_url(self.NAME)])
        self.assertEqual(self.health(run)[0], "error")
        self.assertIn("EMAIL NOT READ: frc-cut-mail (second read): HTTP 403", self.health(run)[1])
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["tries"], e["words"]), ("part", 1, ["bladder"]))
        self.archive = blast_archive()                                          # the link leaves the page: no more request for it
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["part"], e["words"]), ("read", 1, ["bladder"]))

    def test_stopped_link_is_in_the_health_text(self):
        self.start(404)
        for i in range(tracker.BLAST_MAX_TRIES):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.NAME)])
        self.assertEqual(self.state()["links"][email_url(self.NAME)]["status"], "stopped")
        self.assertEqual(self.health(run)[0], "error")
        # round 53 (M4): the stopped links come before the causes
        self.assertRegex(self.health(run)[1], r"blast watch: 0 new emails read, 0 wait; 1 STOPPED LINK \(not read, a person must read\): frc-cut-mail; "
                                              r"EMAIL NOT READ: frc-cut-mail: HTTP 404$")
        self.site[email_url(self.NAME)] = page_of("<p>The pump.</p>")           # the email is there later: the design makes no more request
        for _ in range(3):
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
            self.assertEqual(self.health(run)[0], "ok")
            self.assertRegex(self.health(run)[1], r"blast watch: 0 new emails read, 0 wait; 1 STOPPED LINK \(not read, a person must read\): frc-cut-mail$")
            self.assertLessEqual(len(self.health(run)[1]), 300)

    def test_state_with_a_wrong_part_count_is_repaired(self):
        self.poll()
        st = self.state()
        st["links"][email_url(NEWEST)]["part"] = "x"
        (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(st))
        run, lines, reqs = self.poll()
        self.assertEqual(reqs, [ARCHIVE_URL])                                   # an entry with a wrong form gets no request
        self.assertEqual(lines, ["NOTE blast watch: the stored state had a wrong form (links). The tracker repaired it."])
        self.assertEqual(self.state()["links"][email_url(NEWEST)]["part"], 0)
        st = self.state()                                                       # a state file of pass 1 has no part count: it is not a wrong form
        for e in st["links"].values():
            del e["part"]
        (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(st))
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        self.assertEqual({e["part"] for e in self.state()["links"].values()}, {0})


class Round52Pass2StateFileNotWritten(Round52BlastCase):
    """Defect 8: a fault of the state file does not stop the line of an email."""

    def test_line_comes_when_the_state_file_is_not_written(self):
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url("frc-no-save")])
        self.site[email_url("frc-no-save")] = page_of("<p>The pump is in the kit.</p>")
        real, fail = tracker.save_state, [True]

        def save(sid, st):
            if sid == "blast_watch" and fail[0]:
                raise OSError(28, "No space left on device")
            return real(sid, st)
        tracker.save_state = save
        try:
            line = ("ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-no-save) has 1 alert word: pump. "
                    "Sentence: [pump] The pump is in the kit.")
            for _ in range(2):                                                  # the state is not stored: each poll reads the email again
                run, lines, reqs = self.poll()
                self.assertEqual(reqs, [ARCHIVE_URL, email_url("frc-no-save")])            # inside the limit of 2 requests
                self.assertEqual(lines, [line])
                status, note = self.health(run)
                self.assertEqual(status, "error")
                self.assertRegex(note, r"^\d+ lines; BLAST STATE NOT SAVED \(OSError\): the next run can read an email again; blast watch: 1 new email read, 0 wait$")
                self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("blast")], ["blast_email"])
            fail[0] = False
            run, lines, reqs = self.poll()                                      # the save works again
            self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL, email_url("frc-no-save")], [line], "ok"))
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))
        finally:
            tracker.save_state = real

    def test_first_read_when_the_state_file_is_not_written(self):
        real = tracker.save_state

        def save(sid, st):
            if sid == "blast_watch":
                raise OSError(30, "Read-only file system")
            return real(sid, st)
        tracker.save_state = save
        try:
            for _ in range(2):
                run, lines, reqs = self.poll()
                self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])        # 1 request, as in each first read
                self.assertEqual(lines, [Round52BlastWatch.FIRST_LINE])
                self.assertEqual(self.health(run)[0], "error")
                self.assertIn("BLAST STATE NOT SAVED (OSError)", self.health(run)[1])
        finally:
            tracker.save_state = real


class Round52Pass2RowsOfABillOfAnEarlierPoll(HandlerCase):
    """Defect 5 (L3, case c): a page showed a bill with n rows in an earlier poll. A different page shows the same rows with
    no bill number in a later poll: one NOTE, not n lines."""
    rows = staticmethod(Round52L3RowsWithNoBillNumber.rows)
    with_rows = Round52L3RowsWithNoBillNumber.with_rows
    alerts = Round52L3RowsWithNoBillNumber.alerts

    def case_c(self, n):
        shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
        for slug in (ASF, IFS, IFSTW):
            self.answers[url_of(slug)] = page(slug)
        self.run_source(self.ik)
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = self.with_rows(ASF, self.rows(n, NEW_BILL[6]))
        run, lines = self.run_source(self.ik)                                   # poll 3: the bill on page A
        self.assertEqual(len(self.alerts(lines)), 1, n)
        self.answers[url_of(IFS)] = self.with_rows(IFS, self.rows(n, ""))
        return self.run_source(self.ik)                                         # poll 4: the rows with no bill number on page B

    def test_case_c_gives_one_note(self):
        for n in (2, 5, 20):
            run, lines = self.case_c(n)
            self.assertEqual(self.alerts(lines), [], n)
            notes = [l for l in lines if l.startswith("NOTE")]
            self.assertEqual(len(notes), 1, (n, notes))                         # one line, not n lines
            self.assertTrue(notes[0].startswith(f"NOTE lane watch international-freight-services: {n} rows with no bill number are now on this page also. "
                                                "The tracker saw the bill of these rows in an earlier poll on page asf-global-llc (level ALERT). "
                                                "The level is not higher and the rows have no new watch word: this line is information only. Row: "), notes[0])
            self.assertIn(f"({n} rows of the bill are new on the page)", notes[0])
            self.assertLessEqual(len(notes[0]), tracker.LINE_MAX)
            self.assertEqual(len([e for e in run.events if e["kind"].startswith("lane_row")]), 1, n)
            run, lines = self.run_source(self.ik)                               # poll 5: nothing
            self.assertEqual([l for l in lines if l.startswith(("ALERT", "NOTE"))], [], n)

    def test_case_c_with_1_row_keeps_its_text(self):
        run, lines = self.case_c(1)
        notes = [l for l in lines if l.startswith("NOTE")]
        self.assertEqual((len(notes), self.alerts(lines)), (1, []))
        self.assertTrue(notes[0].startswith("NOTE lane watch international-freight-services: a row with no bill number is now on this page also. "
                                            "The tracker saw this row in an earlier poll on page asf-global-llc (level ALERT). "
                                            "The level is not higher and the row has no new watch word: this line is information only. Row: "), notes[0])

    def test_rows_that_are_not_rows_of_the_bill_keep_their_lines(self):
        shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
        self.run_source(self.ik)
        self.run_source(self.ik)
        self.answers[url_of(ASF)] = add_row(page(ASF), *NEW_BILL)
        self.run_source(self.ik)
        other = [NEW_BILL[:3] + ("AM-5902 ROUND BALL",) + NEW_BILL[4:6] + ("",), ("2026-12-08",) + NEW_BILL[1:6] + ("",)]
        self.answers[url_of(IFS)] = self.with_rows(IFS, other)                  # 2 different rows with no bill number
        run, lines = self.run_source(self.ik)
        self.assertEqual(len(self.alerts(lines)), 2, lines)

    def test_more_rows_than_the_state_keeps_for_one_bill(self):
        """The state keeps LANE_BILL_KEYS (20) row keys for one bill. The rows after them are not known as rows of the bill:
        each of them gives its line. A page shows 5 rows, and the stored rows have 10 rows at most for one bill."""
        run, lines = self.case_c(tracker.LANE_BILL_KEYS + 1)
        self.assertEqual((len([l for l in lines if l.startswith("NOTE")]), len(self.alerts(lines))), (1, 1))


class Round52Pass2ResidualFormsOfL1AndL6(unittest.TestCase):
    """Defect 6. L1: a decimal number that touches AM, a decimal number with 4 to 6 decimal digits and a decimal comma.
    L6: a quote with no end in a src or href value takes no visible word out of the wide test."""
    level3 = Round52L1DecimalNumberBeforeAm59.level3
    NO_PORT, BUYERS = Round52L1DecimalNumberBeforeAm59.NO_PORT, Round52L1DecimalNumberBeforeAm59.BUYERS

    def test_decimal_number_that_touches_am_gives_the_level_of_the_form(self):
        for goods, form in (("1.5AM 5901", "AM 5901"), ("4.50AM-5901", "AM-5901"), ("4.50AM5901", "AM5901"), ("1.11AM-5901 CTNS", "AM-5901 CTNS"),
                            ("9.15AM-5901", "AM-5901"), ("12.50AM_5901", "AM_5901"), ("3,20AM-5901", "AM-5901"), ("0.5AM-5901KOP", "AM-5901KOP")):
            self.assertEqual(self.level3(goods), self.level3(form), goods)
            self.assertNotEqual(self.level3(goods), [""] * 3, goods)
        self.assertEqual(self.level3("4.50AM-5901"), ["ALERT"] * 3)
        self.assertEqual([h[:2] for h in tracker.lane_hits("4.50AM-5901", PROF)], [("strong", "AM-5901")])

    def test_more_decimal_digits_and_a_decimal_comma(self):
        for goods in ("7.1234 AM 5901", "0.12345 AM 5901", "1.123456 AM5901", "3,20 AM 5901", "G.W. 3,2 AM5901", "1,250 AM 5901", "1,250.75 AM 5901"):
            self.assertEqual(self.level3(goods), ["ALERT"] * 3, goods)
        self.assertEqual(self.level3("PKG 3,20 AM_5901"), self.level3("AM_5901"))
        self.assertEqual(self.level3("3,10 AM_5901"), self.level3("AM_5901"))                    # "10" after a decimal comma is not an hour

    def test_forms_that_still_give_nothing_or_a_note(self):
        for goods in ("9:15 AM-5901", "FM/AM 5901 RADIO", "8 AM 5900 MAIN ST", "10 AM. 5901 CTNS", "5AM 5901", "13 AM 5901", "20 AM 5901", "AT 3, 10 AM 5901",
                      "9:15:30 AM-5901", "9:15.30 AM 5901", "9:15.30AM-5901", "09:15AM-5901", "1.5PM 5901", "2.50 ROAM-5901", "2.50 AM59050977-P", "1.5AM59050977-P"):
            self.assertEqual(self.level3(goods), [""] * 3, goods)
        for goods in ("11AM-5901 CTNS", "QTY 10AM-5901", "9 AM_5901"):
            self.assertEqual(self.level3(goods), ["NOTE"] * 3, goods)

    def test_effect_of_the_decision_a_decimal_number_is_not_a_time(self):
        """These texts give an ALERT because the owner decided that a decimal number with a full stop is not a time of day.
        The level is the level of the same text with no number before AM."""
        for goods, form in (("8.00 AM 5900 MAIN ST", "AM 5900 MAIN ST"), ("FM 98.50 AM 5901", "FM AM 5901"), ("9.15 AM. 5901 CTNS", "AM. 5901 CTNS")):
            self.assertEqual(self.level3(goods), self.level3(form), goods)
            self.assertEqual(self.level3(goods), ["ALERT"] * 3, goods)

    def test_time_of_the_patterns(self):
        import time
        for goods in ("1.25 AM " * 2500, "1,25AM " * 2800, "1.2" * 6600 + " AM 5901", "1.123456 AM 5 9 " * 1200, "0.0 AM" * 3300, "1,1,1,1," * 2500 + "AM-5901"):
            t0 = time.perf_counter()
            tracker.lane_row_check({"consignee": "", "description": goods[:20000], "origin_port": "Busan", "us_port": "Mobile", "bol": "B1"}, PROF)
            self.assertLess(time.perf_counter() - t0, 2.0, goods[:20])

    def test_quote_with_no_end_in_an_address_takes_no_visible_word(self):
        for body in (b'<html><head><title>Page</title></head><body><a href="/x>link</a><p>Please solve the captcha.</p><p class="a">end</p></body></html>',
                     b"<html><body><img src='/a.png><p>Please solve the captcha.</p><p class='a'>end</p></body></html>",
                     b'<html><body><script src="https://www.google.com/recaptcha/api.js></script><p>captcha</p><p id="a">x</p></body></html>'):
            self.assertTrue(tracker.bot_check_page(body, wide=True), body[:70])
            self.assertFalse(tracker.bot_check_page(body), body[:70])           # the narrow test: the word is not in the title or in a heading
        for body in (b"<html><head><script src='https://www.google.com/recaptcha/api.js'></script></head><body><p>Write to us.</p></body></html>",
                     b'<html><body><a href="/help/captcha-problems">help</a><img src="/captcha.png" alt="x"><p>x</p></body></html>'):
            self.assertEqual((tracker.bot_check_page(body), tracker.bot_check_page(body, wide=True)), (False, False), body[:70])


# ---------------------------------------------------------------- round 52, pass 3: the defects of the verifier of pass 2
def parser_links(doc: str) -> set:
    """The href values of the <a> tags of a page for the HTML parser of the standard library (an independent reading):
    each value with no space at its ends, no query and no fragment."""
    from html.parser import HTMLParser

    class Reader(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.found = set()

        def handle_starttag(self, tag, attrs):
            if tag == "a":
                for k, v in attrs:
                    if k == "href":
                        self.found.add((v or "").strip(" \t\r\n\f").split("#")[0].split("?")[0])
                        break
    reader = Reader()
    reader.feed(re.sub(r"&#\d{20,};?", "?", doc))
    reader.close()
    return reader.found


class Round52Pass3Links(Round52BlastCase):
    """Defects 1 and 4 of pass 3: the tracker removes nothing from the page before the link search. The HTML parser of the
    standard library reads the tags in their sequence. An <a> tag in a text part that is not a link gives no address."""
    X = "https://info.firstinspires.org/frc-blast-x"
    REAL = '<p><a class="b" href="https://info.firstinspires.org/real-link?hsLang=en" rel="noopener">x</a></p>'
    BLOCK_IN_VALUE = ('<a href="{X}<!--/deep/path?hs_preview=1-->">x</a>', '<a href="{X}<!--y-->">x</a>', '<a href="{X}<!---->">x</a>',
                      '<a href="{X}<script>/deep/path</script>">x</a>', '<a href="{X}<style>/_hcms/preview</style>">x</a>',
                      '<a href="{X}<title>/deep/path</title>">x</a>', '<a href="{X}<textarea>?hs_preview=1</textarea>">x</a>',
                      "<a href='{X}<iframe>/hs/manage</iframe>'>x</a>", '<a href="{X}<svg>/a/b</svg>">x</a>', '<a href="{X}<noscript>/a/b</noscript>">x</a>',
                      '<a href="{X}<template>/a/b</template>">x</a>', '<a href="{X}<xmp>/a/b</xmp>">x</a>', '<a href="{X}<![CDATA[/a/b]]>">x</a>',
                      '<a href="<!--https://evil.example/-->{X}">x</a>', '<a href="{X}<!--/deep/path">link</a>-->" >x</a>',
                      '<a href="{X}<!--y-->?hs_preview=1">x</a>', '<a href="https://info.firstinspires.org/frc-bl<!--y-->ast-x">x</a>',
                      '<a href="{X}<b>">x</a>', '<a href="{X}>">x</a>', '<a href="{X}<">x</a>')
    NOT_A_LINK = ('<div title=\'<a href="{X}">\'>x</div>', '<img alt=\'<a href="{X}">\'>', '<a title=\'<a href="{X}">\' href="/x">x</a>',
                  '<input value="<a href=\'{X}\'>x</a>">', '<p data-x="<a href=\'{X}\'>">x</p>',
                  '<noembed><a href="{X}">x</a></noembed>', '<noframes><a href="{X}">x</a></noframes>', '<xmp><a href="{X}">x</a></xmp>',
                  '<iframe><a href="{X}">x</a></iframe>', '<![CDATA[<a href="{X}">x</a>]]>', '<script data-x="<"><a href="{X}">x</a></script>',
                  '<style media="a>b"><a href="{X}">x</a></style>', '<select><option><a href="{X}">x</a></option></select>',
                  '<SELECT name="s"><a href="{X}">x</a></SELECT>', '<svg><a href="{X}">x</a></svg>', '<svg><title/><a href="{X}">x</a></svg>',
                  '<math><a href="{X}">x</a></math>', '<template><a href="{X}">x</a></template>', '<noscript><a href="{X}">x</a></noscript>',
                  '<textarea/><a href="{X}">x</a></textarea>', '<title/><a href="{X}">x</a></title>', '<?php <a href="{X}"> ?>',
                  '<!DOCTYPE <a href="{X}">>', '<! <a href="{X}"> >', '</ <a href="{X}"> >', '<a/href="{X}">x</a>', '<a\x00href="{X}">x</a>',
                  '<abbr href="{X}">x</abbr>', '<link href="{X}">', '<a href="{X}"')
    NO_END = ('<plaintext><a href="{X}">x</a></plaintext>', '<div title=\'<a href="{X}">x</a></div>', '<select><a href="{X}">x</a>',
              '<!-- <a href="{X}">x</a>', '<![CDATA[<a href="{X}">x</a>', '<textarea><a href="{X}">x</a>', '<svg><a href="{X}">x</a>',
              '<script><a href="{X}">x</a>', '<title><a href="{X}">x</a>', '<noembed><a href="{X}">x</a>', '<xmp><a href="{X}">x</a>')
    AFTER_A_BLOCK = ('<select><option>x</option></select>', '<svg width="1" height="1"/>', '<svg><title/><style/><script/></svg>', '<svg><title>t</title></svg>',
                     '<title>t</title>', '<textarea>t</textarea>', '<noscript>x</noscript>', '<template>x</template>', '<!-- c -->', '<!---->', '<!-->',
                     '<![CDATA[ x ]]>', '<script>var a = "<a href=\'x\'>";</script>', '<style>a > b {}</style>', '<math><mi>x</mi></math>',
                     '</select></svg></title></textarea>', '<div title="a > b">x</div>', '<img alt="a < b">', '<iframe src="/x"></iframe>')

    def forms(self, group):
        return [h.replace("{X}", self.X) for h in group]

    def test_a_block_in_the_value_of_href_gives_no_address(self):
        for h in self.forms(self.BLOCK_IN_VALUE):
            self.assertEqual(tracker.blast_links(h), [], h)
            self.assertEqual(tracker.blast_links("<html><body><p>" + h + "</p></body></html>"), [], h)
            self.assertNotIn(self.X, parser_links(h), h)                        # the independent reading has no link with this address
        self.assertEqual(tracker.blast_links(f'<a href="{self.X}">x</a>'), [self.X])            # control: the same value with no block

    def test_a_tag_in_a_text_part_that_is_not_a_link_gives_no_address(self):
        for h in self.forms(self.NOT_A_LINK):
            self.assertEqual(tracker.blast_links("<html><body>" + h + "</body></html>"), [], h)
        doc = "<html><body>" + "\n".join(self.forms(self.NOT_A_LINK)[:-1]) + "\n" + self.REAL + "</body></html>"      # the last form has no end
        self.assertEqual(tracker.blast_links(doc), [email_url("real-link")])    # the reader goes on after each of these forms

    def test_a_block_with_no_end_takes_the_rest_of_the_page(self):
        for h in self.forms(self.NO_END):
            self.assertEqual(tracker.blast_links("<html><body>" + h + self.REAL + "</body></html>"), [], h)

    def test_a_link_after_the_end_of_a_block_is_a_link(self):
        for h in self.AFTER_A_BLOCK:
            self.assertEqual(tracker.blast_links("<html><body>" + h + self.REAL + "</body></html>"), [email_url("real-link")], h)
        self.assertEqual(tracker.blast_links("<html><body>" + "".join(self.AFTER_A_BLOCK) + self.REAL + "</body></html>"), [email_url("real-link")])

    def test_no_request_for_these_forms(self):
        self.poll()
        forms = self.forms(self.BLOCK_IN_VALUE) + self.forms(self.NOT_A_LINK)[:-1]
        self.archive = archive_raw(blast_archive(), "".join(f"<p>{h}</p>\n" for h in forms))
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))                # no request to the email host
            self.assertEqual(self.health(run)[0], "ok")
        self.assertEqual(len(self.state()["links"]), 40)
        for h in self.forms(self.NO_END):                                       # the rest of the page has no link: no request, and the health says it
            self.archive = archive_raw(blast_archive(), f"<p>{h}</p>\n")
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL], h)
            self.assertNotIn("frc-blast-x", json.dumps(self.state()), h)

    def test_each_address_is_a_link_for_the_independent_parser(self):
        import random
        rnd = random.Random(52)
        hrefs = ["https://info.firstinspires.org/frc-blast-%d", "https://info.firstinspires.org/frc-blast-%d?hsLang=en", " https://info.firstinspires.org/sp-%d ",
                 "https://info.firstinspires.org/a/b%d", "https://info.firstinspires.org/x%d?hs_preview=1", "https://info.firstinspires.org/_hcms/x%d",
                 "https://www.firstinspires.org/x%d", "HTTPS://info.firstinspires.org/up-%d", "https://info.firstinspires.org/q-%d'x/y", "//info.firstinspires.org/x%d"]
        tails = ["", "", "", "<!--c-->", "<title>/a/b</title>", "<script>s</script>", "&#" + "9" * 4400 + ";", "<![CDATA[x]]>", "<svg>", ">", "<"]
        tags = ["<a href=%s%s%s>x</a>", "<a class='b' href=%s%s%s target=_blank>x</a>", "<A HREF=%s%s%s>x</A>", "<a\thref = %s%s%s>", "<link href=%s%s%s>",
                "<a data-href=%s%s%s>", "<!-- <a href=%s%s%s> -->", "<script>'<a href=%s%s%s>'</script>", "<a href=%s%s%s", "<div title='<a href=%s%s%s>'>",
                "<img alt=\"<a href=%s%s%s>\">", "<select><a href=%s%s%s></select>", "<noembed><a href=%s%s%s></noembed>", "<![CDATA[<a href=%s%s%s>]]>"]
        junk = ["<!--x-->", "<title>t</title>", "<svg-icon></svg-icon>", "<style-guide>", "</script foo>", "<textarea>", "</textarea>", "<noembed>", "<![CDATA[", "]]>",
                "<div title='", "'", '"', "<script data-x=\"<\">", "</script>", "<a href='", "<!--", "-->", "<svg>", "</svg>", "<select>", "</select>", "<p>text</p>",
                "<a ", ">", "<", "&#" + "9" * 5000 + ";", "<style>", "</style>", "<plaintext>", "<template>", "</template>", "\x00", "<b>bold</b>", "<title>", "</title>"]
        found = pages = 0
        for _ in range(600):
            parts = []
            for _ in range(rnd.randrange(1, 9)):
                kind = rnd.random()
                if kind < 0.3:                                                  # a link of the expected form
                    parts.append(rnd.choice(tags[:4]) % ('"', rnd.choice(hrefs[:3]) % rnd.randrange(8), '"'))
                elif kind < 0.7:
                    q = rnd.choice(['"', "'", '"', ""])
                    parts.append(rnd.choice(tags) % (q, rnd.choice(hrefs) % rnd.randrange(8) + rnd.choice(tails), q))
                else:
                    parts.append(rnd.choice(junk))
            doc = "".join(parts)
            links = tracker.blast_links(doc)
            real = parser_links(doc)
            for u in links:
                self.assertIn(u, real, doc[:600])                               # no address that is not a link
                self.assertRegex(u, r"^https://info\.firstinspires\.org/[a-z0-9-]{3,80}$")
                self.assertRegex(doc, r"""(?i)<a\s[^<>]*href\s*=\s*["'] ?""" + re.escape(u) + r"""[ ?#"']""")    # the address is on the page, in an <a> tag
                self.assertFalse(any(x in u.lower() for x in tracker.BLAST_FORBIDDEN))
            found += len(links)
            pages += bool(links)
        self.assertGreater(pages, 100)                                          # the check is not empty: many pages have a link
        self.assertGreater(found, 200)

    def test_saved_archive_page_gives_the_same_40_links(self):
        doc = blast_archive()
        own = list(dict.fromkeys(f"https://{INFO}/{n}" for n in re.findall(r'<a href="https://info\.firstinspires\.org/([a-z0-9-]+)\?hsLang=en"', doc)))
        self.assertEqual(len(own), 40)
        self.assertEqual(tracker.blast_links(doc), own)
        self.assertEqual(set(own), {u for u in parser_links(doc) if u.startswith(f"https://{INFO}/")})
        self.assertEqual(tracker.blast_links(doc[:len(doc) // 2]), own[:len(tracker.blast_links(doc[:len(doc) // 2]))])     # a cut page: the links of its start
        self.assertFalse(hasattr(tracker, "_BLAST_NO_LINK_RX"))                 # the code removes no block from the page before the search

    def test_time_of_the_link_search(self):
        import time
        n = 200000
        for part in ("<a href=\"%s<!--c-->\">x</a>" % self.X, "<div title='<a href=\"%s\">'>" % self.X, "<select>", "<select><a href='%s'>" % self.X, "<![CDATA[", "<![CDATA[]]>",
                     "<plaintext>", "<noembed>", "<svg/>", "<svg><title/>", "<a href='%s'>x</a>" % self.X, "<a href='%s' " % self.X, "<a/", "</select>", "<math>", "<title/>",
                     "&#99999999;", "<a href=\"&#99999999;\">", "<a href='%s?a=&#99999999;'>" % self.X, "<", "&", "a<b>"):
            doc = (part * (n // len(part) + 1))[:n]
            t0 = time.perf_counter()
            links = tracker.blast_links(doc)
            self.assertLess(time.perf_counter() - t0, 5.0, part)
            self.assertLessEqual(len(links), 1, part)


class Round52Pass3LongReference(Round52BlastCase):
    """Defect 2 of pass 3: a decimal character reference with more than 4,300 digits raises no exception. The link search
    and the text function read the rest of the page. A fault of the text function is in the line and in the health text."""
    D = "9" * 5000
    X = "https://info.firstinspires.org/frc-blast-x"

    def test_address_and_link_functions_raise_no_exception(self):
        self.assertEqual(tracker.blast_address(f"{self.X}&#{self.D};"), "")
        self.assertEqual(tracker.blast_address(f"https://info.firstinspires.org/x&#{self.D};"), "")
        self.assertEqual(tracker.blast_address("&#" + "9" * 1500 + ";"), "")
        self.assertEqual(tracker.blast_address(self.X + "?" + "a" * 3000), "")                 # a value of more than 2,000 characters gives no address
        self.assertEqual(tracker.blast_address(self.X + "?a=&#99999999;"), self.X)
        self.assertEqual(tracker.blast_links(f'<a href="https://info.firstinspires.org/x&#{self.D};">x</a>'), [])
        self.assertEqual(tracker.blast_links(f'<a href="&#{self.D};">x</a>'), [])
        self.assertEqual(tracker.blast_links(f'<a href="{self.X}?a=&#{self.D};">x</a>'), [self.X])      # the reference is in the query: the address is on the page
        self.assertEqual(tracker.blast_links(f'<div title="&#{self.D};">x</div><p>&#{self.D}</p><a href="{self.X}">x</a>'), [self.X])
        self.assertEqual(tracker.blast_links(f'<a title="&#{self.D};" href="{self.X}">x</a>'), [self.X])
        self.assertEqual(tracker.blast_links('<a href="https://info.firstinspires.org&#0000000047;frc-blast-x">x</a>'), [])   # "/" as a reference: the value is not the address

    def test_link_search_stops_at_a_less_than_sign_with_a_long_reference(self):
        """A tool that replaces the reference with "?" reads a tag start ("<?") at this place. A browser reads text. The link
        search stops there: each address that it gives is a link in the 2 readings."""
        y = "https://info.firstinspires.org/frc-blast-y"
        for doc, want in ((f'<&#{self.D};<a href="{self.X}">x</a>', []), (f'<a href="{y}">y</a><&#{self.D};<a href="{self.X}">x</a>', [y]),
                          (f'<&#{self.D}; <div title=\'> <a href="{self.X}">x</a> \'>', []), (f'<&#99999999;<a href="{self.X}">x</a>', []),
                          (f'<a href="{y}" title="<&#{self.D};">y</a><a href="{self.X}">x</a>', []),
                          (f'< &#{self.D};<a href="{self.X}">x</a>', [self.X]), (f'&#{self.D};<a href="{self.X}">x</a>', [self.X]),
                          (f'<&#9999999;<a href="{self.X}">x</a>', [self.X]), (f'<p>&#{self.D};</p><a href="{self.X}">x</a>', [self.X])):
            links = tracker.blast_links(doc)
            self.assertEqual(links, want, doc[:40] + " ... " + doc[-60:])
            self.assertTrue(set(links) <= parser_links(doc))

    def test_handler_reads_the_other_links_of_a_page_with_a_long_reference(self):
        self.poll()
        self.archive = archive_raw(blast_archive(), f'<p><a href="https://info.firstinspires.org/x&#{self.D};">x</a></p>\n<div title="&#{self.D};">x</div>\n'
                                                    f'<p><a href="https://info.firstinspires.org/frc-new-mail?hsLang=en">new</a></p>\n')
        self.site[email_url("frc-new-mail")] = page_of("<p>Nothing new.</p>")
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-new-mail")])          # the link after the reference is read: 1 request
        self.assertEqual(len(lines), 1)
        status, note = self.health(run)
        self.assertEqual(status, "ok")
        self.assertNotIn("FAULT", note)
        self.assertRegex(note, r"blast watch: 1 new email read, 0 wait$")

    def test_email_with_a_long_reference(self):
        doc = page_of(f"<p>&#{self.D};</p><p>Bring a hand pump.</p>").decode()
        res = tracker.blast_check(doc, PROF)
        self.assertEqual((res["words"], res["fault"]), (["pump"], False))
        self.assertEqual(res["alert"], [(["pump"], "Bring a hand pump.")])
        self.assertIn("�\nBring a hand pump.", res["text"])                # the reference is the replacement character, as for a browser
        for ref in ("&#0000000112;", "&#x" + "0" * 5000 + "70;", "&#" + "0" * 5000 + "112;", "&#112;", "&#0112"):
            res = tracker.blast_check(page_of(f"<p>A pum{ref} is here.</p>").decode(), PROF)
            self.assertEqual((res["words"], res["fault"]), (["pump"], False), ref[:20])
        self.assertEqual(tracker.blast_text("a&#0000000065;b &#00000000; &#99999999; &#1114112; &#12345678901234567890;"), "aAb � � � �")
        self.assertEqual(tracker.blast_text(f"a&#{self.D};b"), "a�b")
        self.assertEqual(tracker.blast_text("&#" + "1" * 300000), "�")
        self.assertEqual(tracker.blast_marked(f"<p>x &#{self.D} y</p>"), ("x � y", False, False))

    def test_fault_of_the_text_function_is_in_the_line_and_in_the_health_text(self):
        class Broken:
            def sub(self, *a, **k):
                raise ValueError("built fault")
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url("frc-fault-mail")])
        self.site[email_url("frc-fault-mail")] = page_of("<p>Bring a hand pump.</p>")
        self.keep[(tracker, "_BLAST_DROP_RX")] = tracker._BLAST_DROP_RX
        tracker._BLAST_DROP_RX = Broken()
        self.assertEqual(tracker.blast_marked("<p>pump</p>"), ("", False, True))
        self.assertEqual(tracker.blast_text("<p>pump</p>"), "")
        res = tracker.blast_check(page_of("<p>Bring a hand pump.</p>").decode(), PROF)
        self.assertEqual((res["words"], res["text"], res["fault"], res["title"]), ([], "", True, "Team Blast: test"))
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-fault-mail")])
        self.assertEqual(lines, ["NOTE blast watch: the tracker read the email 'Team Blast: test' (https://info.firstinspires.org/frc-fault-mail). It has no alert word. "
                                 "No sentence has a note word. TEXT FUNCTION FAULT: the tracker did not read the text of this page. A person must read the email."])
        status, note = self.health(run)
        self.assertEqual(status, "error")                                       # the health is not "ok" for an email with no text check
        self.assertRegex(note, r"blast watch: 1 new email read, 0 wait; TEXT FUNCTION FAULT \(a person must read the email\): frc-fault-mail$")
        e = self.state()["links"][email_url("frc-fault-mail")]
        self.assertEqual((e["status"], e["last"]), ("read", "fault of the text function"))
        tracker._BLAST_DROP_RX = self.keep[(tracker, "_BLAST_DROP_RX")]
        run, lines, reqs = self.poll()                                          # the next run: no request, the health is "ok"
        self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL], [], "ok"))
        res = tracker.blast_check(blast_email(NEWEST).decode("utf-8", "replace"), PROF)
        self.assertIs(res["fault"], False)
        self.assertNotIn("FAULT", tracker.blast_line(email_url(NEWEST), res)[1])


class Round52Pass3Text(Round52BlastCase):
    """Defects 3, 5 and 6 (a) of pass 3: the name of a block with no visible text, the end tag of a block, the text of an
    attribute, and a <br> tag in a note word."""
    S = "<p>Bring a hand pump and an inflation needle.</p>"
    ALL = ["pump", "inflation", "needle"]

    def words(self, body):
        return tracker.blast_check(page_of(body).decode("utf-8"), PROF)["words"]

    def test_an_element_with_a_name_that_starts_as_a_block_name_is_not_a_block(self):
        for tag in ("svg-icon", "style-guide", "template-part", "script-loader", "noscript-x", "svg:x", "svgs", "styles", "script_x", "SVG-Icon"):
            self.assertEqual(self.words(f'<p>Intro.</p><{tag} name="x"></{tag}>' + self.S), self.ALL, tag)
            self.assertEqual(self.words(f"<{tag}>" + self.S), self.ALL, tag)                    # no end tag: the rest of the page stays

    def test_forms_of_the_end_tag_of_a_block(self):
        for end in ("</script>", "</script foo>", "</script\n>", "</script/>", "</SCRIPT >", "</script\tx='>'>"):
            self.assertEqual(self.words("<script>var a = 1;" + end + self.S), self.ALL, end)
        self.assertEqual(self.words("<style>p {}</style media>" + self.S), self.ALL)
        self.assertEqual(self.words("<svg><text>x</text></svg >" + self.S), self.ALL)
        self.assertEqual(self.words("<script>var a = 1;</scripts>" + self.S + "</script><p>Nothing.</p>"), [])       # "</scripts>" is not the end tag
        self.assertEqual(self.words("<script>var a = '</script-x>';" + self.S + "</script><p>Nothing.</p>"), [])
        self.assertEqual(self.words("<script>var a = 1;</script foo" + self.S), self.ALL)     # the end tag ends at the next ">" sign (the end of <p>)
        self.assertEqual(tracker.blast_text("<p>one</p><script>var a = 1;</script foo pump needle"), "one")       # an end tag with no ">" sign takes the rest

    def test_blocks_with_no_visible_text_stay_blocks(self):
        for body in ("<script>var pump = 1;</script><p>Nothing.</p>", "<SCRIPT type='x'>pump</SCRIPT><p>Nothing.</p>", "<style>.pump {}</style><p>Nothing.</p>",
                     "<style\nmedia='x'>.needle {}</style><p>Nothing.</p>", "<svg><text>pump</text></svg><p>Nothing.</p>", "<svg/class='pump'><text>pump</text></svg><p>Nothing.</p>",
                     "<template>" + self.S + "</template>", "<noscript>" + self.S + "</noscript>", "<p>Nothing.</p><script>cut pump", "<p>Nothing.</p><style>cut pump",
                     "<p>Nothing.</p><script data-x='<'>var pump = 1;</script>", "<p>Nothing.</p><script data-x='a>b'>var pump = 1;</script>"):
            self.assertEqual(self.words(body), [], body)

    def test_an_svg_tag_that_closes_itself_is_not_a_block(self):
        self.assertEqual(self.words('<svg width="1" height="1"/>' + self.S), self.ALL)
        self.assertEqual(self.words("<svg/>" + self.S), self.ALL)
        self.assertEqual(self.words('<svg class="a" />' + self.S + "<svg><text>bladder</text></svg>"), self.ALL)
        self.assertEqual(self.words('<svg width="1" height="1">' + self.S), [])               # an svg block with no end takes the rest (as a script)

    def test_text_of_an_attribute_is_not_text_of_the_email(self):
        for body in ('<p><img alt="pump < 5 psi"> Nothing.</p>', '<p><img alt="a < pump > b"> Nothing.</p>', "<p><a href='/x' title='needle <= 5'>link</a> Nothing.</p>",
                     '<p><img alt="5 <  pump" src="/a.png"> Nothing.</p>', '<p><a title="a <1 pump" href="/x">link</a> Nothing.</p>',
                     '<p><input value="pump <"> Nothing.</p>', '<p><img alt="pump <<< needle"/> Nothing.</p>'):
            res = tracker.blast_check(page_of(body).decode(), PROF)
            self.assertEqual((res["words"], res["notes"]), ([], []), body)
            self.assertNotIn("psi", res["text"])
        for body in ('<p><img alt="a < b"> The pump.</p>', "<p>The pump <a href='/x' title='a < b'>is</a> here.</p>", '<p>5 < 6 and the pump</p>',
                     '<p><img alt="a < b" src=x>pump</p>'):
            self.assertEqual(self.words(body), ["pump"], body)                  # the visible text near such a tag stays

    def test_a_tag_with_no_end_at_the_end_of_the_page_is_dropped(self):
        for end in ('<img alt="the pump and the needle', '<img alt="the pump < 5 and the needle', "<a href='/x' title='pump <", "<b pump needle", "<b pump < 5",
                    '<img alt="pump" src="/a.png" ', "</p pump", "<img alt='pump' title=\"needle < 3"):
            self.assertEqual(tracker.blast_check("<html><body><p>Nothing.</p>" + end, PROF)["words"], [], end)
            self.assertEqual(tracker.blast_text("<html><body><p>Nothing.</p>" + end), "Nothing.", end)
        self.assertEqual(tracker.blast_text('<p>one</p><a href="/x>the pump'), "one\nthe pump")        # a ">" sign ends the tag: the text after it stays
        self.assertEqual(tracker.blast_text("<p>one</p><b pump < 5 <i>two</i>"), "one\n<b pump < 5 two")  # a tag start follows: not a tag with no end

    def test_limit_a_tag_in_a_value_in_quotes_is_read_as_text(self):
        """The limit of the text function (see the header of the blast watch): a wrong ALERT is better than no ALERT."""
        self.assertEqual(self.words('<p><img alt="<b>pump</b>"> Nothing.</p>'), ["pump"])
        self.assertEqual(self.words('<p><a href="/x>link</a> The pump is here.</p><p class="a">end</p>'), ["pump"])    # a quote with no end takes no visible text

    def test_br_in_a_note_word_is_a_space(self):
        for body, note in (("<p>The kit of<br>parts ships soon.</p>", "The kit of parts ships soon."), ("<p>The scoring<br/>element is new.</p>", "The scoring element is new."),
                           ("<p>The game<BR>piece is new.</p>", "The game piece is new."), ("<p>The Kickoff <br> Kit ships soon.</p>", "The Kickoff Kit ships soon."),
                           ("<p>A black<br><br>tote is in it.</p>", "A black tote is in it."), ("<p>kit<br>of<br>parts</p>", "kit of parts"),
                           ("<p>The <b>season</b><br class='x'>specific box.</p>", "The season specific box.")):
            res = tracker.blast_check(page_of(body).decode(), PROF)
            self.assertEqual((res["notes"], res["words"]), ([note], []), body)
        res = tracker.blast_check(page_of("<p>The kit of<br>parts ships soon.</p>").decode(), PROF)
        self.assertIn("The kit of\nparts ships soon.", res["text"])             # the stored text keeps the line end

    def test_br_ends_a_sentence_and_a_line(self):
        res = tracker.blast_check(page_of("<p>First item<br>Second item with a valve<br>Third item with a pump<br>Last item</p>").decode(), PROF)
        self.assertEqual(res["notes"], ["Second item with a valve"])
        self.assertEqual(res["alert"], [(["pump"], "Third item with a pump")])
        self.assertIn("First item\nSecond item with a valve\nThird item with a pump\nLast item", res["text"])
        self.assertEqual(tracker.blast_text("a<br>b<br/>c<BR >d<br><br>e <br> f<p><br></p><br>g<br>"), "a\nb\nc\nd\ne\nf\ng")
        self.assertEqual(tracker.blast_text("<br-x>a</br-x> b <br-x> c"), "a b c")        # not a <br> tag: no line end
        self.assertEqual(self.words("<p>Line<br/>pump</p>"), ["pump"])
        self.assertEqual(self.words("<p>pu<br>mp</p>"), [])                     # a <br> tag in a word: 2 words
        res = tracker.blast_check(page_of("<p>The valve<br>and the kit of parts</p>").decode(), PROF)
        self.assertEqual(res["notes"], ["The valve", "and the kit of parts"])
        for doc in ("<p>a\x03b</p>", "<p>kit of&#3;parts</p>", "a<br>b\x03c", "\x03"):
            for text in (tracker.blast_text(doc), tracker.blast_check(doc, PROF)["text"], " ".join(tracker.blast_check(doc, PROF)["notes"])):
                self.assertNotIn("\x03", text)                                  # the mark of the text function is not in the text
        self.assertEqual(tracker.blast_words("The kit of\x03parts.\x03 \x03Next\x03", PROF)["notes"], ["The kit of parts."])

    def test_saved_emails_have_the_same_text_lines(self):
        for name in TOP5:
            doc = blast_email(name).decode("utf-8", "replace")
            res = tracker.blast_check(doc, PROF)
            self.assertEqual(res["text"], tracker.blast_text(doc))
            self.assertGreater(res["text"].count("\n"), 20, name)               # the line ends of the email are in the stored text
            for s in res["notes"]:
                self.assertLessEqual(len(s), tracker.BLAST_SENTENCE_MAX)

    def test_time_of_the_text_function(self):
        import time
        n = 200000
        for part in ('<img alt="< ', '<p a="<', '<p a="x <1 ', "<p < ", "<b a='< ' ", '<img alt="<b>', "<svg/>", "<svg ", "<svg-icon>", "</script ", "<script>x</script x",
                     "<script x='<'>", "kit of<br>parts ", "<br>", "x<br>", "a <br> ", "&#99999999;", "&#000000000", "<p a=\"", "<a href='x' title='< ", "< ", "<b pump < 5 "):
            doc = (part * (n // len(part) + 1))[:n]
            for d in (doc, "<script>" + doc, '<p a="' + doc, doc + '">'):
                t0 = time.perf_counter()
                tracker.blast_check(d, PROF)
                self.assertLess(time.perf_counter() - t0, 5.0, part)


class Round52Pass3TextsAndSmallCases(Round52BlastCase):
    """Defect 6 (b) and (c) of pass 3: the health text of a first read with 1 link, and the NOTE after 4 failed second reads."""
    NAME = "frc-part-mail"

    def test_b_first_read_with_1_link(self):
        self.archive = ('<html><head><title>Team Blast Archive | FIRST</title></head><body><p><a href="https://info.firstinspires.org/frc-blast-12-3-26?hsLang=en">x</a></p>'
                        + "<p>Filler line of the page.</p>" * 900 + "</body></html>")
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(NEWEST)])
        note = self.health(run)[1]
        self.assertIn("blast watch: first read, 1 link stored; 1 new email read, 0 wait", note)
        self.assertNotIn("1 links", note)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].endswith("First read: the tracker stored 1 link of the archive page and read the newest email only."), lines[0][-120:])
        tracker._host_stopped.clear()
        shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
        self.archive = blast_archive()
        run, lines, reqs = self.poll()
        self.assertIn("blast watch: first read, 40 links stored; 1 new email read, 0 wait", self.health(run)[1])

    def test_c_note_after_4_failed_second_reads(self):
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url(self.NAME)])
        self.site[email_url(self.NAME)] = page_of("<p>The first part has a valve.</p>", end=False)
        run, lines, reqs = self.poll()                                          # the first read: a page with no end mark, 1 line
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("NOTE blast watch: the tracker read the email 'Team Blast: test' (https://info.firstinspires.org/frc-part-mail)."))
        self.site[email_url(self.NAME)] = 500
        for i in range(1, tracker.BLAST_MAX_TRIES + 1):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.NAME)])           # 1 try for each run
            self.assertEqual(self.health(run)[0], "error")
            self.assertIn("EMAIL NOT READ: frc-part-mail (second read): HTTP 500", self.health(run)[1])
            if i < tracker.BLAST_MAX_TRIES:
                self.assertEqual(lines, [])
        self.assertEqual(lines, ["NOTE blast watch: the second read of https://info.firstinspires.org/frc-part-mail failed in 4 runs. The first read gave a page with "
                                 "no end mark (</html>): the text can be a part of the email. The tracker stops the tries for this link. "
                                 "A person must read the email. Last cause: HTTP 500."])
        self.assertNotIn("did not read", lines[0])
        e = self.state()["links"][email_url(self.NAME)]
        self.assertEqual((e["status"], e["part"], e["tries"], e["notes"], e["last"]), ("read", 1, 4, 1, "HTTP 500"))   # the result of the first read stays
        self.assertIn("read (the page had no end mark: the text can be a part of the email)", "\n".join(tracker.blast_lines(self.cfg)))
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL], [], "ok"))

    def test_c_note_for_an_email_with_no_read_keeps_its_text(self):
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url(self.NAME)])
        self.site[email_url(self.NAME)] = 500
        for i in range(tracker.BLAST_MAX_TRIES):
            run, lines, reqs = self.poll()
            self.assertIn("EMAIL NOT READ: frc-part-mail: HTTP 500", self.health(run)[1])
        self.assertEqual(lines[-1], "NOTE blast watch: the tracker did not read https://info.firstinspires.org/frc-part-mail in 4 runs. It stops the tries for this link. "
                                    "A person must read the email. Last cause: HTTP 500.")
        self.assertEqual(self.state()["links"][email_url(self.NAME)]["status"], "stopped")


# ---------------------------------------------------------------- round 53: 4 low defects of the round 52 verifier (M1 to M4)
R53_BAD = [chr(c) for a, b in ((0x00, 0x1F), (0x7F, 0x9F), (0x200B, 0x200F), (0x2028, 0x202E), (0x2060, 0x2069), (0xFEFF, 0xFEFF)) for c in range(a, b + 1)]
R53_BAD_RX = re.compile("[" + "".join(R53_BAD) + "]")
R53_COUNTS = (1, 2, 6, 3, 3, 2, 0, 5, 5, 7, 3, 1, 0, 1, 0, 1, 0, 1)        # note sentences of the 18 saved emails, the newest first


def r53_check(body: str) -> dict:
    return tracker.blast_check("<html><body>" + body + "</body></html>", PROF)


class Round53Case(Round52BlastCase):
    def patch(self, name, value, owner=None):
        """A different value for one name of the tracker module (or of `owner`) to the end of the test."""
        owner = owner or tracker
        self.addCleanup(setattr, owner, name, getattr(owner, name))
        setattr(owner, name, value)

    def new_links(self, names, answers=None):
        """A first read, then the archive page with these new links (the first name is the newest email)."""
        self.poll()
        self.archive = archive_with(blast_archive(), [email_url(n) + "?hsLang=en" for n in names])
        for n in names:
            self.site[email_url(n)] = (answers or {}).get(n, page_of(f"<p>Plain text of the email {n}.</p>"))

    def entry(self, name):
        return self.state()["links"][email_url(name)]


class Round53M1SourceLineBreak(Round53Case):
    """M1: a line break of the page source in a text is a space. Only a block tag and a <br> tag end a line."""
    PAIRS = (("<p>The kickoff\nkit ships</p>", "<p>The kickoff kit ships</p>"),
             ("<p>Part AM\n5901 is new.</p>", "<p>Part AM 5901 is new.</p>"),
             ("<p>Systemcore has a\nweight of 2 lbs</p>", "<p>Systemcore has a weight of 2 lbs</p>"))

    def test_the_3_cases_of_the_verifier(self):
        for broken, plain in self.PAIRS:
            a, b = r53_check(broken), r53_check(plain)
            self.assertEqual((a["notes"], a["words"], a["alert"], a["text"]), (b["notes"], b["words"], b["alert"], b["text"]), broken)
        self.assertEqual(r53_check(self.PAIRS[0][0])["notes"], ["The kickoff kit ships"])
        self.assertEqual(r53_check(self.PAIRS[1][0])["words"], ["AM 5901"])
        self.assertEqual(r53_check(self.PAIRS[2][0])["notes"], ["Systemcore has a weight of 2 lbs"])

    def test_carriage_return_tab_form_feed_and_references(self):
        plain = r53_check("<td>The game piece and the kit of parts are in the black tote. Part AM 5901.</td>")
        self.assertEqual((len(plain["notes"]), plain["words"]), (1, ["AM 5901"]))
        for gap in ("\n", "\r", "\r\n", "\t", "\f", "\v", "\n\n\n", " \n ", "\n\t\r\f", "&#10;", "&#13;", "&#9;", "&#12;", "&#x0A;", "&NewLine;", "&Tab;", " ", " ", "\x85", "\x1c"):
            res = r53_check("<td>The game piece and the kit of parts are in the black tote. Part AM 5901.</td>".replace(" ", gap))
            self.assertEqual((res["notes"], res["words"], res["text"]), (plain["notes"], plain["words"], plain["text"]), repr(gap))

    def test_only_a_block_tag_and_a_br_tag_end_a_line(self):
        self.assertEqual(tracker.blast_text("<p>One\nline</p>\n\n<p>Two\r\nwords</p>\n"), "One line\nTwo words")
        self.assertEqual(tracker.blast_text("<div>a\nb<br>\nc\nd</div>\n<ul>\n<li>e\nf</li>\n</ul>"), "a b\nc d\ne f")
        self.assertEqual(tracker.blast_text("a\nb\nc"), "a b c")
        self.assertEqual(tracker.blast_text("\n\n<p>\n</p>\n"), "")                       # no empty line
        res = r53_check("<p>The pump.</p>\n<p>The valve.</p>")                             # 2 paragraphs stay 2 lines and 2 sentences
        self.assertEqual((res["text"], res["notes"], [s for w, s in res["alert"]]), ("The pump.\nThe valve.", ["The valve."], ["The pump."]))
        res = r53_check("<p>First sentence\nof the text. The kit\nof parts is new. Last\nsentence.</p>")
        self.assertEqual(res["notes"], ["The kit of parts is new."])                      # the sentence limits stay

    def test_line_break_in_a_word_and_in_a_tag(self):
        for broken, plain in (("<p>The pu\nmp</p>", "<p>The pu mp</p>"), ("<p>in<b>\n</b>flation</p>", "<p>in<b> </b>flation</p>"),
                              ("<p>hand\n<b>pump</b></p>", "<p>hand <b>pump</b></p>"), ("<p>The <a\nhref='x'\ntitle='y'>pump</a>\n</p>", "<p>The <a href='x' title='y'>pump</a> </p>"),
                              ("<p>kit of\n<br>\nparts</p>", "<p>kit of <br> parts</p>"), ("<p>The <!-- a\nb -->needle\n</p>", "<p>The <!-- a b -->needle </p>")):
            a, b = r53_check(broken), r53_check(plain)
            self.assertEqual((a["notes"], a["words"], a["text"]), (b["notes"], b["words"], b["text"]), broken)
        self.assertEqual(r53_check("<p>The pu\nmp</p>")["words"], [])                     # a line break is a space: "pu mp" is not "pump"
        self.assertEqual(r53_check("<p>The <a\nhref='x'>pump</a></p>")["words"], ["pump"])
        self.assertEqual(r53_check("<p>kit of\n<br>\nparts</p>")["notes"], ["kit of parts"])

    def test_mark_of_a_block_tag_is_not_in_the_text(self):
        for doc in ("<p>a\x04b</p>", "<p>a&#4;b</p>", "a\x04", "\x04<p>pump\x04s</p>"):
            for text in (tracker.blast_text(doc), tracker.blast_marked(doc)[0]):
                self.assertNotIn("\x04", text)
        self.assertEqual(tracker.blast_text("<p>a\x04b</p><p>c</p>"), "ab\nc")

    def test_saved_emails_have_the_results_of_round_52(self):
        names = [u.rsplit("/", 1)[1] for u in tracker.blast_links(blast_archive()) if (BLAST_DIR / "blasts" / (u.rsplit("/", 1)[1] + ".html")).exists()]
        self.assertEqual(len(names), 18)
        counts = []
        for name in names:
            raw = blast_email(name)
            res = tracker.blast_check(raw.decode("utf-8", errors="replace"), PROF)
            self.assertEqual((res["words"], res["alert"], res["complete"], res["cut"], res["fault"]), ([], [], True, False, False), name)
            self.assertIsNone(R53_BAD_RX.search(res["text"].replace("\n", "")), name)
            self.assertIsNone(R53_BAD_RX.search(res["title"]), name)
            counts.append(len(res["notes"]))
        self.assertEqual(tuple(counts), R53_COUNTS)
        self.assertEqual(sum(counts), 41)

    def test_line_of_an_email_with_a_phrase_across_a_line_break(self):
        self.new_links(["frc-break-mail"], {"frc-break-mail": page_of("<p>The kickoff\nkit ships with a hand\r\npump.</p>")})
        run, lines, reqs = self.poll()
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-break-mail) has 1 alert word: pump. "
                                 "Sentence: [pump] The kickoff kit ships with a hand pump."])
        snap = (tracker.SNAP_DIR / "blast_watch" / "frc-break-mail.txt").read_text(encoding="utf-8")
        self.assertIn("The kickoff kit ships with a hand pump.", snap.split("\n"))        # one line in the stored text
        self.assertEqual(self.entry("frc-break-mail")["notes"], 1)

    def test_time_stays_linear(self):
        import time
        n = 200000
        for part in ("word\n", "kickoff\nkit ", "AM\n5901\n", "pump\r\n", "a\t", "a\f", "\n", "\r", "a&#10;", "kit of&NewLine;parts ", "a\x1b", "pu‮mp ", "a\x04", "9:15\nAM 59\n",
                     "<p>\n", "x<br>\n", "kit of\n<br>parts ", " \n \t \r ", ".\nA", "in<b>\n</b>flation "):
            doc = (part * (n // len(part) + 1))[:n]
            t0 = time.perf_counter()
            tracker.blast_check(doc, PROF)
            self.assertLess(time.perf_counter() - t0, 5.0, repr(part))


class Round53M2FaultAfterAGoodAnswer(Round53Case):
    """M2: a fault (an exception) in the request or in the work for an email is a failed run for that link."""
    B, A = "frc-fault-b", "frc-fault-a"

    @staticmethod
    def boom(*a, **k):
        raise RuntimeError("built fault")

    def fault_note(self, name, tries, kind="RuntimeError"):
        return (f"NOTE blast watch: the work for the email https://info.firstinspires.org/{name} had an internal fault ({kind}). "
                f"The tracker counts a failed run for this link ({tries} of 4). A person must read the email if the fault stays.")

    def stop_note(self, name, kind="RuntimeError"):
        return (f"NOTE blast watch: the tracker did not read https://info.firstinspires.org/{name} in 4 runs. It stops the tries for this link. "
                f"A person must read the email. Last cause: internal fault ({kind}).")

    def four_runs(self, kind="RuntimeError"):
        """4 polls with a fault for the 2 new emails, then polls with no request."""
        for i in range(1, 5):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.B), email_url(self.A)])       # 2 requests, each address 1 time
            self.assertEqual(lines[0], self.fault_note(self.B, i, kind))
            self.assertIn(self.fault_note(self.A, i, kind), lines)
            status, note = self.health(run)
            self.assertEqual(status, "error")
            self.assertIn(f"INTERNAL FAULT: {self.B} ({kind}), {self.A} ({kind})", note)
            self.assertEqual([e["kind"] for e in run.events].count("blast_fault"), 2)
            self.assertEqual([e["kind"] for e in run.events].count("blast_email"), 0)
            for name in (self.B, self.A):
                e = self.entry(name)
                self.assertEqual((e["status"], e["tries"], e["last"], e["read_ts"]), ("stopped" if i == 4 else "not read", i, f"internal fault ({kind})", ""))
            if i < 4:
                self.assertEqual(len(lines), 3)                                             # 2 fault notes and the note for the links that wait
                self.assertTrue(lines[2].endswith(f"2 reads had an internal fault in this poll ({self.B}, {self.A})."), lines[2])
        self.assertEqual(lines, [self.fault_note(self.B, 4, kind), self.stop_note(self.B, kind), self.fault_note(self.A, 4, kind), self.stop_note(self.A, kind)])
        self.assertIn(f"2 STOPPED LINKS (not read, a person must read): {self.B}, {self.A}", self.health(run)[1])
        for _ in range(3):                                                                  # the 4 run stop: no more request
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_fault_in_the_check_function(self):
        self.new_links([self.B, self.A])
        self.patch("blast_check", self.boom)
        self.four_runs()
        self.assertEqual(len([c for c in self.cmds if c[-1] in (email_url(self.B), email_url(self.A))]), 8)

    def test_fault_in_the_line_function(self):
        self.new_links([self.B, self.A])

        def bad_line(*a, **k):
            raise KeyError("title")
        self.patch("blast_line", bad_line)
        self.four_runs("KeyError")

    def test_fault_in_the_line_of_the_email(self):
        self.new_links([self.B, self.A])
        real = tracker.Run.flag

        def flag(run, src, level, kind, *a, **k):
            if kind == "blast_email":
                raise UnicodeEncodeError("ascii", "x", 0, 1, "built fault")
            return real(run, src, level, kind, *a, **k)
        self.patch("flag", flag, tracker.Run)
        self.four_runs("UnicodeEncodeError")

    def test_fault_in_the_snapshot_write(self):
        self.new_links([self.B, self.A])

        class Bad:
            real = tracker.SNAP_DIR

            def __truediv__(self, other):
                if other == "blast_watch":
                    raise ValueError("built fault")
                return self.real / other
        tracker.SNAP_DIR = Bad()                    # tearDown sets the folder again
        self.four_runs("ValueError")

    def test_fault_in_the_fetch_function(self):
        # a redirect address that the address functions of the standard library do not accept: the fetch function raises ValueError
        self.new_links([self.B, self.A], {self.B: (301, "https://[bad"), self.A: (301, "//[")})
        self.four_runs("ValueError")
        self.assertEqual(tracker._host_stopped, {})

    def test_fault_for_one_email_does_not_stop_the_next_email(self):
        self.new_links([self.B, self.A], {self.A: page_of("<p>The pump is in the kit.</p>")})
        real = tracker.blast_check

        def check(doc, prof=None):
            if "frc-fault-b" in doc:
                raise ZeroDivisionError("built fault")
            return real(doc, prof)
        self.patch("blast_check", check)
        before = {u: e for u, e in self.state()["links"].items() if u not in (email_url(self.B), email_url(self.A))}
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(self.B), email_url(self.A)])
        self.assertEqual(lines[:2], [self.fault_note(self.B, 1, "ZeroDivisionError"),
                                     "ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-fault-a) has 1 alert word: pump. "
                                     "Sentence: [pump] The pump is in the kit."])
        self.assertEqual(lines[2], "NOTE blast watch: 1 link waits for a read in a later poll (the limit is 2 emails for each poll): frc-fault-b. "
                                   "1 read had an internal fault in this poll (frc-fault-b).")
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; blast watch: 1 new email read, 1 wait; INTERNAL FAULT: frc-fault-b \(ZeroDivisionError\)$")
        self.assertEqual((self.entry(self.A)["status"], self.entry(self.A)["words"], self.entry(self.A)["tries"]), ("read", ["pump"], 0))
        self.assertEqual((self.entry(self.B)["status"], self.entry(self.B)["tries"]), ("not read", 1))
        after = {u: e for u, e in self.state()["links"].items() if u not in (email_url(self.B), email_url(self.A))}
        self.assertEqual(after, before)                                                     # the state of the other links stays
        self.assertEqual(len(after), 40)
        ev = [e for e in run.events if e["kind"] == "blast_fault"]
        self.assertEqual((len(ev), ev[0]["url"]), (1, email_url(self.B)))
        self.assertIn("\nplace of the fault: function check, line ", ev[0]["detail"])
        self.assertNotIn("built fault", ev[0]["title"] + ev[0]["detail"])                   # the text of the exception is not in the line
        self.assertLess(ev[0]["score"], int(self.cfg.get("alert_score", 40)))
        for i in (2, 3, 4):                                                                 # the link with the fault: 1 request for each run, then the stop
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.B)])
        self.assertEqual(lines, [self.fault_note(self.B, 4, "ZeroDivisionError"), self.stop_note(self.B, "ZeroDivisionError")])
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines, self.health(run)[0]), ([ARCHIVE_URL], [], "ok"))
        self.assertIn("not read, the tracker stopped the tries (4 failed runs, last cause: internal fault ZeroDivisionError) |", "\n".join(tracker.blast_lines(self.cfg)))

    def test_status_read_only_after_the_line(self):
        self.new_links([self.A], {self.A: page_of("<p>The pump is in the kit.</p>")})
        real, seen = tracker.Run.flag, []

        def flag(run, src, level, kind, *a, **k):
            if kind == "blast_email":
                e = json.loads((tracker.STATE_DIR / "blast_watch.json").read_text())["links"][email_url(self.A)]
                seen.append((e["status"], e["read_ts"], e["title"]))
            return real(run, src, level, kind, *a, **k)
        self.patch("flag", flag, tracker.Run)
        run, lines, reqs = self.poll()
        self.assertEqual(seen, [("not read", "", "")])                                      # the stored status at the time of the line
        self.assertEqual(len(lines), 1)
        e = self.entry(self.A)
        self.assertEqual((e["status"], e["title"], e["words"], e["tries"]), ("read", "Team Blast: test", ["pump"], 0))
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_email_is_read_when_the_fault_is_gone(self):
        self.new_links([self.A], {self.A: page_of("<p>The valve is new.</p>")})
        real = tracker.blast_check
        self.patch("blast_check", self.boom)
        for i in (1, 2):
            run, lines, reqs = self.poll()
            self.assertEqual(lines[0], self.fault_note(self.A, i))
        tracker.blast_check = real
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(self.A)])
        self.assertEqual(lines, ["NOTE blast watch: the tracker read the email 'Team Blast: test' (https://info.firstinspires.org/frc-fault-a). It has no alert word. "
                                 "1 sentence has a note word: The valve is new."])
        e = self.entry(self.A)
        self.assertEqual((e["status"], e["last"], e["notes"]), ("read", "", 1))
        self.assertEqual(self.health(run)[0], "ok")
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_first_read_with_a_fault(self):
        self.patch("blast_check", self.boom)
        for i in range(1, 5):
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL, email_url(NEWEST)])                        # 1 request, as in each first read
            self.assertEqual(lines[0], self.fault_note(NEWEST, i))
            self.assertEqual(self.health(run)[0], "error")
            self.assertIn(f"INTERNAL FAULT: {NEWEST} (RuntimeError)", self.health(run)[1])
            if i == 1:
                self.assertEqual(lines[1], "NOTE blast watch: first read. The tracker stored 40 links of the archive page. It did not read the newest email "
                                           "(frc-blast-12-3-26: internal fault (RuntimeError)). The next run tries again.")
        self.assertEqual(lines[1], self.stop_note(NEWEST))
        st = self.state()
        self.assertEqual(len(st["links"]), 40)
        self.assertEqual(sorted(e["status"] for e in st["links"].values()), ["stopped"] + ["stored"] * 39)
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_second_read_with_a_fault_keeps_the_result_of_the_first_read(self):
        self.new_links([self.A], {self.A: page_of("<p>The first part has a valve.</p>", end=False)})
        run, lines, reqs = self.poll()                                                      # the first read: a page with no end mark
        self.assertEqual((len(lines), self.entry(self.A)["status"]), (1, "part"))
        self.patch("blast_check", self.boom)
        for i in range(1, 5):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.A)])
            self.assertEqual(lines[0], self.fault_note(self.A, i))
        self.assertEqual(lines[1], "NOTE blast watch: the second read of https://info.firstinspires.org/frc-fault-a failed in 4 runs. The first read gave a page with "
                                   "no end mark (</html>): the text can be a part of the email. The tracker stops the tries for this link. "
                                   "A person must read the email. Last cause: internal fault (RuntimeError).")
        e = self.entry(self.A)
        self.assertEqual((e["status"], e["part"], e["tries"], e["notes"]), ("read", 1, 4, 1))
        run, lines, reqs = self.poll()
        self.assertEqual((reqs, lines), ([ARCHIVE_URL], []))

    def test_count_is_stored_also_if_no_line_is_printed(self):
        self.new_links([self.B, self.A])
        self.patch("flag", self.boom, tracker.Run)                                          # each line gives a fault
        for i in range(1, 5):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.B), email_url(self.A)])       # the fault of the first email does not stop the second email
            self.assertEqual(lines, [])
            self.assertEqual(self.health(run)[0], "error")
            self.assertEqual([self.entry(n)["tries"] for n in (self.B, self.A)], [i, i])
        self.assertIn("BLAST WATCH WARNING: a line was not printed (RuntimeError)", self.health(run)[1])
        self.assertEqual([self.entry(n)["status"] for n in (self.B, self.A)], ["stopped", "stopped"])
        for _ in range(3):
            run, lines, reqs = self.poll()
            self.assertEqual(reqs, [ARCHIVE_URL])                                           # 8 requests in all for the 2 emails

    def test_request_budget_with_faults_and_failed_reads(self):
        names = ["frc-mix-5", "frc-mix-4", "frc-mix-3", "frc-mix-2", "frc-mix-1"]
        self.new_links(names, {"frc-mix-4": 404, "frc-mix-2": 500})
        real = tracker.blast_check

        def check(doc, prof=None):
            if "frc-mix-5" in doc or "frc-mix-1" in doc:
                raise RuntimeError("built fault")
            return real(doc, prof)
        self.patch("blast_check", check)
        counts = {}
        for i in range(12):
            run, lines, reqs = self.poll()
            got = self.info(reqs)
            self.assertLessEqual(len(got), tracker.BLAST_MAX_READS)                         # 2 email requests at most for each poll
            self.assertEqual(len(got), len(set(got)))                                       # each address 1 time at most in a run
            for u in got:
                counts[u] = counts.get(u, 0) + 1
        self.assertEqual(counts, {email_url("frc-mix-5"): 4, email_url("frc-mix-4"): 4, email_url("frc-mix-3"): 1, email_url("frc-mix-2"): 4, email_url("frc-mix-1"): 4})
        self.assertEqual({n: self.entry(n)["status"] for n in names}, {"frc-mix-5": "stopped", "frc-mix-4": "stopped", "frc-mix-3": "read", "frc-mix-2": "stopped", "frc-mix-1": "stopped"})
        self.assertEqual(self.info(reqs), [])

    def test_texts_of_the_fault(self):
        self.new_links([self.A])
        self.patch("blast_check", self.boom)
        run, lines, reqs = self.poll()
        for part in (email_url(self.A), "internal fault", "RuntimeError", "A person must read the email if the fault stays."):
            self.assertIn(part, lines[0])
        self.assertLessEqual(len(lines[0]), tracker.LINE_MAX)
        self.assertNotIn("—", "".join(lines))
        self.assertIsNone(re.search(r"\babout\b", "".join(lines) + self.health(run)[1]))


class Round53M3TitleAndTexts(Round53Case):
    """M3: no control character and no Markdown link text of an email in a line, in the state file or in the report."""
    TITLES = ("a | b | c", "x](https://evil.example/y) [z", "line 1\n## 9. Fake section\n| a | b |", "\x1b[31mred\x1b[0m \x07 bell", "<script>alert(1)</script>",
              "&#x202e;reversed", "`code` ![img](https://evil.example/i.png) <https://evil.example>", "zero​width ⁦iso⁩ ﻿bom \x7f \x85   end",
              "back\\", "[a][b]", "\\[x\\]\\(y\\)", "t" * 5000, "&#27;&#x1b;&#8238;&#x200B;k")
    ROW_RX = re.compile(r"\| \[([^\[\]()<>`|\\]+)\]\((https://info\.firstinspires\.org/[a-z0-9-]+)\) \| ([^\[\]()<>`|\\]*) \| ([^\[\]<>`|\\]*) \| ([^\[\]()<>`|\\]*) \| ([0-9-]+) \|")

    def title_of(self, t):
        return tracker.blast_title(f"<html><head><title>{t}</title></head><body></body></html>")

    def test_title_has_no_control_character(self):
        for c in R53_BAD:
            got = self.title_of(f"Team{c}Blast A{c}{c} B")
            self.assertIn(got, ("TeamBlast A B", "Team Blast A B"), hex(ord(c)))
            self.assertEqual(self.title_of(c), "", hex(ord(c)))
        self.assertEqual(self.title_of("".join(R53_BAD)), "")
        self.assertEqual(self.title_of("line 1\nline 2\tline 3\r\nline 4"), "line 1 line 2 line 3 line 4")     # a line break is a space: the words stay 2 words
        self.assertEqual(self.title_of("\x1b[31mred\x1b[0m \x07 bell"), "[31mred[0m bell")
        self.assertEqual(self.title_of("&#x202e;reversed &#8234;x&#x2066;y"), "reversed xy")
        self.assertEqual(self.title_of("  Team   Blast:  December 3, 2027  "), "Team Blast: December 3, 2027")
        self.assertEqual(self.title_of("A &amp; B (C) [D]"), "A & B (C) [D]")                # the printed line keeps these characters
        self.assertEqual(self.title_of(("\x1b" * 3 + "T") * 600), "T" * tracker.VALUE_MAX)   # the length limit stays
        self.assertEqual(self.title_of("\x07 " * 500 + "late"), "late")
        for t in self.TITLES:
            self.assertIsNone(R53_BAD_RX.search(self.title_of(t)), repr(t))
            self.assertLessEqual(len(self.title_of(t)), tracker.VALUE_MAX)

    def test_clean_function(self):
        self.assertEqual(tracker.blast_clean(" a\x00b \n c‮ ", 10), "ab c")
        self.assertEqual(tracker.blast_clean("x" * 500), "x" * tracker.VALUE_MAX)
        for odd in (None, "", 0, 12, 10 ** 5000, b"x", ["a"], {"a": 1}):
            self.assertIsInstance(tracker.blast_clean(odd), str)
            self.assertIsInstance(tracker.blast_cell(odd, 20), str)
        self.assertEqual(tracker.blast_cell("x](https://evil.example/y) [z", 80), "x https evil.example/y z")    # pass 2: no address start "://"
        self.assertEqual(tracker.blast_cell("a | b ` c \\ d <e> !f", 80), "a b c d e !f")
        self.assertEqual(tracker.blast_cell("[]()<>`|\\", 80), "")
        self.assertEqual(tracker.blast_cell("[x] " * 100, 30), "x " * 13 + "x...")           # pass 2: the limit, and a cut text ends with "..."

    def test_text_function_has_no_control_character(self):
        for c in R53_BAD:
            res = r53_check(f"<p>The pu{c}mp and the kit{c}of{c}parts.</p><p>A{c}B {c} C</p>")
            self.assertIsNone(R53_BAD_RX.search(res["text"].replace("\n", "")), hex(ord(c)))
            self.assertEqual(res["text"].count("\n"), 1, hex(ord(c)))
            for s in res["notes"] + [s for w, s in res["alert"]] + res["words"]:
                self.assertIsNone(R53_BAD_RX.search(s), hex(ord(c)))
            self.assertIn(res["text"], ("The pump and the kitofparts.\nAB C", "The pu mp and the kit of parts.\nA B C"), hex(ord(c)))
        res = r53_check("<p>The pump \x1b[31m is in the ‮kit\x07 here.</p>")
        self.assertEqual((res["text"], res["words"]), ("The pump [31m is in the kit here.", ["pump"]))
        self.assertEqual(r53_check("<p>The pu\x1bmp</p>")["words"], ["pump"])                # a control character in a word: the word is found
        self.assertEqual(r53_check("<p>AM\x00-\x7f5901</p>")["words"], ["AM-5901"])

    def test_lines_state_snapshot_and_events_through_the_handler(self):
        names = [f"frc-ttl-{i}" for i in range(len(self.TITLES))]
        self.new_links(names, {n: page_of("<p>The pump \x1b[31m is in the ‮kit\x07 [a](https://evil.example/s) here.</p>", title=t) for n, t in zip(names, self.TITLES)})
        out, events = [], []
        for _ in range(7):
            run, lines, reqs = self.poll()
            out += lines
            events += run.events
        emails = [l for l in out if l.startswith("ALERT blast watch: the email '")]
        self.assertEqual(len(emails), len(self.TITLES))
        for l in out:
            self.assertIsNone(R53_BAD_RX.search(l), repr(l[:200]))
            self.assertLessEqual(len(l), tracker.LINE_MAX)
        self.assertIn("Sentence: [pump] The pump [31m is in the kit [a](https://evil.example/s) here.", emails[0])
        for e in events:
            self.assertIsNone(R53_BAD_RX.search(e["title"] + e["detail"].replace("\n", "")), e["kind"])
        st = self.state()
        for n in names:
            e = st["links"][email_url(n)]
            self.assertEqual(e["status"], "read")
            self.assertIsNone(R53_BAD_RX.search(e["title"] + e["last"] + "".join(e["words"])), n)
            snap = (tracker.SNAP_DIR / "blast_watch" / f"{n}.txt").read_text(encoding="utf-8")
            self.assertIsNone(R53_BAD_RX.search(snap.replace("\n", "")), n)
        self.assertEqual(st["links"][email_url("frc-ttl-3")]["title"], "[31mred[0m bell")
        self.assertEqual(st["links"][email_url("frc-ttl-7")]["title"], "zerowidth iso bom end")
        self.assertEqual(st["links"][email_url("frc-ttl-12")]["title"], "k")

    def rows(self):
        return [l for l in tracker.blast_lines(self.cfg) if l.startswith("| [")]

    def test_title_in_the_report_cell(self):
        self.poll()
        st = self.state()
        top = st["order"][:3]
        for i in range(0, len(self.TITLES), 3):
            group = self.TITLES[i:i + 3]
            for u, t in zip(top, group):
                st["links"][u].update({"title": html_unescape(t)[:tracker.VALUE_MAX], "status": "read"})
            (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(st))
            rows = self.rows()
            self.assertEqual(len(rows), 3)
            for u, row in zip(top, rows):
                m = self.ROW_RX.fullmatch(row)
                self.assertIsNotNone(m, row)
                self.assertEqual(m.group(2), u)                                             # the link of the cell goes to the email address
                self.assertEqual(row.count("|"), 6)
                self.assertEqual(row.count("]("), 1)                                        # one Markdown link in the row
                self.assertNotIn("![", row)
                self.assertIsNone(R53_BAD_RX.search(row))
        st["links"][top[0]]["title"] = "x](https://evil.example/y) [z"
        st["links"][top[1]]["title"] = "[]()<>`|\\"                                         # no text is left: the cell shows the name of the email
        st["links"][top[2]]["title"] = "a | b | c"
        (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(st))
        rows = self.rows()
        self.assertTrue(rows[0].startswith(f"| [x https evil.example/y z]({top[0]}) | "), rows[0])       # pass 2: no address start "://"
        self.assertTrue(rows[1].startswith(f"| [{top[1].rsplit('/', 1)[1]}]({top[1]}) | "), rows[1])
        self.assertTrue(rows[2].startswith(f"| [a b c]({top[2]}) | "), rows[2])

    def test_report_row_of_an_email_with_a_hostile_title_through_the_handler(self):
        self.new_links(["frc-ttl-x"], {"frc-ttl-x": page_of("<p>The pump is in the kit.</p>", title="x](https://evil.example/y) [z")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.entry("frc-ttl-x")["title"], "x](https://evil.example/y) [z")   # the state keeps the title of the page
        row = self.rows()[0]
        self.assertTrue(row.startswith("| [x https evil.example/y z](https://info.firstinspires.org/frc-ttl-x) | "), row)      # pass 2
        self.assertTrue(row.endswith(" | read | pump | 0 |"), row)
        self.assertIsNotNone(self.ROW_RX.fullmatch(row), row)

    def test_report_row_of_an_email_with_no_title(self):
        self.new_links(["frc-ttl-n"], {"frc-ttl-n": page_of("<p>The pump is in the kit.</p>").replace(b"<title>Team Blast: test</title>", b"")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.entry("frc-ttl-n")["title"], "(no title)")
        row = self.rows()[0]
        self.assertTrue(row.startswith("| [(no title)](https://info.firstinspires.org/frc-ttl-n) | "), row)   # the fixed text keeps its parentheses
        self.assertTrue(row.endswith(" | read | pump | 0 |"), row)
        self.assertEqual((row.count("|"), row.count("]("), row.count("["), row.count("(")), (6, 1, 1, 2))

    def test_other_texts_of_the_state_in_the_report(self):
        self.poll()
        st = self.state()
        top = st["order"][:3]
        bad = "\x1b[31m [a](https://evil.example/c) | <b> `c` ‮ \\ \n## 9. Fake"
        st["links"][top[0]].update({"status": "not read", "tries": 2, "last": bad, "first_seen": bad[:40]})
        st["links"][top[1]].update({"status": "read", "words": [bad[:80], "pump | [w](https://evil.example/w)"], "notes": 3})
        st["links"][top[2]].update({"status": "stopped", "tries": 4, "last": "HTTP 301 redirect not followed (rule: no redirect for this address): https://evil.example/[x](y)|z"})
        st["last_ok"] = bad[:40]
        (tracker.STATE_DIR / "blast_watch.json").write_text(json.dumps(st))
        L = tracker.blast_lines(self.cfg)
        rows = [l for l in L if l.startswith("| [")]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertIsNotNone(self.ROW_RX.fullmatch(row), row)
            self.assertEqual((row.count("|"), row.count("](")), (6, 1))
        for l in L:
            self.assertIsNone(R53_BAD_RX.search(l), l)
            self.assertNotIn("](https://evil", l)
            self.assertFalse(l.startswith("## 9"))
        # pass 2: a cell has no address start ("://"), thus a viewer makes no link from the address of a cause
        self.assertIn("| not read, waits (2 failed runs, last cause: 31m a https evil.example/c b c ## 9. Fake) |", rows[0])
        self.assertIn("| not read, the tracker stopped the tries (4 failed runs, last cause: HTTP 301 redirect not followed rule: no redirect for this address : "
                      "https evil.example/ x y z) |", rows[2])
        self.assertIn("Last read of the archive page: 31m a https evil.example/c b.", "\n".join(L))
        for l in L:
            self.assertNotIn("://evil", l)

    def test_cause_text_of_a_redirect_is_clean(self):
        self.new_links(["frc-red-a"], {"frc-red-a": (301, "https://info.firstinspires.org/x\x1b[31m%20[a](https://evil.example/c)|‮\x07y")})
        for i in range(1, 5):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url("frc-red-a")])                     # the tracker does not request the redirect address
            self.assertIsNone(R53_BAD_RX.search(self.health(run)[1]))
            self.assertIsNone(R53_BAD_RX.search(self.entry("frc-red-a")["last"]))
            for l in lines:
                self.assertIsNone(R53_BAD_RX.search(l), l)
        self.assertEqual(len(lines), 1)
        self.assertIn("Last cause: HTTP 301 redirect not followed (rule: no redirect for this address): https://info.firstinspires.org/x[31m%20[a](http", lines[0])
        row = self.rows()[0]
        self.assertIsNotNone(self.ROW_RX.fullmatch(row), row)
        # pass 2: no address start in the cell, and a cut cause ends with "..."
        self.assertIn("last cause: HTTP 301 redirect not followed rule: no redirect for this address : https info.firstinspires.org/...) |", row)

    def test_saved_emails_keep_their_titles(self):
        for name in TOP5:
            doc = blast_email(name).decode("utf-8", "replace")
            self.assertEqual(tracker.blast_title(doc), tracker.page_title(doc))
        self.assertEqual(tracker.blast_title(blast_email(NEWEST).decode("utf-8", "replace")), "Team Blast: December 3, 2027")


def html_unescape(s: str) -> str:
    import html
    return html.unescape(s)


class Round53M4HealthText(Round53Case):
    """M4: the health note has 300 characters. The stopped links come before the causes, and a cause has 60 characters at most."""
    S1, S2, F1, F2, X1 = "frc-blast-12-17-26", "frc-blast-12-10-26", "frc-blast-12-31-26", "frc-blast-12-24-26", "frc-blast-01-07-27"
    STOPPED = "2 STOPPED LINKS (not read, a person must read): frc-blast-12-17-26, frc-blast-12-10-26"
    LONG = "https://info.firstinspires.org/" + "long-address-of-a-redirect-" * 6

    def two_stopped_links(self):
        self.new_links([self.S1, self.S2], {self.S1: 404, self.S2: 404})
        for _ in range(4):
            run, lines, reqs = self.poll()
        self.assertEqual([self.entry(n)["status"] for n in (self.S1, self.S2)], ["stopped", "stopped"])
        return run

    def more_links(self, names, answers):
        self.archive = archive_with(self.archive, [email_url(n) + "?hsLang=en" for n in names])
        self.site.update({email_url(n): a for n, a in answers.items()})

    def test_cause_has_60_characters_at_most(self):
        self.new_links([self.F1], {self.F1: (301, self.LONG)})
        run, lines, reqs = self.poll()
        status, note = self.health(run)
        self.assertRegex(note, r"^\d+ lines; blast watch: 0 new emails read, 1 wait; EMAIL NOT READ: frc-blast-12-31-26: "
                               r"HTTP 301 redirect not followed \(rule: no redirect for thi\.\.\.$")
        self.assertEqual(len(note.split("frc-blast-12-31-26: ")[1]), tracker.BLAST_CAUSE_MAX)
        self.assertEqual(len(self.entry(self.F1)["last"]), 120)                             # the state file and the NOTE keep the longer text
        self.assertEqual(tracker.blast_health("head", [], [], [], [], 0, [("n", "HTTP 404")]), "head; EMAIL NOT READ: n: HTTP 404")

    def test_stopped_links_come_before_the_causes(self):
        run = self.two_stopped_links()
        note = self.health(run)[1]                                                          # the run that stops the 2 links
        self.assertRegex(note, r"^\d+ lines; blast watch: 0 new emails read, 0 wait; " + re.escape(self.STOPPED)
                               + r"; EMAIL NOT READ: frc-blast-12-17-26: HTTP 404; frc-blast-12-10-26: HTTP 404$")

    def test_2_failed_reads_and_2_stopped_links(self):
        self.two_stopped_links()
        self.more_links([self.F1, self.F2], {self.F1: (301, self.LONG), self.F2: (301, self.LONG)})
        for _ in range(2):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), [email_url(self.F1), email_url(self.F2)])
            status, note = self.health(run)
            self.assertEqual(status, "error")
            self.assertLess(len(note), 300)                                                 # the note was not cut
            m = re.fullmatch(r"\d+ lines; blast watch: 0 new emails read, 2 wait; " + re.escape(self.STOPPED)
                             + r"; EMAIL NOT READ: frc-blast-12-31-26: (HTTP 301 redirect not followed .*\.\.\.); frc-blast-12-24-26: (HTTP 301 redirect not followed .*\.\.\.)", note)
            self.assertIsNotNone(m, note)
            self.assertEqual(len(m.group(1)), len(m.group(2)))
            self.assertGreaterEqual(len(m.group(1)), 40)
            self.assertLessEqual(len(m.group(1)), tracker.BLAST_CAUSE_MAX)

    def test_1_failed_read_1_fault_and_2_stopped_links(self):
        self.two_stopped_links()
        self.more_links([self.F1, self.X1], {self.F1: (301, self.LONG), self.X1: page_of("<p>Text of the email frc-blast-01-07-27.</p>")})
        real = tracker.blast_check

        def check(doc, prof=None):
            if "frc-blast-01-07-27" in doc:
                raise RuntimeError("built fault")
            return real(doc, prof)
        self.patch("blast_check", check)
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url(self.F1), email_url(self.X1)])
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertLess(len(note), 300)
        self.assertRegex(note, r"^\d+ lines; blast watch: 0 new emails read, 2 wait; " + re.escape(self.STOPPED) + r"; INTERNAL FAULT: frc-blast-01-07-27 \(RuntimeError\); "
                               r"EMAIL NOT READ: frc-blast-12-31-26: HTTP 301 redirect not followed \(rule: no redirect for thi\.\.\.$")

    def test_worst_case_2_failed_reads_2_stopped_links_and_1_fault(self):
        cause = "HTTP 500 curl: (22) The requested URL returned error: 500 while the client waited for the next part of the answer of the server"
        head = "blast watch: 0 new emails read, 599 wait"
        fails = [(self.F1, cause), (self.F2, cause)]
        note = "112 lines; " + tracker.blast_health(head, [self.S1, self.S2], [(self.X1, "RuntimeError")], [], [], 0, fails)
        self.assertLessEqual(len(note), 300)                                                # each part is complete in the health note
        m = re.fullmatch(r"112 lines; blast watch: 0 new emails read, 599 wait; " + re.escape(self.STOPPED) + r"; INTERNAL FAULT: frc-blast-01-07-27 \(RuntimeError\); "
                         r"EMAIL NOT READ: frc-blast-12-31-26: (HTTP 500 curl: .*\.\.\.); frc-blast-12-24-26: (HTTP 500 curl: .*\.\.\.)", note)
        self.assertIsNotNone(m, note)
        self.assertEqual((len(m.group(1)), len(m.group(2))), (23, 23))
        # the fault of the text function has a longer text: the function gives the short form, and each part is complete
        note = "112 lines; " + tracker.blast_health(head, [self.S1, self.S2], [], [self.X1], [], 0, fails)
        self.assertLessEqual(len(note), 300)
        m = re.fullmatch(r"112 lines; blast watch: 0 new emails read, 599 wait; " + re.escape(self.STOPPED) + r"; TEXT FUNCTION FAULT: frc-blast-01-07-27; "
                         r"EMAIL NOT READ: frc-blast-12-31-26: (HTTP 500 curl: .*\.\.\.); frc-blast-12-24-26: (HTTP 500 curl: .*\.\.\.)", note)
        self.assertIsNotNone(m, note)
        self.assertGreaterEqual(min(len(m.group(1)), len(m.group(2))), tracker.BLAST_CAUSE_MIN)

    def test_each_combination_of_one_poll_is_in_the_note(self):
        """2 emails at most in one poll. Each email: a read with no answer (first or second read), an internal fault, a fault
        of the text function, a page with no end mark (first or second read) or a good read. 0 to 5 stopped links."""
        import itertools
        cause = "HTTP 500 " + "x" * 111
        names = [f"frc-blast-11-{i:02d}-26" for i in range(10, 20)]
        n = cut_notes = 0
        for emails in itertools.combinations_with_replacement(("fail", "fail2", "broken", "text", "part", "part2", "ok"), 2):
            for n_stop in range(6):
                for gone in (0, 1, 12):
                    it = iter(names)
                    fails, broken, faults, parts = [], [], [], []
                    for k in emails:
                        name = next(it)
                        if k in ("fail", "fail2"):
                            fails.append((name + (" (second read)" if k == "fail2" else ""), cause))
                        elif k == "broken":
                            broken.append((name, "UnicodeDecodeError"))
                        elif k == "text":
                            faults.append(name)
                        elif k in ("part", "part2"):
                            parts.append(name + (" (2 reads, no more read)" if k == "part2" else ""))
                    stopped = [next(it) for _ in range(n_stop)]
                    text = tracker.blast_health("blast watch: 0 new emails read, 599 wait", stopped, broken, faults, parts, gone, fails)
                    note = ("12345 lines; " + text)[:300]                               # the form of the health note
                    # pass 2 (defect 5): the note is not cut. If the causes have no room, the note has the names with no cause.
                    self.assertLessEqual(len(text), tracker.BLAST_NOTE_MAX, (emails, n_stop, gone))
                    self.assertEqual(note, "12345 lines; " + text)
                    names_only = bool(fails) and "HTTP 500" not in text
                    for part in ([name if names_only else f"{name}: HTTP 500" for name, c in fails] + [f"{name} (UnicodeDecodeError)" for name, k in broken]
                                 + faults + parts + stopped[:2]):
                        self.assertIn(part, note, (emails, n_stop, gone))
                    for head, some in (("STOPPED LINK", stopped), ("INTERNAL FAULT: ", broken), ("TEXT FUNCTION FAULT", faults), ("PAGE WITH NO END MARK", parts),
                                       ("EMAIL NOT READ: ", fails), (" left the ", gone)):
                        self.assertEqual(head in note, bool(some), (head, emails, n_stop, gone))
                    if fails and gone:                                                  # pass 2: the causes are the last part
                        self.assertLess(text.index(" left the "), text.index("EMAIL NOT READ: "))
                    if not names_only:
                        self.assertEqual(text.count("HTTP 500 "), len(fails))
                        for name, c in fails:
                            shown = text.split(name + ": ")[1].split(";")[0]
                            self.assertTrue(tracker.BLAST_CAUSE_MIN <= len(shown) <= tracker.BLAST_CAUSE_MAX and shown.endswith("..."), shown)
                    cut_notes += names_only
                    n += 1
        self.assertEqual(n, 28 * 6 * 3)
        self.assertEqual(cut_notes, 7)                  # a failed second read and a page with no end mark in 2 reads, 2 or more stopped links, links that left the page

    def test_short_form_and_long_names(self):
        text = tracker.blast_health("head", ["s1", "s2", "s3", "s4", "s5"], [], ["t1"], ["p1"], 2, [("f1", "HTTP 404")])
        self.assertEqual(text, "head; 5 STOPPED LINKS (not read, a person must read): s1, s2, s3, ...; TEXT FUNCTION FAULT (a person must read the email): t1; "
                               "PAGE WITH NO END MARK (the text can be a part of the email): p1; 2 links left the archive page before a read; EMAIL NOT READ: f1: HTTP 404")
        long = "x" * 60
        text = tracker.blast_health("head", [long + str(i) for i in range(5)], [], ["t1"], ["p1"], 1, [("f1", "HTTP 404")])       # too long: the short form
        self.assertEqual(text, "head; 5 STOPPED LINKS (not read, a person must read): " + long + "0, " + long + "1, ...; TEXT FUNCTION FAULT: t1; "
                               "PAGE WITH NO END MARK: p1; 1 link left the page; EMAIL NOT READ: f1")   # pass 2: the causes are the last part; no room here: the name only
        text = tracker.blast_health("head", [long + str(i) for i in range(5)], [], ["t1"], [], 1, [("f1", "HTTP 404")])
        self.assertEqual(text, "head; 5 STOPPED LINKS (not read, a person must read): " + long + "0, " + long + "1, ...; TEXT FUNCTION FAULT: t1; "
                               "1 link left the page; EMAIL NOT READ: f1: HTTP 404")
        self.assertEqual(tracker.blast_health("head", [], [], [], [], 0, []), "head")
        self.new_links(["m4-" + "y" * 70], {"m4-" + "y" * 70: 404})
        run, lines, reqs = self.poll()
        self.assertIn("EMAIL NOT READ: m4-" + "y" * 18 + "...: HTTP 404", self.health(run)[1])    # a name has 24 characters at most in the health text
        self.assertIn("(m4-" + "y" * 70 + ": HTTP 404)", lines[0])                                  # the NOTE has the full name


# ---------------------------------------------------------------- round 53, pass 2: 5 defects of the pass 1 verifier
class Round53Pass2TwoReadings(Round53Case):
    """Defect 1: the alert check has 2 readings of the page (the text, and the text in the lines of the page source).
    A line break of the page source and a control character hide no alert word that the code of round 52 found."""
    # (body of the page, alert words of the code of round 52 (commit 8837c91))
    BASE = (("<dl><dt>Kickoff kit, quantity 2</dt>\n<dd>AM 5901</dd></dl>", ["AM 5901"]),
            ("<pre>Kickoff kit, quantity 2\nAM 5901</pre>", ["AM 5901"]),
            ("<center>Lot 2</center>\n<center>AM5901</center>", ["AM5901"]),
            ("<p>Each team gets 2\nAM 5901 units.</p>", ["AM 5901"]),
            ("<figcaption>Fig 2</figcaption>\n<figcaption>AM 5901</figcaption>", ["AM 5901"]),
            ("<address>Suite 8</address>\n<address>AM 5901</address>", ["AM 5901"]),
            ("<option>2</option>\n<option>AM 5901</option>", ["AM 5901"]),
            ("<span>Quantity 2</span>\n<span>AM 5901</span>", ["AM 5901"]),
            ("<dd>The pump list has 2</dd>\n<dd>AM5901</dd>", ["pump", "AM5901"]),
            ("<p>at 8\nAM 5901 is here.</p>", ["AM 5901"]),
            ("<p>at 8\r\nAM5901 is here.</p>", ["AM5901"]),
            ("<p>8\n\nam 5901 is here.</p>", ["AM 5901"]),
            ("<p>10\nAM 59 is here.</p>", ["AM 59"]),
            ("<p>PM 3\nAM 5901 Main St is here.</p>", ["AM 5901"]),
            ("<p>No. 3\nAM 5901 is here.</p>", ["AM 5901"]),
            ("<p>Ships 7&#10;AM 5901 is here.</p>", ["AM 5901"]),
            ("<p>at 8\x07AM 5901 is here.</p>", ["AM 5901"]),               # a control character between the number and AM
            ("<p>at 8 \x1b AM 5901 is here.</p>", ["AM 5901"]),
            ("<p>at 8‮AM 5901 is here.</p>", ["AM 5901"]),
            ("<p>FM/\x00AM 5901 is here.</p>", ["AM 5901"]),
            ("<dt>AM</dt><dd>5901</dd>", ["AM 5901"]),                      # the round 52 code read these 2 tags as a space
            ("<center>AM</center><center>5901</center>", ["AM 5901"]),
            ("<dt>hand</dt><dd>pump</dd>", ["pump"]),
            ("<option>in</option><option>flation</option>", ["inflation"]),
            ("<p>at 8\nAM5901 and later AM 5901.</p>", ["AM5901"]))
    # no alert word in the code of round 52, and no alert word now
    NONE = ("<p>9:15\nAM-5901</p>", "<p>Doors open 8\nAM. 5901 seats</p>", "<p>Each team gets 2 AM 5901 units.</p>", "<p>at 12\tAM 5901 Main St is here.</p>",
            "<pre>pu\nmp</pre>", "<p>at 8&#7;AM 5901 is here.</p>")

    def test_each_alert_word_of_round_52_stays(self):
        for body, words in self.BASE:
            res = r53_check(body)
            self.assertEqual(set(words) - set(res["words"]), set(), body)
            self.assertEqual(sorted(w for ws, s in res["alert"] for w in ws), sorted(res["words"]), body)     # each word has its sentence
            self.assertEqual(len(res["words"]), len(set(res["words"])), body)
            for ws, s in res["alert"]:
                self.assertIsNone(R53_BAD_RX.search(s), body)
                self.assertLessEqual(len(s), tracker.BLAST_SENTENCE_MAX)
        for body in self.NONE:
            self.assertEqual(r53_check(body)["words"], [], body)

    def test_the_4_cases_of_the_verifier(self):
        res = r53_check(self.BASE[0][0])                                    # (a) a list of definitions: 2 lines in a browser
        self.assertEqual((res["words"], res["alert"], res["text"], res["notes"]), (["AM 5901"], [(["AM 5901"], "AM 5901")], "Kickoff kit, quantity 2\nAM 5901", ["Kickoff kit, quantity 2"]))
        res = r53_check(self.BASE[1][0])                                    # (b) <pre>: the text has a space, the second reading has the line break
        self.assertEqual((res["words"], res["alert"], res["text"]), (["AM 5901"], [(["AM 5901"], "AM 5901")], "Kickoff kit, quantity 2 AM 5901"))
        res = r53_check(self.BASE[2][0])                                    # (c)
        self.assertEqual((res["words"], res["text"]), (["AM5901"], "Lot 2\nAM5901"))
        res = r53_check(self.BASE[3][0])                                    # (d) a line break in the text of one paragraph
        self.assertEqual((res["words"], res["alert"], res["text"]), (["AM 5901"], [(["AM 5901"], "AM 5901 units.")], "Each team gets 2 AM 5901 units."))

    def test_words_of_the_2_readings(self):
        res = r53_check("<p>at 8\nAM5901 and later AM 5901.</p>")
        self.assertEqual(res["words"], ["AM 5901", "AM5901"])                # the word of the text first, then the word of the second reading
        self.assertEqual(res["alert"], [(["AM 5901"], "at 8 AM5901 and later AM 5901."), (["AM5901"], "AM5901 and later AM 5901.")])
        res = r53_check("<p>at 8\x07AM 5901 \x1b[31m is‮ here.</p>")
        self.assertEqual((res["words"], res["alert"], res["text"]), (["AM 5901"], [(["AM 5901"], "at 8AM 5901 [31m is here.")], "at 8AM 5901 [31m is here."))
        res = r53_check("<p>The pump and part AM-5901.</p>")                 # the 2 readings give the same words: each word one time
        self.assertEqual((res["words"], len(res["alert"])), (["pump", "AM-5901"], 1))

    def test_text_in_the_lines_of_the_page_source(self):
        doc = "<p>a\nb</p><dl><dt>c</dt><dd>d</dd></dl>e\x07f<center>g</center>h"
        self.assertEqual(tracker.blast_marked(doc), ("a b\nc\nd\nef\ng\nh", False, False))
        self.assertEqual(tracker.blast_marked(doc, source=True), ("a\nb\nc\x01d\x01e\x07f\x01g\x01h", False, False))
        self.assertEqual(tracker.blast_marked("<p>x\x04y</p>", source=True)[0], "x\x04y")          # as the code of round 52: this character stays
        self.assertEqual(tracker.blast_marked(None, source=True), ("", False, False))
        self.assertEqual(tracker.blast_marked("<p>a\nb</p>" + "x" * tracker.BLAST_DOC_MAX, source=True)[1], True)
        self.assertEqual(tracker.blast_text("<p>a\nb</p>\n<p>c</p>"), "a b\nc")                     # the text for a person does not change
        for doc in ("&#" + "9" * 5000 + ";", "<p>" * 1000, "\x00\x01\x02\x03\x04", "<" * 500):
            self.assertIsInstance(tracker.blast_marked(doc, source=True)[0], str)

    def test_more_block_tags(self):
        self.assertEqual(len(tracker._BLAST_BLOCK_MORE), 26)
        self.assertEqual(tracker._BLAST_BLOCK_MORE & tracker._BLAST_BLOCK, frozenset())
        for tag in sorted(tracker._BLAST_BLOCK_MORE):
            self.assertEqual(tracker.blast_text(f"a<{tag}>b</{tag}>c"), "a\nb\nc", tag)                 # a line of its own in the text
            self.assertEqual(tracker.blast_text(f"a<{tag.upper()} class='x'>b</{tag.upper()}>c"), "a\nb\nc", tag)
            self.assertEqual(tracker.blast_marked(f"a<{tag}>b</{tag}>c", source=True)[0], "a\x01b\x01c", tag)       # as each tag that is not a block
            self.assertEqual(r53_check(f"<{tag}>kickoff</{tag}><{tag}>kit</{tag}>")["notes"], [], tag)   # 2 lines: no phrase across them
        for tag in ("span", "b", "a", "em", "font", "pres", "dlx", "centered"):
            self.assertEqual(tracker.blast_text(f"a <{tag}>b</{tag}> c"), "a b c", tag)

    def test_random_pages_have_each_word_of_the_2_readings(self):
        import random
        rnd = random.Random(5302)
        parts = ["2", "at 8", "10", "12", "9:15", "AM 5901", "AM5901", "AM-5901", "am 59", "AM 59", "pump", "kit", "KK-AM-59", "AM_5901", "needle", "kickoff", "FM/", ". ", " ",
                 "\n", "\r\n", "\t", "\n\n", "&#10;", "<br>", "</p><p>", "</dt>\n<dd>", "</dt><dd>", "<center>", "</center>", "<b>", "</b>", "<pre>", "</pre>", "<span>", "</span>",
                 "<td>", "</td>", "<option>", "\x07", "\x1b", "‮", "\x00", "\x04", "\x85", "&#7;", "<!-- x -->"]
        some = 0
        for i in range(400):
            doc = "<html><body><p>" + "".join(rnd.choice(parts) for _ in range(rnd.randint(2, 14))) + "</p></body></html>"
            first = tracker.blast_words(tracker.blast_marked(doc)[0], PROF)["words"]
            second = tracker.blast_words(tracker.blast_marked(doc, source=True)[0], PROF)["words"]
            res = tracker.blast_check(doc, PROF)
            self.assertEqual(res["words"][:len(first)], first, repr(doc))
            self.assertEqual(set(res["words"]), set(first) | set(second), repr(doc))
            self.assertEqual(len(res["words"]), len(set(res["words"])), repr(doc))
            self.assertEqual(sorted(w for ws, s in res["alert"] for w in ws), sorted(res["words"]), repr(doc))
            for ws, s in res["alert"]:
                self.assertIsNone(R53_BAD_RX.search(s), repr(doc))
            self.assertIsNone(R53_BAD_RX.search(res["text"].replace("\n", "")), repr(doc))
            some += bool(set(second) - set(first))
        self.assertGreater(some, 5)                     # the test has pages with a word of the second reading only

    def test_the_3_cases_of_m1_stay(self):
        for broken, plain in Round53M1SourceLineBreak.PAIRS:
            a, b = r53_check(broken), r53_check(plain)
            self.assertEqual((a["notes"], a["words"], a["alert"], a["text"]), (b["notes"], b["words"], b["alert"], b["text"]), broken)

    def test_lines_through_the_handler(self):
        bodies = {"frc-two-a": self.BASE[0][0], "frc-two-b": self.BASE[1][0], "frc-two-c": self.BASE[2][0], "frc-two-d": self.BASE[3][0]}
        self.new_links(["frc-two-a", "frc-two-b"], {n: page_of(bodies[n]) for n in ("frc-two-a", "frc-two-b")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-two-a"), email_url("frc-two-b")])
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-two-a) has 1 alert word: AM 5901. Sentence: [AM 5901] AM 5901",
                                 "ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-two-b) has 1 alert word: AM 5901. Sentence: [AM 5901] AM 5901"])
        self.archive = archive_with(self.archive, [email_url(n) + "?hsLang=en" for n in ("frc-two-c", "frc-two-d")])
        self.site.update({email_url(n): page_of(bodies[n]) for n in ("frc-two-c", "frc-two-d")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-two-c"), email_url("frc-two-d")])                # one request for each email
        self.assertEqual(lines, ["ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-two-c) has 1 alert word: AM5901. Sentence: [AM5901] AM5901",
                                 "ALERT blast watch: the email 'Team Blast: test' (https://info.firstinspires.org/frc-two-d) has 1 alert word: AM 5901. "
                                 "Sentence: [AM 5901] AM 5901 units."])
        self.assertEqual([self.entry(n)["words"] for n in sorted(bodies)], [["AM 5901"], ["AM 5901"], ["AM5901"], ["AM 5901"]])
        snap = (tracker.SNAP_DIR / "blast_watch" / "frc-two-d.txt").read_text(encoding="utf-8")
        self.assertIn("Each team gets 2 AM 5901 units.", snap.split("\n"))                                 # the stored text is the text for a person

    def test_time_of_the_2_readings(self):
        import time
        n = 200000
        for part in ("2\nAM 5901\n", "at 8\x07AM 5901 ", "<dt>AM</dt>\n<dd>5901</dd>", "<pre>2\nAM 59\n</pre>", "<center>2</center>\n", "8\r\nAM5901 pump\n", "x\n" * 3 + "<span>2</span>\n"):
            doc = (part * (n // len(part) + 1))[:n]
            t0 = time.perf_counter()
            res = tracker.blast_check(doc, PROF)
            self.assertLess(time.perf_counter() - t0, 5.0, repr(part))
            self.assertLessEqual(len(res["words"]), 12)


class Round53Pass2ReportText(Round53Case):
    """Defects 2 and 3: the text of an email and the cause of a failed read make no Markdown link and no image in the report."""
    TITLE = "![a](https://evil.example/p.png) [click](https://evil.example/y)"
    BODY = ("<p>The kickoff kit list is [here](https://evil.example/s) ![i](https://evil.example/i.png). Mail x@evil.example or see www.evil.example "
            "and https://evil.example/t &amp;#x202e; `now` &lt;b&gt;.</p><p>A pump is in the kit.</p>")

    def report(self, run, ts=None):
        tracker.EVENTS.write_text("".join(json.dumps(e) + "\n" for e in run.events))
        tracker.write_report(self.cfg, ts or run.ts, run.health)
        return tracker.REPORT.read_text()

    def test_safe_function(self):
        self.assertEqual(tracker.blast_safe("a [b](https://evil.example/c) ![d](e) <f> `g` h|i \\ &#x202e; x@evil.example www.evil.example WWW.E.F awww.z (k)\nline 2"),
                         "a  b (https evil.example/c) ! d (e)  f   g  h i    #x202e; x evil.example  evil.example  E.F awww.z (k)\nline 2")
        self.assertEqual(tracker.blast_safe("Team Blast: December 3, 2027 (part 1), 50% - it's \"new\"!"), "Team Blast: December 3, 2027 (part 1), 50% - it's \"new\"!")
        for odd in (None, "", 0, 12, 10 ** 5000, b"x", ["a"], {"a": 1}):
            self.assertIsInstance(tracker.blast_safe(odd), str)
        self.assertEqual(tracker.blast_cell("Q&A &#x202e; &amp;#65; a@evil.example www.evil.example ftp://h/x (k)", 200), "Q A #x202e; amp;#65; a evil.example evil.example ftp h/x k")
        self.assertEqual(tracker.blast_cell("x" * 50, 20), "x" * 17 + "...")
        self.assertEqual(tracker.blast_cell("x" * 20, 20), "x" * 20)

    def test_event_of_a_different_source_does_not_change(self):
        e = {"ts": "t", "source": "s", "kind": "page_changed", "title": "[x](https://evil.example/y) <b> & `c`", "url": "https://example.org/a",
             "detail": "![i](https://evil.example/i.png)\nline 2", "score": 5, "hits": ["w1", "w2"]}
        self.assertEqual(tracker.fmt_event(e), "- **[5]** `s` [x](https://evil.example/y) <b> & `c`  \n  <https://example.org/a>  \n  watch words: w1, w2\n"
                                               "  > ![i](https://evil.example/i.png)\n  > line 2")
        for kind in ("baseline", "lane_goods", "product_changed", "field_changed", "blast", "x_blast_email", ""):
            self.assertEqual((tracker.event_text(dict(e, kind=kind), "title"), tracker.event_text(dict(e, kind=kind), "detail")), (e["title"], e["detail"]), kind)
        self.assertEqual(tracker.event_text({"kind": "page_changed"}, "detail"), "")

    def test_event_of_the_blast_watch(self):
        u = "https://info.firstinspires.org/frc-x"
        e = {"ts": "t", "source": "s", "kind": "blast_email", "url": u, "score": 5, "hits": [],
             "title": f"blast watch: the email '[x](https://evil.example/y)' ({u}) has 1 alert word: pump. Sentence: [pump] A <b>pump</b>.",
             "detail": "![i](https://evil.example/i.png)\nline 2"}
        self.assertEqual(tracker.fmt_event(e), "- **[5]** `s` blast watch: the email ' x (https evil.example/y)' (https://info.firstinspires.org/frc-x) has 1 alert word: pump. "
                                               "Sentence:  pump  A  b pump /b .  \n  <https://info.firstinspires.org/frc-x>\n  > ! i (https evil.example/i.png)\n  > line 2")
        for kind in ("blast_email", "blast_fault", "blast_not_read", "blast_wait", "blast_first_read", "blast_state"):
            for key in ("title", "detail"):
                got = tracker.event_text(dict(e, kind=kind), key)
                self.assertIsNone(re.search(r"[\[\]<>`|\\&@]|www\.", got), (kind, key))
                self.assertEqual(got.count("://"), got.count(u))
        for odd in ({"kind": "blast_email"}, {"kind": "blast_email", "title": 12, "url": 5}, {"kind": "blast_email", "title": None, "url": ""},
                    {"kind": "blast_email", "title": "[a](b)", "url": ["x"]}):
            self.assertIsInstance(tracker.event_text(odd, "title"), str)
        self.assertEqual(tracker.event_text({"kind": "blast_email", "title": "[a](b)", "url": ["x"]}, "title"), " a (b)")

    def test_sections_1_to_4_of_the_report(self):
        self.new_links(["frc-md-a"], {"frc-md-a": page_of(self.BODY, title=self.TITLE)})
        run, lines, reqs = self.poll()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith(f"ALERT blast watch: the email '{self.TITLE}' (https://info.firstinspires.org/frc-md-a) has 1 alert word: pump."), lines[0])
        ev = [e for e in run.events if e["kind"] == "blast_email"]
        self.assertEqual(len(ev), 1)
        self.assertIn(self.TITLE, ev[0]["title"])                                           # the event keeps the text
        self.assertIn("[here](https://evil.example/s)", ev[0]["detail"])
        report = self.report(run)
        part = report.split("## 5. Source health")[0]
        self.assertIn("blast watch: the email '! a (https evil.example/p.png)  click (https evil.example/y)' (https://info.firstinspires.org/frc-md-a) has 1 alert word: pump. "
                      "Sentence:  pump  A pump is in the kit.", part.split("## 2.")[0])
        self.assertIn("\n  <https://info.firstinspires.org/frc-md-a>", part)
        self.assertIn("  >   The kickoff kit list is  here (https evil.example/s) ! i (https evil.example/i.png).", part)
        for bad in ("](", "![", "://evil", "www.evil", "@evil", "&#", "<b>", "`now`"):
            self.assertNotIn(bad, part, bad)
        found = re.findall(r"https?://[^\s)>]+", part)
        self.assertEqual(found, ["https://info.firstinspires.org/frc-md-a"] * 3 + ["https://www.firstinspires.org/resources/library/frc/team-blast-archive"])
        self.assertIn("  > address: https://info.firstinspires.org/frc-md-a\n", part)     # the 3 addresses of the email: the title, the address line, the detail
        self.assertIn("  > The kickoff kit list is  here (https evil.example/s) ! i (https evil.example/i.png). Mail x evil.example or see  evil.example and "
                      "https evil.example/t  #x202e;  now   b .\n", part)
        # section 4 (alerts of the last 14 days) in the report of a later run
        report = self.report(run, ts="2099-01-01T00:00:00Z")
        part = report.split("## 4. Alerts from the last 14 days")[1].split("## 5. Source health")[0]
        self.assertIn("blast watch: the email '! a (https evil.example/p.png)  click (https evil.example/y)' (https://info.firstinspires.org/frc-md-a) has 1 alert word: pump.", part)
        self.assertIn(" <https://info.firstinspires.org/frc-md-a>", part)
        for bad in ("](", "![", "://evil"):
            self.assertNotIn(bad, part, bad)

    def test_cause_cell_has_no_address_that_a_viewer_makes_a_link(self):
        self.new_links(["frc-md-b"], {"frc-md-b": (301, "https://evil.example/login?a=1&b=2&c=3")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.info(reqs), [email_url("frc-md-b")])
        self.assertEqual(self.entry("frc-md-b")["last"], "HTTP 301 redirect not followed (rule: no redirect for this address): https://evil.example/login?a=1&b=2&c=3")
        rows = [l for l in tracker.blast_lines(self.cfg) if l.startswith("| [")]
        self.assertEqual(rows[0].split(" | ")[2], "not read, waits (1 failed runs, last cause: HTTP 301 redirect not followed rule: no redirect for this address : "
                                                  "https evil.example/login?a=1 ...)")
        self.assertEqual(rows[0].count("://"), 1)                                           # the link of the cell to the email
        self.assertIn("(frc-md-b: HTTP 301 redirect not followed (rule: no redirect for this address): https://evil.example/login?a=1&b=2&c=3)", lines[0])   # the printed line keeps the cause
        report = self.report(run)
        part = report.split("## 5. Source health")[0]
        self.assertIn("frc-md-b: HTTP 301 redirect not followed (rule: no redirect for this address): https evil.example/login?a=1 b=2 c=3", part)
        self.assertNotIn("://evil", report)

    def test_title_with_a_character_reference_as_text(self):
        self.new_links(["frc-md-c"], {"frc-md-c": page_of("<p>Plain.</p>", title="Team &amp;#x202e;Blast &amp;amp; Q&amp;A a@evil.example www.evil.example")})
        run, lines, reqs = self.poll()
        self.assertEqual(self.entry("frc-md-c")["title"], "Team &#x202e;Blast &amp; Q&A a@evil.example www.evil.example")
        row = [l for l in tracker.blast_lines(self.cfg) if l.startswith("| [")][0]
        self.assertTrue(row.startswith("| [Team #x202e;Blast amp; Q A a evil.example evil.example](https://info.firstinspires.org/frc-md-c) | "), row)
        report = self.report(run)
        for bad in ("&#", "&amp;", "@evil", "www.evil"):
            self.assertNotIn(bad, report, bad)

    def test_health_note_with_an_error_text_of_curl(self):
        def fake_run(cmd, capture_output=False, timeout=None, real=subprocess.run):
            if cmd[-1] == email_url("frc-md-d"):
                self.cmds.append(list(cmd))
                return type("P", (), {"returncode": 28, "stdout": b"", "stderr": b"curl: (28) [x](https://evil.example/z) ![i](https://evil.example/i.png) <b> www.evil.example a@evil.example"})()
            return real(cmd, capture_output=capture_output, timeout=timeout)
        self.new_links(["frc-md-d"], {"frc-md-d": 200})
        subprocess.run = fake_run
        run, lines, reqs = self.poll()
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; blast watch: 0 new emails read, 1 wait; EMAIL NOT READ: frc-md-d: curl exit 28: curl: \(28\) x \(https evil.example/z\) ! i \(ht\.\.\.$")
        self.assertIn("(frc-md-d: curl exit 28: curl: (28) [x](https://evil.example/z) ![i](https://evil.example/i.png) <b> www.evil.example a@evil.exa...).", lines[0])   # the printed line keeps the text
        report = self.report(run)
        for bad in ("](https://evil", "![", "://evil", "www.evil", "@evil", "<b>"):
            self.assertNotIn(bad, report, bad)
        tail = "x" * 40 + " [x](https://evil.example/z) <b> &#1; a@b.example www.c.example"
        text = tracker.blast_health("head", [], [], [], [], 0, [("n", tracker.one_line(tracker.blast_safe(tail)))])
        self.assertEqual(text, "head; EMAIL NOT READ: n: " + "x" * 40 + " x (https evil.ex...")


class Round53Pass2Faults(Round53Case):
    """Defect 4: a fault in a line of the watch does not stop the watch, and one email gives its event and its line one time at most."""
    A, B = "frc-late-a", "frc-late-b"

    class Boom(Exception):
        pass

    def blast_events(self, run, kind="blast_email"):
        return [e for e in run.events if e["kind"] == kind]

    def test_fault_in_each_event_call_of_the_watch(self):
        self.new_links([self.A, self.B])
        real = tracker.Run.emit

        def emit(run, src, kind, *a, **k):
            if kind.startswith("blast_"):
                raise self.Boom("built fault")
            return real(run, src, kind, *a, **k)
        self.patch("emit", emit, tracker.Run)
        for i in range(1, 7):
            run, lines, reqs = self.poll()
            status, note = self.health(run)
            self.assertEqual(self.info(reqs), [email_url(self.A), email_url(self.B)] if i <= 4 else [], i)      # 4 runs, then the links stop
            self.assertEqual((lines, self.blast_events(run)), ([], []))
            self.assertNotIn("BLAST WATCH FAULT", note)
            if i <= 4:
                self.assertEqual(status, "error")
                self.assertIn("BLAST WATCH WARNING: a line was not printed (Boom); blast watch: 0 new emails read, " + ("2 wait" if i < 4 else "0 wait"), note)
                self.assertIn("INTERNAL FAULT: frc-late-a (Boom), frc-late-b (Boom)", note)                    # the health text has the names of the emails
            self.assertEqual([(self.entry(n)["status"], self.entry(n)["tries"]) for n in (self.A, self.B)], [("not read" if i < 4 else "stopped", min(i, 4))] * 2)
        self.assertIn("2 STOPPED LINKS (not read, a person must read): frc-late-a, frc-late-b", note)

    def test_fault_in_the_note_of_a_repaired_state_and_of_the_first_read(self):
        (tracker.STATE_DIR).mkdir(parents=True, exist_ok=True)
        (tracker.STATE_DIR / "blast_watch.json").write_text('{"links": 5}')
        real = tracker.Run.flag

        def flag(run, src, level, kind, *a, **k):
            if kind in ("blast_state", "blast_first_read"):
                raise self.Boom("built fault")
            return real(run, src, level, kind, *a, **k)
        self.patch("flag", flag, tracker.Run)
        self.site[email_url("frc-blast-12-3-26")] = 404
        run, lines, reqs = self.poll()
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertRegex(note, r"^\d+ lines; BLAST STATE REPAIRED; BLAST WATCH WARNING: a line was not printed \(Boom\); blast watch: first read, 40 links stored; "
                               r"0 new emails read, 1 wait; EMAIL NOT READ: frc-blast-12-3-26: HTTP 404$")
        self.assertEqual(len(self.state()["links"]), 40)                                    # the watch did its work

    def test_fault_after_the_line_is_printed(self):
        self.new_links([self.A, self.B], {self.A: page_of("<p>A pump is in the kit.</p>", title="Team Blast: a")})
        real = tracker.Run.flag

        def flag(run, src, level, kind, title, *a, **k):
            real(run, src, level, kind, title, *a, **k)
            if kind == "blast_email" and "frc-late-a" in title:
                raise self.Boom("built fault after the print")
        self.patch("flag", flag, tracker.Run)
        n_lines = n_events = 0
        for i in range(1, 7):
            run, lines, reqs = self.poll()
            mine = [l for l in lines if l.startswith("ALERT blast watch: the email 'Team Blast: a'")]
            n_lines += len(mine)
            n_events += len([e for e in self.blast_events(run) if e["url"] == email_url(self.A)])
            self.assertEqual(self.info(reqs), [email_url(self.A), email_url(self.B)] if i == 1 else [], i)   # no second read of the email
            e = self.entry(self.A)
            self.assertEqual((e["status"], e["tries"], e["words"], e["last"]), ("read", 1, ["pump"], "internal fault (Boom) in the line step, after the event of the email"))
            self.assertEqual(self.entry(self.B)["status"], "read")                          # the fault does not stop the next email
            status, note = self.health(run)
            if i == 1:
                self.assertEqual(lines[0], "ALERT blast watch: the email 'Team Blast: a' (https://info.firstinspires.org/frc-late-a) has 1 alert word: pump. "
                                           "Sentence: [pump] A pump is in the kit.")
                self.assertEqual(lines[1], "NOTE blast watch: the work for the email https://info.firstinspires.org/frc-late-a had an internal fault (Boom) in the line step, "
                                           "after the tracker wrote the event of the email. The report has the event. It is possible that the line of the email was not "
                                           "printed. The tracker does not read the email again. A person must read the email if the fault stays.")
                self.assertEqual(len(lines), 3)
                self.assertEqual(len(self.blast_events(run, "blast_fault")), 1)
                self.assertEqual(status, "error")
                self.assertRegex(note, r"^\d+ lines; blast watch: 2 new emails read, 0 wait; INTERNAL FAULT: frc-late-a \(Boom\)$")
            else:
                self.assertEqual((lines, status), ([], "ok"))
        self.assertEqual((n_lines, n_events), (1, 1))                                       # one line and one event for the email

    def test_fault_in_the_print_step(self):
        self.new_links([self.A, self.B], {self.A: page_of("<p>A pump is in the kit.</p>", title="Team Blast: a")})
        import builtins

        def bad_print(*a, **k):
            if a and str(a[0]).startswith(("ALERT blast", "NOTE blast")):
                raise self.Boom("built fault in print")
            return builtins.print(*a, **k)
        tracker.print = bad_print
        self.addCleanup(delattr, tracker, "print")
        n_events = 0
        for i in range(1, 6):
            run, lines, reqs = self.poll()
            n_events += len([e for e in self.blast_events(run) if e["url"] == email_url(self.A)])
            self.assertEqual(self.info(reqs), [email_url(self.A), email_url(self.B)] if i == 1 else [], i)
            self.assertEqual(lines, [])
            status, note = self.health(run)
            self.assertNotIn("BLAST WATCH FAULT", note)
            if i == 1:
                self.assertEqual(status, "error")
                self.assertRegex(note, r"^\d+ lines; BLAST WATCH WARNING: a line was not printed \(Boom\); blast watch: 2 new emails read, 0 wait; "
                                       r"INTERNAL FAULT: frc-late-a \(Boom\), frc-late-b \(Boom\)$")
                self.assertEqual([e["kind"] for e in run.events if e["kind"].startswith("blast_")], ["blast_email", "blast_fault", "blast_email", "blast_fault"])
                tracker.EVENTS.write_text("".join(json.dumps(e) + "\n" for e in run.events))
                tracker.write_report(self.cfg, run.ts, run.health)
                self.assertIn("frc-late-a) has 1 alert word: pump.", tracker.REPORT.read_text().split("## 2.")[0])      # the report has the ALERT of the email
            self.assertEqual([(self.entry(n)["status"], self.entry(n)["tries"]) for n in (self.A, self.B)], [("read", 1), ("read", 1)])
        self.assertEqual(n_events, 1)

    def test_fault_before_the_event_is_a_failed_run(self):
        self.new_links([self.A, self.B])
        real = tracker.Run.flag

        def flag(run, src, level, kind, title, *a, **k):
            if kind == "blast_email" and "frc-late-a" in title:
                raise self.Boom("built fault before the event")
            real(run, src, level, kind, title, *a, **k)
        self.patch("flag", flag, tracker.Run)
        for i in range(1, 6):
            run, lines, reqs = self.poll()
            self.assertEqual(self.info(reqs), ([email_url(self.A), email_url(self.B)] if i == 1 else [email_url(self.A)]) if i <= 4 else [], i)
            e = self.entry(self.A)
            self.assertEqual((e["status"], e["tries"], e["last"]), ("not read" if i < 4 else "stopped", min(i, 4), "internal fault (Boom)"))
            self.assertEqual(len([e for e in self.blast_events(run) if e["url"] == email_url(self.A)]), 0)
            if i <= 4:
                self.assertIn("NOTE blast watch: the work for the email https://info.firstinspires.org/frc-late-a had an internal fault (Boom). "
                              f"The tracker counts a failed run for this link ({i} of 4). A person must read the email if the fault stays.", lines)
        self.assertEqual(self.entry(self.B)["status"], "read")

    def test_page_with_no_link_and_a_fault_in_print(self):
        self.poll()
        self.archive = "<html><body><p>No link.</p></body></html>" + "<p>Filler.</p>" * 2000
        tracker.print = self.boom_print
        self.addCleanup(delattr, tracker, "print")
        run, lines, reqs = self.poll()
        self.assertEqual((self.info(reqs), lines), ([], []))
        status, note = self.health(run)
        self.assertEqual(status, "error")
        self.assertIn("blast watch: NO EMAIL LINK on the archive page (40 stored links), no request", note)

    @staticmethod
    def boom_print(*a, **k):
        raise RuntimeError("built fault in print")


class Round53Pass2HealthText(unittest.TestCase):
    """Defect 5: each part of the health text is in the 300 characters of the health note, also with warnings in the head."""
    CAUSE = "HTTP 500 curl: (22) The requested URL returned error: 500 while the client waited for the next part of the answer of the server"
    S = ["frc-blast-12-17-26", "frc-blast-12-10-26"]
    F = [("frc-blast-12-31-26", CAUSE), ("frc-blast-12-24-26", CAUSE)]
    HEAD = "blast watch: 0 new emails read, 2 wait"
    WARN = ("BLAST STATE REPAIRED", "BLAST STATE NOT SAVED (OSError): the next run can read an email again", "BLAST WATCH WARNING: the profile was not read",
            "BLAST WATCH WARNING: a line was not printed (RuntimeError)")
    LABELS = ("STOPPED LINK", "INTERNAL FAULT: ", "TEXT FUNCTION FAULT", "PAGE WITH NO END MARK", " left the ", "EMAIL NOT READ: ")

    def test_cases_of_the_verifier(self):
        for warn in self.WARN[1:]:
            for gone in (0, 3):
                text = tracker.blast_health(warn + "; " + self.HEAD, self.S, [], [], [], gone, self.F)
                self.assertLessEqual(len(text), tracker.BLAST_NOTE_MAX, text)
                for part in [warn.split(" (")[0], self.HEAD, "2 STOPPED LINKS (not read, a person must read): frc-blast-12-17-26, frc-blast-12-10-26",
                             "EMAIL NOT READ: frc-blast-12-31-26", "frc-blast-12-24-26"] + (["; 3 links left the "] if gone else []):
                    self.assertIn(part, text)
                self.assertTrue(text.endswith("frc-blast-12-24-26") or text.endswith("..."), text)          # the reads with no answer are the last part
        text = tracker.blast_health(self.HEAD, self.S, [], ["frc-blast-12-31-26"], ["frc-blast-12-31-26"], 0, self.F[1:])     # a fault of the text function and no end mark
        self.assertEqual(text, "blast watch: 0 new emails read, 2 wait; 2 STOPPED LINKS (not read, a person must read): frc-blast-12-17-26, frc-blast-12-10-26; "
                               "TEXT FUNCTION FAULT: frc-blast-12-31-26; PAGE WITH NO END MARK: frc-blast-12-31-26; EMAIL NOT READ: frc-blast-12-24-26: HTTP 500 curl: (22) The requested ...")
        self.assertEqual(len(text), tracker.BLAST_NOTE_MAX)
        text = tracker.blast_health(self.HEAD, self.S, [], [], [], 150, self.F)                              # the count of links that left the page
        self.assertEqual(text, "blast watch: 0 new emails read, 2 wait; 2 STOPPED LINKS (not read, a person must read): frc-blast-12-17-26, frc-blast-12-10-26; "
                               "150 links left the archive page before a read; EMAIL NOT READ: frc-blast-12-31-26: HTTP 500 curl: (22) The...; "
                               "frc-blast-12-24-26: HTTP 500 curl: (22) The...")
        self.assertEqual(len(text), tracker.BLAST_NOTE_MAX)

    def test_the_4_forms(self):
        f = tracker.blast_health
        self.assertEqual(f("head", ["s1"], [("b1", "K")], ["t1"], ["p1"], 2, [("f1", "HTTP 404")]),
                         "head; 1 STOPPED LINK (not read, a person must read): s1; INTERNAL FAULT: b1 (K); TEXT FUNCTION FAULT (a person must read the email): t1; "
                         "PAGE WITH NO END MARK (the text can be a part of the email): p1; 2 links left the archive page before a read; EMAIL NOT READ: f1: HTTP 404")
        long = "n" * 18
        text = f(self.WARN[1] + "; " + self.HEAD, [long] * 3, [], [], [], 1, [(long, self.CAUSE), (long, self.CAUSE)])    # the names with no cause
        self.assertEqual(text, self.WARN[1] + "; " + self.HEAD + f"; 3 STOPPED LINKS (not read, a person must read): {long}, {long}, ...; 1 link left the page; "
                                                                 f"EMAIL NOT READ: {long}, {long}")
        self.assertEqual(len(text), 280)
        text = f(self.WARN[1] + "; " + self.HEAD, [long[:12]], [], [], [], 1, [(long[:12], self.CAUSE), (long[:12], self.CAUSE)])     # the short form: each cause has an equal part
        self.assertEqual(text, self.WARN[1] + "; " + self.HEAD + "; 1 STOPPED LINK (not read, a person must read): nnnnnnnnnnnn; 1 link left the page; "
                                                                 "EMAIL NOT READ: nnnnnnnnnnnn: HTTP 500 curl: (22)...; nnnnnnnnnnnn: HTTP 500 curl: (22)...")
        long = "n" * 24
        text = f(self.WARN[1] + "; " + self.HEAD, [long] * 3, [], [], [], 1, [(long, self.CAUSE), (long, self.CAUSE)])    # the count form
        self.assertEqual(text, "BLAST STATE NOT SAVED; blast watch: 0 new emails read, 2 wait; 3 STOPPED LINKS; 1 link left the page; EMAIL NOT READ: 2")
        text = f("; ".join(self.WARN) + "; " + self.HEAD, [long] * 600, [(long, "K" * 40)], [long], [long + " (2 reads, no more read)"], 599, [(long + " (second read)", self.CAUSE)])
        self.assertEqual(text, "BLAST STATE REPAIRED; BLAST STATE NOT SAVED; WARNING: the profile was not read; WARNING: a line was not printed; "
                               "blast watch: 0 new emails read, 2 wait; 600 STOPPED LINKS; INTERNAL FAULT: 1; TEXT FUNCTION FAULT: 1; PAGE WITH NO END MARK: 1; "
                               "599 links left the page; EMAIL NOT READ: 1")
        self.assertEqual(f("head", [], [], [], [], 0, []), "head")
        self.assertEqual(f("", ["a"], [("b", "K")], ["c"], ["d"], 1, [("e", "")]),
                         "; 1 STOPPED LINK (not read, a person must read): a; INTERNAL FAULT: b (K); TEXT FUNCTION FAULT (a person must read the email): c; "
                         "PAGE WITH NO END MARK (the text can be a part of the email): d; 1 link left the archive page before a read; EMAIL NOT READ: e: ")

    def test_each_combination_with_warnings_has_each_part(self):
        import itertools
        kind = "K" * 37 + "..."                             # the longest text of an exception class
        warns = ("BLAST STATE REPAIRED", f"BLAST STATE NOT SAVED ({kind}): the next run can read an email again", "BLAST WATCH WARNING: the profile was not read",
                 f"BLAST WATCH WARNING: a line was not printed ({kind})")
        name = "frc-blast-" + "y" * 11 + "..."              # a name of 24 characters
        cause = "HTTP 301 redirect not followed (rule: no redirect for this address): " + "x" * 60
        n = 0
        for r in range(5):
            for warn in itertools.combinations(warns, r):
                for first in (False, True):
                    head = "blast watch: first read, 200 links stored; 0 new emails read, 199 wait" if first else "blast watch: 2 new emails read, 199 wait"
                    kinds = ("fail", "fail2", "broken", "text", "part", "part2", "text+part", "ok")
                    for emails in ([(k,) for k in kinds] if first else itertools.combinations_with_replacement(kinds, 2)):
                        for n_stop in ((0,) if first else (0, 1, 2, 3, 600)):
                            for gone in ((0,) if first else (0, 1, 599)):
                                fails = [(name + (" (second read)" if k == "fail2" else ""), cause) for k in emails if k in ("fail", "fail2")]
                                broken = [(name, kind) for k in emails if k == "broken"]
                                faults = [name for k in emails if "text" in k]
                                parts = [name + (" (2 reads, no more read)" if k == "part2" else "") for k in emails if "part" in k]
                                text = tracker.blast_health("; ".join(warn + (head,)), [name] * n_stop, broken, faults, parts, gone, fails)
                                self.assertLessEqual(len(text), tracker.BLAST_NOTE_MAX, text)
                                for label, some in zip(self.LABELS, (n_stop, broken, faults, parts, gone, fails)):
                                    self.assertEqual(label in text, bool(some), (label, text))
                                self.assertIn(head.split("; ")[-1], text)
                                for w in warn:
                                    self.assertIn(w.split(" (")[0].replace("BLAST WATCH WARNING: ", "WARNING: "), text.replace("BLAST WATCH WARNING: ", "WARNING: "))
                                n += 1
        self.assertEqual(n, 16 * (36 * 5 * 3 + 8))


def tearDownModule():
    if (HERE / "tmp").is_dir() and not any((HERE / "tmp").iterdir()):
        (HERE / "tmp").rmdir()
    assert GUARD_HITS == [], f"a test tried a network or subprocess call: {GUARD_HITS}"


if __name__ == "__main__":
    unittest.main(verbosity=1)
