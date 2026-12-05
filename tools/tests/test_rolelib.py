import hashlib
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import rolelib as r  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
GLYPHS = [
    {"id": "glyph-05", "suggestedRole": "envelope", "confidence": "confirmed by owner"},
    {"id": "glyph-06", "suggestedRole": "antenna", "confidence": "medium"},
    {"id": "glyph-39", "suggestedRole": "brand logo", "confidence": "confirmed by owner"},
]


def catalogue(*extra):
    return {"roles": [
        {"id": "transport.play", "standard": "play", "label": "Play"},
        {"id": "editor.envelope", "standard": "envelope", "brand": "glyph-05", "label": "Envelope"},
        {"id": "brand.logo", "brand": "glyph-39", "label": "SymbioticAudio"},
        *extra,
    ]}


class Validation(unittest.TestCase):
    def problems(self, data):
        with self.assertRaises(r.RoleError) as ctx:
            r.validate(data, GLYPHS)
        return ctx.exception.problems

    def test_valid_catalogue(self):
        self.assertEqual(len(r.validate(catalogue(), GLYPHS)), 3)

    def test_standard_is_required(self):
        p = self.problems(catalogue({"id": "edit.undo", "label": "Undo"}))
        self.assertIn("edit.undo: needs a standard icon", p)

    def test_logo_must_not_have_a_standard_icon(self):
        data = catalogue()
        data["roles"][2]["standard"] = "play"
        self.assertTrue(any("wordmark" in p for p in self.problems(data)))

    def test_logo_is_required(self):
        data = catalogue()
        del data["roles"][2]
        self.assertIn("brand.logo is missing", self.problems(data))

    def test_unconfirmed_glyph_cannot_be_mapped(self):
        p = self.problems(catalogue({"id": "net.wireless", "standard": "play", "brand": "glyph-06", "label": "W"}))
        self.assertIn("net.wireless: brand glyph glyph-06 is not confirmed by the owner", p)

    def test_unknown_glyph(self):
        p = self.problems(catalogue({"id": "x.y", "standard": "play", "brand": "glyph-99", "label": "X"}))
        self.assertIn("x.y: brand glyph 'glyph-99' does not exist", p)

    def test_duplicate_and_bad_ids(self):
        p = self.problems(catalogue({"id": "transport.play", "standard": "play", "label": "Play"},
                                    {"id": "Transport", "standard": "play", "label": "T"}))
        self.assertIn("transport.play: listed twice", p)
        self.assertTrue(any("dotted lower-case" in x for x in p))

    def test_swift_name_clash(self):
        p = self.problems(catalogue({"id": "transport.pla-y", "standard": "play", "label": "A"},
                                    {"id": "transport.pla.y", "standard": "play", "label": "B"}))
        self.assertTrue(any("clashes" in x for x in p))

    def test_label_and_unknown_keys(self):
        p = self.problems(catalogue({"id": "a.b", "standard": "play", "label": " ", "colour": "red"}))
        self.assertIn("a.b: needs a label", p)
        self.assertIn("a.b: unknown key 'colour'", p)


class Hardening(unittest.TestCase):
    def problems(self, data, glyphs=GLYPHS):
        with self.assertRaises(r.RoleError) as ctx:
            r.validate(data, glyphs)
        return ctx.exception.problems

    def test_id_with_trailing_newline(self):
        p = self.problems(catalogue({"id": "transport.play\n", "standard": "play", "label": "P"}))
        self.assertTrue(any("dotted lower-case" in x for x in p))

    def test_label_must_be_one_line(self):
        p = self.problems(catalogue({"id": "a.b", "standard": "play", "label": "Two\nlines"}))
        self.assertIn("a.b: label must be one line without control characters", p)
        p = self.problems(catalogue({"id": "a.c", "standard": "play", "label": "Tab\there"}))
        self.assertIn("a.c: label must be one line without control characters", p)

    def test_designer_name_is_an_optional_string(self):
        glyphs = [dict(g) for g in GLYPHS]
        glyphs[0]["designerName"] = "envelope"
        self.assertEqual(len(r.validate(catalogue(), glyphs)), 3)
        glyphs[1]["designerName"] = 7
        self.assertIn("glyphs.json: glyph-06: designerName must be a one-line string", self.problems(catalogue(), glyphs))
        glyphs[1]["designerName"] = "a\nb"
        self.assertIn("glyphs.json: glyph-06: designerName must be a one-line string", self.problems(catalogue(), glyphs))


class FixRound1(unittest.TestCase):
    def problems(self, data):
        with self.assertRaises(r.RoleError) as ctx:
            r.validate(data, GLYPHS)
        return ctx.exception.problems

    def test_stray_hyphens_in_ids(self):
        for bad in ["a-.b", "a--b.c", "-a.b", "a.b-", "a.-b", "a.b--c", "1a.b"]:
            p = self.problems(catalogue({"id": bad, "standard": "play", "label": "Z"}))
            self.assertTrue(any("dotted lower-case" in x for x in p), bad)

    def test_labels_must_be_unique(self):
        p = self.problems(catalogue({"id": "a.b", "standard": "play", "label": "Play"}))
        self.assertIn("a.b: label 'Play' is already used by transport.play", p)

    def test_standard_name_grammar(self):
        for bad in ["../x", "has space", "Play", "a--b", "-a", "a/b", "x\n"]:
            p = self.problems(catalogue({"id": "a.b", "standard": bad, "label": "Z"}))
            self.assertIn(f"a.b: standard icon name {bad!r} is not a lower-case hyphenated name", p)

    def test_repository_has_part_single_and_distinct_mono(self):
        roles = {x["id"]: x for x in r.load_json(ROOT / "icons" / "roles.json")["roles"]}
        self.assertEqual(roles["part.single"]["label"], "Single")
        self.assertNotEqual(roles["audio.mono"]["label"], roles["voice.mono"]["label"])


class Coverage(unittest.TestCase):
    def test_sections(self):
        roles = r.validate(catalogue({"id": "notation.fermata", "standard": "fermata", "label": "Fermata"}), GLYPHS)
        md = r.coverage_markdown(roles, ["play", "envelope"], GLYPHS)
        brief = md.split("## To draw")[0]
        self.assertIn("| `transport.play` | Play | `play` |", brief)
        self.assertNotIn("editor.envelope", brief)
        self.assertNotIn("brand.logo", brief)
        self.assertIn("| `notation.fermata` | `fermata` |", md)
        unassigned = md.split("## Glyphs not assigned")[1]
        self.assertIn("`glyph-06`", unassigned)
        self.assertNotIn("`glyph-05`", unassigned)

    def test_unassigned_glyph_shows_designer_name(self):
        glyphs = [dict(g) for g in GLYPHS]
        glyphs[1]["designerName"] = "antenna-2009"
        roles = r.validate(catalogue(), glyphs)
        md = r.coverage_markdown(roles, ["play", "envelope"], glyphs)
        self.assertIn("| `glyph-06` | antenna | medium | antenna-2009 |", md)

    def test_nothing_missing(self):
        roles = r.validate(catalogue(), GLYPHS)
        self.assertEqual(r.missing_standard(roles, ["play", "envelope"]), [])
        self.assertIn("None: every role's standard icon exists", r.coverage_markdown(roles, ["play", "envelope"], GLYPHS))


class RepositoryRoles(unittest.TestCase):
    def setUp(self):
        self.glyphs = r.load_json(ROOT / "icons" / "glyphs.json")
        self.roles = r.validate(r.load_json(ROOT / "icons" / "roles.json"), self.glyphs)
        self.by_id = {x["id"]: x for x in self.roles}

    def test_every_confirmed_glyph_is_mapped(self):
        confirmed = {g["id"] for g in self.glyphs if g["confidence"] == "confirmed by owner"}
        self.assertEqual(len(confirmed), 12)
        self.assertEqual({x["brand"] for x in self.roles if "brand" in x}, confirmed)

    def test_designer_names(self):
        names = {g["id"]: g["designerName"] for g in self.glyphs if "designerName" in g}
        self.assertEqual(names, {"glyph-02": "virus", "glyph-03": "joystick", "glyph-07": "echo", "glyph-08": "ps",
                                 "glyph-17": "stafflines", "glyph-23": "controller", "glyph-24": "controller",
                                 "glyph-25": "bassclef", "glyph-35": "natural", "glyph-41": "gclef"})

    def test_owner_assignments(self):
        expect = {"editor.envelope": "glyph-05", "editor.notation-alternate": "glyph-12", "editor.notation": "glyph-13",
                  "notation.fermata": "glyph-15", "monitor.phones-left": "glyph-23", "monitor.phones-right": "glyph-24",
                  "routing.send": "glyph-29", "notation.repeat": "glyph-34", "notation.natural": "glyph-35",
                  "editor.piano-roll": "glyph-38", "brand.logo": "glyph-39", "mode.loop": "glyph-40"}
        self.assertEqual({k: self.by_id[k]["brand"] for k in expect}, expect)

    def test_vizdaw_and_eg13_needs_are_covered(self):
        for rid in ["transport.play", "transport.record", "edit.add", "edit.close", "view.zoom-in", "view.zoom-out",
                    "status.warning", "status.problem", "status.fault", "status.audio-muted", "status.disk-slow",
                    "media.offline", "edit.remove-item", "view.taller-rows", "view.shorter-rows",
                    "record.arm", "monitor.input", "transport.punch-in", "transport.punch-out", "record.takes",
                    "media.pool", "audio.normalize", "audio.fade-in", "audio.fade-out",
                    "part.a", "part.b", "part.layer", "part.split", "part.multi", "voice.poly", "voice.mono",
                    "voice.legato", "audio.mono", "audio.stereo", "slot.source", "slot.filter", "slot.shaper",
                    "slot.fx", "slot.modulation", "control.tempo-sync", "control.midi-learn", "edit.random",
                    "routing.add-route", "routing.remove-route", "routing.via", "mixer.bypass", "mixer.power",
                    "preset.save", "preset.browse", "preset.previous", "preset.next", "preset.init",
                    "app.settings", "app.about"]:
            self.assertIn(rid, self.by_id)


SP7_ROLES = {
    "view.left-pane": "left-pane", "view.bottom-pane": "bottom-pane", "view.right-pane": "right-pane",
    "view.mixer": "mixer", "view.split": "split-stacked", "view.empty": "empty",
    "view.expand": "expand", "view.collapse": "collapse",
    "settings.keys": "keys", "settings.audio": "audio", "settings.surfaces": "surfaces",
    "settings.appearance": "appearance", "status.info": "info", "mixer.eq": "eq",
}


class Sp7Roles(unittest.TestCase):
    def setUp(self):
        self.by_id = {x["id"]: x for x in json.loads((ROOT / "icons" / "roles.json").read_text(encoding="utf-8"))["roles"]}
        self.standard = {x["id"] for x in json.loads((ROOT / "icons" / "standard.json").read_text(encoding="utf-8"))}

    def test_vizdaw_sp7_roles_exist(self):
        self.assertEqual(len(SP7_ROLES), 14)
        for rid, icon in SP7_ROLES.items():
            role = self.by_id[rid]
            self.assertEqual(role["standard"], icon, rid)
            self.assertIn(icon, self.standard, rid)
            self.assertTrue(role["label"].strip() and "\n" not in role["label"], rid)
            self.assertNotIn("brand", role, rid)
        for name, digest in {
            "split": "ff981d5dccfb96a96736a4ee20b34713339b75d9345d050ca5e962a6f828d070",
            "info": "6cd55d98958a237fe54889b38a13bebaa0972a7884659061b71bc9b0dedec676",
        }.items():
            data = (ROOT / "icons" / "standard" / f"{name}.svg").read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)

    def test_coverage_briefs_the_new_roles(self):
        md = (ROOT / "icons" / "coverage.md").read_text(encoding="utf-8")
        brief = md.split("## Brief for the designer")[1].split("\n## ")[0]
        for rid in SP7_ROLES:
            self.assertIn(f"`{rid}`", brief)


VIZDAW_S88_ROLES = {
    "track.audio": "track-audio", "track.instrument": "instrument", "track.midi": "midi-plug",
    "tool.modify": "modify", "app.co-producer": "co-producer", "settings.editing": "editing",
    "settings.recording": "recording", "settings.automation": "automation", "settings.plugins": "plug",
    "record.overdub": "overdub", "record.replace": "replace", "view.follow": "follow",
    "monitor.auto": "monitor-auto", "monitor.off": "monitor-off", "transport.loop-range": "loop-range",
    "tempo.insert": "tempo-insert", "meter.insert": "meter-insert", "editor.exact": "exact",
    "lane.bend": "bend", "lane.expression": "expression", "lane.keyboard": "keyboard-vertical",
    "lane.tracks": "tracks", "view.open-window": "open-window", "view.fit": "fit",
    "list.columns": "columns", "list.insert": "list-insert", "tool.select": "select",
    "sequence.new": "sequence-new", "mixer.add-bus": "bus-add", "mixer.instruments": "instrument",
    "shape.straight": "shape-straight", "shape.curved": "shape-curved", "shape.flat": "shape-flat",
    "shape.free": "shape-free", "shape.random": "shape-random", "shape.oscillator": "shape-oscillator",
    "curve.straight": "curve-straight", "curve.ease-in": "curve-ease-in", "curve.ease-out": "curve-ease-out",
    "curve.s-curve": "curve-s", "wave.sine": "wave-sine", "wave.square": "wave-square",
    "wave.triangle": "wave-triangle", "wave.saw": "wave-saw",
}


class VizdawBriefRoles(unittest.TestCase):
    """VizDAW's icon brief against 0.2.3: roles it borrowed or showed as text."""

    def setUp(self):
        self.by_id = {x["id"]: x for x in json.loads((ROOT / "icons" / "roles.json").read_text(encoding="utf-8"))["roles"]}
        self.standard = {x["id"] for x in json.loads((ROOT / "icons" / "standard.json").read_text(encoding="utf-8"))}

    def test_roles_exist_with_their_standard_icons(self):
        self.assertEqual(len(VIZDAW_S88_ROLES), 44)
        for rid, icon in VIZDAW_S88_ROLES.items():
            role = self.by_id[rid]
            self.assertEqual(role["standard"], icon, rid)
            self.assertIn(icon, self.standard, rid)
            self.assertNotIn("brand", role, rid)

    def test_no_role_borrows_another_subject(self):
        """The borrowed pairs from the brief now draw different icons."""
        for new, old in {"track.audio": "input.audio", "track.instrument": "slot.source",
                         "track.midi": "control.midi-learn", "app.co-producer": "control.link",
                         "settings.editing": "tool.pencil", "settings.recording": "transport.record",
                         "settings.automation": "editor.envelope", "settings.plugins": "mixer.eq"}.items():
            self.assertNotEqual(self.by_id[new]["standard"], self.by_id[old]["standard"], new)


class AngularRoles(unittest.TestCase):
    """0.2.1: an optional 'angular' icon per role (icons/angular/)."""

    def problems(self, data, angular=("play",)):
        with self.assertRaises(r.RoleError) as ctx:
            r.validate(data, GLYPHS, angular)
        return ctx.exception.problems

    def test_angular_is_optional_and_checked_against_the_index(self):
        data = catalogue()
        data["roles"][0]["angular"] = "play"
        self.assertEqual(len(r.validate(data, GLYPHS, ["play"])), 3)
        self.assertEqual(len(r.validate(data, GLYPHS)), 3, "no index given: only the name grammar is checked")
        data["roles"][0]["angular"] = "plya"
        self.assertIn("transport.play: angular icon 'plya' is not in icons/angular.json", self.problems(data))

    def test_angular_name_grammar(self):
        for bad in ["../x", "Play", "", 3]:
            data = catalogue()
            data["roles"][0]["angular"] = bad
            self.assertIn(f"transport.play: angular icon name {bad!r} is not a lower-case hyphenated name",
                          self.problems(data))

    def test_logo_has_no_angular_icon(self):
        data = catalogue()
        data["roles"][2]["angular"] = "play"
        self.assertIn("brand.logo: must not name an angular icon", self.problems(data))

    def test_coverage_lists_the_angular_set(self):
        data = catalogue()
        data["roles"][0]["angular"] = "play"
        roles = r.validate(data, GLYPHS, ["play", "spare"])
        md = r.coverage_markdown(roles, ["play", "envelope"], GLYPHS, ["play", "spare"])
        section = md.split("## Angular set")[1]
        self.assertIn("| `transport.play` | Play | `play` |", section)
        self.assertNotIn("editor.envelope", section.split("\n### ")[0])
        self.assertIn("`spare`", section.split("### Angular icons no role uses")[1])

    def test_repository_angular_roles(self):
        names = [e["id"] for e in r.load_json(ROOT / "icons" / "angular.json")]
        roles = r.validate(r.load_json(ROOT / "icons" / "roles.json"), r.load_json(ROOT / "icons" / "glyphs.json"),
                           names)
        self.assertEqual(sum(1 for x in roles if "angular" in x), 17)
        md = (ROOT / "icons" / "coverage.md").read_text(encoding="utf-8")
        self.assertIn("| `transport.recording` | Recording | `recording` |", md)
        self.assertIn("| `status.fault-indicator` | Fault indicator | `fault-indicator` |", md)


if __name__ == "__main__":
    unittest.main()
