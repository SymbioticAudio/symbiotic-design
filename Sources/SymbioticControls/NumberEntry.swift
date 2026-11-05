// MIT licence: see LICENSE.
import Foundation

/// Typed-entry hygiene for number boxes. Text is refused, never cut (pre-flight I11):
/// a 300-digit paste must not become a valid 32-digit value.
public enum NumberEntry {
    public static let maxLength = 32

    /// The text trimmed of whitespace, with U+2212 MINUS SIGN as "-"; nil when it is
    /// longer than `maxLength` (in Unicode scalars) or holds any control character.
    public static func clean(_ s: String) -> String? {
        let trimmed = s.trimmingCharacters(in: .whitespacesAndNewlines).replacingOccurrences(of: "\u{2212}", with: "-")
        guard trimmed.unicodeScalars.count <= maxLength else { return nil }
        guard !trimmed.unicodeScalars.contains(where: { CharacterSet.controlCharacters.contains($0) }) else { return nil }
        return trimmed
    }
}

/// A number box's editing state, apart from its view (internal, for tests).
struct NumberBoxModel {
    /// The text shown when not editing: the caller's latest text.
    private(set) var shown: String
    private(set) var editing = false
    /// The text being typed.
    var draft = ""
    /// True after a refusal, until editing begins again.
    private(set) var refused = false
    private var fresh = false

    init(text: String) { shown = text }

    /// The caller's text changed (for example after a commit it accepted).
    mutating func update(text: String) { shown = text }

    mutating func begin() {
        editing = true
        refused = false
        draft = shown
        fresh = true
    }

    /// Typing replaces the whole text first (it opens selected), then appends.
    mutating func type(_ s: String) {
        guard editing else { return }
        draft = fresh ? s : draft + s
        fresh = false
    }

    mutating func paste(_ s: String) { type(s) }

    /// Ends editing. Text `NumberEntry.clean` refuses goes to `onRefuse`, not `commit`;
    /// either way the old text stays shown until the caller sends a new one.
    mutating func commit(_ commit: (String) -> Bool, onRefuse: (() -> Void)?) {
        guard editing else { return }
        editing = false
        fresh = false
        guard let text = NumberEntry.clean(draft) else {
            refused = true
            onRefuse?()
            return
        }
        refused = !commit(text)
    }

    /// How an edit ends.
    enum EndReason { case submit, escape, focusLost }

    /// What the field's focus becoming `focusNow` means: losing it ends the edit as
    /// `.focusLost`; gaining it is not an end.
    static func reason(focusNow: Bool) -> EndReason? { focusNow ? nil : .focusLost }

    /// Whether the box takes the keyboard back after an edit ended this way: after Return
    /// or Esc, not after losing focus (a blur must not pull focus back).
    static func refocusesBox(after reason: EndReason) -> Bool { reason != .focusLost }

    /// The one way the view ends an edit. Only Return commits; Esc and losing focus
    /// cancel, calling neither `commit` nor `onRefuse` (Ruling 4, since 0.2.1). Returns
    /// true only when an edit was open: after Return the field hides and loses focus, and
    /// that second end finds no edit, does nothing and returns false.
    @discardableResult
    mutating func end(_ reason: EndReason, commit: (String) -> Bool, onRefuse: (() -> Void)?) -> Bool {
        guard editing else { return false }
        switch reason {
        case .submit: self.commit(commit, onRefuse: onRefuse)
        case .escape, .focusLost: cancel()
        }
        return true
    }

    mutating func cancel() {
        editing = false
        fresh = false
        draft = shown
    }
}
