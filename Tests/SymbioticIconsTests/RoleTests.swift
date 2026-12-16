// MIT licence: see LICENSE.
import AppKit
import Testing
@testable import SymbioticIcons

private struct OneRoleProvider: IconProvider {
    let role: IconRole
    let drawing: IconDrawing
    func drawing(for role: IconRole) -> IconDrawing? { role == self.role ? drawing : nil }
}

@Suite struct RoleTests {
    let plain = IconResolver(provider: nil)

    @Test func rolesAreTypedByTheirDottedID() {
        #expect(IconRole(rawValue: "transport.play") == .transportPlay)
        #expect(IconRole.modeLoop.rawValue == "mode.loop")
        #expect(IconRole.transportPlay.label == "Play")
        #expect(IconRole(rawValue: "transport.plya") == nil)
    }

    @Test(arguments: IconRole.allCases.filter { $0 != .brandLogo }.map(\.rawValue))
    func everyRoleDrawsItsStandardIconWithoutAProvider(id: String) throws {
        let role = try #require(IconRole(rawValue: id))
        let standard = try #require(role.standard)
        #expect(plain.resolve(role) == .drawing(standard.drawing))
        #expect(!role.label.isEmpty)
    }

    @Test func logoWithoutProviderIsTheWordmark() {
        #expect(IconRole.brandLogo.standard == nil)
        #expect(plain.resolve(.brandLogo) == .wordmark("SymbioticAudio"))
    }

    @Test func providerOverridesOnlyTheRolesItMaps() {
        let custom = IconDrawing(shapes: [IconShape(paint: .stroke, weight: 1, cap: .butt, join: .miter,
                                                    ops: [.move(2, 2), .line(22, 22)])])
        let resolver = IconResolver(provider: OneRoleProvider(role: .transportStop, drawing: custom))
        #expect(resolver.resolve(.transportStop) == .drawing(custom))
        #expect(resolver.resolve(.transportPlay) == .drawing(StandardIcon.play.drawing))
        #expect(resolver.resolve(.brandLogo) == .wordmark(Icons.wordmark))
    }

    @Test(arguments: StandardIcon.allCases.map(\.rawValue))
    func everyStandardIconHasInk(name: String) throws {
        let icon = try #require(StandardIcon(rawValue: name))
        #expect(!icon.drawing.shapes.isEmpty)
        let mask = IconBitmap.alpha(of: icon.drawing, size: 24, strokeWidth: 1.2)
        #expect(mask.contains { $0 > 128 })
    }

    @Test(arguments: [IconRole.viewLeftPane, .viewBottomPane, .viewRightPane, .viewMixer, .viewSplit, .viewEmpty,
                      .viewExpand, .viewCollapse, .settingsKeys, .settingsAudio, .settingsSurfaces,
                      .settingsAppearance, .statusInfo, .mixerEq])
    func sp7RolesDrawTheirStandardIcons(role: IconRole) throws {
        let image = NSImage.icon(role, size: 16, theme: .classicLight, resolver: plain)
        #expect(image.isTemplate)
        #expect(image.size == NSSize(width: 16, height: 16))
        let cg = try #require(image.cgImage(forProposedRect: nil, context: nil, hints: nil))
        #expect(IconBitmap.alpha(of: cg).contains { $0 > 128 })
    }

    @Test(arguments: [IconRole.trackAudio, .trackInstrument, .trackMidi, .toolModify, .appCoProducer,
                      .settingsEditing, .settingsRecording, .settingsAutomation, .settingsPlugins,
                      .recordOverdub, .recordReplace, .viewFollow, .monitorAuto, .monitorOff,
                      .transportLoopRange, .tempoInsert, .meterInsert, .editorExact, .laneBend,
                      .laneExpression, .laneKeyboard, .laneTracks, .viewOpenWindow, .viewFit, .listColumns,
                      .listInsert, .toolSelect, .sequenceNew, .mixerAddBus, .mixerInstruments,
                      .shapeStraight, .shapeCurved, .shapeFlat, .shapeFree, .shapeRandom, .shapeOscillator,
                      .curveStraight, .curveEaseIn, .curveEaseOut, .curveSCurve,
                      .waveSine, .waveSquare, .waveTriangle, .waveSaw, .toolSplit])
    func vizdawBriefRolesDrawTheirStandardIcons(role: IconRole) throws {
        let image = NSImage.icon(role, size: 16, theme: .classicLight, resolver: plain)
        #expect(image.isTemplate)
        let cg = try #require(image.cgImage(forProposedRect: nil, context: nil, hints: nil))
        #expect(IconBitmap.alpha(of: cg).contains { $0 > 128 })
    }
}
