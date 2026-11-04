// MIT licence: see LICENSE.
import CoreGraphics

/// The three knob sizes of the family geometry (README "Controls").
public enum KnobSize: Sendable, Hashable, CaseIterable {
    case small, medium, large
}

/// The family's fixed control geometry, in points at 100 %. Identical in every app;
/// only colours (palettes) and the theme's finish vary.
public enum ControlMetrics {
    /// Skirt diameter: small 28, medium 38, large 48.
    public static func knobDiameter(_ s: KnobSize) -> CGFloat {
        switch s {
        case .small: return 28
        case .medium: return 38
        case .large: return 48
        }
    }

    /// Cap diameter as a part of the skirt: 10.5/17 for small and medium, 23/34 for large.
    public static func capRatio(_ s: KnobSize) -> CGFloat {
        switch s {
        case .small, .medium: return 10.5 / 17
        case .large: return 23.0 / 34.0
        }
    }

    /// The knob's sweep in degrees, 7:30 to 4:30.
    public static let sweep = 270.0
    /// A fader cap's drawn size.
    public static let faderCap = CGSize(width: 36, height: 52)
    /// A number box's drawn size.
    public static let numberBox = CGSize(width: 56, height: 22)
    /// The smallest hit target, in both directions, so every control is easy on a trackpad.
    public static let minimumHit: CGFloat = 24

    /// What a hit frame is for.
    public enum ControlKind: Sendable, Hashable {
        case knob(KnobSize)
        case faderCap
        case numberBox
        case toggle
    }

    /// The size a control draws at (a toggle draws as an 18-point square).
    public static func drawnSize(_ c: ControlKind) -> CGSize {
        switch c {
        case .knob(let s):
            let d = knobDiameter(s)
            return CGSize(width: d, height: d)
        case .faderCap: return faderCap
        case .numberBox: return numberBox
        case .toggle: return CGSize(width: 18, height: 18)
        }
    }

    /// The hit frame every view uses: the drawn size, grown to at least `minimumHit` each way.
    public static func hitSize(_ c: ControlKind) -> CGSize {
        let d = drawnSize(c)
        return CGSize(width: max(d.width, minimumHit), height: max(d.height, minimumHit))
    }

    /// Points of vertical drag that move a knob through its whole range.
    public static let dragTravel: CGFloat = 200
    /// With ⌥ held, a drag moves this many times slower.
    public static let fineDivisor = 10.0
}

/// Clamps to 0...1; NaN becomes 0.
@inline(__always)
func clampUnit(_ v: Double) -> Double {
    guard v.isFinite else { return v == .infinity ? 1 : 0 }
    return min(max(v, 0), 1)
}
