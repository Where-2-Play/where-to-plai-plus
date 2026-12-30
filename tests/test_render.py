"""Functional tests for the worksheet-view renderer (render.py).

They check that the renderer turns any wtp-data.json into the right markup: every
map cell, stacked notes, every factor and overall level, the WS1 tree and its
statuses, the WS3 columns, the dartboard rings, escaping and the CSP, broken or
odd input, and the output-folder guard. The data is artificial on purpose: these
tests are about the renderer working, not about the scores making sense.

Standard library only, Python 3.9 or newer:

    python3 -m unittest discover -s tests -v
"""
import base64
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[1]
# WTP_RENDER points the tests at another render.py, e.g. an older one for a check that they fail.
RENDER = pathlib.Path(os.environ.get("WTP_RENDER") or
                      ROOT / "plugins/where-to-plai-plus/skills/worksheet-view/renderer/render.py")
STATIC = RENDER.parent / "static"
PAGES = ("overview", "ws1", "ws2", "ws3")
MARKER = ".where-to-play-navigator"

BANDS = ["low", "lowmid", "mid", "midhigh", "high", "highsuper", "super"]
LEVELS = {"Low": [0, 1], "Mid": [2, 3], "High": [4, 5], "Super High": [6, 7]}
FACTORS = ["reasonToBuy", "marketVolume", "economicViability",
           "implementationObstacles", "timeToRevenue", "externalRisks"]


# --- a small DOM, enough to query the renderer's markup ----------------------------

VOID = {"img", "input", "meta", "link", "br", "hr"}


class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children, self.texts = [], []

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def has(self, cls):
        return cls in self.classes

    def text(self):
        return "".join(self.texts) + "".join(c.text() for c in self.children)

    def iter(self):
        for c in self.children:
            yield c
            yield from c.iter()

    def find_all(self, tag=None, cls=None, **attrs):
        return [n for n in self.iter()
                if (tag is None or n.tag == tag) and (cls is None or n.has(cls))
                and all(n.attrs.get(k) == v for k, v in attrs.items())]

    def find(self, tag=None, cls=None, **attrs):
        found = self.find_all(tag, cls, **attrs)
        return found[0] if found else None


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {})
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.texts.append(data)


def dom(html_text):
    b = _Builder()
    b.feed(html_text)
    return b.root


def norm(s):
    return " ".join(s.split())


# --- running the renderer -----------------------------------------------------------

def run_render(src, out):
    return subprocess.run([sys.executable, "-I", str(RENDER), str(src), str(out)],
                          capture_output=True, text=True)


class Rendered:
    """Render `data` (a dict, or raw bytes) into a fresh temp folder."""

    def __init__(self, data):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = pathlib.Path(self._tmp.name)
        src = tmp / "wtp-data.json"
        if isinstance(data, bytes):
            src.write_bytes(data)
        else:
            src.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.out = tmp / "navigator"
        self.proc = run_render(src, self.out)
        self.html, self.dom = {}, {}
        if self.proc.returncode == 0:
            for p in PAGES:
                self.html[p] = (self.out / (p + ".html")).read_text(encoding="utf-8")
                self.dom[p] = dom(self.html[p])

    def close(self):
        self._tmp.cleanup()


def opp(app, customer, **extra):
    o = {"application": app, "customer": customer}
    o.update(extra)
    return o


class RenderCase(unittest.TestCase):
    def render(self, data):
        r = Rendered(data)
        self.addCleanup(r.close)
        self.assertEqual(r.proc.returncode, 0, r.proc.stdout + r.proc.stderr)
        return r


# --- the attractiveness map ----------------------------------------------------------

def map_boxes(r):
    el = r.dom["overview"].find("div", "attractiveness-map-element")
    return [n for n in el.children if n.has("box")]


def box_label(b):
    return (b.find("span", "sticky-note__app").text(), b.find("span", "sticky-note__title").text())


class MapTests(RenderCase):
    def test_every_cell_gets_its_position_classes_and_id(self):
        opps = [opp("A", "%s/%s" % (c, p), overallChallenge=c, overallPotential=p)
                for c in BANDS for p in BANDS]
        r = self.render({"opportunities": opps})
        boxes = map_boxes(r)
        self.assertEqual(len(boxes), 49)
        for b, o in zip(boxes, opps):
            c, p = o["overallChallenge"], o["overallPotential"]
            want = {"box"} | ({"x" + c} if c != "low" else set()) | ({"y" + p} if p != "low" else set())
            self.assertEqual(set(b.classes), want, o["customer"])
            self.assertEqual(b.attrs.get("id"), "Tooltip-%d%d" % (BANDS.index(p), BANDS.index(c)))
            self.assertIsNone(b.find("div", "count"))
            self.assertNotIn("title", b.attrs)
            self.assertEqual(box_label(b), ("A", o["customer"]))

    def test_notes_in_one_cell_are_stacked_with_count_and_hover(self):
        for n in range(1, 6):
            with self.subTest(notes=n):
                opps = [opp("App %d" % i, "Seg %d" % i, overallChallenge="high", overallPotential="mid")
                        for i in range(n)]
                boxes = map_boxes(self.render({"opportunities": opps}))
                self.assertEqual(len(boxes), n)
                steps = [set(b.classes) - {"box", "xhigh", "ymid"} for b in boxes]
                self.assertEqual(steps, [set()] + [{"second"}] + [{"third"}] * (n - 2) if n > 1 else [set()])
                for b in boxes[:-1]:
                    self.assertIsNone(b.find("div", "count"))
                    self.assertNotIn("title", b.attrs)
                top = boxes[-1]
                if n == 1:
                    self.assertIsNone(top.find("div", "count"))
                    self.assertNotIn("title", top.attrs)
                else:
                    self.assertEqual(top.find("div", "count").text(), str(n))
                    self.assertEqual(top.attrs["title"].split("\n"),
                                     ["App %d – Seg %d" % (i, i) for i in range(n)])

    def test_stacks_in_different_cells_are_independent(self):
        opps = [opp("A", "a1", overallChallenge="low", overallPotential="high"),
                opp("A", "b1", overallChallenge="super", overallPotential="super"),
                opp("A", "a2", overallChallenge="low", overallPotential="high"),
                opp("A", "c1", overallChallenge="mid", overallPotential="mid"),
                opp("A", "b2", overallChallenge="super", overallPotential="super")]
        boxes = {box_label(b)[1]: b for b in map_boxes(self.render({"opportunities": opps}))}
        self.assertNotIn("second", boxes["a1"].classes)
        self.assertIn("second", boxes["a2"].classes)
        self.assertEqual(boxes["a2"].find("div", "count").text(), "2")
        self.assertEqual(boxes["a2"].attrs["title"], "A – a1\nA – a2")
        self.assertEqual(boxes["b2"].attrs["title"], "A – b1\nA – b2")
        self.assertIsNone(boxes["c1"].find("div", "count"))

    def test_unscored_or_unknown_bands_stay_off_the_map(self):
        opps = [opp("A", "both", overallChallenge="mid", overallPotential="mid"),
                opp("A", "no scores"),
                opp("A", "only potential", overallPotential="high"),
                opp("A", "only challenge", overallChallenge="high"),
                opp("A", "unknown band", overallChallenge="extreme", overallPotential="mid"),
                opp("A", "empty band", overallChallenge="", overallPotential="mid"),
                opp("A", "null band", overallChallenge=None, overallPotential="mid")]
        self.assertEqual([box_label(b)[1] for b in map_boxes(self.render({"opportunities": opps}))],
                         ["both"])


# --- Worksheet 2: factor and overall scales -------------------------------------------

def filled(scale):
    return [i for i, s in enumerate(scale.find_all("div", "arrow-section")) if s.has("filled")]


def ws2_blocks(r):
    return r.dom["ws2"].find_all("div", "ws2-block")


def factor_scales(block):
    pot = block.find("div", "potential-section").find_all("div", "arrow-component")
    cha = block.find("div", "challenge-section").find_all("div", "arrow-component")
    return pot + cha


def overall_scales(block):
    return [o.find("div", "arrow-component") for o in block.find_all("div", "overall")]


class Ws2Tests(RenderCase):
    def test_every_level_fills_the_pair_under_its_label_for_every_factor(self):
        opps = [opp("A", level, showInWs2=True, factors={f: level for f in FACTORS},
                    overallPotential="mid", overallChallenge="mid") for level in LEVELS]
        r = self.render({"opportunities": opps})
        for block, level in zip(ws2_blocks(r), LEVELS):
            scales = factor_scales(block)
            self.assertEqual(len(scales), 6)
            for f, sc in zip(FACTORS, scales):
                self.assertEqual(len(sc.find_all("div", "arrow-section")), 8)
                self.assertEqual(filled(sc), LEVELS[level], "%s=%s" % (f, level))

    def test_factors_keep_their_own_row(self):
        levels = ["Low", "Mid", "High", "Super High", "Mid", "Low"]
        o = opp("A", "x", showInWs2=True, factors=dict(zip(FACTORS, levels)))
        block = ws2_blocks(self.render({"opportunities": [o]}))[0]
        self.assertEqual([filled(s) for s in factor_scales(block)], [LEVELS[v] for v in levels])

    def test_missing_or_unknown_levels_stay_empty(self):
        o = opp("A", "x", showInWs2=True,
                factors={"reasonToBuy": "High", "marketVolume": "Very High",
                         "economicViability": None, "implementationObstacles": "", "timeToRevenue": 3})
        block = ws2_blocks(self.render({"opportunities": [o]}))[0]
        self.assertEqual([filled(s) for s in factor_scales(block)], [[4, 5], [], [], [], [], []])
        self.assertEqual([filled(s) for s in overall_scales(block)], [[], []])

    def test_every_overall_band_fills_its_pair(self):
        opps = [opp("A", b, showInWs2=True, factors={}, overallPotential=b,
                    overallChallenge=BANDS[-1 - i]) for i, b in enumerate(BANDS)]
        r = self.render({"opportunities": opps})
        for i, block in enumerate(ws2_blocks(r)):
            pot, cha = overall_scales(block)
            self.assertEqual(filled(pot), [i, i + 1])
            self.assertEqual(filled(cha), [6 - i, 7 - i])

    def test_only_flagged_opportunities_get_a_block_first_one_shown(self):
        opps = [opp("A", "one", showInWs2=True, factors={}),
                opp("A", "not flagged", factors={"reasonToBuy": "High"}),
                opp("A", "no factors", showInWs2=True),
                opp("A", "factors not a dict", showInWs2=True, factors=["High"]),
                opp("B", "two", showInWs2=True, factors={}),
                opp("B", "three", showInWs2=True, factors={})]
        r = self.render({"opportunities": opps})
        blocks = ws2_blocks(r)
        self.assertEqual(len(blocks), 3)
        self.assertNotIn("style", blocks[0].attrs)
        self.assertTrue(all(b.attrs.get("style") == "display:none" for b in blocks[1:]))
        self.assertEqual([o.text() for o in r.dom["ws2"].find("select", id="ws2-select").find_all("option")],
                         ["A - one", "B - two", "B - three"])
        self.assertEqual(r.dom["ws2"].find("span", id="ws2-title-text").text(), "A - one")

    def test_a_single_or_no_opportunity_has_no_dropdown(self):
        r = self.render({"opportunities": [opp("A", "one", showInWs2=True, factors={})]})
        self.assertIsNone(r.dom["ws2"].find("select"))
        r = self.render({"opportunities": []})
        self.assertEqual(ws2_blocks(r), [])
        self.assertEqual(r.dom["ws2"].find("span", id="ws2-title-text").text(), "")


# --- Worksheet 1: abilities and the application -> segment tree ------------------------

def ws1_columns(r):
    return r.dom["ws1"].find_all("div", "opportunity-section")


def ws1_rows(col):
    """(kind, status classes, value) for every row of a column: seg, sub or blank."""
    rows = []
    for d in col.find("div", "customer-section").find_all("div", "segment-input"):
        inp = d.find("input")
        kind = "sub" if d.has("sub") else "seg" if d.has("set") else "blank"
        status = sorted(set(d.classes) & {"wtp-out", "wtp-parked"})
        onset = inp.has("is-on-set")
        rows.append((kind, status + (["on-set"] if onset else []), inp.attrs.get("value")))
    return rows


class Ws1Tests(RenderCase):
    def test_statuses_mark_each_row(self):
        opps = [opp("A", "on", status="onSet"), opp("A", "out", status="screenedOut"),
                opp("A", "parked", status="parked"), opp("A", "none"),
                opp("A", "legacy on", isOnSet=True), opp("A", "legacy off", isOnSet=False),
                opp("A", "status wins", status="parked", isOnSet=True),
                opp("A", "unknown status", status="maybe")]
        r = self.render({"applications": [{"title": "A"}], "opportunities": opps})
        self.assertEqual(ws1_rows(ws1_columns(r)[0]), [
            ("seg", ["on-set"], "on"), ("seg", ["wtp-out"], "out"), ("seg", ["wtp-parked"], "parked"),
            ("seg", [], "none"), ("seg", ["on-set"], "legacy on"), ("seg", ["wtp-out"], "legacy off"),
            ("seg", ["wtp-parked"], "status wins"), ("seg", [], "unknown status"),
            ("blank", [], None)])

    def test_legend_only_when_something_is_not_on_the_set(self):
        cases = {"onSet": False, None: False, "screenedOut": True, "parked": True}
        for status, legend in cases.items():
            with self.subTest(status=status):
                o = opp("A", "x", **({"status": status} if status else {}))
                r = self.render({"applications": [{"title": "A"}], "opportunities": [o]})
                self.assertEqual(r.dom["ws1"].find("div", "wtp-legend") is not None, legend)

    def test_sub_segments_nest_under_their_segment(self):
        opps = [opp("A", "Parent", status="onSet"),
                opp("A", "Child 1", segment="Parent", status="parked"),
                opp("A", "Other", status="screenedOut"),
                opp("A", "Child 2", segment="Parent", status="onSet"),
                opp("A", "Orphan child", segment="Group only")]
        r = self.render({"applications": [{"title": "A"}], "opportunities": opps})
        self.assertEqual(ws1_rows(ws1_columns(r)[0]), [
            ("seg", ["on-set"], "Parent"), ("sub", ["wtp-parked"], "Child 1"),
            ("sub", ["on-set"], "Child 2"), ("seg", ["wtp-out"], "Other"),
            ("seg", [], "Group only"), ("sub", [], "Orphan child"), ("blank", [], None)])

    def test_has_sub_adds_one_empty_sub_row_only_without_subs(self):
        opps = [opp("A", "announces", hasSub=True), opp("A", "has one", hasSub=True),
                opp("A", "the one", segment="has one")]
        r = self.render({"applications": [{"title": "A"}], "opportunities": opps})
        self.assertEqual(ws1_rows(ws1_columns(r)[0]), [
            ("seg", [], "announces"), ("sub", [], None), ("seg", [], "has one"),
            ("sub", [], "the one"), ("blank", [], None)])

    def test_each_application_lists_only_its_segments_in_order(self):
        apps = [{"title": "A"}, {"title": "B", "deletable": True}, {"title": "Empty"}]
        opps = [opp("B", "b1"), opp("A", "a1"), opp("B", "b2"), opp("Unlisted", "u1"), opp("A", "a2")]
        r = self.render({"applications": apps, "opportunities": opps})
        cols = ws1_columns(r)
        self.assertEqual([c.find("input", "application-input").attrs["value"] for c in cols],
                         ["A", "B", "Empty"])
        self.assertEqual([[v for _, _, v in ws1_rows(c) if v] for c in cols], [["a1", "a2"], ["b1", "b2"], []])
        self.assertEqual([c.find("img", "delete-icon") is not None for c in cols], [False, True, False])

    def test_abilities_pad_to_four_rows_and_counters_count(self):
        abilities = [{"title": "One", "properties": ["p1"]},
                     {"title": "Six", "properties": ["a", "b", "c", "d", "e", "f"]},
                     {"title": "None"}]
        r = self.render({"abilities": abilities, "applications": [{"title": "A"}, {"title": "B"}]})
        secs = r.dom["ws1"].find_all("div", "ability-section")
        self.assertEqual([s.find("input", "ability-title").attrs["value"] for s in secs], ["One", "Six", "None"])
        props = [[i.attrs.get("value") for i in s.find_all("input") if not i.has("ability-title")] for s in secs]
        self.assertEqual(props, [["p1", "", "", ""], ["a", "b", "c", "d", "e", "f"], ["", "", "", ""]])
        self.assertEqual([norm(c.text()) for c in r.dom["ws1"].find_all("div", "counter")], ["3 / 8", "2 / 6"])


# --- Overview: the opportunity set ---------------------------------------------------

class SetTests(RenderCase):
    def test_only_on_set_opportunities_reach_the_set(self):
        opps = [opp("A", "on", status="onSet"), opp("A", "out", status="screenedOut"),
                opp("A", "parked", status="parked"), opp("A", "none"), opp("A", "legacy", isOnSet=True)]
        r = self.render({"opportunities": opps})
        notes = r.dom["overview"].find("div", "has-opportunity").find_all("textarea")
        self.assertEqual([n.text() for n in notes], ["on", "legacy"])

    def test_note_height_is_clamped_to_whole_pixels(self):
        cases = [(18, 18), (27, 27), (5, 10), (999, 200), (33.9, 33), ("40", 40), ("x", 18),
                 (None, 18), ("10px; color:red", 18)]
        opps = [opp("A", "n%d" % i, status="onSet", noteHeight=h) for i, (h, _) in enumerate(cases)]
        r = self.render({"opportunities": opps})
        notes = r.dom["overview"].find("div", "has-opportunity").find_all("textarea")
        heights = [re.search(r"height: (\d+)px;", n.attrs["style"]).group(1) for n in notes]
        self.assertEqual(heights, [str(want) for _, want in cases])
        self.assertTrue(all(n.attrs["style"].endswith("px;") for n in notes))


# --- Worksheet 3 ---------------------------------------------------------------------

def ws3_columns(r):
    return r.dom["ws3"].find_all("div", "select-opportunity-section")


def column_state(col):
    title = norm(col.find("span", "dropdown-title-black").text())
    groups = col.find_all("div", "selection-boxes")
    act = [[i for i, b in enumerate(g.find_all("div", "box")) if b.has("active")] for g in groups]
    checks = ["checked" in i.attrs for i in col.find_all("input", "checkbox")]
    return title, act, checks


class Ws3Tests(RenderCase):
    def test_primary_shows_once_in_the_top_row(self):
        opps = [opp("A", "prim", isPrimary=True, isCandidate=True, agileFocusOption="pursueNow"),
                opp("A", "cand", isCandidate=True)]
        r = self.render({"opportunities": opps})
        self.assertEqual(norm(r.dom["ws3"].find("span", "dropdown-title-primary").text()), "A - prim")
        self.assertEqual([column_state(c)[0] for c in ws3_columns(r)], ["A - cand"])

    def test_no_primary_leaves_the_top_row_empty(self):
        r = self.render({"opportunities": [opp("A", "cand", isCandidate=True)]})
        self.assertEqual(norm(r.dom["ws3"].find("span", "dropdown-title-primary").text()), "")
        self.assertEqual(len(ws3_columns(r)), 1)

    def test_relatedness_options_and_checkboxes(self):
        rel = ["none", "somewhat", "tightly", None, "very"]
        opps = []
        for i, pr in enumerate(rel):
            opps.append(opp("A", "c%d" % i, isCandidate=True, productRelatedness=pr,
                            marketRelatedness=rel[-1 - i], backupOption=i % 2 == 0,
                            growthOption=i % 3 == 0,
                            agileFocusOption=["pursueNow", "keepOpen", "placeInStorage", None, "x"][i]))
        r = self.render({"opportunities": opps})
        idx = {"none": [0], "somewhat": [1], "tightly": [2], None: [], "very": []}
        agile = {"pursueNow": [0], "keepOpen": [1], "placeInStorage": [2], None: [], "x": []}
        for col, o in zip(ws3_columns(r), opps):
            title, act, checks = column_state(col)
            self.assertEqual(title, "A - " + o["customer"])
            self.assertEqual(act, [idx[o["productRelatedness"]], idx[o["marketRelatedness"]],
                                   agile[o["agileFocusOption"]]])
            self.assertEqual(checks, [o["backupOption"], o["growthOption"]])

    def test_empty_columns_are_clamped_and_counted(self):
        cases = [(0, 0), (3, 3), (-2, 0), (99, 8), ("2", 2), ("many", 0), (None, 0)]
        for value, want in cases:
            with self.subTest(ws3EmptyColumns=value):
                r = self.render({"opportunities": [opp("A", "c", isCandidate=True)],
                                 "ws3EmptyColumns": value})
                cols = ws3_columns(r)
                self.assertEqual(len(cols), 1 + want)
                self.assertTrue(all(c.find("img", "delete-icon") for c in cols[1:]))
                self.assertTrue(all(column_state(c)[0] == "" for c in cols[1:]))
                self.assertEqual(norm(r.dom["ws3"].find("div", "counter").text()), "%d / 8" % (1 + want))


# --- the dartboard -------------------------------------------------------------------

STORAGE = ["left", "left second", "left third", "left fourth", "left fifth",
           "bottom", "bottom second", "bottom third", "bottom fourth",
           "right", "right second", "right third", "right fourth", "right fifth",
           "top-right-1", "top-right-2", "top-right-3"]
KEEP = ["left", "left second", "left third", "bottom", "bottom second",
        "right", "right second", "right third", "top-right-1", "top-right-2"]


def dart_boxes(r):
    el = r.dom["overview"].find("div", "agile-focus-element")
    return [n for n in el.children if n.has("box")]


class DartboardTests(RenderCase):
    def test_rings_slots_and_order(self):
        opps = ([opp("A", "p%d" % i, agileFocusOption="pursueNow") for i in range(3)]
                + [opp("A", "s%d" % i, agileFocusOption="placeInStorage") for i in range(len(STORAGE))]
                + [opp("A", "k%d" % i, agileFocusOption="keepOpen") for i in range(len(KEEP))]
                + [opp("A", "none"), opp("A", "null", agileFocusOption=None),
                   opp("A", "odd", agileFocusOption="later")])
        boxes = dart_boxes(self.render({"opportunities": opps}))
        got = [(box_label(b)[1], " ".join(c for c in b.classes if c != "box"), b.attrs.get("id")) for b in boxes]
        want = ([("s%d" % i, "place-in-storage " + s, "Tooltip-placeInStorage" if i >= 14 else None)
                 for i, s in enumerate(STORAGE)]
                + [("k%d" % i, "keep-open " + s, "Tooltip-keepOpen" if i >= 8 else None)
                   for i, s in enumerate(KEEP)]
                + [("p%d" % i, "pursue-now middle-%d" % (i + 1), "Tooltip-pursueNow") for i in range(3)])
        self.assertEqual(got, want)


# --- escaping, scripts and the CSP -----------------------------------------------------

EVIL = ['<script>alert(1)</script>', '"><img src=x onerror=alert(1)>', "' onmouseover='alert(1)",
        "&amp; <b>bold</b>"]


class SafetyTests(RenderCase):
    def evil_data(self, s):
        return {
            "title": s,
            "abilities": [{"title": s, "properties": [s]}],
            "applications": [{"title": s}],
            "opportunities": [
                opp(s, s, status="onSet", overallChallenge="mid", overallPotential="mid",
                    showInWs2=True, factors={}, isPrimary=True, agileFocusOption="pursueNow"),
                opp(s, s + " 2", segment=s, status="parked", overallChallenge="mid",
                    overallPotential="mid", showInWs2=True, factors={}, isCandidate=True,
                    agileFocusOption="keepOpen"),
            ],
        }

    def test_worksheet_text_is_escaped_everywhere(self):
        for s in EVIL:
            with self.subTest(payload=s):
                r = self.render(self.evil_data(s))
                for p in PAGES:
                    raw = r.html[p]
                    self.assertNotIn("<script>alert", raw, p)
                    self.assertNotIn("<img src=x", raw, p)
                    self.assertNotIn("<b>bold", raw, p)
                    self.assertNotIn("onmouseover='", raw, p)
                    self.assertNotIn(' onerror=', raw.replace("&#34;&gt;&lt;img src=x onerror=", ""), p)
                # the text still reads as typed, e.g. in the map's hover text
                top = map_boxes(r)[-1]
                self.assertEqual(top.attrs["title"], "%s – %s\n%s – %s 2" % (s, s, s, s))
                self.assertEqual(box_label(top), (s, s + " 2"))

    def test_only_the_two_fixed_scripts_run_and_the_csp_names_them(self):
        r = self.render(self.evil_data(EVIL[0]))
        for p in PAGES:
            nodes = r.dom[p].find_all("script")  # the parser finds <SCRIPT> and <script src> too
            self.assertEqual(len(nodes), 2 if p == "ws2" else 1, p)
            self.assertEqual([n.attrs for n in nodes], [{}] * len(nodes), p)
            scripts = [n.text() for n in nodes]
            csp = r.dom[p].find("meta", **{"http-equiv": "Content-Security-Policy"})
            self.assertIsNotNone(csp, p)
            policy = csp.attrs["content"]
            self.assertIn("default-src 'none'", policy)
            self.assertIn("base-uri 'none'", policy)
            self.assertIn("form-action 'none'", policy)
            hashes = re.findall(r"'sha256-([^']+)'", policy)
            want = [base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() for s in scripts]
            self.assertEqual(hashes, want, p)
            self.assertNotIn("unsafe-inline';", policy.split("style-src")[0])

    def test_pages_load_nothing_from_the_network(self):
        r = self.render(self.evil_data("x"))
        for p in PAGES:
            for n in r.dom[p].iter():
                for attr in ("src", "href"):
                    v = n.attrs.get(attr)
                    if v:
                        self.assertNotRegex(v, r"^(?i:[a-z]+:|//)", "%s %s=%s" % (p, attr, v))


# --- odd or broken input ---------------------------------------------------------------

class RobustnessTests(RenderCase):
    def test_empty_object_renders_all_pages(self):
        r = self.render({})
        self.assertEqual(sorted(r.html), sorted(PAGES))
        self.assertEqual(map_boxes(r), [])
        self.assertEqual(dart_boxes(r), [])

    def test_nulls_and_wrong_types_do_not_crash(self):
        cases = [
            {"opportunities": None, "applications": None, "abilities": None},
            {"opportunities": "x", "applications": {"title": "A"}, "abilities": 3},
            {"opportunities": [None, 1, "x", []], "applications": [None, 2, {}],
             "abilities": [None, {}, {"properties": None}, {"properties": "abc"}]},
            {"opportunities": [{}], "applications": [{"title": None}]},
            {"opportunities": [{"application": 1, "customer": 2, "status": None, "factors": None,
                                "showInWs2": True, "isCandidate": True, "noteHeight": [],
                                "overallPotential": 4, "overallChallenge": {}},
                               {"status": [1], "showInWs2": True, "factors": {"reasonToBuy": ["High"]},
                                "isCandidate": True, "productRelatedness": {}, "marketRelatedness": [],
                                "agileFocusOption": ["keepOpen"], "segment": None, "hasSub": "yes"}]},
            {"title": None, "ws3EmptyColumns": [1]},
        ]
        for data in cases:
            with self.subTest(data=data):
                self.render(data)

    def test_unicode_survives(self):
        s = "Grüße – 日本語 – emoji 🎧"
        r = self.render({"title": s, "applications": [{"title": s}],
                         "opportunities": [opp(s, s, status="onSet")]})
        self.assertEqual(ws1_columns(r)[0].find("input", "application-input").attrs["value"], s)

    def test_input_encodings(self):
        data = {"applications": [{"title": "Café"}], "opportunities": [opp("Café", "Ä")]}
        text = json.dumps(data, ensure_ascii=False)
        for label, raw in [("utf-8", text.encode("utf-8")),
                           ("utf-8 with BOM", b"\xef\xbb\xbf" + text.encode("utf-8")),
                           ("cp1252", text.encode("cp1252"))]:
            with self.subTest(encoding=label):
                r = self.render(raw)
                self.assertEqual(ws1_columns(r)[0].find("input", "application-input").attrs["value"], "Café")

    def assert_clean_error(self, proc, words):
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertIn(words, proc.stderr)

    def test_bad_input_gives_a_clear_message(self):
        for raw, words in [(b"{not json", "not valid JSON"), (b"[1, 2]", "one JSON object"),
                           (b"", "not valid JSON")]:
            with self.subTest(raw=raw):
                r = Rendered(raw)
                self.addCleanup(r.close)
                self.assert_clean_error(r.proc, words)
                self.assertFalse((r.out / "overview.html").exists())

    def test_missing_input_and_wrong_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_render(pathlib.Path(tmp) / "missing.json", pathlib.Path(tmp) / "out")
            self.assert_clean_error(proc, "can't read")
            proc = subprocess.run([sys.executable, "-I", str(RENDER)], capture_output=True, text=True)
            self.assert_clean_error(proc, "usage")


# --- the output folder ------------------------------------------------------------------

class OutputFolderTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = pathlib.Path(self._tmp.name)
        self.src = self.tmp / "wtp-data.json"
        self.src.write_text('{"title": "T"}', encoding="utf-8")

    def static_dirs(self):
        return {p.name for p in STATIC.iterdir() if p.is_dir()}

    def test_new_folder_gets_pages_marker_and_static_folders(self):
        out = self.tmp / "a" / "navigator"
        self.assertEqual(run_render(self.src, out).returncode, 0)
        names = {p.name for p in out.iterdir()}
        self.assertEqual(names, {p + ".html" for p in PAGES} | {MARKER} | self.static_dirs())

    def test_rendering_again_replaces_the_pages(self):
        out = self.tmp / "navigator"
        self.assertEqual(run_render(self.src, out).returncode, 0)
        (out / "css" / "stale.css").write_text("old", encoding="utf-8")
        self.src.write_text('{"title": "Second"}', encoding="utf-8")
        self.assertEqual(run_render(self.src, out).returncode, 0)
        self.assertFalse((out / "css" / "stale.css").exists())

    def test_an_empty_existing_folder_is_used(self):
        out = self.tmp / "empty"
        out.mkdir()
        self.assertEqual(run_render(self.src, out).returncode, 0)
        self.assertTrue((out / MARKER).exists())

    def test_a_foreign_folder_is_refused_and_left_alone(self):
        out = self.tmp / "project"
        (out / "css").mkdir(parents=True)
        (out / "css" / "mine.css").write_text("keep", encoding="utf-8")
        (out / "notes.md").write_text("keep", encoding="utf-8")
        proc = run_render(self.src, out)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("didn't make", proc.stderr)
        self.assertEqual((out / "css" / "mine.css").read_text(encoding="utf-8"), "keep")
        self.assertEqual({p.name for p in out.iterdir()}, {"css", "notes.md"})

    def test_a_folder_from_before_the_marker_is_accepted(self):
        out = self.tmp / "old"
        out.mkdir()
        for p in PAGES:
            (out / (p + ".html")).write_text("old", encoding="utf-8")
        (out / "css").mkdir()
        self.assertEqual(run_render(self.src, out).returncode, 0)
        self.assertTrue((out / MARKER).exists())

    def test_old_pages_with_foreign_files_are_refused(self):
        out = self.tmp / "mixed"
        out.mkdir()
        for p in PAGES:
            (out / (p + ".html")).write_text("old", encoding="utf-8")
        (out / "report.docx").write_text("keep", encoding="utf-8")
        self.assertNotEqual(run_render(self.src, out).returncode, 0)
        self.assertEqual((out / "overview.html").read_text(encoding="utf-8"), "old")

    def symlink(self, link, target, is_dir=False):
        try:
            link.symlink_to(target, target_is_directory=is_dir)
        except OSError as e:  # e.g. Windows without the right to create links
            self.skipTest("can't create symbolic links: %s" % e)

    def test_links_in_the_output_folder_are_refused_and_not_followed(self):
        victim = self.tmp / "victim.txt"
        victim.write_text("keep", encoding="utf-8")
        for i, name in enumerate([p + ".html" for p in PAGES] + [MARKER]):
            for target in (victim, self.tmp / "missing.txt"):
                with self.subTest(name=name, target=target.name):
                    out = self.tmp / ("nav%d-%s" % (i, target.stem))
                    out.mkdir()
                    if name != MARKER:
                        (out / MARKER).write_text("", encoding="utf-8")
                    self.symlink(out / name, target)
                    proc = run_render(self.src, out)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn("symbolic link", proc.stderr)
                    self.assertEqual(victim.read_text(encoding="utf-8"), "keep")
                    self.assertFalse((self.tmp / "missing.txt").exists())

    def test_linked_folders_are_refused_and_left_alone(self):
        theirs = self.tmp / "theirs"
        theirs.mkdir()
        (theirs / MARKER).write_text("keep", encoding="utf-8")
        self.symlink(self.tmp / "linked-out", theirs, is_dir=True)
        out = self.tmp / "nav"
        out.mkdir()
        (out / MARKER).write_text("", encoding="utf-8")
        self.symlink(out / "css", theirs, is_dir=True)
        for target in (self.tmp / "linked-out", out):
            with self.subTest(target=target.name):
                proc = run_render(self.src, target)
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("symbolic link", proc.stderr)
        self.assertEqual({p.name for p in theirs.iterdir()}, {MARKER})
        self.assertEqual((theirs / MARKER).read_text(encoding="utf-8"), "keep")

    def test_a_file_as_output_is_refused(self):
        out = self.tmp / "navigator"
        out.write_text("a file", encoding="utf-8")
        proc = run_render(self.src, out)
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertIn("is a file", proc.stderr)
        self.assertEqual(out.read_text(encoding="utf-8"), "a file")


if __name__ == "__main__":
    unittest.main()
