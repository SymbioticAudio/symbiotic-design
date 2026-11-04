// MIT licence: see LICENSE.
import CoreGraphics

/// Fader throw geometry. Positions are measured up from the bottom of the throw.
public enum FaderGeometry {
    /// The cap centre for `value` (clamped to 0...1): 0 at the bottom, `throwLength` at the top.
    public static func capCentre(value: Double, throwLength: CGFloat) -> CGFloat {
        CGFloat(clampUnit(value)) * max(throwLength, 0)
    }

    /// The value for a cap centre, clamped to 0...1; 0 for an empty throw.
    public static func value(capCentre: CGFloat, throwLength: CGFloat) -> Double {
        guard throwLength > 0 else { return 0 }
        return clampUnit(Double(capCentre / throwLength))
    }
}
