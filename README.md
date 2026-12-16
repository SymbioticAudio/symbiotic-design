# symbiotic-design

A design library for SymbioticAudio apps — the shared design language of
VizDAW and EG13: design tokens, icons and a Swift package that draws them.

## Licences (two of them)

- **Code, design tokens and the standard and angular icon sets**
  (`icons/standard/`, `icons/angular/`): MIT — see `LICENSE`. The standard
  and angular icons and their sections of the contact sheet are MIT.
- **Branded artwork** (the owner's glyphs and logo, and anything rendered
  from them): **all rights reserved** — see `ASSETS-LICENSE`, which lists
  the reserved paths (among them `source-art/`, `icons/svg/glyph-*`,
  `icons/glyphs.json`, `icons/coverage.md`, `Sources/SymbioticBrand/`, the
  brand tests and glyph reference renders). Public visibility grants no
  rights to reuse it. Every generated `SymbioticBrand` file starts with the
  `ASSETS-LICENSE` notice.

## Status

Current release: **0.2.5** (see [Releases](#releases)). Tags are `MAJOR.MINOR.PATCH`.

## Swift package

Add `https://github.com/SymbioticAudio/symbiotic-design` (pin a version tag),
macOS 14 or later. Four products:

| Product | Licence | What it gives you |
|---|---|---|
| `SymbioticTokens` | MIT | `Theme` with typed groups (`theme.meter.clip.color`, `theme.spacing.m`, `theme.type.body.font`), the themes below, `Theme.all`, the theme-independent `Brand` colours, and the SwiftUI environment value `\.symbioticTheme` |
| `SymbioticIcons` | MIT | the standard and angular icons as drawing code, `IconRole`, `IconSet`, `Icon(_:size:set:)` (SwiftUI), `NSImage.icon(_:size:theme:set:)` (template image), `Icons.register(_:)` |
| `SymbioticBrand` | all rights reserved | the owner's glyphs and logo as drawing code, and `SymbioticBrand.provider` |
| `SymbioticControls` | MIT | the family's knob, fader and number box (SwiftUI): geometry and interaction shared, colours injected through palettes |

```swift
import SymbioticIcons
#if canImport(SymbioticBrand)
import SymbioticBrand
#endif

// once, at launch, before any UI is created
#if canImport(SymbioticBrand)
Icons.register(SymbioticBrand.provider)
#endif

// anywhere
Icon(.transportPlay, size: 16)                 // SwiftUI, current foreground style
NSImage.icon(.modeLoop, size: 16, theme: .studioDark)   // AppKit template image
Icon(.transportRecording, size: 16, set: .angular)      // the angular set, for this call only
```

A role draws its brand glyph when the brand provider is registered and maps
that role, otherwise its standard icon. `brand.logo` without the provider is
the text wordmark "SymbioticAudio". That is `IconSet.standard`, the default.
`IconSet.angular` (since 0.2.1) draws the role's angular icon
(`icons/angular/`, `IconRole.angular`) where it has one and otherwise falls
back to the default; the set is chosen per call, with no app-wide switch. The
angular set covers 17 roles: `transportPlay`, `transportStop`,
`transportRewind`, `transportFastForward`, `transportReturnToZero`,
`transportRecord`, `transportRecording`, `recordArm`, `inputAudio`,
`editorPianoRoll`, `editRemove`, `viewZoomIn`, `viewZoomOut`, `statusFault`,
`statusFaultIndicator`, `settingsKeys` and `settingsAudio`. A fork removes only the `SymbioticBrand`
dependency and still has a complete icon set. After removing the Brand
product, clean the build folder (a stale `SymbioticBrand` module in `.build`
or DerivedData can make `canImport` succeed and then fail at link time). The
package ships no resource files, so it works inside plugin bundles.

Icons are drawn on their 24-unit grid scaled to the requested size; the
stroke width comes from the theme's `iconStroke` token for that size
(`s16`, `s24`, `s32`, interpolated between them and proportional outside).

## Themes

Six themes ship (0.2.0), each with a display name (`Theme.name`) and an ID:

| Name | ID | Appearance | Knob finish | Direction |
|---|---|---|---|---|
| Classic Light (default) | `classic-light` | light | flat | light neutral-grey chrome, white canvases, crisp outlines |
| Studio Dark | `studio-dark` | dark | flat | charcoal panels, a cool blue accent |
| Flat | `flat` | light | flat | square colour tiles, one cobalt accent, big light type |
| Console | `console` | dark | shaded | an analogue console drawn in code: bands, knurled knobs, ridged caps |
| Symbiotic | `symbiotic` | light | flat | SymbioticAudio's blue-and-gold site look, condensed bold capitals |
| EG13 | `eg13` | light | flat | the EG13 synth: light grey sections, black ring knobs, lime readouts |

They are mainly for VizDAW, which lets the user switch. Every built-in colour
is hex (no system colours, no placeholders). The six `Brand` colours (gold,
cyan, cyan ink, ink, paper and rule) are the same in every theme.

An app can build its own `Theme` with the public initialisers. Every parameter
added since 0.1.0 has a default, so 0.1.0 calls still build: `name` reads back
as the ID, `knobFinish` is `.flat`, `style` is `ThemeStyle()`, and each 0.2.0
colour group takes `classic-light`'s values (`Theme.ReliefColors.classicLight`,
and so on).

A theme re-pins macOS system colours in a custom theme to its own light or
dark appearance, so a light theme stays light when macOS is in Dark Mode.

### The theme schema

`tokens/tokens.json` holds every theme. A theme is an object with:

- `id`: lower-case words joined by hyphens, unique;
- `name`: one line of 1 to 32 characters, unique;
- `appearance`: `light` or `dark`;
- `knobFinish`: `flat` or `shaded` (shaded knobs and caps are drawn from the
  `relief` tokens; in a flat theme those are all `#00000000`);
- `placeholder` (optional, false) and `note` (one line);
- `style`: one value for each field of the file's `styles`, the drawing
  choices:

  | Field | Values (first is the default) |
  |---|---|
  | `labels` | `plain`, `lowercase`, `caps`, `condensedCaps` |
  | `legendFamily` | `system`, `serif`, `technical` (names, legends, buttons, menus; `technical` is DIN Alternate, else the system sans) |
  | `numberFamily` | `system`, `serif` (scale marks, readouts, number boxes) |
  | `corners` | `rounded`, `square` |
  | `panelBands` | `plain`, `banded` (strip sections on the `band` colours) |
  | `knobSkirt` | `plain`, `knurled` |
  | `capStyle` | `outlined`, `flush`, `ridged` |
  | `tile` | `bar`, `tile` (the strip header) |

- `values`: one value for every token of every group in `tokens`, by group:
  a colour is `#RRGGBB` or `#RRGGBBAA` (or, in a custom theme,
  `{"system": "<macOS colour>", "fallback": "#RRGGBB"}`), a metric is a
  non-negative number, and a type style is `{"size": 13, "weight": "regular"}`.
  The groups are `surface`, `text`, `accent`, `state`, `meter`, `graph`,
  `control`, `strip`, `brand`, `spacing`, `radius`, `iconStroke` and `type`,
  and since 0.2.0 `knob`, `fader`, `relief`, `swatch` (the eight user strip
  and lane colours), `keys` (piano keys, white and black in every theme),
  `readout` and `band`. Each token's meaning is its description in `tokens`.

`python3 tools/generate.py` rejects a theme with a missing, unknown or
malformed field and lists every problem at once.

A user theme file in VizDAW uses the same schema and adds `base`, the ID of a
built-in theme. It may be partial: anything it leaves out, or gets wrong, comes
from the base theme. For example:

```json
{
  "name": "My Dark",
  "base": "studio-dark",
  "style": {"labels": "caps"},
  "values": {"accent": {"accent": "#2F5FC4"}, "swatch": {"red": "#E04040"}}
}
```

### Applying a theme

For SwiftUI, `.symbioticTheme(_:)` sets both `\.symbioticTheme` and
`\.colorScheme`, so icons (which follow the foreground style) match the
theme even against the OS appearance:

```swift
ContentView().symbioticTheme(.classicLight)
```

For AppKit, set the window's `appearance` (or, in a plugin, the
`NSHostingView`'s) to `NSAppearance(named: theme.appearance.nsAppearanceName)`
and pass `theme:` to `NSImage.icon`. To honour Increase Contrast, use
`theme.appearance.nsAppearanceName(highContrast: NSWorkspace.shared.accessibilityDisplayShouldIncreaseContrast)`
instead.

## Controls

`SymbioticControls` (since 0.2.0) holds the family's knob, fader and number box.
Geometry and behaviour are the same in every app; colours come in through
palettes, built from a theme or by hand with their public initialisers:

```swift
import SymbioticControls
import SymbioticTokens
Knob(value: gain, arcColour: Theme.console.control.gain.color, style: KnobStyle(size: .medium), palette: KnobPalette(theme: .console),
     relief: Relief(theme: .console), accessibilityLabel: "Gain", accessibilityValue: "0.0 dB", onBegin: touch, onChange: { gain = $0 }, onEnd: release, onReset: { gain = 0.5 })
```

`themedLabelFont(theme, size:weight:)` (public since 0.2.3) is the font for an
app's own legends in the theme's legend family and label style: the caption
size and bold by default. The knob's labels use it.

- **Knob:** three sizes (28, 38 and 48 points), cap and skirt band, a 270° sweep
  from 7:30 to 4:30, the value arc in the skirt band, outside, or off, an
  optional inner ring and ticks, a plain, accent or dark cap, and a text or chip
  label. The finish is a theme token: the relief layer is drawn only when
  `theme.knobFinish` is `shaded` (Console); flat themes draw none. The skirt
  (`style.knobSkirt`) and fader cap (`style.capStyle`) styles come from the
  theme too. Corner radii come from the `radius` tokens, which win over
  `style.corners`.
- **Fader:** a well, scale marks and a cap in the caller's colour. The cap
  draws 29 × 42 points (`ControlMetrics.faderCap`; 36 × 52 in 0.2.0); its hit
  frame stays at least 36 × 52 (`ControlMetrics.faderCapHit`), so the grab
  area did not shrink with it.
- **Number box:** click to type; Return commits; Esc or losing focus cancels
  and shows the old text, calling neither `commit` nor `onRefuse` (since
  0.2.1; 0.2.0 committed on losing focus). Text is trimmed
  and refused (never cut) past 32 characters or with control characters; a
  refusal or a `commit` that returns false keeps the old text.
- **Interaction:** drag up or down (⌥ for fine; pressing or releasing ⌥
  mid-drag does not jump), double-click to reset, arrow keys (⇧ for ×10) when
  focused, and VoiceOver adjust. A press that moves 2 points or more is a drag;
  one that moves less starts no gesture. A double-click resets, except within
  0.25 s of a drag's release (that click counts as part of the drag). A drag
  that SwiftUI cancels (the view goes away, the window stops being key) still
  sends its end, once.
  Every hit frame is at least 24 × 24 points. There is no scroll-wheel control
  (as of 0.2.1).

## Sources and generated files

| Source | Generated from it |
|---|---|
| `tokens/tokens.json` | `Sources/SymbioticTokens/Generated/`, `tokens/contrast.md` |
| `icons/standard/*.svg`, `icons/standard.json` | `Sources/SymbioticIcons/Generated/StandardIcon+Generated.swift` |
| `icons/angular/*.svg`, `icons/angular.json` | `Sources/SymbioticIcons/Generated/AngularIcon+Generated.swift` |
| `icons/roles.json` | `Sources/SymbioticIcons/Generated/IconRole+Generated.swift`, `icons/coverage.md` |
| `icons/svg/glyph-*.svg`, `icons/glyphs.json` | `Sources/SymbioticBrand/Generated/` |
| the SVGs above | `icons/contact-sheet.html` (`tools/contact_sheet.py`) |

After changing a source:

```bash
python3 tools/generate.py              # validate and regenerate (stdlib Python 3 only)
python3 tools/contact_sheet.py         # rebuild the contact sheet
python3 tools/references.py            # only if an SVG changed: reference PNGs (headless Chrome)
python3 -m unittest discover -s tools/tests
scripts/swift.sh test                  # Command Line Tools: export DEVELOPER_DIR=/Library/Developer/CommandLineTools first
```

Generated Swift is committed; apps never run the generator. CI regenerates
(including the contact sheet) and fails on any difference, runs the Python
and Swift tests on Xcode pinned to a Swift 6.2 or later toolchain, and builds
the `SymbioticTokens` and `SymbioticIcons` targets (`swift build --target`,
not `--product`, which SwiftPM ignores for automatic library products and
then builds everything), and `SymbioticControls`, in a clean scratch folder, failing if any
`SymbioticBrand` module or object appears, to prove that a fork without
`SymbioticBrand` builds. A second job builds every product with the
macos-15 runner's default Xcode (Swift 6.1), the oldest toolchain supported.

- `tokens/contrast.md` lists each text/surface pair declared in
  `tokens.json` against WCAG AA per theme; warnings do not fail the build.
- `icons/coverage.md` is the designer's brief: roles with no brand glyph,
  standard icons still to draw, the roles of the angular set, and glyphs not
  yet assigned to a role.
- The SVG subset the generator accepts is listed in
  `docs/superpowers/specs/2026-10-20-design-system-design.md` section 3.1;
  anything else is an error.

## Checking by eye (owner)

Automated tests cannot judge looks. Before tagging a release:

- Open `icons/contact-sheet.html` and confirm the glyphs, standard icons and
  angular icons look right.
- In an app, switch through all six themes in both light and dark macOS.
  `classic-light` must stay light in Dark Mode, with dark icons.
- Read `tokens/contrast.md`: body text passes AA on every surface in every theme (tested).

## Contents

- `source-art/` — the master glyph artwork (Photoshop).
- `tokens/` — `tokens.json` (the single source of every theme) and the
  generated `contrast.md`.
- `tools/` — the stdlib-Python generator, `contact_sheet.py`,
  `references.py` and their tests.
- `icons/` — the glyphs as 24-unit monoline SVGs, their roles
  (`glyphs.json`), the role catalogue (`roles.json`) and a contact sheet.
- `icons/standard/` — 162 standard icons (transport, edit, app, audio,
  editor, notation) drawn in the same house style, MIT-licensed; index in
  `icons/standard.json`.
- `icons/angular/` — 17 angular icons (since 0.2.1), MIT-licensed; index in
  `icons/angular.json`, roles in `icons/roles.json`.
- Requests between the app projects are kept in a local, unpublished HANDOFF file.

## Releases

### 0.2.5

- **Split tool:** new role `tool.split` (`IconRole.toolSplit`, "Split tool")
  for VizDAW's arrangement tool bar, drawn by the new standard icon `razor`
  (162 in all), a utility blade on the diagonal that matches the Arrow,
  Pencil and Eraser tools. No brand glyph yet.

### 0.2.4

- **44 roles from VizDAW's icon brief, with 43 new standard icons** (161 in
  all): the track types, Modify and Select, Co-Producer, the Editing,
  Recording, Automation and Plug-ins settings tabs, overdub and replace,
  follow, auto and off input monitoring, loop range, tempo and meter inserts,
  Exact, the Piano Roll lanes, open in window, fit, the List's columns and
  insert, new sequence, add bus and instruments (`track.instrument` and
  `mixer.instruments` share `instrument`), and the menu pictures for Strip
  Chart shapes (`shape.*`), Change Values curves (`curve.*`) and waves
  (`wave.*`). Each draws its standard icon; none has a brand glyph yet.

### 0.2.3

- **Technical legend family:** `style.legendFamily` gains `technical`, DIN
  Alternate (macOS ships it in `/System/Library/Fonts/Supplemental`), falling
  back to the system sans where it is missing (`LegendFont.technicalInstalled`).
  Console's legends use it; its numbers stay on the system sans.
- **`themedLabelFont` is public**, with an optional size and weight, so apps
  set their own legends in the theme's family.

### 0.2.2

- **Three angular transport icons:** `rewind`, `fast-forward` and
  `return-to-zero`, drawn for the roles `transport.rewind`,
  `transport.fast-forward` and `transport.return-to-zero` (17 angular icons).
- **Number box focus:** the number box gives the keyboard back to the box after
  Return or Esc, not after losing focus. The public API is unchanged.

### 0.2.1

- **Fader cap 20 % smaller:** `ControlMetrics.faderCap` is 29 × 42 (was
  36 × 52). The hit frame is unchanged: `hitSize(.faderCap)` is at least
  `ControlMetrics.faderCapHit`, 36 × 52. A fader is 10 points shorter for the
  same `throwLength` (its height is the throw plus the cap). The 0.2.0 mockups
  (`tools/mockup.py`) draw the new cap.
- **Angular icon set (MIT):** 14 icons (15 approved drawings; Settings' recording page and `transport.record` share `record`) in `icons/angular/`, generated into
  `AngularIcon`. New `IconSet` (`.standard`, `.angular`), chosen per call:
  `Icon(_:size:set:)`, `Icon(_:size:set:resolver:)`,
  `NSImage.icon(_:size:theme:set:resolver:)` and
  `IconResolver.resolve(_:set:)`. `set` defaults to `.standard`, so existing
  calls build and draw as before. `IconRole.angular` names a role's angular
  icon. The `recording` icon's diamond is a true cutout.
- **Number box: losing focus cancels** (changed from 0.2.0): like Esc, it shows the old
  text and calls neither `commit` nor `onRefuse`. Only Return commits. In
  0.2.0, leaving the field committed.
- **Two new roles:** `transport.recording` ("Recording", standard `record`)
  and `status.fault-indicator` ("Fault indicator", standard `status-dot`).
  Adds `IconRole.transportRecording` and `.statusFaultIndicator`: an exhaustive
  `switch` over `IconRole` needs the two cases.

### 0.2.0

- `SymbioticControls` (knob, fader, number box), the six themes and the
  0.2.0 token groups and styles.

## Special thanks

Special thanks to **Clayton Hibbert** for the original glyph designs.
