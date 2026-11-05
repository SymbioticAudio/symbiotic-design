// MIT licence: see LICENSE.
import SwiftUI
import SymbioticTokens

/// A typed-value box. Click (or press Return or Space when focused) to edit; Return
/// commits; Esc or leaving the field cancels and shows the old text (since 0.2.1). After Return or
/// Esc the box takes the keyboard back; after leaving the field it does not (since 0.2.2). The
/// text goes through `NumberEntry.clean` first: refused text never reaches `commit`
/// (`onRefuse` is called instead), and nothing is ever cut to fit. If `commit` returns
/// false the old text stays.
public struct NumberBox: View {
    public var text: String
    public var accessibilityLabel: String
    public var palette: NumberBoxPalette
    public var commit: (String) -> Bool
    public var onRefuse: (() -> Void)?

    private var model: State<NumberBoxModel>
    @FocusState private var fieldFocused: Bool
    @FocusState private var boxFocused: Bool
    @Environment(\.isEnabled) private var isEnabled

    public init(
        text: String, accessibilityLabel: String, palette: NumberBoxPalette,
        commit: @escaping (String) -> Bool, onRefuse: (() -> Void)? = nil
    ) {
        self.text = text
        self.accessibilityLabel = accessibilityLabel
        self.palette = palette
        self.commit = commit
        self.onRefuse = onRefuse
        model = State(initialValue: NumberBoxModel(text: text))
    }

    public var body: some View {
        let size = ControlMetrics.numberBox
        let hit = ControlMetrics.hitSize(.numberBox)
        let m = model.wrappedValue
        let shape = RoundedRectangle(cornerRadius: palette.cornerRadius)
        ZStack {
            shape.fill(m.editing ? palette.editingBackground : palette.background)
            if m.editing {
                TextField("", text: Binding(get: { model.wrappedValue.draft }, set: { model.wrappedValue.draft = $0 }))
                    .textFieldStyle(.plain)
                    .font(palette.font)
                    .foregroundStyle(palette.text)
                    .multilineTextAlignment(.center)
                    .focused($fieldFocused)
                    .onAppear { fieldFocused = true }
                    .onSubmit { end(.submit) }
                    .onExitCommand { end(.escape) }
                    .onChange(of: fieldFocused) { _, now in if let r = NumberBoxModel.reason(focusNow: now) { end(r) } }
                    .padding(.horizontal, 3)
            } else {
                Text(text)
                    .font(palette.font)
                    .foregroundStyle(palette.text)
                    .lineLimit(1)
                    .fixedSize()
            }
            if m.refused || (boxFocused && !m.editing) {
                shape.strokeBorder(m.refused ? palette.refused : palette.focus, lineWidth: m.refused ? 1 : 2)
            }
        }
        .frame(width: size.width, height: size.height)
        .frame(minWidth: hit.width, minHeight: hit.height)
        .contentShape(Rectangle())
        .opacity(isEnabled ? 1 : 0.45)
        .onTapGesture { begin() }
        .focusable(!m.editing)
        .focused($boxFocused)
        .focusEffectDisabled()
        .onKeyPress(keys: [.return, .space]) { _ in
            guard !model.wrappedValue.editing else { return .ignored }
            begin()
            return .handled
        }
        .onChange(of: text) { _, now in model.wrappedValue.update(text: now) }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text(accessibilityLabel))
        .accessibilityValue(Text(text))
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { begin() }
    }

    private func begin() {
        guard isEnabled, !model.wrappedValue.editing else { return }
        var m = model.wrappedValue
        m.update(text: text)
        m.begin()
        model.wrappedValue = m
    }

    private func end(_ reason: NumberBoxModel.EndReason) {
        var m = model.wrappedValue
        let wasOpen = m.end(reason, commit: commit, onRefuse: onRefuse)
        model.wrappedValue = m
        if wasOpen { boxFocused = NumberBoxModel.refocusesBox(after: reason) }
    }
}
