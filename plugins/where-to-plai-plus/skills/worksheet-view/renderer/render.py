#!/usr/bin/env python3
"""Stage (2) renderer: compact wtp-data.json -> 4 faithful "Where to Play"
worksheet HTML files matching the real app's markup.

Usage:
    python3 render.py <wtp-data.json> <out-dir>     (Windows: py render.py ...)

Needs Python 3.9 or newer and nothing else: it uses only the standard library,
so there is nothing to install.

Loads the JSON, builds overview/ws1/ws2/ws3.html into <out-dir> (the page
builders below carry the real app's markup), and copies the static/ folders
into <out-dir> (copy, never read).
"""
import base64
import hashlib
import html
import json
import pathlib
import shutil
import sys

if sys.version_info < (3, 9):
    sys.exit("render.py needs Python 3.9 or newer; this is Python %d.%d. "
             "Install a newer Python (see the plugin README, Requirements) and run it again."
             % sys.version_info[:2])

# Don't leave .pyc files in the plugin folder.
sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).parent
DIST = HERE / "static"

# The output folder carries this file, so re-rendering only ever replaces folders
# inside a folder render.py made itself.
MARKER = ".where-to-play-navigator"

# Content Security Policy for every page: local styles, images and fonts only, no
# network, and only the page's own two inline scripts (tab nav, WS2 dropdown),
# allowed by the hash of their fixed source text. Worksheet text is HTML-escaped
# (esc() below); if markup ever got through anyway, it couldn't load anything, and
# a script in it wouldn't run, because only these two scripts' hashes are allowed.
CSP = ("default-src 'none'; script-src {scripts}; style-src 'self' 'unsafe-inline'; "
       "img-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'")

# --- band / level -> markup tokens (derived from dist HTML + verified vs app JS) ---

# Attractiveness-map x/y class.  App JS: 1->lowmid,2->mid,3->midhigh,4->high,
# 5->highsuper,6->super ; band "low" (index 0) yields NO class (empty string).
_BAND_X = {"lowmid": "xlowmid", "mid": "xmid", "midhigh": "xmidhigh",
           "high": "xhigh", "highsuper": "xhighsuper", "super": "xsuper"}
_BAND_Y = {"lowmid": "ylowmid", "mid": "ymid", "midhigh": "ymidhigh",
           "high": "yhigh", "highsuper": "yhighsuper", "super": "ysuper"}
# numeric band index used both for the Tooltip-id and as the overall-bar start slot
BAND_IDX = {"low": 0, "lowmid": 1, "mid": 2, "midhigh": 3, "high": 4,
            "highsuper": 5, "super": 6}

# WS2 factor enum -> first of the two adjacent filled arrow-sections (0-based). The
# scale has 8 sections, two under each label, so a level fills the pair under its
# own label: Low 0-1, Mid 2-3, High 4-5, Super High 6-7 (as the overall bars do).
FACTOR_IDX = {"Low": 0, "Mid": 2, "High": 4, "Super High": 6}

# WS3 relatedness -> which of the 3 circle boxes is active (0-based)
RELATEDNESS_IDX = {"none": 0, "somewhat": 1, "tightly": 2}

# agile-focus dartboard ring -> CSS ring class
RING_CLASS = {"pursueNow": "pursue-now", "keepOpen": "keep-open",
              "placeInStorage": "place-in-storage"}

# WS1 leaf status -> marker class on the segment row (on the set = the app's yellow note)
STATUS_CLASS = {"onSet": "", "screenedOut": "wtp-out", "parked": "wtp-parked"}


def _int(value, default, low, high):
    """A whole number for a layout slot (pixels, column count), clamped, so data
    can't put CSS into a style attribute or ask for millions of columns."""
    try:
        n = int(float(value))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, n))


def _known(value, table):
    """`value` if it is one of the table's keys (strings only), else None; never
    raises for lists, objects or numbers in the data."""
    return value if isinstance(value, str) and value in table else None


def _list(value):
    """A JSON list, or an empty one for a missing value, null or any other type."""
    return value if isinstance(value, list) else []


def opp_status(o):
    """Explicit `status` wins; old files fall back to isOnSet (false = screened out).
    Neither key -> None (listed, not yet screened: neutral grey)."""
    if _known(o.get("status"), STATUS_CLASS):
        return o["status"]
    if "isOnSet" in o:
        return "onSet" if o["isOnSet"] else "screenedOut"
    return None


def ws1_segments(app_title, opps):
    """Application -> segment -> optional sub-segments, in input order.
    An opportunity with `segment` is a sub-segment of that segment; without it,
    `customer` is the segment itself. A segment named only via `segment` is a
    grouping node (no status of its own)."""
    nodes, by_name = [], {}

    def node(name):
        if name not in by_name:
            by_name[name] = {"text": name, "status": None, "hasSub": False, "subs": []}
            nodes.append(by_name[name])
        return by_name[name]

    for o in opps:
        if o.get("application") != app_title:
            continue
        if o.get("segment"):
            node(o["segment"])["subs"].append(
                {"text": o.get("customer", ""), "status": opp_status(o)})
        else:
            n = node(o.get("customer", ""))
            n["status"] = opp_status(o)
            n["hasSub"] = n["hasSub"] or bool(o.get("hasSub"))
    return nodes


def map_box_class(challenge, potential):
    parts = [p for p in (_BAND_X.get(challenge, ""), _BAND_Y.get(potential, "")) if p]
    parts.append("box")
    return " ".join(parts)


def map_box_id(challenge, potential):
    return "Tooltip-%d%d" % (BAND_IDX.get(potential, 0), BAND_IDX.get(challenge, 0))


def map_stack(boxes):
    """Opportunities in the same map cell would sit exactly on top of each other.
    Stack them with the app's own offset classes (the 2nd gets `second`, the 3rd and
    any later one `third`; the app CSS has no further steps). The top note carries
    the app's count badge and, as a hover text, every opportunity in the cell, so
    the hidden ones can still be read."""
    cells = {}
    for b in boxes:
        cells.setdefault(b["cls"], []).append(b)
    for group in cells.values():
        for i, b in enumerate(group[1:], start=1):
            b["cls"] += " second" if i == 1 else " third"
        if len(group) > 1:
            group[-1]["count"] = len(group)
            group[-1]["hover"] = "\n".join(
                "%s – %s" % (b["app"], b["customer"]) for b in group)
    return boxes


# --- dartboard slot logic (verbatim from app JS main.c6cbc3cf.js) ---
def _storage_slot(i):                       # place-in-storage ring
    base = "left" if i < 5 else "bottom" if i < 9 else "right" if i < 14 \
        else "top-right-%d" % (i - 13)
    mod = {1: "second", 2: "third", 3: "fourth", 4: "fifth",
           6: "second", 7: "third", 8: "fourth",
           10: "second", 11: "third", 12: "fourth", 13: "fifth"}.get(i, "")
    return base, mod, i >= 14


def _keepopen_slot(i):                       # keep-open ring
    base = "left" if i < 3 else "bottom" if i < 5 else "right" if i < 8 \
        else "top-right-%d" % (i - 7)
    mod = {1: "second", 2: "third", 4: "second",
           6: "second", 7: "third"}.get(i, "")
    return base, mod, i >= 8


def _pursue_slot(i):                         # pursue-now ring
    return "middle-%d" % (i + 1), "", True    # always carries id=Tooltip-pursueNow


def dartboard_items(opps):
    """Return ordered list of dartboard boxes: storage, then keep-open, then pursue-now
    (the order the app renders them)."""
    rings = [
        ("placeInStorage", _storage_slot),
        ("keepOpen", _keepopen_slot),
        ("pursueNow", _pursue_slot),
    ]
    out = []
    for option, slotfn in rings:
        members = [o for o in opps if o.get("agileFocusOption") == option]
        for i, o in enumerate(members):
            base, mod, has_id = slotfn(i)
            cls = " ".join(p for p in ["box", RING_CLASS[option], base, mod] if p)
            out.append({
                "cls": cls,
                "id": ("Tooltip-" + option) if has_id else None,
                "app": o.get("application", ""),
                "customer": o.get("customer", ""),
            })
    return out


def pad(seq, n):
    seq = list(seq)
    return seq + [""] * (n - len(seq)) if len(seq) < n else seq


def build_context(data):
    opps = [o for o in _list(data.get("opportunities")) if isinstance(o, dict)]
    apps = [a for a in _list(data.get("applications")) if isinstance(a, dict)]

    set_opps = [o for o in opps if opp_status(o) == "onSet"]

    map_opps = [o for o in opps
                if _known(o.get("overallChallenge"), BAND_IDX) and _known(o.get("overallPotential"), BAND_IDX)]
    map_boxes = map_stack([{
        "cls": map_box_class(o["overallChallenge"], o["overallPotential"]),
        "id": map_box_id(o["overallChallenge"], o["overallPotential"]),
        "app": o.get("application", ""),
        "customer": o.get("customer", ""),
    } for o in map_opps])

    # WS1: one column per application listing ALL its customer segments as a tree
    # (segment -> sub-segments), each marked on the set / screened out / parked.
    ws1_cols = [{
        "title": a.get("title", ""),
        "deletable": a.get("deletable", False),
        "segments": ws1_segments(a.get("title", ""), opps),
    } for a in apps]
    ws1_statuses = {s["status"] for c in ws1_cols for n in c["segments"]
                    for s in [n] + n["subs"]}

    abilities = [{"title": ab.get("title", ""), "rows": pad(_list(ab.get("properties")), 4)}
                 for ab in _list(data.get("abilities")) if isinstance(ab, dict)]

    # WS2: every opportunity flagged showInWs2 (and carrying factor data)
    ws2_opps = []
    for o in opps:
        if not o.get("showInWs2") or not isinstance(o.get("factors"), dict):
            continue
        f = o["factors"]
        ws2_opps.append({
            "app": o.get("application", ""),
            "customer": o.get("customer", ""),
            # a level that is missing or not one of the four stays empty, never "Low"
            "factors": {k: FACTOR_IDX[v] for k, v in f.items() if _known(v, FACTOR_IDX)},
            "overallPotentialStart": BAND_IDX.get(_known(o.get("overallPotential"), BAND_IDX)),
            "overallChallengeStart": BAND_IDX.get(_known(o.get("overallChallenge"), BAND_IDX)),
        })

    # WS3: the Primary sits in the top row only; candidate columns are the others
    # (the Primary stays on the dartboard via its agileFocusOption).
    primary = next((o for o in opps if o.get("isPrimary")), None)
    candidates = []
    for o in opps:
        if not o.get("isCandidate") or o is primary:
            continue
        candidates.append({
            "app": o.get("application", ""),
            "customer": o.get("customer", ""),
            "product": RELATEDNESS_IDX.get(_known(o.get("productRelatedness"), RELATEDNESS_IDX)),
            "market": RELATEDNESS_IDX.get(_known(o.get("marketRelatedness"), RELATEDNESS_IDX)),
            "backup": bool(o.get("backupOption")),
            "growth": bool(o.get("growthOption")),
            "agile": o.get("agileFocusOption"),
        })

    return {
        "title": data.get("title", ""),
        "set_opps": set_opps,
        "map_boxes": map_boxes,
        "dartboard": dartboard_items(opps),
        "abilities": abilities,
        "ws1_cols": ws1_cols,
        "status_class": STATUS_CLASS,
        "ws1_legend": bool(ws1_statuses & {"screenedOut", "parked"}),
        "ws2_opps": ws2_opps,
        "primary": primary,
        "candidates": candidates,
        "ws3_empty": _int(data.get("ws3EmptyColumns", 0), 0, 0, 8),
    }


# --- page builders (the real app's markup; every worksheet value goes through esc) ---

def esc(value):
    """HTML-escape a worksheet value for text and attribute positions:
    & < > " ' become &amp; &lt; &gt; &#34; &#39;."""
    return (html.escape(str(value), quote=True)
            .replace("&quot;", "&#34;").replace("&#x27;", "&#39;"))


_QM = ('<img alt="question-mark" class="question-mark-icon" id="tooltip" '
       'src="assets/icons/question-mark.png"/>')

# left nav tabs: (page, extra section class, link, extra img attribute, image,
# worksheet label, heading)
_NAV = [
    ("overview", " overview", "/", ' class="overview-fix-height"', "overview.png", "",
     "MARKET OPPORTUNITY NAVIGATOR"),
    ("ws1", "", "/worksheet-1", "", "opportunity-set.png", "Worksheet 1", "MARKET OPPORTUNITY SET"),
    ("ws2", "", "/worksheet-2", "", "attractiveness-map.png", "Worksheet 2", "ATTRACTIVENESS MAP"),
    ("ws3", "", "/worksheet-3", "", "agile-focus.png", "Worksheet 3", "AGILE FOCUS DARTBOARD"),
]


def nav(active):
    out = ['<div class="navigation-section-container"><div class="left-navigation print-hide">'
           '<span class="line"></span>']
    for page, cls, href, img_attr, img, label, heading in _NAV:
        on = page == active
        out.append(
            '<div class="navigation-section%s%s"><div class="gray-box"></div>'
            '<a href="%s" style="position: relative; z-index: 1;"><div class="navigation-item-center">'
            '<img alt="heading"%s src="assets/images/%s"/><div class="navigation-container">%s'
            '<div class="navigation-item navigation-heading">%s</div>%s</div></div></a></div>'
            '<span class="line"></span>'
            % (cls, " active" if on else "", href, img_attr, img,
               '<div class="worksheet-title">%s</div>' % label if label else "",
               heading, _QM if on else ""))
    out.append('</div></div>')
    return "".join(out)


_NOTES = (
    '<div class="notes-container"><div class=""></div><div class="notes-section hidden-notes">'
    '<div class="cross"><div class="close-notes__btn"><span></span></div></div>'
    '<div class="notes-flex-base-container"><div class="notes-flex-item note"></div>'
    '<div class="notes-flex-item text">Notes</div></div><div class="rect-container">'
    '<div class="rect"></div></div><div class="notes-content-comment"></div>'
    '<div class="notes-content-textarea"><div class="notes-content"><textarea cols="40" id="notes" '
    'name="notes" placeholder="Your note goes here" rows="10"></textarea>'
    '<button class="styled-button">Add note</button></div></div></div></div>'
    '<div class="comment-list" hidden=""><div class="comment-list__close"></div>'
    '<div class="comment-list__container"><div class="comment-list__content">'
    '<div class="comment-list__head"><div class="comment-list__cross"></div>'
    '<div class="comment-list__top"><div class="comment-list__bubble"></div>'
    '<div class="comment-list__title">Notes <span class="comment-list__count">(0)</span></div></div>'
    '<div class="comment-list__bottom"></div></div><div class="comment-list__list"></div></div>'
    '<div class="comment-list__input"><textarea class="comment-list__textarea" '
    'placeholder="Your note goes here"></textarea><button class="comment-list__send">Add a note</button>'
    '</div></div></div>')

_NAVSCRIPT = (
    "<script>(function(){var files=['overview.html','ws1.html','ws2.html','ws3.html'];"
    "var nav=document.querySelectorAll('.left-navigation .navigation-section');"
    "nav.forEach(function(n,i){n.style.cursor='pointer';n.addEventListener('click',function(e)"
    "{e.preventDefault();if(files[i])location.href=files[i];});});})();</script>")


def page(active, title, body, style="", script=""):
    """The shared page shell: head, nav, page body, notes panel, scripts."""
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Where to Play — %s</title>\n'
        '<link rel="stylesheet" href="css/bootstrap.css">\n'
        '<link rel="stylesheet" href="css/app.css">\n'
        '%s</head>\n<body class="wtp-static">\n'
        '<div id="root"><div class="page"><div class="projects-loading" data-active="false">'
        '<div class="projects-loading__title">Loading ..</div></div><main class="page-content">'
        '%s%s%s</main></div></div>\n%s%s\n</body>\n</html>'
        % (title, style + "\n" if style else "", nav(active), body, _NOTES,
           script + "\n" if script else "", _NAVSCRIPT))


# --- Overview ---

def sticky_box(b):
    """A sticky note on the attractiveness map or the dartboard."""
    count = '<div class="count">%d</div>' % b["count"] if b.get("count") else ""
    hover = ' title="%s"' % esc(b["hover"]) if b.get("hover") else ""
    return ('<div class="%s"%s%s><div class="title"><span class="sticky-note__app">%s</span>'
            '<span class="sticky-note__title">%s</span></div>%s</div>'
            % (esc(b["cls"]), ' id="%s"' % esc(b["id"]) if b["id"] else "", hover,
               esc(b["app"]), esc(b["customer"]), count))


def set_note(o):
    """A sticky note in the Overview's Market Opportunity Set."""
    customer = esc(o.get("customer", ""))
    return ('<div class="opportunity-container"><div class="opportunity-container-wrapper">'
            '<div class="opportunity-app-title sticky-note__app">%s</div>'
            '<textarea class="opportunity-title sticky-note__title" id="%s" maxlength="50" '
            'placeholder="Type your opportunity" spellcheck="false" style="overflow: hidden; '
            'overflow-wrap: break-word; height: %spx;">%s</textarea>'
            '<img alt="delete" class="delete-opportunity-button" src="assets/icons/delete-icon.png"/>'
            '</div></div>'
            % (esc(o.get("application", "")), customer, _int(o.get("noteHeight", 18), 18, 10, 200), customer))


def overview_page(ctx):
    body = (
        '<div class="overview-container"><div class="overview-page"><div class="overview-container">'
        '<div class="overview-section set"><a href="/"><div class="section-image">'
        '<img alt="MARKET OPPORTUNITY SET" src="assets/images/opportunity-set-big.png"/>'
        '<div class="opportunity-set-controls"><div class="opportunity-wrapper">'
        '<div class="has-opportunity">'
        + "".join(set_note(o) for o in ctx["set_opps"]) +
        '</div></div></div></div></a><div class="section-heading">MARKET OPPORTUNITY SET</div>'
        '<div class="details"><div class="section-icon"><img alt="sheet-icon" '
        'src="assets/icons/sheet-icon-1.png"/></div><div class="section-text">Use '
        '<a class="link" href="/worksheet-1">Worksheet 1</a> to identify potential market '
        'opportunities. Your selected options will be placed here automatically</div></div></div>'
        '<div class="overview-section map"><a href="/"><div class="section-image map">'
        '<img alt="ATTRACTIVENESS MAP" src="assets/images/attractiveness-map-big.png"/>'
        '<div class="attractiveness-map-element">'
        + "".join(sticky_box(b) for b in ctx["map_boxes"]) +
        '</div></div></a><div class="section-heading">ATTRACTIVENESS MAP</div>'
        '<div class="details"><div class="section-icon"><img alt="sheet-icon" '
        'src="assets/icons/sheet-icon-2.png"/></div><div class="section-text">Use '
        '<a class="link" href="/worksheet-2">Worksheet 2</a> to evaluate the attractiveness of '
        'each opportunity. It will then be automatically positioned on the map</div></div></div>'
        '<div class="overview-section agile"><a href="/"><div class="section-image">'
        '<img alt="AGILE FOCUS DARTBOARD" src="assets/images/agile-focus-big.png"/>'
        '<div class="agile-focus-element">'
        + "".join(sticky_box(b) for b in ctx["dartboard"]) +
        '</div></div></a><div class="section-heading">AGILE FOCUS DARTBOARD</div>'
        '<div class="details"><div class="section-icon smaller"><img alt="sheet-icon" '
        'src="assets/icons/sheet-icon-3.png"/></div><div class="section-text">Use '
        '<a class="link" href="/worksheet-3">Worksheet 3</a> to design your Agile Focus strategy.  '
        'It will then be automatically depicted on the dartboard</div></div></div>'
        '</div></div></div>')
    return page("overview", "Overview", body)


# --- Worksheet 1 ---

_WS1_STYLE = (
    '<style>.wtp-static .opportunity-section{height:auto;min-height:35rem}'
    '.wtp-static .opportunity-section .customer-section{height:auto;min-height:30rem;padding-bottom:1rem}'
    '.wtp-static .segment-input.sub{padding-left:1.6rem}'
    '.wtp-static .segment-input.sub input{width:calc(75% - 1.6rem)}'
    '.wtp-static .segment-input.wtp-out input{opacity:.45;text-decoration:line-through}'
    '.wtp-static .segment-input.wtp-parked input{opacity:.7;font-style:italic;outline:1px dashed #999;'
    'outline-offset:-1px}'
    '.wtp-static .segment-input.wtp-out::after,.wtp-static .segment-input.wtp-parked::after'
    '{position:absolute;left:calc(75% + 1rem);top:50%;transform:translateY(-50%);font-size:.9rem;'
    'color:#888}'
    '.wtp-static .segment-input.wtp-out::after{content:"out"}'
    '.wtp-static .segment-input.wtp-parked::after{content:"parked"}'
    '.wtp-legend{font-size:1rem;color:#666;margin-top:.5rem}'
    '.wtp-legend span{display:inline-block;padding:0 .4rem;margin:0 .3rem}</style>')

_DELSVG = (
    '<svg fill="none" height="16" viewbox="0 0 16 16" width="16" xmlns="http://www.w3.org/2000/svg">'
    '<path class="on-mouse-over-svg" d="M2 4h12M5.333 4V2.667a1.333 1.333 0 011.334-1.334h2.666a1.334 '
    '1.334 0 011.334 1.334V4m2 0v9.333a1.334 1.334 0 01-1.334 1.334H4.667a1.333 1.333 0 01-1.334-1.334V4'
    'h9.334zM6.667 7.333v4M9.333 7.333v4" stroke="black" stroke-linecap="round" stroke-linejoin="round" '
    'stroke-width="1.333"></path></svg>')


def ability_column(ab):
    return ('<div class="col-sm-3 col-without-padding"><div class="ability-section">'
            '<div class="ability-title-section"><img alt="gear" src="assets/icons/gear.png"/>'
            '<input class="ability-title" maxlength="50" spellcheck="false" value="%s"/></div>'
            '<div class="bottom-border"></div>%s</div></div>'
            % (esc(ab["title"]),
               "".join('<input maxlength="50" spellcheck="false" value="%s"/>' % esc(r)
                       for r in ab["rows"])))


def segment_rows(n):
    """One WS1 segment row, its sub-segment rows, and an empty sub row if announced."""
    out = ['<div class="customer-input segment-input set %s"><input class="%s" maxlength="50" '
           'placeholder="Type customer segment here" value="%s"/><div class="segment-menu">'
           '<div class="delete-section">%s</div></div></div>'
           % (esc(STATUS_CLASS.get(n["status"], "")), "is-on-set" if n["status"] == "onSet" else "",
              esc(n["text"]), _DELSVG)]
    for sub in n["subs"]:
        out.append('<div class="sub segment-input %s"><input class="%s" maxlength="50" '
                   'placeholder="Type sub segment here" value="%s"/></div>'
                   % (esc(STATUS_CLASS.get(sub["status"], "")),
                      "is-on-set" if sub["status"] == "onSet" else "", esc(sub["text"])))
    if n["hasSub"] and not n["subs"]:
        out.append('<div class="sub segment-input"><input maxlength="50" '
                   'placeholder="Type sub segment here"/></div>')
    return "".join(out)


def application_column(c):
    return ('<div class="col-sm-4 col-without-padding"><div class="opportunity-section">'
            '<div class="applications-section"><div class="arrow"></div>'
            '<img alt="box" src="assets/icons/box.png"/>'
            '<input class="application-input" maxlength="50" value="%s"/>%s</div>'
            '<div class="customer-section"><img alt="customers" src="assets/icons/customers-icon.png"/>'
            '%s<div class="customer-input segment-input"><input maxlength="50" '
            'placeholder="Type customer segment here"/></div></div></div></div>'
            % (esc(c["title"]),
               '<img alt="delete" class="delete-icon" src="assets/icons/add-icon.png"/>'
               if c["deletable"] else "",
               "".join(segment_rows(n) for n in c["segments"])))


def ws1_page(ctx):
    body = (
        '<div class=""><div class="worksheet-page"><div class="page-title"></div>'
        '<div class="worksheet-page1"><div class="section-title">Abilities</div>'
        '<div class="section-title">Applications</div><div class="section-title">Customers</div>'
        '<div class="worksheet-title ability"><img alt="question-mark" class="question-mark-icon" '
        'id="Tooltip-market-1" src="assets/icons/question-mark.png"/><div class="title-content">'
        '<div class="main-heading">List the venture’s core abilities or technological elements</div>'
        '<div class="sub-heading">Characterize them based on their functions and properties. '
        'Describe them in a general manner, independent from your (envisioned) product.</div>'
        '</div></div><div class="helper-wrapper" style="overflow: visible; position: relative;">'
        '<div class="abilities-wrapper"><div class="abilities-section"><div class="row ability-row">'
        + "".join(ability_column(ab) for ab in ctx["abilities"]) +
        '</div></div><div class="adder"><img alt="add" class="add-icon" id="Tooltip-abilities" '
        'src="assets/icons/add-icon.png"/><div class="counter">%d / 8</div></div></div>'
        '<div class="arrow"></div></div><div class="worksheet-title identify">'
        '<img alt="question-mark" class="question-mark-icon" id="Tooltip-market-2" '
        'src="assets/icons/question-mark.png"/><div class="title-content">'
        '<div class="main-heading">Identify your market opportunities</div>'
        '<div class="sub-heading">Which applications can you offer with your core abilities? '
        'Which customers may need them? Zoom in to further segment each customer group.</div>'
        '</div></div><div class="opportunities-section__wrapper"><div class="opportunities-section">'
        '<div class="row row-without-margin">' % len(ctx["abilities"])
        + "".join(application_column(c) for c in ctx["ws1_cols"]) +
        '</div></div><div class="adder"><img alt="add" class="add-icon" id="Tooltip-opportunities" '
        'src="assets/icons/add-icon.png"/><div class="counter">%d / 6</div></div></div>'
        '<div class="opportunity-equation"><span class="application part">'
        '<img alt="box" src="assets/icons/box.png"/><span>application</span><span>+</span></span>'
        '<span class="customer part"><img alt="customer" src="assets/icons/customer.png"/>'
        '<span>customer</span><span>=</span></span><span class="opportunity part">'
        '<img alt="box-icon" src="assets/icons/box-icon.png"/><span>market opportunity</span>'
        '</span></div>' % len(ctx["ws1_cols"])
        + ('<div class="wtp-legend">Market opportunities: <span class="is-on-set" '
           'style="background-color:#f2ee93">on the set</span><span style="opacity:.45;'
           'text-decoration:line-through">screened out</span><span style="opacity:.7;'
           'font-style:italic;outline:1px dashed #999">parked</span></div>'
           if ctx["ws1_legend"] else "") +
        '</div><div class="bottom-line"><a href="/"><img alt="Worksheet 1" '
        'src="assets/images/opportunity-set.png"/></a><div class="bottom-text">Click on  the '
        'markets that you would like to further investigate to send them into your Market '
        'Opportunity Set.</div></div></div></div>')
    return page("ws1", "Worksheet 1 — Market Opportunity Set", body, style=_WS1_STYLE)


# --- Worksheet 2 ---

_WS2_STYLE = ('<style>.ws2-native-select{position:absolute;left:0;top:0;width:100%;height:100%;'
              'opacity:0;cursor:pointer;border:0;}</style>')

_WS2_SCRIPT = (
    "<script>(function(){var s=document.getElementById('ws2-select');if(!s)return;"
    "var t=document.getElementById('ws2-title-text');var b=document.querySelectorAll('.ws2-block');"
    "s.addEventListener('change',function(){var i=s.selectedIndex;b.forEach(function(x,j)"
    "{x.style.display=j===i?'':'none';});if(t)t.textContent=s.options[i].text;});})();</script>")

_DROPDOWN_ARROW = (
    '<span style="margin-left: 0.5rem;"><svg fill="none" height="6" viewbox="0 0 10 6" width="10" '
    'xmlns="http://www.w3.org/2000/svg"><path d="M5 6L.67 0h8.66L5 6z" fill="#00AEEF"></path>'
    '</svg></span>')

_ARROWICON = (
    '<svg class="arrow-icon" height="90px" version="1.1" viewbox="0 0 52 90" width="52px" '
    'xmlns="http://www.w3.org/2000/svg"><g fill="none" fill-rule="evenodd" id="Page-1" stroke="none" '
    'stroke-width="2"><polyline id="Path" points="1 19 1 3 50 45 1 87 1 71" stroke="#979797" '
    'stroke-width="2"></polyline></g></svg>')

_NOTEICON = (
    '<svg cursor="pointer" fill="none" height="24" viewbox="0 0 24 24" width="24" '
    'xmlns="http://www.w3.org/2000/svg"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 '
    '002-2V8l-6-6z" stroke="#000" stroke-linecap="round" stroke-linejoin="round" stroke-width="2">'
    '</path><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" stroke="#000" stroke-linecap="round" '
    'stroke-linejoin="round" stroke-width="2"></path></svg>')

# WS2 factor rows: (icon, heading, info lines, factors key)
_POT = [
    ("potential-1.png", "Compelling reason to buy",
     ["Unmet need", "Effective solution", "Better than current solutions"], "reasonToBuy"),
    ("potential-2.png", "Market volume", ["Current market size", "Expected growth"], "marketVolume"),
    ("potential-3.png", "Economic viability",
     ["Margins (value vs. cost)", "Customers’ ability to pay", "Customer stickiness"],
     "economicViability"),
]
_CHA = [
    ("challenge-1.png", "Implementation obstacles",
     ["Product development difficulties", "Sales and distribution difficulties", "Funding challenges"],
     "implementationObstacles"),
    ("challenge-2.png", "Time to revenue",
     ["Development time", "Time between product and market readiness", "Length of sale cycle"],
     "timeToRevenue"),
    ("challenge-3.png", "External risks",
     ["Competitive threat", "3rd party dependencies", "Barriers to adoption"], "externalRisks"),
]


def scale(start):
    """The 8-section arrow scale with sections start and start+1 filled (None: empty)."""
    return ('<div class="arrow-component">%s%s<div class="levels-text"><div class="align-mid">Low</div>'
            '<div class="align-mid">Mid</div><div class="align-mid">High</div>'
            '<div class="align-mid">Super High</div></div></div>'
            % ("".join('<div class="arrow-section%s"></div>'
                       % (" filled" if start is not None and k in (start, start + 1) else "")
                       for k in range(8)),
               _ARROWICON))


def factor_row(icon, heading, infos, start):
    return ('<div class="attractiveness-section"><div class="section-icon"><img alt="heading" '
            'src="assets/icons/%s"/></div><div class="section-evaluate">%s'
            '<div class="section-heading">%s</div>%s</div><div class="section-comment">'
            '<div class="comment-origin"><div class="comment-origin__icon">%s</div>'
            '<div class="comment-origin__text">Add a note</div></div></div></div>'
            % (icon, scale(start), heading,
               "".join('<div class="info-text">%s</div>' % t for t in infos), _NOTEICON))


def ws2_block(o, first):
    factors = o["factors"]
    return (
        '<div class="ws2-block"%s><div class="evaluate-section" data-transparent="false">'
        '<div class="row"><div class="col-sm-6 potential-section section-border">'
        '<div class="section-title">Potential</div><img alt="question-mark" class="question-mark-icon" '
        'id="Tooltip-attract-1" src="assets/icons/question-mark.png"/>%s</div>'
        '<div class="col-sm-6 challenge-section section-border-right">'
        '<div class="section-title">Challenge</div><img alt="question-mark" class="question-mark-icon" '
        'id="Tooltip-attract-2" src="assets/icons/question-mark.png"/>%s</div></div></div>'
        '<div class="overall-section"><div class="row h-padding-bottom"><div class="col-sm-6">'
        '<div class="overall"><div class="section-title">Overall potential</div>%s</div>'
        '<span class="overall-image"><img alt="overall-potential" '
        'src="assets/icons/overall-potential.png"/></span></div><div class="col-sm-6">'
        '<div class="overall"><div class="section-title">Overall challenge</div>%s</div>'
        '<span class="overall-image"><img alt="overall-challenge" '
        'src="assets/icons/overall-challenge.png"/></span></div></div></div></div>'
        % ("" if first else ' style="display:none"',
           "".join(factor_row(i, h, t, factors.get(k)) for i, h, t, k in _POT),
           "".join(factor_row(i, h, t, factors.get(k)) for i, h, t, k in _CHA),
           scale(o["overallPotentialStart"]), scale(o["overallChallengeStart"])))


def ws2_label(o):
    return "%s - %s" % (esc(o["app"]), esc(o["customer"]))


def ws2_page(ctx):
    opps = ctx["ws2_opps"]
    body = (
        '<div class=""><div class="worksheet-page"><div class="page-title"><div class="info-text">'
        'Use this worksheet for every market opportunity you would like to evaluate. Navigate '
        'between opportunities through the drop down menu.</div></div><div class="worksheet-page2">'
        '<div class="select-section" style="position: relative;"><img alt="opportunity" '
        'src="assets/icons/box-icon.png"/><span>Market Opportunity:</span>'
        '<span class="select-dropdown fix" style="line-height: 1.2rem;"><span>'
        '<span class="dropdown-repair-worksheet3 dropdown-title opportunity-select '
        'dropdown-title-primary" style="font-size: 1.2rem; line-height: 1.6rem;">'
        '<span id="ws2-title-text">%s</span>%s</span></span></span>%s</div>'
        % (ws2_label(opps[0]) if opps else "", _DROPDOWN_ARROW,
           '<select class="ws2-native-select" id="ws2-select">%s</select>'
           % "".join("<option>%s</option>" % ws2_label(o) for o in opps) if len(opps) > 1 else "")
        + "".join(ws2_block(o, i == 0) for i, o in enumerate(opps)) +
        '</div></div><div class="bottom-line"><a href="/"><img alt="Worksheet 2" '
        'src="assets/images/attractiveness-map.png"/></a><div class="bottom-text">Once you have '
        'rated the overall Potential and Challenge of a market opportunity, it will automatically '
        'be positioned on the Attractiveness Map</div></div></div></div>')
    return page("ws2", "Worksheet 2 — Attractiveness Map", body,
                style=_WS2_STYLE, script=_WS2_SCRIPT)


# --- Worksheet 3 ---

_AGILE = [("Pursue now", "pursueNow"), ("Keep open", "keepOpen"),
          ("Place in storage", "placeInStorage")]


def relatedness_row(active):
    """Three circle boxes; box number `active` (0-based, -1 = none) is on."""
    boxes = []
    for i in range(3):
        on = i == active
        circle = "circle-active" if on else "circle"
        boxes.append('<div class="box %s"><span class="circle-image"><span class="circle-image-%d">'
                     '<span class="%s"></span><span class="%s" id="circle2"></span></span></span></div>'
                     % ("active" if on else "false", i + 1, circle, circle))
    return '<div class="selection-boxes">%s</div>' % "".join(boxes)


def agile_row(active):
    return '<div class="selection-boxes">%s</div>' % "".join(
        '<div class="box %s"><span>%s</span></div>' % ("active" if active == key else "false", label)
        for label, key in _AGILE)


def checkbox(checked, label):
    return ('<div class="col-sm-12 white-bg br-md v-align"><div class="checkbox-wrapper"><span>'
            '<div class="checkbox-element"><input %sclass="checkbox" readonly="" type="checkbox"/>'
            '<span></span></div><span class="label">%s</span></span></div></div>'
            % ('checked="checked" ' if checked else "", label))


def candidate_column(c):
    """A WS3 candidate column; c=None draws an empty slot."""
    empty = c is None
    if empty:
        c = {"product": None, "market": None, "backup": False, "growth": False, "agile": None}
    return (
        '<div class="col-sm-4 select-opportunity-section"><div class="row section-row bb-md bt-lg">'
        '<div class="selection-container col-sm-12 white-bg br-md pt-3"><div class="arrow"></div>%s'
        '<span><img alt="opportunity" class="box-icon" src="assets/icons/box-icon.png" '
        'style="vertical-align: top;"/><span class="select-dropdown fix" style="line-height: 1.6rem;">'
        '<span><span class="dropdown-repair-worksheet3 dropdown-title opportunity-select '
        'dropdown-title-black" style="font-size: 1.6rem; line-height: 2rem;">%s%s</span></span>'
        '</span></span></div></div><div class="row section-row bb-sm">'
        '<div class="col-sm-12 white-bg br-md v-align h-align">%s</div></div>'
        '<div class="row section-row bb-md"><div class="col-sm-12 white-bg br-md v-align h-align">'
        '%s</div></div><div class="row section-row bb-sm">%s</div><div class="row section-row">%s'
        '</div><div class="row section-row bt-lg"><div class="col-sm-12 white-bg br-md v-align h-align">'
        '<div class="arrow"></div><span>%s</span></div></div></div>'
        % ('<img alt="delete" class="delete-icon" src="assets/icons/add-icon.png"/>' if empty else "",
           "" if empty else "%s - %s" % (esc(c["app"]), esc(c["customer"])), _DROPDOWN_ARROW,
           relatedness_row(-1 if c["product"] is None else c["product"]),
           relatedness_row(-1 if c["market"] is None else c["market"]),
           checkbox(c["backup"], "Backup"), checkbox(c["growth"], "Growth"),
           agile_row(c["agile"])))


def ws3_page(ctx):
    primary = ctx["primary"]
    body = (
        '<div class=""><div class="worksheet-page"><div class="page-title"><div class="info-text">'
        'Build a smart portfolio around your Primary Market Opportunity to mitigate your risk and '
        'increase your value.</div></div><div class="worksheet-page3"><div class="row section-row-sm">'
        '<div class="col-sm-3"><img alt="question-mark" class="question-mark-icon" id="Tooltip-agile-1" '
        'src="assets/icons/question-mark.png"/><div class="section-text"><div class="row">'
        '<div class="col-sm-1 number">I.</div><div class="col-sm-11 text">Choose a Primary Market '
        'Opportunity to focus on (based on the Attractiveness Map).</div></div></div></div>'
        '<div class="selection-container col-sm-9 white-bg radius-bl radius-br pt-3">'
        '<img alt="opportunity" class="box-icon" src="assets/icons/box-icon.png"/>'
        '<span class="select-dropdown fix" style="line-height: 1.6rem;"><span>'
        '<span class="dropdown-repair-worksheet3 dropdown-title opportunity-select '
        'dropdown-title-primary" style="font-size: 1.6rem; line-height: 2rem;">%s%s</span></span>'
        '</span></div></div>'
        % ("%s - %s" % (esc(primary.get("application", "")), esc(primary.get("customer", "")))
           if primary else "", _DROPDOWN_ARROW) +
        '<div class="select-section row" data-transparent="false"><div class="col-sm-3">'
        '<div class="row section-row bb-md bt-lg"><div class="col-sm-12"><img alt="question-mark" '
        'class="question-mark-icon" id="Tooltip-agile-2" src="assets/icons/question-mark.png"/>'
        '<div class="section-text"><div class="row"><div class="col-sm-1 number">II.</div>'
        '<div class="col-sm-11 text">Pick other attractive market opportunities from your set to '
        'examine possible Backup and Growth Options.</div></div></div></div></div>'
        '<div class="row section-row bb-sm"><div class="col-sm-12 white-bg br-md v-align">'
        '<span class="section-text"><p class="section-text-intro">Relatedness to your Primary Market '
        'Opportunity:</p><span class="section-heading">PRODUCT RELATEDNESS</span><br/>To what extent '
        'do the products share:<br/> technological competences, required resources, necessary '
        'networks</span></div></div><div class="row section-row bb-md">'
        '<div class="col-sm-12 white-bg br-md v-align"><span class="section-text">'
        '<span class="section-heading">MARKET RELATEDNESS</span><br/> To what extent do the customers '
        'share:<br/> values and benefits, sales channels, word-of-mouth</span></div></div>'
        '<div class="row section-row bb-sm"><div class="col-sm-12 white-bg br-md v-align">'
        '<span class="section-text"><p class="section-text-intro">Suitable as:</p>'
        '<span class="section-heading">BACKUP OPTION</span><br/> Attractive market opportunities that '
        'do not share major risks with your Primary Market Opportunity to allow for a change in '
        'direction</span></div></div><div class="row section-row">'
        '<div class="col-sm-12 white-bg br-md d-flex v-align radius-bl"><span class="section-text">'
        '<span class="section-heading">GROWTH OPTION</span><br/> Attractive market opportunities that '
        'allow your business to create additional value</span></div></div>'
        '<div class="row section-row bt-lg"><div class="col-sm-12"><img alt="question-mark" '
        'class="question-mark-icon" id="Tooltip-agile-3" src="assets/icons/question-mark.png"/>'
        '<div class="section-text"><div class="row"><div class="col-sm-1 number with-line-height">III.'
        '</div><div class="col-sm-11 text"><span class="section-text-title">Design your Agile Focus '
        'Strategy:</span> <ul><li>Keep at least one Backup and one Growth Option open</li><li>Decide '
        'if any option is worth pursuing now</li><li>Place the rest in storage</li></ul></div></div>'
        '</div></div></div></div><div class="col-sm-9"><div class="row opportunities-section">'
        + "".join(candidate_column(c) for c in ctx["candidates"])
        + "".join(candidate_column(None) for _ in range(ctx["ws3_empty"])) +
        '</div><div class="adder"><img alt="add" class="add-icon" id="Tooltip-undefined" '
        'src="assets/icons/add-icon.png"/><div class="counter">%s / 8</div></div></div></div></div>'
        '<div class="bottom-line"><a href="/"><img alt="Worksheet 3" '
        'src="assets/images/agile-focus.png"/></a><div class="bottom-text">Once you complete this '
        'worksheet, your strategy will be automatically depicted on the Agile Focus Dartboard</div>'
        '</div></div></div>' % (len(ctx["candidates"]) + ctx["ws3_empty"]))
    return page("ws3", "Worksheet 3 — Agile Focus Dartboard", body)


PAGES = {"overview": overview_page, "ws1": ws1_page, "ws2": ws2_page, "ws3": ws3_page}


def _script_hash(script):
    body = script[len("<script>"):-len("</script>")]
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()


def with_csp(page_html):
    # Only the renderer's own fixed scripts get a hash, in the order they appear.
    ours = sorted((page_html.find(s), s) for s in (_NAVSCRIPT, _WS2_SCRIPT) if s in page_html)
    hashes = [_script_hash(s) for _, s in ours]
    meta = '<meta http-equiv="Content-Security-Policy" content="%s">' % CSP.format(
        scripts=" ".join(hashes) or "'none'")
    head = '<meta charset="utf-8">'
    if head not in page_html:
        sys.exit("render.py: a page lost its <meta charset> line; the CSP can't be placed")
    return page_html.replace(head, head + "\n" + meta, 1)


def prepare_out(out):
    """Create the output folder, or reuse one render.py made before (it has the marker
    file, or, from versions before the marker, all four pages and nothing else but
    the folders render.py copies).
    Refuse any other non-empty folder, so a wrong path can never delete the
    project's own folders. Refuse symbolic links too: writing through one would
    replace a file somewhere else (a shared project can carry such links)."""
    ours = {"overview.html", "ws1.html", "ws2.html", "ws3.html", MARKER} | {p.name for p in DIST.iterdir()}
    for path in [out] + [out / name for name in sorted(ours)]:
        if path.is_symlink():
            sys.exit(f"render.py: {path} is a symbolic link, so nothing was written. "
                     "Remove the link, or render into a new folder.")
    pages = {"overview.html", "ws1.html", "ws2.html", "ws3.html"}
    names = {p.name for p in out.iterdir()} if out.exists() else set()
    made_before = (out / MARKER).exists() or (pages <= names and names <= ours)
    if out.exists() and any(out.iterdir()) and not made_before:
        sys.exit(f"render.py: {out} already holds files that render.py didn't make. "
                 "Render into a new folder, e.g. where-to-play/navigator.")
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("Made by the Where to PlAI worksheet view. Re-rendering replaces this folder's pages.\n",
                              encoding="utf-8")


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: render.py <wtp-data.json> <out-dir>")
    src = pathlib.Path(sys.argv[1])
    try:
        raw = src.read_bytes()
    except OSError as e:
        sys.exit(f"render.py: can't read {src}: {e.strerror or e}")
    try:
        text = raw.decode("utf-8-sig")            # UTF-8, with or without BOM
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")  # e.g. saved by a Windows editor
    try:
        data = json.loads(text)
    except ValueError as e:
        sys.exit(f"render.py: {src} is not valid JSON ({e})")
    if not isinstance(data, dict):
        sys.exit(f"render.py: {src} must hold one JSON object, not a {type(data).__name__}")
    out = pathlib.Path(sys.argv[2])
    if out.exists() and not out.is_dir():
        sys.exit(f"render.py: {out} is a file, not a folder. Render into a new folder, "
                 "e.g. where-to-play/navigator.")
    prepare_out(out)

    ctx = build_context(data)
    for name, build in PAGES.items():
        (out / (name + ".html")).write_text(with_csp(build(ctx)), encoding="utf-8")
        print("rendered", out / (name + ".html"))

    # copy every static/ subfolder as-is (copy, never read)
    for src in sorted(p for p in DIST.iterdir() if p.is_dir()):
        dst = out / src.name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        print("copied", src.name)


if __name__ == "__main__":
    main()
