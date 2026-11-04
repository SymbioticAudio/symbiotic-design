// MIT licence: see LICENSE.
import CoreGraphics
import SwiftUI
import Testing
@testable import SymbioticControls

@Suite struct GeometryTests {
    @Test func knobSizesAndCapsFollowTheHandoff() {
        #expect(ControlMetrics.knobDiameter(.small) == 28)
        #expect(ControlMetrics.knobDiameter(.medium) == 38)
        #expect(ControlMetrics.knobDiameter(.large) == 48)
        #expect(abs(ControlMetrics.capRatio(.small) - 0.618) < 0.001)
        #expect(abs(ControlMetrics.capRatio(.medium) - 0.618) < 0.001)
        #expect(abs(ControlMetrics.capRatio(.large) - 0.676) < 0.001)
    }

    @Test func theSweepRunsFromSevenThirtyToFourThirty() {
        #expect(ControlMetrics.sweep == 270)
        #expect(abs(KnobGeometry.angle(0).degrees - 225) < 1e-9)
        #expect(abs(KnobGeometry.angle(1).degrees - -45) < 1e-9)
        #expect(abs(KnobGeometry.angle(0.5).degrees - 90) < 1e-9)
    }

    @Test func aBipolarArcFillsFromItsOrigin() {
        #expect(KnobGeometry.arc(origin: 0.5, value: 0.2) == (0.2, 0.5))
        #expect(KnobGeometry.arc(origin: 0, value: 0.7) == (0, 0.7))
    }

    @Test func theIndicatorIsSizedFromTheCap() {
        let r = KnobGeometry.indicator(diameter: 48, size: .large, value: 0.3)
        #expect(abs(r.width - max(2, 0.07 * 48)) < 0.01)
        #expect(abs(r.height - 0.42 * 48 * 0.676) < 0.01)
        // Its centre sits 0.25 x cap above the knob's centre, before rotation.
        #expect(abs(r.midX - 24) < 0.01)
        #expect(abs(r.midY - (24 - 0.25 * 48 * ControlMetrics.capRatio(.large))) < 0.01)
        #expect(abs(KnobGeometry.band(diameter: 48, size: .large) - (48 - 48 * ControlMetrics.capRatio(.large)) / 2) < 1e-9)
    }

    @Test func aDragIsRelativeClampedAndFine() {
        #expect(abs(ControlDrag.value(start: 0.5, translation: -100, travel: 200, fine: false) - 1.0) < 1e-9)
        #expect(abs(ControlDrag.value(start: 0.5, translation: -100, travel: 200, fine: true) - 0.55) < 1e-9)
        #expect(ControlDrag.value(start: 0.5, translation: 1000, travel: 200, fine: false) == 0)
        #expect(ControlDrag.value(start: .nan, translation: 0, travel: 200, fine: false) == 0)
        #expect(ControlDrag.value(start: 0.5, translation: -10, travel: 0, fine: false) == 0.5)
    }

    /// 0.2.1: the cap draws 20 % smaller (29 x 42, was 36 x 52); its grab area stays 36 x 52.
    @Test func theFaderCapIsSmallerButItsGrabAreaIsNot() {
        #expect(ControlMetrics.faderCap == CGSize(width: 29, height: 42))
        #expect(ControlMetrics.drawnSize(.faderCap) == CGSize(width: 29, height: 42))
        #expect(ControlMetrics.faderCapHit == CGSize(width: 36, height: 52))
        let hit = ControlMetrics.hitSize(.faderCap)
        #expect(hit.width >= 36 && hit.height >= 52)
        #expect(hit == ControlMetrics.faderCapHit)
    }

    @Test func theFaderCapRoundTrips() {
        for i in 0...10 {
            let v = Double(i) / 10
            let c = FaderGeometry.capCentre(value: v, throwLength: 300)
            #expect(abs(FaderGeometry.value(capCentre: c, throwLength: 300) - v) < 1e-9)
        }
        #expect(FaderGeometry.capCentre(value: 0, throwLength: 300) == 0)
        #expect(FaderGeometry.capCentre(value: 2, throwLength: 300) == 300)
        #expect(FaderGeometry.capCentre(value: -1, throwLength: 300) == 0)
        #expect(FaderGeometry.value(capCentre: 400, throwLength: 300) == 1)
        #expect(FaderGeometry.value(capCentre: -5, throwLength: 300) == 0)
        #expect(FaderGeometry.value(capCentre: 5, throwLength: 0) == 0)
    }

    @Test func everyControlMeetsTheMinimumHit() {
        let kinds: [ControlMetrics.ControlKind] = [.knob(.small), .knob(.medium), .knob(.large), .faderCap, .numberBox, .toggle]
        for k in kinds {
            let hit = ControlMetrics.hitSize(k)
            let drawn = ControlMetrics.drawnSize(k)
            #expect(hit.width >= ControlMetrics.minimumHit && hit.height >= ControlMetrics.minimumHit, "\(k)")
            #expect(hit.width >= drawn.width && hit.height >= drawn.height, "\(k)")
        }
        #expect(ControlMetrics.drawnSize(.faderCap) == ControlMetrics.faderCap)
        #expect(ControlMetrics.drawnSize(.numberBox) == ControlMetrics.numberBox)
    }

    @Test func aFineToggleMidDragDoesNotJump() {
        var t = ControlDrag.Tracker(start: 0.5, travel: 200)
        let before = t.value(translation: -50, fine: false)
        #expect(abs(before - 0.75) < 1e-9)
        let after = t.value(translation: -50, fine: true)
        #expect(abs(after - before) < 1e-9)
        let further = t.value(translation: -70, fine: true)
        #expect(abs(further - (before + 20.0 / 200 / ControlMetrics.fineDivisor)) < 1e-9)
        // And back to coarse: still no jump, then full speed again.
        let coarse = t.value(translation: -70, fine: false)
        #expect(abs(coarse - further) < 1e-9)
        #expect(abs(t.value(translation: -90, fine: false) - (further + 0.1)) < 1e-9)
    }

    @Test func aCancelledDragStillEndsOnce() {
        // Review M3: a gesture cancelled mid-drag (view gone, window not key) must end the touch.
        final class Log { var begins = 0, ends = 0 }
        let log = Log()
        var m = ControlGestureModel(now: { 0 })
        m.actions = ControlGestureModel.Actions(
            start: { 0.5 }, onBegin: { log.begins += 1 }, onChange: { _ in }, onEnd: { log.ends += 1 }, onReset: nil)
        m.cancelled()
        #expect(log.ends == 0)
        m.changed(translation: -10, fine: false)
        m.cancelled()
        #expect(log.begins == 1 && log.ends == 1 && !m.isDragging)
        m.ended()
        m.cancelled()
        #expect(log.ends == 1)
    }

    @Test func aClickWithoutMovementSendsNoGesture() {
        final class Log { var begins = 0, changes = 0, ends = 0, resets = 0 }
        let log = Log()
        var clock = 100.0
        var m = ControlGestureModel(now: { clock })
        m.actions = ControlGestureModel.Actions(
            start: { 0.5 }, onBegin: { log.begins += 1 }, onChange: { _ in log.changes += 1 },
            onEnd: { log.ends += 1 }, onReset: { log.resets += 1 })
        // A press and release that never moves: no touch.
        m.changed(translation: 0, fine: false)
        m.ended()
        #expect(log.begins == 0 && log.ends == 0 && log.changes == 0)
        // A double tap after it resets, once (pre-flight I10).
        m.doubleTapped()
        #expect(log.resets == 1)
        // A drag, then a double tap at its release: no reset.
        m.changed(translation: -10, fine: false)
        m.doubleTapped()
        m.ended()
        m.doubleTapped()
        #expect(log.begins == 1 && log.ends == 1 && log.resets == 1)
        // A later double-click resets again.
        clock += 1
        m.doubleTapped()
        #expect(log.resets == 2)
        // ended() without a begin sends nothing.
        m.ended()
        #expect(log.ends == 1)
    }
}
