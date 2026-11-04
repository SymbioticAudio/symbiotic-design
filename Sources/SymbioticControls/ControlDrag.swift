// MIT licence: see LICENSE.
import CoreGraphics
import Foundation

/// Relative vertical drag: up raises the value, ⌥ makes it ten times finer.
public enum ControlDrag {
    /// `start` moved by a drag of `translation` points (SwiftUI's height: down is positive,
    /// so it is negated here), `travel` points for the whole range; clamped to 0...1.
    public static func value(start: Double, translation: CGFloat, travel: CGFloat, fine: Bool) -> Double {
        guard travel > 0, translation.isFinite else { return clampUnit(start) }
        let delta = Double(-translation / travel) / (fine ? ControlMetrics.fineDivisor : 1)
        return clampUnit(clampUnit(start) + delta)
    }

    /// One drag's state. When `fine` changes mid-drag it re-anchors (start = the current
    /// value, origin = the current translation), so toggling ⌥ never makes the value jump.
    public struct Tracker: Sendable {
        private var start: Double
        private var origin: CGFloat = 0
        private var fine: Bool?
        public let travel: CGFloat

        public init(start: Double, travel: CGFloat) {
            self.start = clampUnit(start)
            self.travel = travel
        }

        public mutating func value(translation: CGFloat, fine: Bool) -> Double {
            if let was = self.fine, was != fine {
                start = ControlDrag.value(start: start, translation: translation - origin, travel: travel, fine: was)
                origin = translation
            }
            self.fine = fine
            return ControlDrag.value(start: start, translation: translation - origin, travel: travel, fine: fine)
        }
    }
}

/// What a knob or fader does with its gestures, apart from drawing (HANDOFF (k)).
///
/// `onBegin` is sent on the first change that moves, `onEnd` only after a begin, and
/// `onReset` on a double tap only when no drag is under way or has just ended (the tap
/// that closes a drag is not a reset). A press without movement sends nothing, so a
/// double-click is never swallowed by a touch (pre-flight I10).
struct ControlGestureModel {
    struct Actions {
        var start: () -> Double
        var onBegin: () -> Void
        var onChange: (Double) -> Void
        var onEnd: () -> Void
        var onReset: (() -> Void)?
    }

    /// Seconds after a drag ends during which a double tap is taken as part of it.
    static let settle = 0.25

    var actions = Actions(start: { 0 }, onBegin: {}, onChange: { _ in }, onEnd: {}, onReset: nil)
    var travel: CGFloat
    private let now: () -> Double
    private var tracker: ControlDrag.Tracker?
    private var firstTranslation: CGFloat = 0
    private var lastEnd: Double?

    init(travel: CGFloat = ControlMetrics.dragTravel, now: @escaping () -> Double = { ProcessInfo.processInfo.systemUptime }) {
        self.travel = travel
        self.now = now
    }

    var isDragging: Bool { tracker != nil }

    mutating func changed(translation: CGFloat, fine: Bool) {
        if tracker == nil {
            guard translation != 0, translation.isFinite else { return }
            tracker = ControlDrag.Tracker(start: actions.start(), travel: travel)
            firstTranslation = translation
            actions.onBegin()
        }
        guard var t = tracker else { return }
        let v = t.value(translation: translation - firstTranslation, fine: fine)
        tracker = t
        actions.onChange(v)
    }

    mutating func ended() {
        guard tracker != nil else { return }
        tracker = nil
        lastEnd = now()
        actions.onEnd()
    }

    /// The gesture was cancelled or its view went away mid-drag (SwiftUI then never calls
    /// `onEnded`): ends a drag under way, once, so a host's touch is always released.
    mutating func cancelled() { ended() }

    mutating func doubleTapped() {
        guard tracker == nil else { return }
        if let e = lastEnd, now() - e < Self.settle { return }
        actions.onReset?()
    }
}
