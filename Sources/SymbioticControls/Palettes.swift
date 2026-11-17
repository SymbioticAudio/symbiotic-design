// MIT licence: see LICENSE.
import AppKit
import SwiftUI
import SymbioticTokens

/// A knob's colours (slot names match EG13's) plus the theme's finish and skirt style.
/// The value arc's colour is passed per knob as `arcColour`.
public struct KnobPalette: Sendable {
    public var skirt: Color
    public var plainCap: Color
    public var darkCap: Color
    public var track: Color
    public var tick: Color
    public var indicator: Color
    public var indicatorOnDark: Color
    public var label: Color
    public var chipText: Color
    public var focus: Color
    /// From `theme.knobFinish`: `.shaded` draws the relief layer, `.flat` none.
    public var finish: KnobFinish
    /// From `theme.style.knobSkirt`; a knurled skirt is drawn only with a relief.
    public var skirtStyle: ThemeStyle.KnobSkirt
    /// From `theme.style.labels`.
    public var labels: ThemeStyle.Labels
    public var labelFont: Font
    /// The label chip's corner radius, from `theme.radius.s` (the radius tokens win over `style.corners`).
    public var chipRadius: CGFloat

    public init(
        skirt: Color, plainCap: Color, darkCap: Color, track: Color, tick: Color,
        indicator: Color, indicatorOnDark: Color, label: Color, chipText: Color, focus: Color,
        finish: KnobFinish = .flat, skirtStyle: ThemeStyle.KnobSkirt = .plain,
        labels: ThemeStyle.Labels = .caps, labelFont: Font = .system(size: 10, weight: .bold),
        chipRadius: CGFloat = 2
    ) {
        self.skirt = skirt
        self.plainCap = plainCap
        self.darkCap = darkCap
        self.track = track
        self.tick = tick
        self.indicator = indicator
        self.indicatorOnDark = indicatorOnDark
        self.label = label
        self.chipText = chipText
        self.focus = focus
        self.finish = finish
        self.skirtStyle = skirtStyle
        self.labels = labels
        self.labelFont = labelFont
        self.chipRadius = chipRadius
    }

    public init(theme: Theme) {
        self.init(
            skirt: theme.knob.skirt.color, plainCap: theme.knob.cap.color, darkCap: theme.surface.inset.color,
            track: theme.knob.track.color, tick: theme.knob.track.color, indicator: theme.knob.indicator.color,
            indicatorOnDark: theme.text.inverse.color, label: theme.text.secondary.color,
            chipText: theme.accent.onAccent.color, focus: theme.surface.focusRing.color,
            finish: theme.knobFinish, skirtStyle: theme.style.knobSkirt, labels: theme.style.labels,
            labelFont: themedLabelFont(theme), chipRadius: theme.radius.s)
    }
}

/// A fader's colours plus the theme's cap style and cap corner radius.
public struct FaderPalette: Sendable {
    public var well: Color
    public var scale: Color
    public var capLine: Color
    /// The focus ring around the cap (`surface.focusRing` in `init(theme:)`; required, like every colour slot).
    public var focus: Color
    /// From `theme.style.capStyle`.
    public var capStyle: ThemeStyle.CapStyle
    /// From `theme.radius.s` (the radius tokens win over `style.corners`, A2 ruling M2).
    public var capRadius: CGFloat
    /// The well's corner radius, from `theme.radius.s` (so square themes draw a square well).
    public var wellRadius: CGFloat
    public var scaleFont: Font

    public init(
        well: Color, scale: Color, capLine: Color, focus: Color, capStyle: ThemeStyle.CapStyle = .outlined,
        capRadius: CGFloat = 3, wellRadius: CGFloat = 2, scaleFont: Font = .system(size: 9)
    ) {
        self.well = well
        self.scale = scale
        self.capLine = capLine
        self.focus = focus
        self.capStyle = capStyle
        self.capRadius = capRadius
        self.wellRadius = wellRadius
        self.scaleFont = scaleFont
    }

    public init(theme: Theme) {
        self.init(
            well: theme.fader.well.color, scale: theme.fader.scale.color, capLine: theme.fader.capLine.color,
            focus: theme.surface.focusRing.color, capStyle: theme.style.capStyle, capRadius: theme.radius.s, wellRadius: theme.radius.s,
            scaleFont: themedNumberFont(theme, size: max(theme.type.caption.size - 1, 8)))
    }
}

/// A number box's colours plus its corner radius and font.
public struct NumberBoxPalette: Sendable {
    public var background: Color
    public var editingBackground: Color
    public var text: Color
    public var refused: Color
    public var focus: Color
    /// From `theme.radius.s` (the radius tokens win over `style.corners`, A2 ruling M2).
    public var cornerRadius: CGFloat
    public var font: Font

    public init(
        background: Color, editingBackground: Color, text: Color, refused: Color, focus: Color,
        cornerRadius: CGFloat = 3, font: Font = .system(size: 11).monospacedDigit()
    ) {
        self.background = background
        self.editingBackground = editingBackground
        self.text = text
        self.refused = refused
        self.focus = focus
        self.cornerRadius = cornerRadius
        self.font = font
    }

    public init(theme: Theme) {
        self.init(
            background: theme.surface.inset.color, editingBackground: theme.surface.raised.color,
            text: theme.text.primary.color, refused: theme.state.error.color, focus: theme.surface.focusRing.color,
            cornerRadius: theme.radius.s, font: themedNumberFont(theme, size: theme.type.label.size).monospacedDigit())
    }
}

/// The optional shading layer (bevel highlight and shadow, cap gradient). `.none` in
/// every theme whose relief tokens are clear; drawn only where they are not (Console).
public struct Relief: Equatable, Sendable {
    public var highlight: Color
    public var shadow: Color
    public var capTop: Color
    public var capBottom: Color
    private var clear: Bool

    public init(highlight: Color, shadow: Color, capTop: Color, capBottom: Color) {
        self.highlight = highlight
        self.shadow = shadow
        self.capTop = capTop
        self.capBottom = capBottom
        clear = [highlight, shadow, capTop, capBottom].allSatisfy { c in
            (NSColor(c).usingColorSpace(.sRGB)?.alphaComponent ?? 1) == 0
        }
    }

    public init(theme: Theme) {
        let r = theme.relief
        self.init(highlight: r.highlight.color, shadow: r.shadow.color, capTop: r.capTop.color, capBottom: r.capBottom.color)
        clear = [r.highlight, r.shadow, r.capTop, r.capBottom].allSatisfy { $0.fallbackComponents.alpha == 0 }
    }

    public static let none = Relief(highlight: .clear, shadow: .clear, capTop: .clear, capBottom: .clear)

    /// True when every colour is fully transparent: nothing to draw.
    public var isNone: Bool { clear }
}

/// The fonts behind `ThemeStyle.LegendFamily.technical`.
public enum LegendFont {
    /// The technical legend family: DIN Alternate, which macOS ships in
    /// /System/Library/Fonts/Supplemental (Bold only).
    public static let technicalFamily = "DIN Alternate"
    /// True when this Mac has the technical family; otherwise technical
    /// legends fall back to the system sans.
    public static let technicalInstalled = NSFontManager.shared.availableMembers(ofFontFamily: technicalFamily) != nil
}

/// A legend (a name, section legend, button or menu) in the theme's legend
/// family and label style, at `size` (the caption size by default) and
/// `weight`. The technical family has one weight, so `weight` applies only
/// to the system sans and serif.
public func themedLabelFont(_ theme: Theme, size: CGFloat? = nil, weight: Font.Weight = .bold) -> Font {
    let size = size ?? theme.type.caption.size
    let font: Font
    switch theme.style.legendFamily {
    case .technical where LegendFont.technicalInstalled:
        font = .custom(LegendFont.technicalFamily, fixedSize: size)
    case .serif:
        font = .system(size: size, weight: weight, design: .serif)
    case .system, .technical:
        font = .system(size: size, weight: weight, design: .default)
    }
    return theme.style.labels == .condensedCaps ? font.width(.condensed) : font
}

private func themedNumberFont(_ theme: Theme, size: CGFloat) -> Font {
    .system(size: size, design: theme.style.numberFamily == .serif ? .serif : .default)
}

extension ThemeStyle.Labels {
    /// `text` set in this label style.
    func apply(_ text: String) -> String {
        switch self {
        case .plain: return text
        case .lowercase: return text.lowercased()
        case .caps, .condensedCaps: return text.uppercased()
        }
    }
}
