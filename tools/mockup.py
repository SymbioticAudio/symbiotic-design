#!/usr/bin/env python3
"""Render the 0.2.0 theme mockups (Gate G1) from docs/mockups/0.2.0/palettes.json.

Usage: python3 tools/mockup.py IN OUT [ACCENTS_OUT [CONSOLE_TYPE_OUT]]
       python3 tools/mockup.py docs/mockups/0.2.0/palettes.json docs/mockups/0.2.0/themes.html \\
           docs/mockups/0.2.0/flat-accents.html docs/mockups/0.2.0/console-type.html

Each theme becomes one CSS block of custom properties, `[data-theme="<id>"]`,
named `--<group>-<token>` in kebab case (`--strip-aux-return`). Everything
else on the page takes its colours from those variables only, so an approved
palette moves into tokens/tokens.json by copy. Stdlib only.

The page shows, under one tab per theme: VizDAW's arrange window and mix view
at 1440 x 900, the controls at 100 % and 200 %, the eight swatches as strip
colour bars and piano-roll lane colours, and the theme's knob finish. Append
`#<theme id>` to the URL to open a tab, or `#<theme id>/<section>` (window,
mix, controls, swatches, finish) to show one section alone.
"""
import html
import json
import math
import re
import sys

NEW_GROUPS = {
    "knob": ["skirt", "cap", "track", "indicator"],
    "fader": ["well", "scale", "capLine"],
    "relief": ["highlight", "shadow", "capTop", "capBottom", "panelTop", "panelBottom"],
    "swatch": ["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink"],
    # G1 round 1 (owner, 2026-11-03): piano keys in their own colours, readouts (number boxes and
    # the transport display), and the section bands behind a console strip (clear elsewhere).
    "keys": ["white", "black"],
    "readout": ["background", "text"],
    "band": ["light", "dark"],
}
SYSTEM_STACK = "system-ui, sans-serif"
# The system serif (SwiftUI `.design(.serif)`); nothing is shipped.
SERIF_STACK = "ui-serif, serif"
WEIGHTS = {"ultraLight": 100, "thin": 200, "light": 300, "regular": 400, "medium": 500,
           "semibold": 600, "bold": 700, "heavy": 800, "black": 900}
SWATCHES = NEW_GROUPS["swatch"]
AUTOMATION = [("off", "Off", "--state-offline"), ("read", "Read", "--state-play"),
              ("touch", "Touch", "--state-solo"), ("latch", "Latch", "--state-warning"),
              ("write", "Write", "--state-record"), ("trim", "Trim", "--control-send")]
KINDS = {"channel": ("--strip-channel", "Audio"), "instrument": ("--strip-instrument", "Instrument"),
         "aux": ("--strip-aux-return", "Aux Return"), "bus": ("--strip-bus", "Bus"),
         "master": ("--strip-master", "Master")}
MINUS = "−"


def _kebab(name):
    return re.sub(r"([A-Z])", r"-\1", name).lower()


def css_name(group: str, token: str) -> str:
    """`("strip", "auxReturn")` -> `"--strip-aux-return"`."""
    return f"--{_kebab(group)}-{_kebab(token)}"


def _declarations(theme):
    out = []
    for group, items in theme["values"].items():
        for token, value in items.items():
            name = css_name(group, token)
            if isinstance(value, dict):  # a type style
                out.append(f"{name}-size:{value['size']}px")
                out.append(f"{name}-weight:{WEIGHTS[value['weight']]}")
            elif isinstance(value, str):
                out.append(f"{name}:{value}")
            else:
                out.append(f"{name}:{value:g}px")
    return out


def _theme_block(theme):
    return f'[data-theme="{theme["id"]}"]{{color-scheme:{theme["appearance"]};' + ";".join(_declarations(theme)) + "}"


def _attrs(theme, style=None):
    st = {**theme["style"], **(style or {})}
    return (f'data-theme="{theme["id"]}" data-knob-finish="{theme["knobFinish"]}" '
            f'data-appearance="{theme["appearance"]}" data-labels="{st["labels"]}" '
            f'data-legend="{st["legendFamily"]}" data-numbers="{st["numberFamily"]}"')


def _e(text):
    return html.escape(text, quote=True)


def _db(db):
    if db is None:
        return f"{MINUS}∞ dB"
    return (f"{MINUS}{abs(db):.1f}" if db < 0 else f"{db:.1f}") + " dB"


def _fader_pos(db):
    """VizDAW's fader law: linear in dB from -60 to +12, -inf at 0."""
    if db is None or db <= -60:
        return 0.0
    return min(1.0, (db + 60) / 72)


# ---------------------------------------------------------------- icons

ICON_PATHS = {
    "start": '<path d="M4 3v10M13 3 6 8l7 5z"/>',
    "rewind": '<path d="M8 3 2 8l6 5zM15 3 9 8l6 5z"/>',
    "stop": '<rect x="3.5" y="3.5" width="9" height="9" rx="1"/>',
    "play": '<path d="M4.5 2.5v11l9-5.5z"/>',
    "record": '<circle cx="8" cy="8" r="5"/>',
    "cycle": '<path d="M3 7a5 5 0 0 1 9-2.6M13 9a5 5 0 0 1-9 2.6M12.2 1.8v2.8H9.4M3.8 14.2v-2.8h2.8"/>',
    "left-pane": '<rect x="1.5" y="2.5" width="13" height="11" rx="1.5"/><path d="M5.5 2.5v11"/>',
    "bottom-pane": '<rect x="1.5" y="2.5" width="13" height="11" rx="1.5"/><path d="M1.5 9.5h13"/>',
    "right-pane": '<rect x="1.5" y="2.5" width="13" height="11" rx="1.5"/><path d="M10.5 2.5v11"/>',
    "click": '<path d="M5.5 14h5l-1.6-11h-1.8zM8 9l4-6"/>',
    "count": '<path d="M8 2v2M8 12v2M2 8h2M12 8h2"/><circle cx="8" cy="8" r="3"/>',
    "plus": '<path d="M8 3v10M3 8h10"/>',
    "power": '<path d="M8 2.5v5M5 4.5a4.5 4.5 0 1 0 6 0"/>',
    "chevron": '<path d="M5 6.5 8 9.5l3-3"/>',
    "marker": '<path d="M4 14V2.5h7l-1.5 2.5L11 7.5H4"/>',
    "pencil": '<path d="M3 13l1-3.5 6.5-6.5 2.5 2.5L6.5 12zM9.5 4l2.5 2.5"/>',
    "pointer": '<path d="M4 2.5v10l3-3 2 4.5 1.8-.8-2-4.3h4z"/>',
    "scissors": '<circle cx="4.5" cy="11.5" r="2"/><circle cx="11.5" cy="11.5" r="2"/><path d="M5.8 10 12 2.5M10.2 10 4 2.5"/>',
}
FILLED = {"play", "record", "stop", "rewind", "start"}


def icon(name, cls=""):
    fill = " fill" if name in FILLED else ""
    return (f'<svg class="ic{fill} {cls}" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">'
            f"{ICON_PATHS[name]}</svg>")


# ---------------------------------------------------------------- controls

def _point(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


def _arc(cx, cy, r, a0, a1):
    if abs(a1 - a0) < 0.01:
        return ""
    lo, hi = sorted((a0, a1))
    x0, y0 = _point(cx, cy, r, lo)
    x1, y1 = _point(cx, cy, r, hi)
    large = 1 if hi - lo > 180 else 0
    return f"M{x0:.2f} {y0:.2f}A{r:.2f} {r:.2f} 0 {large} 1 {x1:.2f} {y1:.2f}"


def knob(d, value, arc="pan", origin=0.0, disabled=False):
    """A knob in the family geometry (Ruling 4): skirt, value arc in the skirt band, cap, indicator."""
    ratio = 0.676 if d >= 48 else 0.618
    cap = d * ratio
    band = (d - cap) / 2
    r = cap / 2 + band / 2
    stroke = band * 0.7
    c = d / 2
    a_val = -135 + 270 * value
    a_org = -135 + 270 * origin
    w = max(2.0, 0.07 * d)
    length = 0.42 * cap
    centre = 0.25 * cap
    dis = " dis" if disabled else ""
    return (f'<div class="knob f-{arc}{dis}" style="width:{d}px;height:{d}px">'
            f'<svg viewBox="0 0 {d} {d}" width="{d}" height="{d}">'
            f'<circle class="kskirt" cx="{c}" cy="{c}" r="{c}"/>'
            f'<path class="ktrack" d="{_arc(c, c, r, -135, 135)}" style="stroke-width:{stroke:.2f}px"/>'
            f'<path class="karc a-{arc}" d="{_arc(c, c, r, a_org, a_val)}" style="stroke-width:{stroke:.2f}px"/>'
            f"</svg>"
            f'<div class="kcap" style="left:{c - cap / 2:.2f}px;top:{c - cap / 2:.2f}px;'
            f'width:{cap:.2f}px;height:{cap:.2f}px"></div>'
            f'<div class="kind" style="left:{c - w / 2:.2f}px;top:{c - centre - length / 2:.2f}px;'
            f'width:{w:.2f}px;height:{length:.2f}px;transform-origin:{w / 2:.2f}px {centre + length / 2:.2f}px;'
            f'transform:rotate({a_val:.1f}deg)"></div></div>')


def numbox(text, state="idle", width=56, label=""):
    cls = {"idle": "", "editing": " editing", "refused": " refused"}[state]
    inner = _e(text)
    if state == "editing":
        inner = f'<span class="sel">{_e(text)}</span><span class="caret"></span>'
    aria = f' aria-label="{_e(label)}"' if label else ""
    return f'<div class="nbox{cls}" style="width:{width}px"{aria}>{inner}</div>'


SCALE = [("+12", 12), ("+6", 6), ("0", 0), (f"{MINUS}6", -6), (f"{MINUS}12", -12), (f"{MINUS}24", -24),
         (f"{MINUS}36", -36), (f"{MINUS}48", -48), (f"{MINUS}∞", None)]


def fader(kind, db, meter_l, meter_r, height=None, peak=None):
    """Scale, well and cap (29 x 42 since 0.2.1, capLine across its middle), then the 14-point meter.

    With height None the fader fills its flex parent; otherwise it is `height` points tall.
    The cap and the scale marks sit on the throw, which is the height less the cap.
    """
    style = f' style="height:{height}px"' if height else ""
    marks = []
    for label, mdb in SCALE:
        f = 1 - _fader_pos(mdb)
        zero = " zero" if mdb == 0 else ""
        marks.append(f'<div class="mark{zero}" style="top:calc(21px + (100% - 42px) * {f:.4f})">'
                     f"<span>{label}</span><i></i></div>")
    f = 1 - _fader_pos(db)
    cap = (f'<div class="fcap k-{kind}" style="top:calc((100% - 42px) * {f:.4f})"><i></i></div>')

    def bar(level):
        lit = max(0.0, min(1.0, level))
        return (f'<div class="mbar"><div class="mlit"></div>'
                f'<div class="moff" style="height:{(1 - lit) * 100:.1f}%"></div></div>')
    pk = ""
    if peak is not None:
        pk = f'<div class="mpeak" style="bottom:{peak * 100:.1f}%"></div>'
    return (f'<div class="fader"{style}><div class="fscale">{"".join(marks)}</div>'
            f'<div class="fwellbox"><div class="fwell"></div>{cap}</div>'
            f'<div class="meter"><div class="mbars">{bar(meter_l)}{bar(meter_r)}{pk}</div></div></div>')


def toggle(letter, on=False, disabled=False, kind="m", small=False):
    cls = "tog" + (" sm" if small else "") + (f" on t-{kind}" if on else "") + (" dis" if disabled else "")
    return f'<div class="{cls}">{letter}</div>'


def msri(mute=False, solo=False, arm=False, mon=False, master=False, armable=True):
    return (f'<div class="msri">{toggle("M", mute, kind="m")}'
            f'{toggle("S", solo, disabled=master, kind="s")}'
            f'{toggle("R", arm, disabled=not armable, kind="r")}'
            f'{toggle("I", mon, disabled=not armable, kind="i")}</div>')


def automenu(mode, wide=True):
    label = dict((m, n) for m, n, _ in AUTOMATION)[mode]
    w = " wide" if wide else ""
    return f'<div class="amenu am-{mode}{w}"><i></i><span>{label}</span>{icon("chevron", "chev")}</div>'


def picker(text, dim=False, cls=""):
    d = " dim" if dim else ""
    return f'<div class="pick{d} {cls}"><span>{_e(text)}</span>{icon("chevron", "chev")}</div>'


def slot(name, state="live", bypass=False):
    by = " byp" if bypass else ""
    return (f'<div class="slot{by}"><i class="dot d-{state}"></i><span>{_e(name)}</span>'
            f'{icon("power", "pw")}</div>')


# ---------------------------------------------------------------- the channel strip

def strip(s, height=None, selected=False):
    """One ChannelStrip, 120 points wide, in Ruling 14's order."""
    kind = s["kind"]
    bar = f'sw-{s["colour"]}' if s.get("colour") else f"k-{kind}"
    style = f' style="height:{height}px"' if height else ""
    sel = " selected" if selected else ""
    parts = [f'<div class="strip{sel}"{style}>',
             f'<div class="cbar {bar}"></div>',
             f'<div class="sname">{_e(s["name"])}</div>',
             f'<div class="skind">{_e(s.get("kindLabel", KINDS[kind][1]))}</div>']
    # Input: the instrument's own slot, or an audio path's input lane, or nothing.
    if s.get("instrument"):
        parts.append(f'<div class="sec">{slot(s["instrument"])}</div>')
    elif s.get("input"):
        parts.append(f'<div class="sec">{picker(s["input"], cls="inp")}</div>')
    else:
        parts.append('<div class="sec"><div class="pick dim inp"><span>No input</span></div></div>')
    # EQ slot.
    if s.get("eq"):
        parts.append(f'<div class="sec eqsec">{slot(s["eq"])}</div>')
    else:
        parts.append('<div class="sec eqsec"><div class="eqempty">EQ ＋</div></div>')
    # Inserts.
    ins = "".join(slot(n, st, b) for n, st, b in s.get("inserts", []))
    rows = len(s.get("inserts", []))
    ins += '<div class="slot add">＋</div>' if rows < 3 else ""
    ins += '<div class="slot blank"></div>' * max(0, 2 - rows)
    parts.append(f'<div class="sec inserts"><div class="lab">Inserts</div>{ins}</div>')
    # Sends.
    sends = []
    for target, db, pre, on in s.get("sends", []):
        fn = "fxsend" if target in AUX_RETURNS else "send"
        name_cls = "sendname" + ("" if on else " off")
        chip = '<span class="chip">PRE</span>' if pre else ""
        sends.append(f'<div class="send"><div class="{name_cls}"><span>{_e(target)}</span>{chip}</div>'
                     f'<div class="sendrow">{knob(28, _fader_pos(db), fn, disabled=not on)}'
                     f'{numbox(_db(db))}</div></div>')
    blanks = '<div class="send blank"></div>' * max(0, 2 - len(sends))
    parts.append(f'<div class="sec sends"><div class="lab">Sends</div>{"".join(sends)}'
                 f'{picker("Send", cls="addsend")}{blanks}</div>')
    # Output.
    if kind != "master":
        out = "→ " + s.get("output", "Master")
        parts.append(f'<div class="sec">{picker(out, cls="out")}</div>')
    else:
        parts.append('<div class="sec"><div class="pick dim out"><span>Out 1–2</span></div></div>')
    # Pan.
    if kind != "master":
        pan = s.get("pan", 0)
        text = "C" if pan == 0 else (f"L {-pan}" if pan < 0 else f"R {pan}")
        parts.append(f'<div class="sec panrow">{knob(38, (pan + 100) / 200, "pan", origin=0.5)}'
                     f'{numbox(text)}</div>')
    else:
        parts.append('<div class="sec panrow nopan"></div>')
    # Fader, level box, M S R I, automation.
    parts.append(fader(kind, s.get("db"), *s.get("meter", (0.0, 0.0)), peak=s.get("peak")))
    parts.append(f'<div class="sec lvl">{numbox(_db(s.get("db")), width=72)}</div>')
    parts.append(msri(*s.get("msri", (False, False, False, False)), master=kind == "master",
                      armable=kind == "channel"))
    parts.append(automenu(s.get("auto", "read")))
    parts.append("</div>")
    return "".join(parts)


AUX_RETURNS = {"Reverb"}
STRIPS = [
    {"name": "Built-in Synth", "kind": "instrument", "kindLabel": "Instrument", "instrument": "Built-in Synth",
     "inserts": [("Chorus", "live", False)], "sends": [("Reverb", -20.0, False, False)],
     "pan": -24, "db": -6.5, "meter": (0.58, 0.55), "peak": 0.66, "auto": "read"},
    {"name": "Vocal", "kind": "channel", "colour": "blue", "input": "In 1 (mono)", "eq": "EQ plug-in",
     "inserts": [("Compressor", "live", False), ("De-esser", "live", True)],
     "sends": [("Reverb", -8.0, False, True)], "pan": 0, "db": -4.2, "meter": (0.71, 0.71), "peak": 0.8,
     "msri": (False, True, True, True), "auto": "touch"},
    {"name": "Guitar", "kind": "channel", "input": "In 3–4", "inserts": [("Amp Sim", "loading", False)],
     "sends": [("Reverb", -14.5, True, True), ("Drums Bus", -30.0, False, False)], "pan": 10,
     "db": -9.0, "meter": (0.46, 0.5), "peak": 0.6, "msri": (True, False, False, False), "auto": "latch"},
    {"name": "Reverb", "kind": "aux", "inserts": [("Reverb", "live", False)], "pan": 0, "db": -12.0,
     "meter": (0.38, 0.41), "peak": 0.5, "auto": "trim"},
    {"name": "Drums Bus", "kind": "bus", "inserts": [("Bus Comp", "faulted", False)], "pan": 0, "db": 0.0,
     "meter": (0.84, 0.86), "peak": 0.97, "auto": "write"},
    {"name": "Master", "kind": "master", "inserts": [("Limiter", "placeholder", False)], "db": 0.0,
     "meter": (0.88, 0.9), "peak": 1.0, "auto": "off"},
]


# ---------------------------------------------------------------- windows

def _lcd(label, value, cls=""):
    return f'<div class="lcd {cls}"><span class="lcdl">{label}</span><span class="lcdv">{value}</span></div>'


def transport(view):
    arr = " on" if view == "arrange" else ""
    mix = " on" if view == "mix" else ""
    panes = "" if view == "mix" else (
        f'<div class="tgroup"><div class="tbtn on" title="Left pane">{icon("left-pane")}</div>'
        f'<div class="tbtn on" title="Bottom pane">{icon("bottom-pane")}</div>'
        f'<div class="tbtn on" title="Right pane">{icon("right-pane")}</div></div>')
    return (f'<div class="transport">'
            f'<div class="tgroup"><div class="tbtn">{icon("start")}</div><div class="tbtn">{icon("rewind")}</div>'
            f'<div class="tbtn">{icon("stop")}</div><div class="tbtn play on">{icon("play")}</div>'
            f'<div class="tbtn rec">{icon("record")}</div><div class="tbtn on">{icon("cycle")}</div></div>'
            f'<div class="lcdgroup">{_lcd("Bar", "12 . 3 . 1 . 000", "pos")}{_lcd("Time", "0:22.875")}'
            f'{_lcd("Tempo", "120.00")}{_lcd("Sig", "4/4")}</div>'
            f'<div class="tgroup"><div class="tbtn wide">{icon("count")}<span>Count-in</span></div>'
            f'<div class="tbtn wide on">{icon("click")}<span>Click</span></div></div>'
            f'<div class="spacer"></div>'
            f'<div class="seg"><div class="segb{arr}">Arrange</div><div class="segb{mix}">Mix</div></div>'
            f"{panes}</div>")


def _wave(seed, width, height, cls="wave"):
    """A deterministic waveform path, filled, mirrored about the middle."""
    x = seed * 9301 + 49297
    pts = []
    mid = height / 2
    for i in range(0, int(width) + 1, 2):
        x = (x * 9301 + 49297) % 233280
        noise = x / 233280
        env = 0.35 + 0.65 * abs(math.sin(i / (17 + seed * 3))) * (0.6 + 0.4 * math.sin(i / 53 + seed))
        pts.append((i, max(0.6, mid * 0.92 * env * (0.55 + 0.45 * noise))))
    top = " ".join(f"L{px} {mid - a:.1f}" for px, a in pts)
    bottom = " ".join(f"L{px} {mid + a:.1f}" for px, a in reversed(pts))
    return (f'<svg class="{cls}" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'preserveAspectRatio="none"><path d="M0 {mid} {top} {bottom} Z"/></svg>')


def _midi(seed, width, height):
    x = seed * 7919 + 13
    rects = []
    pos = 4
    while pos < width - 8:
        x = (x * 1103515245 + 12345) % 2147483648
        w = 6 + (x >> 8) % 3 * 7
        y = 4 + (x >> 12) % max(1, int(height) - 10)
        rects.append(f'<rect x="{pos}" y="{y}" width="{min(w, width - pos - 3)}" height="3" rx="1"/>')
        pos += w + 2 + (x >> 16) % 6
    return (f'<svg class="mnotes" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
            f'{"".join(rects)}</svg>')


BAR = 28
LANES = [
    ("Built-in Synth", "instrument", [(4, 8, "Chords", "midi", False), (12, 8, "Chords 2", "midi", False),
                                      (20, 8, "Chords 3", "midi", False)], (False, False, False)),
    ("Vocal", "channel", [(4, 8, "Vox Verse", "audio", False), (12, 8, "Vox Chorus", "audio", True),
                          (24, 6, "Vox Out", "audio", False)], (False, True, True)),
    ("Guitar", "channel", [(0, 12, "Gtr DI", "audio", False), (12, 16, "Gtr DI 2", "audio", False)],
     (True, False, False)),
    ("Drums", "channel", [(0, 8, "Beat A", "audio", False), (8, 8, "Beat A", "audio", False),
                          (16, 8, "Beat B", "audio", False), (24, 8, "Beat B", "audio", False)],
     (False, False, False)),
    ("Pad", "instrument", [(12, 16, "Pad Swell", "midi", False)], (False, False, False)),
]
MARKERS = [("Intro", 1), ("Verse 1", 5), ("Chorus", 13), ("Verse 2", 21), ("Bridge", 25), ("Outro", 29)]


def arrangement():
    bars = "".join(f'<div class="bar" style="left:{i * BAR}px"><span>{i + 1}</span></div>' for i in range(32))
    flags = "".join(f'<div class="rflag" style="left:{(b - 1) * BAR}px">{_e(n)}</div>' for n, b in MARKERS)
    ruler = (f'<div class="ruler"><div class="rhead"><span>Lanes</span><span class="rcount">5</span></div>'
             f'<div class="rtime"><div class="cycle" style="left:{4 * BAR}px;width:{8 * BAR}px"></div>'
             f'{bars}{flags}<div class="phead" style="left:{11.5 * BAR}px"></div></div></div>')
    lanes = []
    for i, (name, kind, regions, (m, s_, r)) in enumerate(LANES):
        sel = " selected" if name == "Vocal" else ""
        head = (f'<div class="lhead{sel}"><div class="lkind k-{kind}"></div>'
                f'<div class="lbody"><div class="lname"><span class="lnum">{i + 1}</span>{_e(name)}</div>'
                f'<div class="lctl">{toggle("M", m, kind="m", small=True)}{toggle("S", s_, kind="s", small=True)}'
                f'{toggle("R", r, kind="r", small=True)}'
                f'<div class="hmeter"><i style="width:{[62, 74, 48, 80, 30][i]}%"></i></div></div></div></div>')
        regs = []
        for start, length, label, kindr, selr in regions:
            w = length * BAR - 2
            body = _wave(i * 5 + start, w - 2, 40) if kindr == "audio" else _midi(i * 3 + start, w - 2, 40)
            regs.append(f'<div class="region{" sel" if selr else ""}" data-kind="{kind}" style="left:{start * BAR + 1}px;width:{w}px">'
                        f'<div class="rlabel">{_e(label)}</div>{body}</div>')
        grid = "".join(f'<i style="left:{j * BAR}px"></i>' for j in range(33))
        lanes.append(f'<div class="lane{sel}">{head}<div class="ltrack"><div class="lgrid">{grid}</div>'
                     f'{"".join(regs)}</div></div>')
    return (f'<div class="arrange">{ruler}<div class="lanes">{"".join(lanes)}'
            f'<div class="lane-fill"><div class="lhead empty"></div><div class="ltrack">'
            f'<div class="lgrid">{"".join(f"<i style=left:{j * BAR}px></i>" for j in range(33))}</div></div>'
            f'</div><div class="phline" style="left:{200 + 11.5 * BAR}px"></div></div></div>')


ROLL_ROWS = 20  # semitones shown
ROLL_TOP = 64   # MIDI note number of the top row (E4); the bottom row is A2
BLACK = {1, 3, 6, 8, 10}


def piano_roll(lanes, title, width, notes, height=300, legend=False):
    """The bottom piano roll. `notes`: (lane index, start in 16ths, length, pitch, velocity, selected)."""
    row = 10
    step = 7  # points per 16th
    rows = []
    keys = []
    for i in range(ROLL_ROWS):
        pitch = ROLL_TOP - i
        black = pitch % 12 in BLACK
        rows.append(f'<div class="prow{" blk" if black else ""}" style="top:{i * row}px"></div>')
        label = f"C{pitch // 12 - 1}" if pitch % 12 == 0 else ""
        keys.append(f'<div class="key{" blk" if black else ""}" style="top:{i * row}px">'
                    f'<span>{label}</span></div>')
    beats = "".join(f'<i class="{"bl" if j % 16 == 0 else ("bt" if j % 4 == 0 else "sx")}" '
                    f'style="left:{j * step}px"></i>' for j in range(0, width // step + 1))
    nts, vels = [], []
    for lane, start, length, pitch, vel, sel in notes:
        top = (ROLL_TOP - pitch) * row + 1
        nts.append(f'<div class="pnote sw-{SWATCHES[lane]}{" sel" if sel else ""}" '
                   f'style="left:{start * step + 1}px;top:{top}px;width:{length * step - 2}px"></div>')
        vels.append(f'<div class="vbar sw-{SWATCHES[lane]}" style="left:{start * step + 2}px;'
                    f'height:{vel * 0.36:.0f}px"></div>')
    rnums = "".join(f'<span style="left:{j * 16 * step + 3}px">{12 + j}</span>'
                    for j in range(0, width // (16 * step) + 1))
    leg = ""
    if legend:
        leg = '<div class="plegend">' + "".join(
            f'<span><i class="sw-{SWATCHES[i]}"></i>{_e(n)}</span>' for i, n in enumerate(lanes)) + "</div>"
    grid_h = ROLL_ROWS * row
    return (f'<div class="proll" style="height:{height}px">'
            f'<div class="ptabs"><div class="ptab on">Piano Roll</div><div class="ptab">List</div>'
            f'<div class="ptab">Drums</div><div class="ptab">Audio</div>'
            f'<div class="ptitle">{_e(title)}</div><div class="spacer"></div>{leg}'
            f'<div class="ptools"><div class="tbtn sm on">{icon("pointer")}</div>'
            f'<div class="tbtn sm">{icon("pencil")}</div><div class="tbtn sm">{icon("scissors")}</div>'
            f'{picker("Snap 1/16", cls="snap")}</div></div>'
            f'<div class="pbody"><div class="pkeys"><div class="pkruler"></div>'
            f'<div class="pkeyset" style="height:{grid_h}px">{"".join(keys)}</div>'
            f'<div class="pvlabel">Velocity</div></div>'
            f'<div class="pgridwrap"><div class="pruler">{rnums}</div>'
            f'<div class="pgrid" style="height:{grid_h}px">{"".join(rows)}<div class="pbeats">{beats}</div>'
            f'{"".join(nts)}<div class="phline" style="left:{8 * step}px"></div></div>'
            f'<div class="pvel">{"".join(vels)}</div></div></div></div>')


def _roll_notes(lanes_used):
    """A chord part for lane 0 and a counter line for lane 1 (or all eight lanes)."""
    notes = []
    chords = [(0, [48, 52, 55]), (16, [45, 48, 52]), (32, [53, 57, 60]), (48, [55, 59, 62]),
              (64, [48, 52, 55]), (80, [45, 48, 52]), (96, [53, 57, 60]), (112, [55, 59, 62])]
    for start, chord in chords:
        for p in chord:
            notes.append((0, start, 14, p, 92 + (p % 5) * 6, start == 32))
    melody = [(4, 64), (8, 62), (12, 60), (20, 59), (24, 60), (28, 62), (36, 64), (44, 62), (52, 59),
              (60, 57), (68, 60), (76, 62), (84, 64), (92, 62), (100, 60), (108, 59), (116, 57)]
    for i, (start, p) in enumerate(melody):
        lane = 1 if lanes_used == 2 else 1 + i % 7
        notes.append((lane, start, 3 + (i % 3), p, 70 + (i * 13) % 50, False))
    return notes


def markers_pane():
    rows = "".join(f'<div class="mrow{" selected" if n == "Chorus" else ""}"><span class="mnum">{i + 1}</span>'
                   f'<span class="mname">{_e(n)}</span><span class="mpos">{b}.1.1</span></div>'
                   for i, (n, b) in enumerate(MARKERS))
    return (f'<div class="rpane"><div class="phdr"><span>Markers</span><div class="tbtn sm">{icon("plus")}</div>'
            f'</div><div class="mhead"><span>#</span><span>Name</span><span>Position</span></div>{rows}'
            f'<div class="phdr sub"><span>Region</span></div>'
            f'<div class="props"><span>Name</span><b>Vox Chorus</b><span>Start</span><b>13.1.1.000</b>'
            f'<span>Length</span><b>8.0.0.000</b><span>Gain</span><b>0.0 dB</b><span>Fade in</span><b>12 ms</b>'
            f"</div></div>")


def titlebar(text):
    return f'<div class="titlebar"><span>{_e(text)}</span></div>'


def statusbar(left, right):
    return f'<div class="status"><span>{left}</span><div class="spacer"></div><span>{right}</span></div>'


def arrange_window():
    left = {"name": "Vocal", **STRIPS[1]}
    roll = piano_roll(["Built-in Synth", "Pad"], "Built-in Synth — Chords 2 · Pad — Pad Swell",
                      899, _roll_notes(2), height=300)
    return (f'<div class="win">{titlebar("Demo Song")}{transport("arrange")}'
            f'<div class="wbody"><div class="lpane">{strip(left, selected=False)}</div>'
            f'<div class="centre">{arrangement()}<div class="bpane">{roll}</div></div>'
            f"{markers_pane()}</div>"
            f'{statusbar("Playing · Cycle 5.1.1–13.1.1", "48 kHz · 128 samples · CPU 14 %")}'
            f"</div>")


def mix_window():
    strips = "".join(strip(s, selected=s["name"] == "Vocal") for s in STRIPS[:-1])
    bar = (f'<div class="mixbar"><span class="mtitle">Mixer</span>'
           f'<div class="seg small"><div class="segb on">All</div><div class="segb">Audio</div>'
           f'<div class="segb">Instruments</div><div class="segb">Buses</div></div>'
           f'<div class="spacer"></div><div class="tbtn wide">{icon("plus")}<span>Bus</span></div>'
           f'<div class="tbtn wide">{icon("plus")}<span>Aux</span></div></div>')
    return (f'<div class="win">{titlebar("Demo Song — Mix")}{transport("mix")}{bar}'
            f'<div class="mixer"><div class="mstrips">{strips}</div><div class="spacer"></div>'
            f'<div class="mmaster">{strip(STRIPS[-1])}</div></div>'
            f'{statusbar("6 strips · Vocal selected", "48 kHz · 128 samples · CPU 14 %")}</div>')


# ---------------------------------------------------------------- sheets

def controls_sheet():
    knobs = (f'<div class="cgroup"><div class="ctitle">Knobs</div><div class="crow knobs">'
             f'<figure class="hl-teal">{knob(28, 0.62, "send")}{numbox(f"{MINUS}8.0 dB")}<figcaption>Small 28 · send'
             f'</figcaption></figure>'
             f'<figure>{knob(38, 0.38, "pan", origin=0.5)}{numbox("L 24")}<figcaption>Medium 38 · pan, '
             f'bipolar</figcaption></figure>'
             f'<figure class="hl-pink">{knob(48, 0.78, "gain")}{numbox("+4.5 dB")}<figcaption>Large 48 · gain'
             f'</figcaption></figure>'
             f'<figure>{knob(38, 0.7, "pan", origin=0.5, disabled=True)}{numbox("R 40")}'
             f'<figcaption>Disabled</figcaption></figure></div>'
             f'<div class="crow arcs">' + "".join(
                 f'<figure>{knob(28, v, a)}<figcaption>{n}</figcaption></figure>'
                 for a, n, v in [("eqlow", "EQ low", 0.3), ("eqlowmid", "Low mid", 0.55), ("eqhighmid", "High mid", 0.7),
                                 ("eqhigh", "EQ high", 0.45), ("dynamics", "Dynamics", 0.8),
                                 ("filter", "Filter", 0.25)]) + "</div></div>")
    faders = (f'<div class="cgroup"><div class="ctitle">Fader, scale and meter</div><div class="crow">'
              f'{fader("channel", -4.2, 0.71, 0.68, height=260, peak=0.8)}'
              f'<div class="capset">' + "".join(
                  f'<figure><div class="fcap solo k-{k}"><i></i></div><figcaption>{KINDS[k][1]}</figcaption></figure>'
                  for k in KINDS) + "</div></div></div>")
    boxes = (f'<div class="cgroup"><div class="ctitle">Number box</div><div class="crow boxes">'
             f'<figure>{numbox(f"{MINUS}4.2 dB", width=72)}<figcaption>Idle</figcaption></figure>'
             f'<figure>{numbox(f"{MINUS}6.5", "editing", width=72)}<figcaption>Editing</figcaption></figure>'
             f'<figure class="refusal">{numbox(f"{MINUS}4.2 dB", "refused", width=72)}'
             f'<div class="hint"><i class="dot d-faulted"></i>Type a level in dB, like {MINUS}4.2 or {MINUS}inf.'
             f'</div><figcaption>Refused “1e3”</figcaption></figure></div></div>')
    tog = (f'<div class="cgroup"><div class="ctitle">M S R I</div><div class="crow togs">'
           f'<figure>{msri()}<figcaption>Off</figcaption></figure>'
           f'<figure>{msri(True, True, True, True)}<figcaption>On</figcaption></figure>'
           f'<figure>{msri(False, False, False, False, armable=False)}<figcaption>R I disabled</figcaption>'
           f"</figure></div></div>")
    auto = ('<div class="cgroup"><div class="ctitle">Automation modes</div><div class="crow autos">'
            + "".join(f"<figure>{automenu(m, wide=False)}</figure>" for m, _, _ in AUTOMATION) + "</div></div>")
    return f'<div class="csheet">{knobs}{faders}{boxes}{tog}{auto}</div>'


def swatch_sheet():
    heads = "".join(
        f'<div class="sthead"><div class="cbar sw-{n}"></div><div class="sname">{n.capitalize()}</div>'
        f'<div class="skind">swatch.{n}</div></div>' for n in SWATCHES)
    kinds = "".join(
        f'<div class="sthead"><div class="cbar k-{k}"></div><div class="sname">{v[1]}</div>'
        f'<div class="skind">strip.{"auxReturn" if k == "aux" else k}</div></div>' for k, v in KINDS.items())
    lanes = ["Synth", "Lead", "Bass", "Pad", "Keys", "Arp", "Strings", "Bells"]
    roll = piano_roll(lanes, "Eight lanes — lane colours in order", 1040, _roll_notes(8), height=300,
                      legend=True)
    return (f'<div class="swsheet"><div class="ctitle">User colours: strip colour bars (4 points on '
            f'surface.panel)</div><div class="stheads">{heads}</div>'
            f'<div class="ctitle">Kind colours, when no user colour is set</div><div class="stheads">{kinds}</div>'
            f'<div class="ctitle">Piano roll lane colours</div><div class="rollbox">{roll}</div></div>')


FINISH_NOTES = {
    "shaded": "Shaded: caps drawn from relief.capTop to relief.capBottom with a one-point highlight bevel "
              "and a drop shadow, in CSS gradients and shadows only.",
    "flat": "Flat: caps are one solid colour; relief tokens are clear.",
    "console": "Shaded console knobs: a knurled skirt (a repeating gradient of relief.highlight and "
               "relief.shadow over knob.skirt), a cap in its function colour shaded from relief.capTop to "
               "relief.capBottom, and a pointer line. The value arc uses the family's arc-off option, so "
               "the pointer shows the value. Gain red, dynamics purple, EQ charcoal with light-grey mids, "
               "aux sends green, FX sends blue (the return's colour), pan yellow.",
}


def finish_sheet(theme):
    fin = theme["knobFinish"]
    knobs = "".join(f'<figure>{knob(d, v, a, origin=o)}<figcaption>{n} {d}</figcaption></figure>'
                    for d, v, a, o, n in [(28, 0.62, "send", 0, "Small"), (38, 0.38, "pan", 0.5, "Medium"),
                                          (48, 0.78, "gain", 0, "Large")])
    caps = "".join(f'<figure><div class="fcap solo k-{k}"><i></i></div><figcaption>{KINDS[k][1]}</figcaption>'
                   f"</figure>" for k in ["channel", "master"])
    return (f'<div class="fsheet"><div class="ctitle">Knob finish: {fin}</div>'
            f'<div class="finrow"><div class="finpanel">{knobs}{caps}</div>'
            f'<div class="finpanel big">{knob(96, 0.66, "gain")}</div>'
            f'<p class="finnote">{FINISH_NOTES.get(theme["id"], FINISH_NOTES[fin])} '
            f"Geometry is the family’s: skirts 28, 38 and 48; cap ratio 0.618, 0.618 and 0.676; "
            f"270° sweep; arc 0.7 of the skirt band. The 96 is the large knob at 200 %.</p></div></div>")


def compare_sheet(themes):
    cols = []
    for t in themes:
        knobs = "".join(knob(d, v, a, origin=o) for d, v, a, o in
                        [(28, 0.62, "send", 0), (38, 0.38, "pan", 0.5), (48, 0.78, "gain", 0)])
        caps = "".join(f'<div class="fcap solo k-{k}"><i></i></div>' for k in KINDS)
        bars = "".join(f'<i class="sw-{n}"></i>' for n in SWATCHES)
        cols.append(f'<div class="ccol" {_attrs(t)}><div class="ccname">{_e(t["name"])}</div>'
                    f'<div class="ccsub">{t["appearance"]} · knobs {t["knobFinish"]}</div>'
                    f'<div class="ccknobs">{knobs}</div><div class="cccaps">{caps}</div>'
                    f'<div class="ccbars">{bars}</div>{msri(True, True, True, True)}'
                    f'<div class="ccauto">{"".join(automenu(m, wide=False) for m, _, _ in AUTOMATION[1:4])}</div>'
                    f'<div class="cctext"><span class="p">Primary text</span><span class="s">Secondary text</span>'
                    f'<span class="sel">Selection</span><span class="acc">Accent</span></div></div>')
    return f'<div class="compare">{"".join(cols)}</div>'


SECTIONS = [("window", "1 · Arrange window, 1440 × 900"), ("mix", "2 · Mix view, 1440 × 900"),
            ("controls", "3 · Controls at 100 % and 200 %"),
            ("swatches", "4 · The eight swatches"), ("finish", "5 · Knob finish")]


def _cand_block(theme_id, cand):
    return (f'[data-theme="{theme_id}"][data-accent="{cand["id"]}"]{{'
            + ";".join(_declarations(cand)) + "}")


def accents_section(theme, cands):
    """Flat's accent candidates (G1 round 2): each one's arrange window and mix view, at 48 %."""
    def cards(body):
        out = []
        for i, c in enumerate(cands):
            tag = " \u00b7 provisional default" if i == 0 else ""
            out.append(f'<div class="cand" data-candidate="{theme["id"]}-{c["id"]}" {_attrs(theme)} '
                       f'data-accent="{c["id"]}">'
                       f'<div class="candlabel"><b>{c["id"].upper()}</b> {_e(c["name"])}{tag}</div>'
                       f'<div class="candwin">{body()}</div></div>')
        return "".join(out)
    return (f'<div class="cands"><div class="ctitle">Arrange window</div><div class="candgrid">{cards(arrange_window)}'
            f'</div><div class="ctitle">Mix view</div><div class="candgrid">{cards(mix_window)}</div></div>')


def theme_panel(theme, cands=None):
    bodies = {
        "window": arrange_window(),
        "mix": mix_window(),
        "controls": (f'<div class="cpair"><div class="scale1">{controls_sheet()}</div>'
                     f'<div class="scale2">{controls_sheet()}</div></div>'),
        "swatches": swatch_sheet(),
        "finish": finish_sheet(theme),
    }
    sections = list(SECTIONS)
    if cands:
        letters = "\u2013".join([cands[0]["id"].upper(), cands[-1]["id"].upper()])
        bodies["accents"] = accents_section(theme, cands)
        sections.append(("accents", f"6 \u00b7 Accent candidates {letters}"))
    secs = "".join(f'<section class="sect" data-section="{k}"><h2 class="shead">{_e(title)}</h2>{bodies[k]}</section>'
                   for k, title in sections)
    meta = (f'<div class="tmeta"><h1>{_e(theme["name"])}</h1><span class="tag">{theme["appearance"]}</span>'
            f'<span class="tag">knobs {theme["knobFinish"]}</span><p>{_e(theme.get("note", ""))}</p></div>')
    return f'<div class="tpanel" {_attrs(theme)} data-tab="{theme["id"]}">{meta}{secs}</div>'


SCRIPT = """
(function(){
  var ids=%s, finishes=%s;
  function show(){
    var h=(location.hash||'').replace(/^#/,'').split('/');
    var id=ids.indexOf(h[0])>=0||h[0]==='compare'?h[0]:ids[0], only=h[1]||'';
    var body=document.body, base=id==='compare'?ids[0]:id;
    body.setAttribute('data-theme',base);
    body.setAttribute('data-knob-finish',finishes[base]);
    body.setAttribute('data-appearance',appearances[base]);
    body.setAttribute('data-labels',labels[base]);
    body.classList.toggle('solo',!!only);
    document.querySelectorAll('.tpanel,.cpanel').forEach(function(p){
      p.hidden=p.getAttribute('data-tab')!==id;});
    document.querySelectorAll('.tab').forEach(function(t){
      t.classList.toggle('on',t.getAttribute('data-tab')===id);});
    document.querySelectorAll('.sect').forEach(function(s){
      s.hidden=!!only&&s.getAttribute('data-section')!==only;});
    body.setAttribute('data-height',document.documentElement.scrollHeight);
  }
  var appearances=%s, labels=%s;
  document.querySelectorAll('.tab').forEach(function(t){
    t.addEventListener('click',function(){location.hash=t.getAttribute('data-tab');});});
  window.addEventListener('hashchange',show);
  show();
})();
"""


def render(palettes: dict) -> str:
    themes = palettes["themes"]
    label = "All " + ["one", "two", "three", "four", "five", "six", "seven", "eight"][len(themes) - 1]
    first = themes[0]
    # Colour candidates only (Flat's accents); style candidates have their own page.
    cands = {tid: [c for c in cs if "values" in c] for tid, cs in palettes.get("candidates", {}).items()}
    cands = {tid: cs for tid, cs in cands.items() if cs}
    blocks = "\n".join([_theme_block(t) for t in themes]
                       + [_cand_block(tid, c) for tid, cs in cands.items() for c in cs])
    tabs = "".join(f'<button class="tab" data-tab="{t["id"]}">{_e(t["name"])}</button>' for t in themes)
    tabs += f'<button class="tab" data-tab="compare">{label}</button>'
    panels = "".join(theme_panel(t, cands.get(t["id"])) for t in themes)
    compare = (f'<div class="cpanel" data-tab="compare" hidden><div class="tmeta"><h1>{label}</h1>'
               f"<p>Each theme’s knobs in its finish, its fader caps by kind, swatches, toggles and text "
               f"roles, side by side.</p></div>{compare_sheet(themes)}</div>")
    script = SCRIPT % (json.dumps([t["id"] for t in themes]),
                       json.dumps({t["id"]: t["knobFinish"] for t in themes}),
                       json.dumps({t["id"]: t["appearance"] for t in themes}),
                       json.dumps({t["id"]: t["style"]["labels"] for t in themes}))
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
        "<title>VizDAW 0.2.0 themes — Gate G1 mockups</title>\n"
        "<!-- Generated by tools/mockup.py from docs/mockups/0.2.0/palettes.json; do not edit. -->\n"
        f"<style>\n{blocks}\n{CSS}\n{_kind_css()}</style></head>\n"
        f'<body {_attrs(first)}><header class="tabs"><div class="brandline">VizDAW 0.2.0 themes'
        f'<span>Gate G1 · palettes as named tokens</span></div>{tabs}</header>'
        f"<main>{panels}{compare}</main>\n<script>{script}</script></body></html>\n")


def render_accents(palettes: dict, theme_id: str = "flat") -> str:
    """A standalone page of one theme's accent candidates, side by side."""
    theme = next(t for t in palettes["themes"] if t["id"] == theme_id)
    cands = palettes["candidates"][theme_id]
    blocks = "\n".join([_theme_block(theme)] + [_cand_block(theme_id, c) for c in cands])
    names = ", ".join(f'{c["id"].upper()} {c["name"]}' for c in cands)
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
        f"<title>VizDAW 0.2.0 \u2014 {_e(theme['name'])} accent candidates</title>\n"
        "<!-- Generated by tools/mockup.py from docs/mockups/0.2.0/palettes.json; do not edit. -->\n"
        f"<style>\n{blocks}\n{CSS}\n{_kind_css()}</style></head>\n"
        f'<body {_attrs(theme)}><div class="tmeta"><h1>{_e(theme["name"])} accent candidates</h1>'
        f"<p>{_e(names)}. A is the provisional default until the owner picks.</p></div>"
        f'<section class="sect">{accents_section(theme, cands)}</section></body></html>\n')


def render_console_type(palettes: dict) -> str:
    """Console's legend type options (G1 round 4) side by side: transport, strips, controls."""
    theme = next(t for t in palettes["themes"] if t["id"] == "console")
    cols = []
    for c in palettes["candidates"]["console"]:
        st = c["style"]
        desc = {("system", "system"): "System sans for everything (today).",
                ("serif", "serif"): "System serif for legends and numbers.",
                ("serif", "system"): "Serif for names and section legends; sans for scale marks and readouts."}[
            (st["legendFamily"], st["numberFamily"])]
        strips = "".join(strip(x, selected=x["name"] == "Vocal") for x in (STRIPS[1], STRIPS[3], STRIPS[5]))
        cols.append(
            f'<div class="cand tcol" data-candidate="console-{c["id"]}" {_attrs(theme, st)}>'
            f'<div class="candlabel"><b>{c["id"].upper()}</b> {_e(c["name"])}</div>'
            f'<p class="finnote">{desc} legendFamily {st["legendFamily"]}, numberFamily {st["numberFamily"]}.</p>'
            f'<div class="transport ctrans">'
            f'<div class="tgroup"><div class="tbtn">{icon("start")}</div><div class="tbtn">{icon("stop")}</div>'
            f'<div class="tbtn play on">{icon("play")}</div><div class="tbtn rec">{icon("record")}</div>'
            f'<div class="tbtn wide on">{icon("click")}<span>Click</span></div></div>'
            f'<div class="lcdgroup">{_lcd("Bar", "12 . 3 . 1 . 000", "pos")}{_lcd("Tempo", "120.00")}'
            f'{_lcd("Sig", "4/4")}</div></div>'
            f'<div class="tstrips">{strips}</div>'
            f'<div class="tsheet">{controls_sheet()}</div></div>')
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
        "<title>VizDAW 0.2.0 \u2014 Console legend type options</title>\n"
        "<!-- Generated by tools/mockup.py from docs/mockups/0.2.0/palettes.json; do not edit. -->\n"
        f"<style>\n{_theme_block(theme)}\n{CSS}\n{_kind_css()}</style></head>\n"
        f'<body {_attrs(theme)}><div class="tmeta"><h1>Console legend type</h1>'
        f"<p>A sans, B serif, C serif names with sans numbers. Console stays on A until the owner picks.</p></div>"
        f'<section class="sect"><div class="tgrid">{"".join(cols)}</div></section></body></html>\n')


def _kind_css():
    out = []
    for k, (var, _) in KINDS.items():
        out.append(f".k-{k}{{background-color:var({var})}}")
    for n in SWATCHES:
        out.append(f".sw-{n}{{background-color:var(--swatch-{n})}}")
    for m, _, var in AUTOMATION:
        out.append(f".am-{m}{{background:color-mix(in srgb,var({var}) 20%,var(--surface-raised));"
                   f"border-color:color-mix(in srgb,var({var}) 70%,var(--surface-separator))}}"
                   f".am-{m} i{{background:var({var})}}")
    arcs = {"pan": "--control-pan", "send": "--control-send", "fxsend": "--control-send", "gain": "--control-gain", "eqlow": "--control-eq-low",
            "eqlowmid": "--control-eq-low-mid", "eqhighmid": "--control-eq-high-mid",
            "eqhigh": "--control-eq-high", "dynamics": "--control-dynamics", "filter": "--control-filter"}
    for a, var in arcs.items():
        out.append(f".a-{a}{{stroke:var({var})}}")
    return "\n".join(out) + "\n"


LOOKS_FUNCTIONS = {"gain": "--control-gain", "pan": "--control-pan", "send": "--control-send",
                   "fxsend": "--strip-aux-return", "eqlow": "--control-eq-low", "eqlowmid": "--control-eq-low-mid",
                   "eqhighmid": "--control-eq-high-mid", "eqhigh": "--control-eq-high",
                   "dynamics": "--control-dynamics", "filter": "--control-filter"}
LIGHT_CAPS = ["pan", "eqlowmid", "eqhighmid"]

# Per-theme drawing styles (G1 round 1). They change shape, weight and layering only; every colour
# still comes from the theme's variables.
LOOKS = """
/* Flat: tiles, square, no outlines or shadows, big light type */
[data-theme="flat"] .tbtn,[data-theme="flat"] .pick,[data-theme="flat"] .slot,[data-theme="flat"] .tog,
[data-theme="flat"] .amenu,[data-theme="flat"] .seg,[data-theme="flat"] .segb,[data-theme="flat"] .nbox,
[data-theme="flat"] .eqempty,[data-theme="flat"] .fcap,[data-theme="flat"] .region,[data-theme="flat"] .ptab,
[data-theme="flat"] .lcdgroup,[data-theme="flat"] .tab{border-color:transparent;box-shadow:none}
[data-theme="flat"] .pick.dim,[data-theme="flat"] .slot.add,[data-theme="flat"] .eqempty{background:var(--surface-window)}
[data-theme="flat"] .slot{background:var(--surface-raised)}
[data-theme="flat"] .strip{border-right:none}
[data-theme="flat"] .mstrips{gap:4px;border:none;padding-left:4px}
[data-theme="flat"] .mmaster{border:none;padding-right:4px}
[data-theme="flat"] .cbar{height:48px;margin-bottom:-42px}
[data-theme="flat"] .sname{color:var(--text-inverse);font-size:calc(var(--type-title-size) * .8);
 font-weight:var(--type-title-weight);text-align:left;padding:0 4px;line-height:20px}
[data-theme="flat"] .skind{color:var(--text-inverse);text-align:left;padding:0 4px;text-transform:lowercase}
[data-theme="flat"] .lab,[data-theme="flat"] .mtitle,[data-theme="flat"] .phdr,[data-theme="flat"] .rhead{
 text-transform:lowercase;letter-spacing:0;color:var(--text-primary);font-weight:var(--type-title-weight)}
[data-theme="flat"] .lab{font-size:var(--type-body-size);line-height:16px}
[data-theme="flat"] .mtitle,[data-theme="flat"] .phdr,[data-theme="flat"] .rhead{font-size:var(--type-title-size)}
[data-theme="flat"] .phdr{height:40px;border-bottom:none}
[data-theme="flat"] .titlebar{justify-content:flex-start;padding-left:var(--spacing-m);height:36px;
 font-size:var(--type-title-size);font-weight:var(--type-title-weight);text-transform:lowercase;
 color:var(--text-primary);border-bottom:none}
[data-theme="flat"] .lcdgroup{background:transparent;gap:4px}
[data-theme="flat"] .lcd{background:var(--accent-accent);color:var(--accent-on-accent)}
[data-theme="flat"] .lcdl{color:var(--accent-on-accent);text-transform:lowercase;letter-spacing:0}
[data-theme="flat"] .lcdv{font-weight:var(--type-title-weight);font-size:var(--type-title-size)}
[data-theme="flat"] .tbtn.on,[data-theme="flat"] .ptab.on,[data-theme="flat"] .tab.on{background:var(--accent-accent);
 color:var(--accent-on-accent)}
[data-theme="flat"] .tbtn.on .ic{color:var(--accent-on-accent)}
[data-theme="flat"] .status{background:var(--accent-accent);color:var(--accent-on-accent);border-top:none}
[data-theme="flat"] .lkind{width:10px}
[data-theme="flat"] .lname{font-weight:var(--type-title-weight);font-size:calc(var(--type-title-size) * .8)}
[data-theme="flat"] .rlabel{color:var(--text-inverse)}
[data-theme="flat"] .fwell{width:4px;left:18px;border-radius:0}
[data-theme="flat"] .mbar,[data-theme="flat"] .hmeter{border-radius:0}
[data-theme="flat"] .knob .ktrack,[data-theme="flat"] .knob .karc{stroke-linecap:butt}
[data-theme="flat"] .csheet,[data-theme="flat"] .finpanel,[data-theme="flat"] .ccol{border-color:transparent}
[data-theme="flat"] .shead,[data-theme="flat"] .ctitle{text-transform:lowercase;letter-spacing:0;
 font-weight:var(--type-title-weight);font-size:var(--type-title-size);color:var(--text-primary)}

/* Console: knurled function-coloured knobs, ridged caps in a long slot, banded panels, printed legends */
[data-theme="console"] .knob svg{display:none}
[data-theme="console"] .knob::before{content:"";position:absolute;inset:0;border-radius:50%;
 background:repeating-conic-gradient(var(--relief-highlight) 0deg 2deg,var(--knob-skirt) 2deg 6deg,
 var(--relief-shadow) 6deg 9deg),var(--knob-skirt);
 box-shadow:0 0 0 1px var(--relief-shadow),0 2px 4px var(--relief-shadow),0 5px 8px var(--relief-shadow)}
[data-theme="console"] .kcap{box-shadow:inset 0 1px 0 var(--relief-highlight),inset 0 -2px 3px var(--relief-shadow),
 0 0 0 1px var(--relief-shadow),0 2px 3px var(--relief-shadow)}
[data-theme="console"] .kind{border-radius:1px}
[data-theme="console"] .fcap{border-radius:2px;border-color:var(--relief-shadow);
 background-image:repeating-linear-gradient(180deg,transparent 0 3px,var(--relief-shadow) 3px 4px,
 var(--relief-highlight) 4px 5px),linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom));
 box-shadow:inset 0 1px 0 var(--relief-highlight),inset 0 -1px 0 var(--relief-shadow),0 4px 7px var(--relief-shadow),
 0 1px 1px var(--relief-shadow)}
[data-theme="console"] .fcap i{border-top-width:2px;top:19px;left:0;right:0}
[data-theme="console"] .fwell{left:18px;width:4px;top:2px;bottom:2px;border-radius:2px;
 box-shadow:0 0 0 2px var(--surface-inset),0 0 0 3px var(--relief-highlight)}
[data-theme="console"] .strip .eqsec,[data-theme="console"] .strip .inserts,[data-theme="console"] .strip .panrow{
 background:var(--band-dark);margin:0 -6px;padding:4px 6px}
[data-theme="console"] .strip .sends{background:var(--band-light);margin:0 -6px;padding:4px 6px}
[data-theme="console"] .strip .panrow{padding:0 6px;height:46px}
[data-theme="console"] .lab,[data-theme="console"] .lcdl,[data-theme="console"] .mtitle,[data-theme="console"] .phdr,
[data-theme="console"] .ctitle{text-transform:uppercase;letter-spacing:.16em;font-weight:700;font-size:9px;
 color:var(--text-primary)}
[data-theme="console"] .sname{text-transform:uppercase;letter-spacing:.04em;font-weight:700}
[data-theme="console"] .skind{text-transform:uppercase;letter-spacing:.12em;font-size:9px}
[data-theme="console"] .mark span{font-weight:600}
[data-theme="console"] .mbar::after{content:"";position:absolute;inset:0;
 background:repeating-linear-gradient(0deg,transparent 0 3px,var(--meter-background) 3px 4px)}
[data-theme="console"] .lcdv{letter-spacing:.1em}

/* EG13: dark header, grey canvas with light section panels, ring knobs, chips, lime readouts */
[data-theme="eg13"] .titlebar,[data-theme="eg13"] .transport,[data-theme="eg13"] .status{
 background:var(--readout-background);color:var(--text-inverse);border-color:transparent;box-shadow:none}
[data-theme="eg13"] .transport .tbtn{background:color-mix(in srgb,var(--text-inverse) 12%,var(--readout-background));
 color:var(--text-inverse);border-color:transparent;box-shadow:none}
[data-theme="eg13"] .transport .tbtn.on .ic{color:var(--state-mute)}
[data-theme="eg13"] .transport .tbtn.play.on .ic{color:var(--state-solo)}
[data-theme="eg13"] .lcdgroup{border-color:transparent;background:transparent;gap:4px;box-shadow:none}
[data-theme="eg13"] .seg{background:var(--readout-background);border-color:transparent}
[data-theme="eg13"] .segb{color:var(--readout-text);border-color:transparent}
[data-theme="eg13"] .segb.on{background:var(--readout-text);color:var(--readout-background)}
[data-labels="condensedCaps"] .segb{text-transform:uppercase;font-weight:700;letter-spacing:.06em}
[data-labels="condensedCaps"] .lab,[data-labels="condensedCaps"] .skind,[data-labels="condensedCaps"] .sname,
[data-labels="condensedCaps"] .lcdl,[data-labels="condensedCaps"] .mtitle,[data-labels="condensedCaps"] .phdr,
[data-labels="condensedCaps"] .ptab,[data-labels="condensedCaps"] figcaption,[data-labels="condensedCaps"] .lname,
[data-labels="condensedCaps"] .rhead,[data-labels="condensedCaps"] .ctitle,[data-labels="condensedCaps"] .pick,
[data-labels="condensedCaps"] .slot,[data-labels="condensedCaps"] .amenu,
[data-labels="condensedCaps"] .tbtn{text-transform:uppercase;
 font-stretch:condensed;font-weight:700;letter-spacing:.03em}
[data-theme="eg13"] .lcdl{color:var(--readout-text)}
[data-theme="eg13"] .nbox{border-color:transparent;box-shadow:none}
[data-labels="condensedCaps"] .nbox{font-weight:700}
[data-labels="condensedCaps"] .sendname{text-transform:uppercase;font-weight:700}
[data-theme="eg13"] .slot{background:var(--readout-background);color:var(--readout-text);border-color:transparent;
 box-shadow:none}
[data-theme="eg13"] .slot.add,[data-theme="eg13"] .eqempty,[data-theme="eg13"] .pick.dim{background:transparent;
 color:var(--text-secondary);border:1px solid var(--surface-separator)}
[data-theme="eg13"] .mixer{background:var(--surface-window)}
[data-theme="eg13"] .mstrips{gap:8px;padding:8px;border:none}
[data-theme="eg13"] .mmaster{padding:8px;border:none}
[data-theme="eg13"] .strip{border:none;border-radius:var(--radius-m);box-shadow:none}
[data-theme="eg13"] .strip.selected{box-shadow:inset 0 0 0 2px var(--accent-accent)}
[data-theme="eg13"] .strip.selected .sname{background:var(--accent-accent);color:var(--accent-on-accent);
 border-radius:var(--radius-s)}
[data-theme="eg13"] .lpane{width:134px;padding:7px;border-right:none;background:var(--surface-window)}
[data-theme="eg13"] .lpane .strip{border-radius:var(--radius-m)}
[data-theme="eg13"] .cbar{box-shadow:inset 0 0 0 1px var(--text-primary)}
[data-theme="eg13"] .fcap{border-color:var(--knob-skirt)}
[data-theme="eg13"] .chip{background:var(--accent-accent);color:var(--accent-on-accent)}
[data-theme="eg13"] .hl-teal .kcap{background:var(--state-mute)}
[data-theme="eg13"] .hl-pink .kcap{background:var(--control-pan)}
[data-theme="eg13"] .hl-teal figcaption,[data-theme="eg13"] .hl-pink figcaption{padding:1px 5px;
 border-radius:var(--radius-s);color:var(--accent-on-accent)}
[data-theme="eg13"] .hl-teal figcaption{background:var(--accent-accent)}
[data-theme="eg13"] .hl-pink figcaption{background:var(--state-record)}
[data-theme="eg13"] .ptab.on{background:var(--readout-background);color:var(--readout-text);border-color:transparent}
""" + "".join(
    f'[data-theme="console"] .knob.f-{f} .kcap{{background-color:var({v})}}\n' for f, v in LOOKS_FUNCTIONS.items()
) + "".join(
    f'[data-theme="console"] .knob.f-{f} .kind{{background:var(--surface-inset)}}\n' for f in LIGHT_CAPS
) + "".join(
    f'[data-theme="flat"] .region[data-kind="{k}"] .rlabel{{background:var({v[0]})}}\n' for k, v in KINDS.items()
)


CSS = """
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:system-ui, sans-serif;font-size:var(--type-body-size);font-weight:var(--type-body-weight);
 background:var(--surface-window);color:var(--text-primary);width:1440px;font-variant-numeric:tabular-nums;
 -webkit-font-smoothing:antialiased}
.spacer{flex:1}
[hidden]{display:none!important}
.ic{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:var(--icon-stroke-s24);
 stroke-linecap:round;stroke-linejoin:round;flex:none}
.ic.fill{fill:currentColor;stroke:none}

/* page chrome */
.tabs{position:sticky;top:0;z-index:5;display:flex;align-items:center;gap:var(--spacing-xs);height:48px;
 padding:0 var(--spacing-l);background:var(--surface-panel);border-bottom:1px solid var(--surface-separator)}
.brandline{font-size:var(--type-title-size);font-weight:var(--type-title-weight);margin-right:var(--spacing-xl);
 display:flex;flex-direction:column;line-height:1.15}
.brandline span{font-size:var(--type-caption-size);font-weight:var(--type-caption-weight);color:var(--text-secondary)}
.tab{font-family:system-ui, sans-serif;font-size:var(--type-body-size);font-weight:var(--type-label-weight);
 color:var(--text-primary);background:var(--surface-raised);border:1px solid var(--surface-separator);
 border-radius:var(--radius-s);padding:6px 14px;cursor:pointer}
.tab.on{background:var(--accent-accent);color:var(--accent-on-accent);border-color:var(--accent-accent)}
body.solo .tabs,body.solo .tmeta,body.solo .shead{display:none}
.tpanel,.cpanel{background:var(--surface-window);color:var(--text-primary)}
.tmeta{display:flex;align-items:baseline;gap:var(--spacing-s);padding:var(--spacing-l) var(--spacing-l) 0}
.tmeta h1{margin:0;font-size:var(--type-display-size);font-weight:var(--type-display-weight)}
.tmeta p{margin:0 0 0 var(--spacing-s);color:var(--text-secondary)}
.tag{font-size:var(--type-caption-size);border:1px solid var(--surface-separator);border-radius:var(--radius-s);
 padding:1px 6px;color:var(--text-secondary);background:var(--surface-panel)}
.shead{margin:0;padding:var(--spacing-xl) var(--spacing-l) var(--spacing-s);font-size:var(--type-title-size);
 font-weight:var(--type-title-weight)}
.ctitle{font-size:var(--type-label-size);font-weight:600;color:var(--text-secondary);text-transform:uppercase;
 letter-spacing:.06em;margin:0 0 var(--spacing-s)}
figure{margin:0;display:flex;flex-direction:column;align-items:center;gap:var(--spacing-xs)}
figcaption{font-size:var(--type-caption-size);color:var(--text-secondary);white-space:nowrap}

/* window */
.win{width:1440px;height:900px;display:flex;flex-direction:column;overflow:hidden;background:var(--surface-window);
 border-top:1px solid var(--surface-separator);border-bottom:1px solid var(--surface-separator)}
.titlebar{height:28px;flex:none;display:flex;align-items:center;justify-content:center;
 font-size:var(--type-body-size);font-weight:600;color:var(--text-secondary);background:var(--surface-window);
 border-bottom:1px solid var(--surface-separator)}
.transport{height:52px;flex:none;display:flex;align-items:center;gap:var(--spacing-m);padding:0 var(--spacing-m);
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel);
 border-bottom:1px solid var(--surface-separator);box-shadow:inset 0 1px 0 var(--relief-highlight)}
.tgroup{display:flex;gap:var(--spacing-xxs)}
.tbtn{height:28px;min-width:30px;display:flex;align-items:center;justify-content:center;gap:var(--spacing-xs);
 padding:0 6px;color:var(--text-primary);border:1px solid var(--surface-separator);border-radius:var(--radius-s);
 background:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom)),var(--surface-raised);
 box-shadow:inset 0 1px 0 var(--relief-highlight),0 1px 1px var(--relief-shadow);
 font-size:var(--type-label-size);font-weight:var(--type-label-weight)}
.tbtn.sm{height:22px;min-width:22px;padding:0 3px}
.tbtn.on{background:color-mix(in srgb,var(--accent-accent) 18%,var(--surface-raised));color:var(--text-primary)}
.tbtn.on .ic{color:var(--accent-accent)}
.tbtn.play.on .ic{color:var(--state-play)}
.tbtn.rec .ic{color:var(--state-record)}
.lcdgroup{display:flex;gap:1px;background:var(--surface-separator);border:1px solid var(--surface-separator);
 border-radius:var(--radius-m);overflow:hidden;box-shadow:inset 0 1px 3px var(--relief-shadow)}
.lcd{display:flex;flex-direction:column;justify-content:center;height:38px;padding:0 var(--spacing-m);
 background:var(--readout-background);color:var(--readout-text);min-width:74px}
.lcdl{font-size:var(--type-caption-size);color:color-mix(in srgb,var(--readout-text) 72%,var(--readout-background));text-transform:uppercase;letter-spacing:.08em;
 line-height:1.1}
.lcdv{font-size:var(--type-title-size);font-weight:var(--type-title-weight);letter-spacing:.04em;line-height:1.25;
 white-space:nowrap}
.lcd.pos{min-width:150px}
.lcd.pos .lcdv{font-size:17px}
.seg{display:flex;border:1px solid var(--surface-separator);border-radius:var(--radius-s);overflow:hidden;
 background:var(--surface-raised)}
.segb{padding:5px 16px;font-size:var(--type-body-size);font-weight:var(--type-label-weight);
 border-right:1px solid var(--surface-separator)}
.segb:last-child{border-right:none}
.segb.on{background:var(--accent-accent);color:var(--accent-on-accent)}
.seg.small .segb{padding:3px 10px;font-size:var(--type-label-size)}
.wbody{flex:1;display:flex;min-height:0}
.status{height:24px;flex:none;display:flex;align-items:center;padding:0 var(--spacing-m);
 font-size:var(--type-caption-size);color:var(--text-secondary);background:var(--surface-window);
 border-top:1px solid var(--surface-separator)}
.lpane{width:121px;flex:none;border-right:1px solid var(--surface-separator);display:flex}
.centre{flex:1;display:flex;flex-direction:column;min-width:0}
.bpane{height:300px;flex:none;border-top:1px solid var(--surface-separator)}

/* arrangement */
.arrange{flex:1;display:flex;flex-direction:column;min-height:0;position:relative;background:var(--surface-inset)}
.ruler{height:30px;flex:none;display:flex;background:var(--surface-panel);border-bottom:1px solid var(--surface-separator)}
.rhead{width:200px;flex:none;display:flex;align-items:center;justify-content:space-between;padding:0 var(--spacing-s);
 font-size:var(--type-label-size);font-weight:600;color:var(--text-secondary);border-right:1px solid var(--surface-separator)}
.rcount{font-weight:400}
.rtime{position:relative;flex:1;overflow:hidden}
.bar{position:absolute;top:0;bottom:0;border-left:1px solid var(--graph-grid)}
.bar span{position:absolute;left:3px;top:2px;font-size:var(--type-caption-size);color:var(--text-secondary)}
.cycle{position:absolute;top:0;height:12px;background:color-mix(in srgb,var(--accent-accent) 35%,transparent);
 border-bottom:2px solid var(--accent-accent)}
.rflag{position:absolute;bottom:2px;padding-left:4px;font-size:var(--type-caption-size);color:var(--text-primary);
 border-left:2px solid var(--graph-line);line-height:12px;white-space:nowrap}
.phead{position:absolute;bottom:0;width:0;height:0;margin-left:-6px;border-left:6px solid transparent;
 border-right:6px solid transparent;border-top:9px solid var(--state-record)}
.lanes{flex:1;position:relative;overflow:hidden;display:flex;flex-direction:column}
.lane{height:76px;flex:none;display:flex;border-bottom:1px solid var(--surface-separator)}
.lane-fill{flex:1;display:flex}
.lhead{width:200px;flex:none;display:flex;background:var(--surface-panel);border-right:1px solid var(--surface-separator)}
.lhead.selected{background:color-mix(in srgb,var(--surface-selection) 16%,var(--surface-panel))}
.lhead.empty{background:var(--surface-panel)}
.lkind{width:4px;flex:none}
.lbody{flex:1;padding:var(--spacing-s);display:flex;flex-direction:column;gap:var(--spacing-s);min-width:0}
.lname{font-size:var(--type-body-size);font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lnum{color:var(--text-secondary);font-weight:400;margin-right:6px}
.lctl{display:flex;align-items:center;gap:3px}
.hmeter{flex:1;height:6px;margin-left:6px;background:var(--meter-background);border-radius:var(--radius-s);overflow:hidden}
.hmeter i{display:block;height:100%;background:linear-gradient(90deg,var(--meter-low) 0 60%,var(--meter-mid) 60% 85%,
 var(--meter-high) 85%);background-size:120px 100%}
.ltrack{flex:1;position:relative;overflow:hidden}
.lane.selected .ltrack{background:color-mix(in srgb,var(--surface-selection) 6%,transparent)}
.lgrid i{position:absolute;top:0;bottom:0;width:0;border-left:1px solid var(--graph-grid)}
.region{position:absolute;top:6px;bottom:6px;background:var(--graph-fill);border:1px solid var(--graph-line);
 border-radius:var(--radius-s);overflow:hidden}
.region.sel{border:2px solid var(--graph-handle-selected);box-shadow:0 0 0 1px var(--graph-handle-selected)}
.rlabel{height:16px;padding:1px 4px;font-size:var(--type-caption-size);font-weight:600;color:var(--text-primary);
 background:color-mix(in srgb,var(--graph-line) 16%,transparent);white-space:nowrap;overflow:hidden}
.wave,.mnotes{display:block;margin:1px}
.wave path{fill:var(--graph-line);opacity:.85}
.mnotes rect{fill:var(--graph-line)}
.phline{position:absolute;top:0;bottom:0;width:1px;background:var(--state-record);pointer-events:none}

/* piano roll */
.proll{display:flex;flex-direction:column;background:var(--surface-panel)}
.ptabs{height:30px;flex:none;display:flex;align-items:center;gap:2px;padding:0 var(--spacing-s);
 border-bottom:1px solid var(--surface-separator)}
.ptab{padding:3px 10px;font-size:var(--type-label-size);font-weight:var(--type-label-weight);color:var(--text-secondary);
 border-radius:var(--radius-s)}
.ptab.on{background:var(--surface-raised);color:var(--text-primary);border:1px solid var(--surface-separator)}
.ptitle{margin-left:var(--spacing-m);font-size:var(--type-label-size);font-weight:600}
.ptools{display:flex;gap:3px;align-items:center}
.plegend{display:flex;gap:var(--spacing-s);margin-right:var(--spacing-m);font-size:var(--type-caption-size);
 color:var(--text-secondary)}
.plegend span{display:flex;align-items:center;gap:3px}
.plegend i{width:10px;height:10px;border-radius:var(--radius-s)}
.pbody{flex:1;display:flex;min-height:0}
.pkeys{width:56px;flex:none;display:flex;flex-direction:column;border-right:1px solid var(--surface-separator)}
.pkruler{height:18px;flex:none;border-bottom:1px solid var(--surface-separator)}
.pkeyset{position:relative;flex:none;overflow:hidden}
.key{position:absolute;left:0;right:0;height:10px;background:var(--keys-white);
 border-bottom:1px solid color-mix(in srgb,var(--keys-black) 22%,transparent)}
.key.blk{right:20px;background:var(--keys-black);z-index:1}
.key span{position:absolute;right:3px;top:0;font-size:9px;line-height:9px;color:var(--keys-black)}
.pvlabel{flex:1;font-size:var(--type-caption-size);color:var(--text-secondary);padding:4px;
 border-top:1px solid var(--surface-separator)}
.pgridwrap{flex:1;display:flex;flex-direction:column;min-width:0;position:relative}
.pruler{height:18px;flex:none;position:relative;border-bottom:1px solid var(--surface-separator);
 font-size:var(--type-caption-size);color:var(--text-secondary)}
.pruler span{position:absolute;top:2px}
.pgrid{position:relative;flex:none;overflow:hidden;background:var(--surface-inset)}
.prow{position:absolute;left:0;right:0;height:10px;border-bottom:1px solid color-mix(in srgb,var(--graph-grid) 50%,transparent)}
.prow.blk{background:color-mix(in srgb,var(--graph-grid) 45%,transparent)}
.pbeats i{position:absolute;top:0;bottom:0;width:0}
.pbeats i.bl{border-left:1px solid color-mix(in srgb,var(--text-secondary) 55%,transparent)}
.pbeats i.bt{border-left:1px solid var(--graph-grid)}
.pbeats i.sx{border-left:1px solid color-mix(in srgb,var(--graph-grid) 40%,transparent)}
.pnote{position:absolute;height:8px;border-radius:var(--radius-s);
 box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--meter-background) 35%,transparent)}
.pnote.sel{box-shadow:0 0 0 2px var(--graph-handle-selected)}
.pvel{flex:1;position:relative;background:var(--surface-inset);border-top:1px solid var(--surface-separator);overflow:hidden}
.vbar{position:absolute;bottom:2px;width:3px}

/* right pane */
.rpane{width:220px;flex:none;border-left:1px solid var(--surface-separator);background:var(--surface-panel);
 display:flex;flex-direction:column}
.phdr{height:30px;flex:none;display:flex;align-items:center;justify-content:space-between;padding:0 var(--spacing-s);
 font-size:var(--type-label-size);font-weight:600;border-bottom:1px solid var(--surface-separator);
 text-transform:uppercase;letter-spacing:.06em;color:var(--text-secondary)}
.phdr.sub{margin-top:var(--spacing-l);border-top:1px solid var(--surface-separator)}
.mhead{display:grid;grid-template-columns:24px 1fr 64px;padding:4px var(--spacing-s);font-size:var(--type-caption-size);
 color:var(--text-secondary);border-bottom:1px solid var(--surface-separator)}
.mrow{display:grid;grid-template-columns:24px 1fr 64px;align-items:center;height:26px;padding:0 var(--spacing-s);
 font-size:var(--type-body-size);border-bottom:1px solid color-mix(in srgb,var(--surface-separator) 50%,transparent)}
.mrow.selected{background:var(--surface-selection);color:var(--text-inverse)}
.mrow .mnum,.mrow .mpos{color:var(--text-secondary)}
.mrow.selected .mnum,.mrow.selected .mpos{color:var(--text-inverse)}
.mpos{text-align:right}
.props{display:grid;grid-template-columns:64px 1fr;gap:6px var(--spacing-s);padding:var(--spacing-s);
 font-size:var(--type-label-size)}
.props span{color:var(--text-secondary)}
.props b{font-weight:500}

/* the strip */
.strip{width:120px;flex:none;display:flex;flex-direction:column;gap:6px;padding:6px 6px 8px;
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel);
 border-right:1px solid var(--surface-separator);
 box-shadow:inset 1px 0 0 var(--relief-highlight),inset -1px 0 0 var(--relief-shadow)}
.lpane .strip{border-right:none}
.strip.selected{box-shadow:inset 0 0 0 2px var(--surface-selection)}
.cbar{height:4px;flex:none;border-radius:var(--radius-s)}
.sname{font-size:var(--type-body-size);font-weight:600;text-align:center;white-space:nowrap;overflow:hidden;
 text-overflow:ellipsis;line-height:16px;margin-top:-2px}
.skind{font-size:var(--type-caption-size);color:var(--text-secondary);text-align:center;margin-top:-6px;line-height:13px}
.sec{flex:none;display:flex;flex-direction:column;gap:2px}
.lab{font-size:var(--type-caption-size);color:var(--text-secondary);text-transform:uppercase;letter-spacing:.06em;
 line-height:12px}
.pick{height:22px;display:flex;align-items:center;gap:2px;padding:0 3px 0 6px;font-size:var(--type-label-size);
 font-weight:var(--type-label-weight);border:1px solid var(--surface-separator);border-radius:var(--radius-s);
 background:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom)),var(--surface-raised);
 box-shadow:inset 0 1px 0 var(--relief-highlight)}
.pick span{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pick.dim{color:var(--text-secondary);background:transparent;border-style:dashed;box-shadow:none}
.pick .chev{width:12px;height:12px;color:var(--text-secondary)}
.slot{height:22px;display:flex;align-items:center;gap:5px;padding:0 4px 0 5px;font-size:var(--type-label-size);
 background:var(--surface-inset);border:1px solid var(--surface-separator);border-radius:var(--radius-s);
 box-shadow:inset 0 1px 2px var(--relief-shadow)}
.slot span{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.slot .pw{width:12px;height:12px;color:var(--state-play)}
.slot.byp span{color:var(--text-disabled);text-decoration:line-through}
.slot.byp .pw{color:var(--text-disabled)}
.slot.add{justify-content:center;color:var(--text-secondary);background:transparent;border-style:dashed;box-shadow:none}
.slot.blank{visibility:hidden}
.dot{width:6px;height:6px;border-radius:50%;flex:none;display:inline-block}
.d-live{background:var(--state-play)}
.d-loading{background:var(--state-offline)}
.d-placeholder{background:var(--state-warning)}
.d-faulted{background:var(--state-error)}
.slot.byp .dot{background:var(--text-disabled)}
.eqempty{height:22px;display:flex;align-items:center;justify-content:center;font-size:var(--type-label-size);
 font-weight:600;color:var(--text-secondary);border:1px dashed var(--surface-separator);border-radius:var(--radius-s)}
.sends .send{height:46px;display:flex;flex-direction:column;gap:2px}
.send.blank{visibility:hidden}
.sendname{display:flex;align-items:center;gap:4px;font-size:var(--type-caption-size);line-height:14px;height:14px}
.sendname span{flex:1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sendname.off span{text-decoration:line-through;color:var(--text-disabled)}
.chip{flex:none;font-size:9px;font-weight:700;letter-spacing:.04em;padding:0 3px;line-height:12px;
 border-radius:var(--radius-s);background:var(--control-send);color:var(--accent-on-accent)}
.sendrow{display:flex;align-items:center;justify-content:space-between}
.addsend{margin-top:2px}
.panrow{flex-direction:row;align-items:center;justify-content:space-between;height:40px}
.nopan{visibility:hidden}
.lvl{align-items:center}

/* number box */
.nbox{height:22px;display:flex;align-items:center;justify-content:center;font-size:var(--type-label-size);
 font-weight:var(--type-label-weight);white-space:nowrap;background:var(--readout-background);color:var(--readout-text);
 border:1px solid var(--surface-separator);border-radius:var(--radius-s);box-shadow:inset 0 1px 2px var(--relief-shadow)}
.nbox.editing{border:2px solid var(--surface-focus-ring);
 box-shadow:0 0 0 2px color-mix(in srgb,var(--surface-focus-ring) 35%,transparent)}
.nbox .sel{background:var(--surface-selection);color:var(--text-inverse);padding:0 1px}
.nbox .caret{width:1px;height:13px;background:var(--readout-text);margin-left:1px}
.nbox.refused{border:2px solid var(--state-error);
 box-shadow:0 0 0 2px color-mix(in srgb,var(--state-error) 30%,transparent)}
.hint{display:flex;align-items:center;gap:6px;font-size:var(--type-caption-size);color:var(--text-primary);
 max-width:180px;text-align:left;line-height:1.3}

/* knob */
.knob{position:relative;flex:none}
.knob svg{position:absolute;left:0;top:0;overflow:visible}
.kskirt{fill:var(--knob-skirt)}
.ktrack,.karc{fill:none;stroke-linecap:butt}
.ktrack{stroke:var(--knob-track)}
.kcap{position:absolute;border-radius:50%;background:var(--knob-cap)}
.kind{position:absolute;border-radius:9px;background:var(--knob-indicator)}
.knob.dis{opacity:.45}
[data-knob-finish="shaded"] .kcap{
 background:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom)),var(--knob-cap);
 box-shadow:inset 0 1px 0 var(--relief-highlight),inset 0 -1px 0 var(--relief-shadow),0 1px 2px var(--relief-shadow),
 0 2px 5px var(--relief-shadow)}
[data-knob-finish="shaded"] .knob svg{filter:drop-shadow(0 1px 1px var(--relief-shadow))}

/* fader */
.fader{flex:1;min-height:212px;display:flex;align-items:stretch;gap:0}
.fscale{width:34px;flex:none;position:relative}
.mark{position:absolute;left:0;right:0;height:0;display:flex;align-items:center}
.mark span{flex:1;text-align:right;font-size:9px;line-height:10px;color:var(--fader-scale);padding-right:3px;
 margin-top:-1px}
.mark i{width:5px;border-top:1px solid var(--fader-scale)}
.mark.zero span{font-weight:700}
.mark.zero i{width:7px}
.fwellbox{width:40px;flex:none;position:relative}
.fwell{position:absolute;left:17px;width:6px;top:17px;bottom:17px;background:var(--fader-well);
 border-radius:3px;box-shadow:inset 0 1px 2px var(--relief-shadow),0 1px 0 var(--relief-highlight)}
.fcap{position:absolute;left:5.5px;width:29px;height:42px;border-radius:var(--radius-s);
 border:1px solid var(--surface-separator);
 background-image:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom));
 box-shadow:inset 0 1px 0 var(--relief-highlight),0 2px 4px var(--relief-shadow)}
.fcap i{position:absolute;left:3px;right:3px;top:20px;border-top:1px solid var(--fader-cap-line)}
.fcap.solo{position:relative;left:0}
.meter{width:14px;flex:none;margin-left:6px;position:relative}
.mbars{position:absolute;left:0;right:0;top:21px;bottom:21px;display:flex;gap:2px}
.mbar{flex:1;position:relative;background:var(--meter-background);border-radius:1px;overflow:hidden}
.mlit{position:absolute;inset:0;background:linear-gradient(0deg,var(--meter-low) 0 58%,var(--meter-mid) 58% 80%,
 var(--meter-high) 80% 94%,var(--meter-clip) 94%)}
.moff{position:absolute;left:0;right:0;top:0;background:var(--meter-background)}
.mpeak{position:absolute;left:0;right:0;height:2px;background:var(--meter-high)}
[data-theme="console"] .mbar::after{content:"";position:absolute;inset:0;
 background:repeating-linear-gradient(0deg,transparent 0 3px,var(--meter-background) 3px 4px)}
[data-theme="console"] .mlit{filter:saturate(1.15)}

/* toggles */
.msri{display:flex;gap:4px;flex:none}
.tog{width:24px;height:24px;display:flex;align-items:center;justify-content:center;font-size:var(--type-label-size);
 font-weight:700;border:1px solid var(--surface-separator);border-radius:var(--radius-s);color:var(--text-primary);
 background:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom)),var(--surface-raised);
 box-shadow:inset 0 1px 0 var(--relief-highlight),0 1px 1px var(--relief-shadow)}
.tog.sm{width:18px;height:18px;font-size:var(--type-caption-size)}
.tog.dis{opacity:.4}
.tog.on{color:var(--meter-background)}
.t-m{background-color:var(--state-mute)}
.t-s{background-color:var(--state-solo)}
.t-r{background-color:var(--state-record)}
.t-i{background-color:var(--accent-accent)}
.tog.on{background-image:linear-gradient(var(--relief-cap-top),var(--relief-cap-bottom))}
[data-knob-finish="shaded"] .tog.on{box-shadow:inset 0 1px 0 var(--relief-highlight),
 0 0 6px color-mix(in srgb,var(--state-solo) 30%,transparent)}

/* automation menu */
.amenu{height:22px;display:flex;align-items:center;gap:5px;padding:0 3px 0 6px;font-size:var(--type-label-size);
 font-weight:var(--type-label-weight);border:1px solid var(--surface-separator);border-radius:var(--radius-s);flex:none}
.amenu i{width:8px;height:8px;border-radius:50%;flex:none}
.amenu span{flex:1}
.amenu .chev{width:12px;height:12px;color:var(--text-secondary)}
.amenu:not(.wide){width:84px}

/* mix view */
.mixbar{height:36px;flex:none;display:flex;align-items:center;gap:var(--spacing-m);padding:0 var(--spacing-m);
 background:var(--surface-panel);border-bottom:1px solid var(--surface-separator)}
.mtitle{font-size:var(--type-label-size);font-weight:600;text-transform:uppercase;letter-spacing:.06em;
 color:var(--text-secondary)}
.mixer{flex:1;display:flex;min-height:0;background:var(--surface-window)}
.mstrips{display:flex;border-right:1px solid var(--surface-separator)}
.mmaster{display:flex;border-left:1px solid var(--surface-separator)}
.mmaster .strip{border-right:none}

/* legend families (style.legendFamily, style.numberFamily) */
[data-legend="serif"] .lab,[data-legend="serif"] .sname,[data-legend="serif"] .skind,[data-legend="serif"] .mtitle,
[data-legend="serif"] .phdr,[data-legend="serif"] .ctitle,[data-legend="serif"] .lcdl,[data-legend="serif"] figcaption,
[data-legend="serif"] .pick,[data-legend="serif"] .slot,[data-legend="serif"] .amenu,[data-legend="serif"] .tbtn,
[data-legend="serif"] .segb,[data-legend="serif"] .tog,[data-legend="serif"] .chip,[data-legend="serif"] .sendname,
[data-legend="serif"] .eqempty,[data-legend="serif"] .lname,[data-legend="serif"] .rhead,
[data-legend="serif"] .titlebar,[data-legend="serif"] .candlabel,[data-legend="serif"] .hint{font-family:ui-serif, serif}
[data-legend="serif"] .sname{font-size:calc(var(--type-body-size) + 1px)}
[data-numbers="serif"] .mark span,[data-numbers="serif"] .nbox,[data-numbers="serif"] .lcdv,
[data-numbers="serif"] .bar span,[data-numbers="serif"] .mpos,[data-numbers="serif"] .pruler span{font-family:ui-serif, serif}

/* console type page */
.tgrid{display:grid;grid-template-columns:repeat(3,456px);gap:var(--spacing-l);padding:0 var(--spacing-l) var(--spacing-l)}
.tcol{background:var(--surface-window)}
.ctrans{height:auto;flex-wrap:wrap;padding:var(--spacing-s);gap:var(--spacing-s)}
.ctrans .lcd{min-width:60px}
.ctrans .lcd.pos{min-width:140px}
.tstrips{display:flex;height:760px;border:1px solid var(--surface-separator);width:max-content}
.tsheet{zoom:.68}

/* accent candidates */
.cands{padding:0 var(--spacing-l) var(--spacing-l)}
.candgrid{display:grid;grid-template-columns:repeat(2,max-content);gap:var(--spacing-l);margin-bottom:var(--spacing-xl)}
.cand{display:flex;flex-direction:column;gap:var(--spacing-xs)}
.candlabel{font-size:var(--type-title-size);font-weight:var(--type-title-weight);color:var(--text-primary)}
.candlabel b{display:inline-block;min-width:28px;text-align:center;margin-right:var(--spacing-xs);
 background:var(--accent-accent);color:var(--accent-on-accent);font-weight:700}
.candwin .win{zoom:.48;outline:1px solid var(--surface-separator)}

/* sheets */
.cpair{display:flex;flex-direction:column;gap:var(--spacing-xl);padding:0 var(--spacing-l) var(--spacing-l)}
.scale2{zoom:2}
.csheet{display:grid;grid-template-columns:repeat(2,max-content);gap:var(--spacing-l) var(--spacing-xl);align-items:start;width:max-content;
 padding:var(--spacing-l);border:1px solid var(--surface-separator);border-radius:var(--radius-m);
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel)}
.cgroup{display:flex;flex-direction:column}
.crow{display:flex;gap:var(--spacing-m);align-items:flex-end}
.crow.arcs{margin-top:var(--spacing-m);gap:var(--spacing-m)}
.capset{display:grid;grid-template-columns:repeat(2,auto);gap:var(--spacing-m) var(--spacing-l);align-self:center}
.crow.boxes{align-items:flex-start}
.crow.togs,.crow.autos{gap:var(--spacing-m)}
.crow .fader{flex:none}
.crow.togs{flex-wrap:wrap;width:240px}
.crow.autos{flex-wrap:wrap;width:300px}
.refusal{align-items:flex-start}
.swsheet,.fsheet{padding:0 var(--spacing-l) var(--spacing-l)}
.stheads{display:flex;gap:1px;margin-bottom:var(--spacing-xl);background:var(--surface-separator);
 border:1px solid var(--surface-separator);width:max-content}
.sthead{width:120px;display:flex;flex-direction:column;gap:6px;padding:6px 6px 8px;
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel)}
.rollbox{width:1100px;border:1px solid var(--surface-separator)}
.finrow{display:flex;gap:var(--spacing-xl);align-items:center}
.finpanel{display:flex;gap:var(--spacing-xl);align-items:flex-end;padding:var(--spacing-l) var(--spacing-xl);
 border:1px solid var(--surface-separator);border-radius:var(--radius-m);
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel)}
.finpanel.big{padding:var(--spacing-l)}
.finnote{max-width:360px;color:var(--text-secondary);font-size:var(--type-label-size);line-height:1.45}
.compare{display:flex;gap:var(--spacing-m);padding:var(--spacing-l)}
.ccol{width:216px;display:flex;flex-direction:column;gap:var(--spacing-m);padding:var(--spacing-m);
 border:1px solid var(--surface-separator);border-radius:var(--radius-m);color:var(--text-primary);
 background:linear-gradient(var(--relief-panel-top),var(--relief-panel-bottom)),var(--surface-panel)}
.ccname{font-size:var(--type-title-size);font-weight:var(--type-title-weight)}
.ccsub{font-size:var(--type-caption-size);color:var(--text-secondary);margin-top:-8px}
.ccknobs{display:flex;gap:var(--spacing-m);align-items:flex-end}
.cccaps{display:flex;gap:6px}
.cccaps .fcap{width:24px;height:34px}
.cccaps .fcap i{top:16px}
.ccbars{display:grid;grid-template-columns:repeat(8,1fr);gap:4px}
.ccbars i{height:4px;border-radius:var(--radius-s)}
.ccauto{display:flex;flex-direction:column;gap:4px}
.cctext{display:flex;flex-wrap:wrap;gap:6px;font-size:var(--type-label-size)}
.cctext span{padding:3px 6px;border-radius:var(--radius-s)}
.cctext .p{background:var(--surface-inset)}
.cctext .s{background:var(--surface-raised);color:var(--text-secondary)}
.cctext .sel{background:var(--surface-selection);color:var(--text-inverse)}
.cctext .acc{background:var(--accent-accent);color:var(--accent-on-accent)}
""" + LOOKS


def main(argv):
    if len(argv) not in (3, 4, 5):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        palettes = json.load(f)
    page = render(palettes)
    with open(argv[2], "w", encoding="utf-8") as f:
        f.write(page)
    print(f"wrote {argv[2]} ({len(palettes['themes'])} themes)")
    if len(argv) >= 4:
        with open(argv[3], "w", encoding="utf-8") as f:
            f.write(render_accents(palettes))
        print(f"wrote {argv[3]} (flat accent candidates)")
    if len(argv) == 5:
        with open(argv[4], "w", encoding="utf-8") as f:
            f.write(render_console_type(palettes))
        print(f"wrote {argv[4]} (console legend type options)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
