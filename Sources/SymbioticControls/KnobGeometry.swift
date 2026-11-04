// MIT licence: see LICENSE.
import CoreGraphics
import SwiftUI

/// Knob geometry shared by the family (HANDOFF M7 request 1). Values are 0...1.
public enum KnobGeometry {
    /// The pointer angle for `value`: 0 is 225° (7:30), 1 is −45° (4:30), measured as
    /// degrees from 3 o'clock, counter-clockwise positive. Out-of-range values clamp.
    public static func angle(_ value: Double) -> Angle {
        .degrees(225 - ControlMetrics.sweep * clampUnit(value))
    }

    /// The filled part of the value arc, as values: from the origin (0, or 0.5 for a
    /// bipolar knob) to the value, lowest first.
    public static func arc(origin: Double, value: Double) -> (from: Double, to: Double) {
        let o = clampUnit(origin), v = clampUnit(value)
        return (min(o, v), max(o, v))
    }

    /// The skirt band: the ring between the cap and the skirt's edge.
    public static func band(diameter: CGFloat, size: KnobSize) -> CGFloat {
        (diameter - diameter * ControlMetrics.capRatio(size)) / 2
    }

    /// The indicator capsule's unrotated frame in the knob's own square (0...diameter),
    /// pointing at 12 o'clock: width max(2, 0.07 × d), height 0.42 × cap, its centre
    /// 0.25 × cap above the knob's centre. It is drawn rotated by 90° − `angle(value)`
    /// (clockwise on screen) about the knob's centre.
    public static func indicator(diameter: CGFloat, size: KnobSize, value: Double) -> CGRect {
        _ = value
        let cap = diameter * ControlMetrics.capRatio(size)
        let w = max(2, 0.07 * diameter), h = 0.42 * cap
        let cx = diameter / 2, cy = diameter / 2 - 0.25 * cap
        return CGRect(x: cx - w / 2, y: cy - h / 2, width: w, height: h)
    }
}
