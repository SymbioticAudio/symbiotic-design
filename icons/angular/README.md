# Angular icons

Angular icons — MIT (see ../../LICENSE). Since 0.2.1.

14 filled-style icons, one file per icon: `<name>.svg`. The index with names, categories
and descriptions is `../angular.json`; `../roles.json` maps a role to one with its
`angular` key. Each keeps the subject and fill of the conventional system symbol it
stands in for, drawn in the house construction: miter joins, butt caps, square corners.
Callers choose the set per call (`IconSet.angular`); a role with no angular icon draws as
`IconSet.standard` (its brand glyph if registered, else its standard icon).

Roles that share an icon share one file: Settings' recording page and `transport.record`
both draw `record`. `armed` (`record.arm`) is drawn the same as `record`.

## Style rules

The same as `../standard/README.md`, with two differences:

| Rule | Value |
|---|---|
| Root element | Exactly the standard root (`stroke="currentColor"`, `stroke-width="1.2"`, butt caps, miter joins, 24 viewBox) |
| Fills | Solid marks are the norm here: `fill="currentColor" stroke="none"`. No other paint and no white: a knockout is a true cutout, a counter-wound subpath in the same filled path (`recording`'s diamond), so it is see-through in a template image under the non-zero rule both renderers use. |
| Child stroke widths | Only the two deliberate weights, kept at the drafts' ratio to the main stroke: `0.86` (piano-roll key dividers) and `1.71` (the zoom handle). They scale with the theme's icon stroke like every stroke. |
| No transforms | Rotated squares are written out as polygons. |
| Live area, centring, rounding | As for the standard set: ink inside 1.5 to 22.5, ink box centred on (12, 12) within 0.3, coordinates to 0.01. `play` and the zoom pair sit 0.5 and 0.4 units left (and up) of the drafts to meet the centring rule. |

Check new icons at 16, 24 and 32 px on light and dark backgrounds in `../contact-sheet.html`
(rebuild it with `python3 tools/contact_sheet.py`), and render their references with
`python3 tools/references.py`.
