"""The 0.2.0 theme mockups: palettes.json and the page tools/mockup.py renders from it."""
import json
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import mockup  # noqa: E402
import tokenlib  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
PALETTES = ROOT / "docs" / "mockups" / "0.2.0" / "palettes.json"
PAGE = ROOT / "docs" / "mockups" / "0.2.0" / "themes.html"
ACCENTS_PAGE = ROOT / "docs" / "mockups" / "0.2.0" / "flat-accents.html"
# G1 round 2 (owner, 2026-11-03): four calmer Flat accents; A is the provisional default.
CANDIDATES = [("a", "Cobalt"), ("b", "Teal"), ("c", "Emerald"), ("d", "Steel")]
CAND = re.compile(r'\[data-theme="flat"\]\[data-accent="([a-z])"\]\s*\{([^{}]*)\}')

ORDER = ["classic-light", "studio-dark", "flat", "console", "symbiotic", "eg13"]
NAMES = {"classic-light": "Classic Light", "studio-dark": "Studio Dark", "flat": "Flat",
         "console": "Console", "symbiotic": "Symbiotic", "eg13": "EG13"}
METRIC_GROUPS = ["spacing", "radius", "iconStroke", "type"]
RELIEF = ["highlight", "shadow", "capTop", "capBottom", "panelTop", "panelBottom"]
# G1 round 1 (owner, 2026-11-03): Symbiotic's off-state buttons go neutral and its bus bar darker.
SYMBIOTIC_CHANGES = {"surface.raised", "strip.bus", "type.label"}
# Per-theme style tokens (controller ruling R-G1a); G1 round 3 gives Symbiotic EG13's label treatment.
LABEL_STYLES = {"plain", "lowercase", "caps", "condensedCaps"}
# G1 round 4: legend and number font families (system sans or system serif); Console's options.
# 0.2.3 adds the technical legend family (DIN Alternate).
FAMILIES = {"system", "serif", "technical"}
CONSOLE_TYPE = [("a", "Sans legends", "system", "system"), ("b", "Serif legends", "serif", "serif"),
                ("c", "Serif names, sans numbers", "serif", "system")]
TYPE_PAGE = ROOT / "docs" / "mockups" / "0.2.0" / "console-type.html"
CLEAR = "#00000000"
# The clean-room list (plan 7b, Global Constraints).
BANNED = re.compile(r"\b(logic|apple|midas|soundcraft|steinberg|cubase|microsoft|metro|zune|opcode|svp"
                    r"|studio vision)\b", re.IGNORECASE)
HEXLIKE = re.compile(r"#[0-9A-Fa-f]{3,8}\b")
FUNCTIONS = re.compile(r"\b(rgba?|hsla?)\(|url\(|<img", re.IGNORECASE)
BLOCK = re.compile(r'\[data-theme="([a-z0-9-]+)"\]\s*\{([^{}]*)\}')


def load_all():
    tokens = tokenlib.load(ROOT / "tokens" / "tokens.json")
    with open(PALETTES, encoding="utf-8") as f:
        palettes = json.load(f)
    return tokens, palettes


class Palettes(unittest.TestCase):
    def test_every_theme_has_every_token(self):
        tokens, palettes = load_all()
        self.assertEqual(list(palettes), ["themes", "candidates"])
        self.assertEqual(list(palettes["candidates"]), ["flat", "console"])
        console_type = palettes["candidates"]["console"]
        self.assertEqual([(c["id"], c["name"], c["style"]["legendFamily"], c["style"]["numberFamily"])
                          for c in console_type], CONSOLE_TYPE)
        console_style = palettes["themes"][ORDER.index("console")]["style"]
        self.assertEqual({k: console_style[k] for k in console_type[0]["style"]}, console_type[0]["style"],
                         "Console stays on option A until the owner picks")
        themes = palettes["themes"]
        self.assertEqual([t["id"] for t in themes], ORDER)
        kinds = {f"{g}.{n}": spec["kind"] for g, spec in tokens["tokens"].items() for n in spec["items"]}
        for group, names in mockup.NEW_GROUPS.items():
            # A2 (tokens 0.2.0) moved the approved groups into tokens.json, in the same names.
            self.assertEqual(tokens["tokens"][group].get("since"), "0.2.0")
            self.assertEqual(list(tokens["tokens"][group]["items"]), names)
            kinds.update({f"{group}.{n}": "color" for n in names})
        self.assertEqual(mockup.NEW_GROUPS["swatch"],
                         ["red", "orange", "yellow", "green", "teal", "blue", "purple", "pink"])
        self.assertEqual(mockup.NEW_GROUPS["relief"], RELIEF)
        self.assertEqual(mockup.NEW_GROUPS["keys"], ["white", "black"])
        self.assertEqual(mockup.NEW_GROUPS["readout"], ["background", "text"])
        self.assertEqual(mockup.NEW_GROUPS["band"], ["light", "dark"])
        today = {t["id"]: tokenlib.flat_values(t) for t in tokens["themes"]}
        brand = {k: v for k, v in today["symbiotic"].items() if k.startswith("brand.")}
        self.assertTrue(tokens["tokens"]["brand"]["constant"])
        for theme in themes:
            tid = theme["id"]
            with self.subTest(theme=tid):
                self.assertLessEqual(set(theme), {"id", "name", "appearance", "knobFinish", "placeholder",
                                                  "note", "style", "values"})
                self.assertEqual(list(theme["style"]), ["labels", "legendFamily", "numberFamily"])
                self.assertIn(theme["style"]["legendFamily"], FAMILIES)
                self.assertIn(theme["style"]["numberFamily"], FAMILIES)
                self.assertIn(theme["style"]["labels"], LABEL_STYLES)
                self.assertEqual(theme["name"], NAMES[tid])
                self.assertIn(theme["appearance"], {"light", "dark"})
                self.assertIs(theme.get("placeholder", False), False)
                self.assertIn(theme["knobFinish"], {"flat", "shaded"})
                note = theme.get("note", "")
                self.assertTrue(tokenlib._one_line(note), "every theme needs a one-line note")
                self.assertIsNone(BANNED.search(note + " " + theme["name"]), note)
                values = tokenlib.flat_values(theme)
                self.assertEqual(set(values), set(kinds))
                for token, value in values.items():
                    kind = kinds[token]
                    if kind == "color":
                        self.assertIsInstance(value, str, f"{token} must be hex, not a system colour")
                        self.assertRegex(value, r"\A#[0-9A-F]{6}([0-9A-F]{2})?\Z", token)
                    self.assertIsNone(tokenlib._check_value(kind, value), token)
                for group in METRIC_GROUPS:
                    self.assertEqual(tokens["tokens"][group]["kind"],
                                     {"spacing": "points", "radius": "points", "iconStroke": "points",
                                      "type": "font"}[group])
                self.assertEqual({k: v for k, v in values.items() if k.startswith("brand.")}, brand)
                swatches = [values[f"swatch.{n}"].upper() for n in mockup.NEW_GROUPS["swatch"]]
                self.assertEqual(len(set(swatches)), 8, "swatches must be distinct")
                relief = [values[f"relief.{n}"] for n in RELIEF]
                if theme["knobFinish"] == "shaded":
                    self.assertNotEqual(values["relief.capTop"], CLEAR)
                    self.assertNotEqual(values["relief.capBottom"], CLEAR)
                elif tid != "console":
                    self.assertEqual(relief, [CLEAR] * 6, "a flat theme other than Console has clear relief")
                if tid != "console":
                    self.assertEqual([values["relief.panelTop"], values["relief.panelBottom"]], [CLEAR] * 2,
                                     "only Console has panel gradients")
                    self.assertEqual([values["band.light"], values["band.dark"]], [CLEAR] * 2,
                                     "only Console has section bands")
        console = tokenlib.flat_values(themes[ORDER.index("console")])
        self.assertTrue(all(console[f"relief.{n}"] != CLEAR for n in RELIEF), "Console's relief is real")
        flat = tokenlib.flat_values(themes[ORDER.index("flat")])
        cands = palettes["candidates"]["flat"]
        self.assertEqual([(c["id"], c["name"]) for c in cands], CANDIDATES)
        accents = set()
        for c in cands:
            over = tokenlib.flat_values(c)
            self.assertLessEqual(set(over), set(flat), c["id"])
            for token, value in over.items():
                self.assertRegex(value, r"\A#[0-9A-F]{6}([0-9A-F]{2})?\Z", token)
            accents.add(over["accent.accent"])
            ratio = tokenlib.contrast_ratio((1.0, 1.0, 1.0, 1.0), tokenlib.rgba(over["accent.accent"]))
            self.assertGreaterEqual(ratio, 4.5, f"white text on candidate {c['id']}")
        self.assertEqual(len(accents), 4)
        self.assertEqual({k: flat[k] for k in tokenlib.flat_values(cands[0])}, tokenlib.flat_values(cands[0]),
                         "candidate A is Flat's provisional default")
        self.assertEqual(themes[ORDER.index("symbiotic")]["style"], themes[ORDER.index("eg13")]["style"])
        symbiotic = tokenlib.flat_values(themes[ORDER.index("symbiotic")])
        self.assertEqual(symbiotic["type.label"]["weight"], "bold")
        kept = {k: v for k, v in today["symbiotic"].items() if k not in SYMBIOTIC_CHANGES}
        self.assertEqual({k: v for k, v in symbiotic.items() if k in kept}, kept)

    def test_css_names_are_kebab_case_and_unique(self):
        self.assertEqual(mockup.css_name("strip", "auxReturn"), "--strip-aux-return")
        self.assertEqual(mockup.css_name("relief", "capTop"), "--relief-cap-top")
        self.assertEqual(mockup.css_name("surface", "window"), "--surface-window")
        _, palettes = load_all()
        for theme in palettes["themes"]:
            names = [mockup.css_name(*token.split(".", 1)) for token in tokenlib.flat_values(theme)]
            for name in names:
                self.assertRegex(name, r"\A--[a-z][a-z0-9]*(-[a-z0-9]+)*\Z")
            self.assertEqual(len(names), len(set(names)), theme["id"])

    def test_the_page_uses_only_theme_variables(self):
        _, palettes = load_all()
        page = mockup.render(palettes)
        accents = mockup.render_accents(palettes)
        for name, text, ids in [("themes", page, ORDER), ("flat-accents", accents, ["flat"])]:
            with self.subTest(page=name):
                self.assertEqual(sorted(tid for tid, _ in BLOCK.findall(text)), sorted(ids))
                self.assertEqual([cid for cid, _ in CAND.findall(text)], [c for c, _ in CANDIDATES])
                for cid, _ in CANDIDATES:
                    self.assertIn(f'data-accent="{cid}"', text)
                bare = CAND.sub("", BLOCK.sub("", text))
                self.assertIsNone(HEXLIKE.search(bare))
                self.assertIsNone(FUNCTIONS.search(bare))
                self.assertIsNone(BANNED.search(text))
                used = set(re.findall(r"var\((--[A-Za-z0-9-]+)", bare))
                for tid, body in BLOCK.findall(text):
                    self.assertEqual(used - set(re.findall(r"(--[A-Za-z0-9-]+)\s*:", body)), set(), tid)
        self.assertEqual(ACCENTS_PAGE.read_text(encoding="utf-8"), accents,
                         "run python3 tools/mockup.py docs/mockups/0.2.0/palettes.json "
                         "docs/mockups/0.2.0/themes.html docs/mockups/0.2.0/flat-accents.html")
        blocks = BLOCK.findall(page)
        self.assertEqual(sorted(tid for tid, _ in blocks), sorted(ORDER))
        rest = CAND.sub("", BLOCK.sub("", page))
        self.assertIsNone(HEXLIKE.search(rest), HEXLIKE.search(rest) and HEXLIKE.search(rest).group())
        self.assertIsNone(FUNCTIONS.search(rest), FUNCTIONS.search(rest) and FUNCTIONS.search(rest).group())
        self.assertIsNone(BANNED.search(page), BANNED.search(page) and BANNED.search(page).group())
        families = re.findall(r"font-family\s*:\s*([^;}\"]+)", rest)
        self.assertEqual({f.strip() for f in families}, {mockup.SYSTEM_STACK, mockup.SERIF_STACK})
        self.assertNotRegex(rest, r"(?<![-\w])font\s*:")
        used = set(re.findall(r"var\((--[A-Za-z0-9-]+)", rest))
        self.assertTrue(used)
        for tid, body in blocks:
            defined = set(re.findall(r"(--[A-Za-z0-9-]+)\s*:", body))
            self.assertEqual(used - defined, set(), tid)
        finishes = {t["id"]: t["knobFinish"] for t in palettes["themes"]}
        labels = {t["id"]: t["style"]["labels"] for t in palettes["themes"]}
        tagged = re.findall(r"<[^>]*\bdata-theme=\"([a-z0-9-]+)\"[^>]*>", page)
        self.assertEqual(set(tagged), set(ORDER))
        styles = {t["id"]: t["style"] for t in palettes["themes"]}
        for tag in re.findall(r"<[^>]*\bdata-theme=\"[a-z0-9-]+\"[^>]*>", page):
            tid = re.search(r'data-theme="([a-z0-9-]+)"', tag).group(1)
            self.assertIn(f'data-legend="{styles[tid]["legendFamily"]}"', tag)
            self.assertIn(f'data-numbers="{styles[tid]["numberFamily"]}"', tag)
            tid = re.search(r'data-theme="([a-z0-9-]+)"', tag).group(1)
            finish = re.search(r'data-knob-finish="([a-z]+)"', tag)
            self.assertIsNotNone(finish, tag)
            self.assertEqual(finish.group(1), finishes[tid], tag)
            self.assertIn(f'data-labels="{labels[tid]}"', tag)
        for name in mockup.NEW_GROUPS["swatch"]:
            self.assertIn(f"var(--swatch-{name})", rest)
        # The Console type comparison page: one block (Console), three options side by side.
        ctype = mockup.render_console_type(palettes)
        self.assertEqual([tid for tid, _ in BLOCK.findall(ctype)], ["console"])
        bare = BLOCK.sub("", ctype)
        self.assertIsNone(HEXLIKE.search(bare))
        self.assertIsNone(FUNCTIONS.search(bare))
        self.assertIsNone(BANNED.search(ctype))
        self.assertLessEqual({f.strip() for f in re.findall(r"font-family\s*:\s*([^;}\"]+)", bare)},
                             {mockup.SYSTEM_STACK, mockup.SERIF_STACK})
        body = BLOCK.findall(ctype)[0][1]
        self.assertEqual(set(re.findall(r"var\((--[A-Za-z0-9-]+)", bare)) - set(re.findall(r"(--[A-Za-z0-9-]+)\s*:", body)),
                         set())
        for cid, _, legend, numbers in CONSOLE_TYPE:
            self.assertRegex(ctype, rf'data-candidate="console-{cid}"[^>]*data-legend="{legend}" data-numbers="{numbers}"')
        self.assertEqual(TYPE_PAGE.read_text(encoding="utf-8"), ctype, "regenerate console-type.html")
        self.assertEqual(PAGE.read_text(encoding="utf-8"), page,
                         "run python3 tools/mockup.py docs/mockups/0.2.0/palettes.json "
                         "docs/mockups/0.2.0/themes.html and commit the result")


    def test_fader_cap_is_the_controls_size(self):
        """0.2.1: the cap is ControlMetrics.faderCap, 29 x 42, centred on the 40-point well box."""
        _, palettes = load_all()
        page = mockup.render(palettes)
        self.assertIn(".fcap{position:absolute;left:5.5px;width:29px;height:42px;", page)
        self.assertIn("top:calc((100% - 42px) * ", page)
        self.assertNotIn("52px)", page)


if __name__ == "__main__":
    unittest.main()
