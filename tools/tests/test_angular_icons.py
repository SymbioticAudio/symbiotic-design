"""House-style checks for icons/angular/ (icons/angular/README.md)."""
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import svgsubset as s  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
ANGULAR = ROOT / "icons" / "angular"
ROOT_ELEMENT = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.2" stroke-linecap="butt" stroke-linejoin="miter">')
# The two deliberate weights of the drafts, at their ratio to the house stroke (1.0 and 2.0 of 1.4).
CHILD_WEIGHTS = {"0.86", "1.71"}
# The roles the owner mapped (2026-11-04): role id -> angular icon.
MAPPING = {
    "status.fault": "fault", "status.fault-indicator": "fault-indicator", "edit.remove": "remove",
    "view.zoom-in": "zoom-in", "view.zoom-out": "zoom-out", "input.audio": "audio",
    "editor.piano-roll": "piano-roll", "transport.record": "record", "record.arm": "armed",
    "transport.recording": "recording", "settings.keys": "settings-keys", "settings.audio": "settings-audio",
    "transport.play": "play", "transport.stop": "stop",
    "transport.rewind": "rewind", "transport.fast-forward": "fast-forward",
    "transport.return-to-zero": "return-to-zero",
}


def index():
    with open(ROOT / "icons" / "angular.json", encoding="utf-8") as f:
        return json.load(f)


def roles():
    with open(ROOT / "icons" / "roles.json", encoding="utf-8") as f:
        return json.load(f)["roles"]


def flatten(ops, samples=32):
    """Subpaths of a shape as closed polygons (cubics sampled)."""
    polys, cur, px, py = [], [], 0.0, 0.0
    for op in ops:
        if op[0] == "M":
            if cur:
                polys.append(cur)
            cur, (px, py) = [(op[1], op[2])], (op[1], op[2])
        elif op[0] == "L":
            cur.append((op[1], op[2]))
            px, py = op[1], op[2]
        elif op[0] == "C":
            for k in range(1, samples + 1):
                t = k / samples
                u = 1 - t
                cur.append((u**3 * px + 3 * u * u * t * op[1] + 3 * u * t * t * op[3] + t**3 * op[5],
                            u**3 * py + 3 * u * u * t * op[2] + 3 * u * t * t * op[4] + t**3 * op[6]))
            px, py = op[5], op[6]
    if cur:
        polys.append(cur)
    return polys


def winding(ops, x, y):
    """Non-zero winding number of the point for one shape's path."""
    w = 0
    for poly in flatten(ops):
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if y0 <= y < y1 and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) > 0:
                w += 1
            elif y1 <= y < y0 and (x1 - x0) * (y - y0) - (x - x0) * (y1 - y0) < 0:
                w -= 1
    return w


class AngularIcons(unittest.TestCase):
    def test_index_matches_files(self):
        names = [e["id"] for e in index()]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(sorted(names), sorted(p.stem for p in ANGULAR.glob("*.svg")))
        for e in index():
            self.assertEqual(set(e), {"id", "name", "category", "description"}, e["id"])

    def test_roles_map_to_the_approved_icons(self):
        mapped = {r["id"]: r["angular"] for r in roles() if "angular" in r}
        self.assertEqual(mapped, MAPPING)
        # Every angular icon is used by a role; settingsRecording shares transport.record's.
        self.assertEqual(sorted(set(mapped.values())), sorted(e["id"] for e in index()))

    def test_the_two_new_roles_exist(self):
        by_id = {r["id"]: r for r in roles()}
        self.assertEqual(by_id["transport.recording"]["standard"], "record")
        self.assertEqual(by_id["status.fault-indicator"]["standard"], "status-dot")

    def test_house_style(self):
        """Root element, paint, rounding, live area and centring, as for icons/standard."""
        for path in sorted(ANGULAR.glob("*.svg")):
            with self.subTest(path.stem):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.split("\n")[0], ROOT_ELEMENT)
                body = text.split("\n", 1)[1]
                self.assertLessEqual(set(re.findall(r'stroke-width="([^"]*)"', body)), CHILD_WEIGHTS)
                for paint in re.findall(r'(?:fill|stroke)="([^"]*)"', body):
                    self.assertIn(paint, ("currentColor", "none"))
                self.assertNotIn("#", body)
                self.assertNotIn("transform", body)
                for num in re.findall(r"-?\d+\.\d+", body):
                    self.assertLessEqual(len(num.split(".")[1]), 2, f"{num} not rounded to 0.01")
                x0, y0, x1, y1 = s.bounds(s.parse_svg_text(text, path.stem))
                self.assertGreaterEqual(min(x0, y0), 1.5 - 1e-6, "ink outside the live area")
                self.assertLessEqual(max(x1, y1), 22.5 + 1e-6, "ink outside the live area")
                self.assertLessEqual(abs((x0 + x1) / 2 - 12), 0.3, "not centred horizontally")
                self.assertLessEqual(abs((y0 + y1) / 2 - 12), 0.3, "not centred vertically")

    def test_recording_diamond_is_a_true_cutout(self):
        """One filled path: the disc and a counter-wound diamond, so the diamond is a hole
        under the non-zero rule the renderers use (a template image shows it see-through)."""
        shapes = s.parse_svg_file(ANGULAR / "recording.svg")
        self.assertEqual(len(shapes), 1)
        disc = shapes[0]
        self.assertTrue(disc.fill)
        self.assertFalse(disc.stroke)
        self.assertEqual(winding(disc.ops, 12, 12), 0, "the diamond's centre is not cut out")
        self.assertEqual(winding(disc.ops, 13.5, 13), 0, "inside the diamond is not cut out")
        self.assertNotEqual(winding(disc.ops, 12, 5.5), 0, "the ring is not filled")
        self.assertNotEqual(winding(disc.ops, 17, 17), 0, "the ring is not filled")

    def test_the_transport_jumps_are_solid(self):
        """rewind, fast-forward and return-to-zero: polygons only, solid, two each; the first
        two are mirror images about x = 12."""
        points = {}
        for name in ("rewind", "fast-forward", "return-to-zero"):
            root = ET.parse(ANGULAR / f"{name}.svg").getroot()
            kids = list(root)
            self.assertEqual(len(kids), 2, name)
            for k in kids:
                self.assertEqual(k.tag.split("}")[1], "polygon", name)
                self.assertEqual(k.get("fill"), "currentColor", name)
                self.assertEqual(k.get("stroke"), "none", name)
            points[name] = {tuple(float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", k.get("points")))
                            for k in kids}
        def pts(poly):
            return {(poly[i], poly[i + 1]) for i in range(0, len(poly), 2)}
        mirror = {frozenset((24 - x, y) for x, y in pts(poly)) for poly in points["fast-forward"]}
        self.assertEqual({frozenset(pts(poly)) for poly in points["rewind"]}, mirror)

    def test_contact_sheet_shows_the_angular_set(self):
        page = (ROOT / "icons" / "contact-sheet.html").read_text(encoding="utf-8")
        section = page.split('<section id="angular">')[1].split("</section>")[0]
        for e in index():
            self.assertIn(f'title="{e["id"]}"', section, e["id"])
            self.assertIn(f'<div class="id">{e["id"]} ', section, e["id"])

    def test_licences_name_the_angular_set_as_mit(self):
        notice = " ".join((ROOT / "ASSETS-LICENSE").read_text(encoding="utf-8").split())
        self.assertIn("icons/angular/ (and icons/angular.json)", notice)
        self.assertIn("are MIT-licensed under LICENSE", notice)
        swift = (ROOT / "Sources" / "SymbioticIcons" / "Generated" / "AngularIcon+Generated.swift").read_text(
            encoding="utf-8")
        self.assertEqual(swift.split("\n")[1], "// MIT licence: see LICENSE.")
        self.assertNotIn("All rights reserved", swift)


if __name__ == "__main__":
    unittest.main()
