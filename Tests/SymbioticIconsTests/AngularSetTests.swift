// MIT licence: see LICENSE.
import AppKit
import SwiftUI
import Testing
import SymbioticTokens
@testable import SymbioticIcons

private struct OneRoleProvider: IconProvider {
    let role: IconRole
    let drawing: IconDrawing
    func drawing(for role: IconRole) -> IconDrawing? { role == self.role ? drawing : nil }
}

/// 0.2.1: the angular set, chosen per call with `IconSet`.
@Suite struct AngularSetTests {
    let plain = IconResolver(provider: nil)

    /// The owner's mapping (2026-11-04). settingsRecording shares transport.record's icon.
    static let mapping: [IconRole: AngularIcon] = [
        .statusFault: .fault, .statusFaultIndicator: .faultIndicator, .editRemove: .remove,
        .viewZoomIn: .zoomIn, .viewZoomOut: .zoomOut, .inputAudio: .audio, .editorPianoRoll: .pianoRoll,
        .transportRecord: .record, .recordArm: .armed, .transportRecording: .recording,
        .settingsKeys: .settingsKeys, .settingsAudio: .settingsAudio, .transportPlay: .play, .transportStop: .stop,
        .transportRewind: .rewind, .transportFastForward: .fastForward, .transportReturnToZero: .returnToZero,
    ]

    @Test func theRolesMapToTheApprovedAngularIcons() {
        let mapped = Dictionary(uniqueKeysWithValues: IconRole.allCases.compactMap { r in r.angular.map { (r, $0) } })
        #expect(mapped == Self.mapping)
        #expect(Set(mapped.values) == Set(AngularIcon.allCases))
    }

    @Test func theTwoNewRolesExist() {
        #expect(IconRole(rawValue: "transport.recording") == .transportRecording)
        #expect(IconRole(rawValue: "status.fault-indicator") == .statusFaultIndicator)
        #expect(IconRole.transportRecording.standard == .record)
        #expect(IconRole.statusFaultIndicator.standard == .statusDot)
        #expect(IconRole.transportRecording.label == "Recording")
        #expect(IconRole.statusFaultIndicator.label == "Fault indicator")
    }

    @Test(arguments: IconRole.allCases.map(\.rawValue))
    func angularDrawsTheAngularIconOrFallsBackToTheDefault(id: String) throws {
        let role = try #require(IconRole(rawValue: id))
        #expect(plain.resolve(role) == plain.resolve(role, set: .standard))
        if let angular = role.angular {
            #expect(plain.resolve(role, set: .angular) == .drawing(angular.drawing))
        } else {
            #expect(plain.resolve(role, set: .angular) == plain.resolve(role))
        }
    }

    @Test func standardKeepsTheBrandGlyphAndAngularWinsWhereItHasAnIcon() {
        let brand = IconDrawing(shapes: [IconShape(paint: .stroke, weight: 1, cap: .butt, join: .miter,
                                                   ops: [.move(2, 2), .line(22, 22)])])
        let pianoRoll = IconResolver(provider: OneRoleProvider(role: .editorPianoRoll, drawing: brand))
        #expect(pianoRoll.resolve(.editorPianoRoll) == .drawing(brand))
        #expect(pianoRoll.resolve(.editorPianoRoll, set: .standard) == .drawing(brand))
        #expect(pianoRoll.resolve(.editorPianoRoll, set: .angular) == .drawing(AngularIcon.pianoRoll.drawing))
        // No angular icon: the default, which is the brand glyph when registered.
        let loop = IconResolver(provider: OneRoleProvider(role: .modeLoop, drawing: brand))
        #expect(loop.resolve(.modeLoop, set: .angular) == .drawing(brand))
        #expect(plain.resolve(.brandLogo, set: .angular) == .wordmark(Icons.wordmark))
    }

    @Test(arguments: AngularIcon.allCases.map(\.rawValue))
    func everyAngularIconHasInk(name: String) throws {
        let icon = try #require(AngularIcon(rawValue: name))
        #expect(!icon.drawing.shapes.isEmpty)
        #expect(IconBitmap.alpha(of: icon.drawing, size: 24, strokeWidth: 1.2).contains { $0 > 128 })
    }

    /// The diamond in `recording` is see-through, not painted: a template image tints only the disc.
    @Test func recordingHasATrueCutout() throws {
        let size = 48
        let mask = IconBitmap.alpha(of: AngularIcon.recording.drawing, size: size, strokeWidth: 2.4)
        func alpha(_ x: Int, _ y: Int) -> UInt8 { mask[y * size + x] }
        #expect(alpha(24, 24) == 0, "the diamond's centre is painted")
        #expect(alpha(26, 25) == 0, "inside the diamond is painted")
        #expect(alpha(24, 12) == 255, "the disc above the diamond is not filled")
        #expect(alpha(33, 33) == 255, "the disc is not filled")

        let image = NSImage.icon(.transportRecording, size: 48, theme: .classicLight, set: .angular, resolver: plain)
        #expect(image.isTemplate)
        let cg = try #require(image.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let imageMask = IconBitmap.alpha(of: cg)
        let side = cg.width
        #expect(imageMask[(side / 2) * side + side / 2] == 0)
        #expect(imageMask[(side / 4) * side + side / 2] > 250)
    }

    @Test func nsImageTakesTheSet() throws {
        let angular = NSImage.icon(.transportStop, size: 16, theme: .classicLight, set: .angular, resolver: plain)
        let standard = NSImage.icon(.transportStop, size: 16, theme: .classicLight, resolver: plain)
        #expect(angular.isTemplate && standard.isTemplate)
        #expect(angular.accessibilityDescription == "Stop")
        let a = try #require(angular.cgImage(forProposedRect: nil, context: nil, hints: nil))
        let s = try #require(standard.cgImage(forProposedRect: nil, context: nil, hints: nil))
        #expect(IconBitmap.alpha(of: a) != IconBitmap.alpha(of: s))
    }

    @Test func theTransportJumpsDrawAngular() throws {
        for role in [IconRole.transportRewind, .transportFastForward, .transportReturnToZero] {
            let angular = NSImage.icon(role, size: 16, theme: .classicLight, set: .angular, resolver: plain)
            let standard = NSImage.icon(role, size: 16, theme: .classicLight, set: .standard, resolver: plain)
            let a = try #require(angular.cgImage(forProposedRect: nil, context: nil, hints: nil))
            let s = try #require(standard.cgImage(forProposedRect: nil, context: nil, hints: nil))
            let mask = IconBitmap.alpha(of: a)
            #expect(mask.contains { $0 > 128 }, "\(role) is blank")
            #expect(mask != IconBitmap.alpha(of: s), "\(role) draws as the standard icon")
        }
    }

    /// Existing call sites compile unchanged; the set is an extra, defaulted argument.
    @MainActor @Test func theSwiftUIViewTakesTheSet() throws {
        _ = Icon(.transportPlay)
        _ = Icon(.transportPlay, size: 16)
        _ = Icon(.transportPlay, size: 16, resolver: plain)
        _ = NSImage.icon(.transportPlay, size: 16, theme: .classicLight)
        let view = Icon(.transportRecording, size: 48, set: .angular, resolver: plain)
            .foregroundStyle(Color.black)
            .symbioticTheme(.classicLight)
        let renderer = ImageRenderer(content: view)
        renderer.scale = 1
        let image = try #require(renderer.cgImage)
        let mask = IconBitmap.alpha(of: image)
        #expect(mask[(image.height / 2) * image.width + image.width / 2] == 0)
        #expect(mask[(image.height / 4) * image.width + image.width / 2] > 250)
        _ = Icon(.transportPlay, size: 16, set: .angular)
        #expect(IconSet.allCases == [.standard, .angular])
    }
}
