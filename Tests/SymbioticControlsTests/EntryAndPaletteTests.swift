// MIT licence: see LICENSE.
import SwiftUI
import Testing
import SymbioticTokens
@testable import SymbioticControls

@Suite struct EntryAndPaletteTests {
    @Test func numberEntryCleansAndRefuses() {
        #expect(NumberEntry.maxLength == 32)
        #expect(NumberEntry.clean("  \u{2212}4.2 dB ") == "-4.2 dB")
        #expect(NumberEntry.clean(String(repeating: "1", count: 32)) == String(repeating: "1", count: 32))
        #expect(NumberEntry.clean(String(repeating: "1", count: 33)) == nil)
        #expect(NumberEntry.clean("4\u{0}2") == nil)
        #expect(NumberEntry.clean("4\u{7}2") == nil)
        #expect(NumberEntry.clean("") == "")
    }

    @Test func palettesComeFromTheTheme() {
        #expect(KnobPalette(theme: .console).skirt == Theme.console.knob.skirt.color)
        #expect(KnobPalette(theme: .console).darkCap == Theme.console.surface.inset.color)
        #expect(KnobPalette(theme: .console).skirtStyle == .knurled)
        #expect(FaderPalette(theme: .flat).well == Theme.flat.fader.well.color)
        #expect(FaderPalette(theme: .console).capStyle == .ridged)
        #expect(NumberBoxPalette(theme: .flat).cornerRadius == Theme.flat.radius.s)
    }

    @Test func cornerRadiiComeFromTheRadiusTokens() {
        // Review M5: Flat's square corners draw square chips and wells too.
        #expect(KnobPalette(theme: .flat).chipRadius == 0 && FaderPalette(theme: .flat).wellRadius == 0)
        for t in Theme.all {
            #expect(KnobPalette(theme: t).chipRadius == t.radius.s, "\(t.id)")
            #expect(FaderPalette(theme: t).wellRadius == t.radius.s, "\(t.id)")
        }
    }

    @Test func reliefIsNoneOutsideConsole() {
        for t in Theme.all {
            #expect(Relief(theme: t).isNone == (t.knobFinish == .flat && t.id != "console"), "\(t.id)")
            #expect(KnobPalette(theme: t).finish == t.knobFinish, "\(t.id)")
        }
        #expect(Relief.none.isNone)
        #expect(Relief(theme: .console) != .none)
    }

    @Test func aNumberBoxRefusalKeepsTheOldText() {
        var m = NumberBoxModel(text: "0.0 dB")
        m.begin()
        #expect(m.editing)
        m.type("abc")
        var passed: [String] = []
        m.commit({ passed.append($0); return false }, onRefuse: nil)
        #expect(passed == ["abc"])
        #expect(m.shown == "0.0 dB" && m.editing == false)
        m.begin()
        m.type("-3")
        m.commit({ passed.append($0); return true }, onRefuse: nil)
        m.update(text: "-3.0 dB")
        #expect(passed == ["abc", "-3"])
        #expect(m.shown == "-3.0 dB" && !m.editing)
    }

    @Test func escapeCancelsEditing() {
        var m = NumberBoxModel(text: "0.0 dB")
        m.begin()
        m.type("1")
        m.cancel()
        var called = false
        m.commit({ _ in called = true; return true }, onRefuse: nil)  // nothing to commit once cancelled
        #expect(m.shown == "0.0 dB" && !m.editing && !called)
    }

    /// Ruling 4 (VizDAW final review I2): losing focus cancels like Esc; only Return commits.
    @Test(arguments: ["-6", "abc", String(repeating: "9", count: 300)])
    func losingFocusAfterTypingCancels(typed: String) {
        var m = NumberBoxModel(text: "0.0 dB")
        m.begin()
        m.type(typed)
        var commits = 0
        var refusals = 0
        m.end(.focusLost, commit: { _ in commits += 1; return true }, onRefuse: { refusals += 1 })
        #expect(commits == 0 && refusals == 0)
        #expect(!m.editing && !m.refused)
        #expect(m.shown == "0.0 dB" && m.draft == "0.0 dB")
        // The next edit starts from the old text, as after Esc.
        m.begin()
        #expect(m.draft == "0.0 dB")
    }

    @Test func returnStillCommitsAndEscapeStillCancels() {
        var m = NumberBoxModel(text: "0.0 dB")
        var passed: [String] = []
        m.begin()
        m.type("-6")
        m.end(.submit, commit: { passed.append($0); return true }, onRefuse: nil)
        #expect(passed == ["-6"] && !m.editing)
        // The field going away after Return is a focus loss too: it must not undo or repeat the commit.
        m.end(.focusLost, commit: { passed.append($0); return true }, onRefuse: nil)
        #expect(passed == ["-6"])
        m.begin()
        m.type("-9")
        m.end(.escape, commit: { passed.append($0); return true }, onRefuse: nil)
        #expect(passed == ["-6"] && !m.editing && m.draft == m.shown)
    }

    @Test func aLongPasteIsRefusedNotCut() {
        var m = NumberBoxModel(text: "0.0 dB")
        m.begin()
        m.paste(String(repeating: "9", count: 300))
        var called = false
        var refusals = 0
        m.commit({ _ in called = true; return true }, onRefuse: { refusals += 1 })
        #expect(!called && refusals == 1)
        #expect(m.shown == "0.0 dB" && !m.editing && m.refused)
        m.begin()
        #expect(!m.refused)
    }
}
