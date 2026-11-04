// MIT licence: see LICENSE.
import AppKit
import SwiftUI
import SymbioticTokens

/// A scale mark beside a fader: `position` is a value (0...1) on the throw.
public struct FaderMark: Equatable, Sendable {
    public var position: Double
    public var label: String

    public init(position: Double, label: String) {
        self.position = position
        self.label = label
    }
}

/// The family fader: a well, scale marks and labels on the left, and a cap in the
/// caller's colour (by function, never by strip colour) drawn in the theme's cap style.
/// Drag up/down anywhere on it (the cap follows the pointer, ⌥ fine), double-click to
/// reset, arrow keys (⇧ ×10) when focused, VoiceOver adjustable. No scroll wheel in 0.2.0.
public struct Fader: View {
    public var value: Double
    public var throwLength: CGFloat
    public var cap: Color
    public var palette: FaderPalette
    public var relief: Relief
    public var marks: [FaderMark]
    public var accessibilityLabel: String
    public var accessibilityValue: String
    public var step: Double
    public var onBegin: () -> Void
    public var onChange: (Double) -> Void
    public var onEnd: () -> Void
    public var onReset: (() -> Void)?

    private var gesture = State(initialValue: ControlGestureModel())
    /// True while the drag gesture is live; SwiftUI resets it on end and on cancel.
    private var dragActive = GestureState(initialValue: false)
    @Environment(\.controlActiveState) private var activeState
    @FocusState private var focused: Bool
    @Environment(\.isEnabled) private var isEnabled

    /// Width of the scale label column, left of the cap column.
    static let scaleWidth: CGFloat = 24

    public init(
        value: Double, throwLength: CGFloat, cap: Color, palette: FaderPalette, relief: Relief = .none,
        marks: [FaderMark], accessibilityLabel: String, accessibilityValue: String, step: Double = 0.01,
        onBegin: @escaping () -> Void, onChange: @escaping (Double) -> Void, onEnd: @escaping () -> Void,
        onReset: (() -> Void)? = nil
    ) {
        self.value = value
        self.throwLength = throwLength
        self.cap = cap
        self.palette = palette
        self.relief = relief
        self.marks = marks
        self.accessibilityLabel = accessibilityLabel
        self.accessibilityValue = accessibilityValue
        self.step = step
        self.onBegin = onBegin
        self.onChange = onChange
        self.onEnd = onEnd
        self.onReset = onReset
    }

    public var body: some View {
        let throwLength = max(self.throwLength, 0)
        let capSize = ControlMetrics.faderCap
        let hit = ControlMetrics.hitSize(.faderCap)
        let capColumn = max(hit.width, capSize.width)
        let height = throwLength + capSize.height
        let drawing = FaderDrawing(
            value: clampUnit(value), throwLength: throwLength, cap: cap, palette: palette, relief: relief,
            marks: marks.map { clampUnit($0.position) }, focused: focused, capColumn: capColumn)
        HStack(spacing: 0) {
            ZStack(alignment: .topLeading) {
                Color.clear
                ForEach(Array(marks.enumerated()), id: \.offset) { _, mark in
                    Text(mark.label)
                        .font(palette.scaleFont)
                        .foregroundStyle(palette.scale)
                        .fixedSize()
                        .frame(width: Self.scaleWidth - 2, alignment: .trailing)
                        .position(x: (Self.scaleWidth - 2) / 2, y: drawing.y(clampUnit(mark.position)))
                }
            }
            .frame(width: Self.scaleWidth, height: height)
            .accessibilityHidden(true)
            Canvas { context, _ in drawing.draw(in: &context) }
                .frame(width: capColumn, height: height)
                .contentShape(Rectangle())
                .gesture(dragGesture(travel: throwLength))
                .simultaneousGesture(TapGesture(count: 2).onEnded {
                    var m = gesture.wrappedValue
                    m.actions = actions
                    m.doubleTapped()
                    gesture.wrappedValue = m
                })
        }
        .opacity(isEnabled ? 1 : 0.45)
        .onChange(of: dragActive.wrappedValue) { _, active in if !active { cancelDrag() } }
        .onChange(of: activeState) { _, state in if state != .key { cancelDrag() } }
        .onDisappear { cancelDrag() }
        .focusable()
        .focused($focused)
        .focusEffectDisabled()
        .onKeyPress(keys: [.upArrow, .downArrow]) { press in
            let up = press.key == .upArrow
            nudge(by: (up ? step : -step) * (press.modifiers.contains(.shift) ? 10 : 1))
            return .handled
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text(accessibilityLabel))
        .accessibilityValue(Text(accessibilityValue))
        .accessibilityAdjustableAction { direction in
            switch direction {
            case .increment: nudge(by: step)
            case .decrement: nudge(by: -step)
            @unknown default: break
            }
        }
    }

    private var actions: ControlGestureModel.Actions {
        let v = value
        return .init(start: { v }, onBegin: onBegin, onChange: onChange, onEnd: onEnd, onReset: onReset)
    }

    private func dragGesture(travel: CGFloat) -> some Gesture {
        DragGesture(minimumDistance: 2)
            .updating(dragActive) { _, active, _ in active = true }
            .onChanged { g in
                var m = gesture.wrappedValue
                m.travel = max(travel, 1)
                m.actions = actions
                m.changed(translation: g.translation.height, fine: NSEvent.modifierFlags.contains(.option))
                gesture.wrappedValue = m
            }
            .onEnded { _ in
                var m = gesture.wrappedValue
                m.actions = actions
                m.ended()
                gesture.wrappedValue = m
            }
    }

    /// Ends a drag SwiftUI cancelled without `onEnded` (review M3); a no-op otherwise.
    private func cancelDrag() {
        guard gesture.wrappedValue.isDragging else { return }
        var m = gesture.wrappedValue
        m.actions = actions
        m.cancelled()
        gesture.wrappedValue = m
    }

    private func nudge(by delta: Double) {
        onBegin()
        onChange(clampUnit(clampUnit(value) + delta))
        onEnd()
    }
}

/// The fader's drawing, apart from its behaviour.
struct FaderDrawing: Sendable {
    var value: Double
    var throwLength: CGFloat
    var cap: Color
    var palette: FaderPalette
    var relief: Relief
    var marks: [Double]
    var focused: Bool
    var capColumn: CGFloat

    /// The y (down from the top) of a value's cap centre.
    func y(_ v: Double) -> CGFloat {
        ControlMetrics.faderCap.height / 2 + throwLength - FaderGeometry.capCentre(value: v, throwLength: throwLength)
    }

    func draw(in ctx: inout GraphicsContext) {
        let capSize = ControlMetrics.faderCap
        let cx = capColumn / 2
        let shaded = !relief.isNone
        // Well.
        let well = CGRect(x: cx - 2, y: capSize.height / 2 - 2, width: 4, height: throwLength + 4)
        ctx.fill(Path(roundedRect: well, cornerRadius: palette.wellRadius), with: .color(palette.well))
        // Scale ticks either side of the well.
        for m in marks {
            let y = y(m)
            var p = Path()
            p.move(to: CGPoint(x: cx - 10, y: y)); p.addLine(to: CGPoint(x: cx - 5, y: y))
            p.move(to: CGPoint(x: cx + 5, y: y)); p.addLine(to: CGPoint(x: cx + 10, y: y))
            ctx.stroke(p, with: .color(palette.scale), lineWidth: 1)
        }
        // Cap.
        let rect = CGRect(x: cx - capSize.width / 2, y: y(value) - capSize.height / 2,
                          width: capSize.width, height: capSize.height)
        let body = Path(roundedRect: rect, cornerRadius: palette.capRadius)
        if shaded && palette.capStyle != .flush {
            var shadow = ctx
            shadow.translateBy(x: 0, y: 1.5)
            shadow.fill(body, with: .color(relief.shadow))
        }
        ctx.fill(body, with: .color(cap))
        if shaded {
            ctx.fill(body, with: .linearGradient(
                Gradient(colors: [relief.capTop, relief.capBottom]),
                startPoint: CGPoint(x: rect.midX, y: rect.minY), endPoint: CGPoint(x: rect.midX, y: rect.maxY)))
        }
        switch palette.capStyle {
        case .outlined:
            ctx.stroke(body, with: .color(palette.capLine.opacity(0.6)), lineWidth: 1)
        case .flush:
            break
        case .ridged:
            for i in 1...4 {
                for sign in [-1.0, 1.0] {
                    let y = rect.midY + CGFloat(sign) * CGFloat(i) * rect.height / 11
                    var p = Path()
                    p.move(to: CGPoint(x: rect.minX + 4, y: y)); p.addLine(to: CGPoint(x: rect.maxX - 4, y: y))
                    ctx.stroke(p, with: .color(shaded ? relief.shadow : palette.capLine.opacity(0.4)), lineWidth: 1)
                    if shaded {
                        var h = Path()
                        h.move(to: CGPoint(x: rect.minX + 4, y: y + 1)); h.addLine(to: CGPoint(x: rect.maxX - 4, y: y + 1))
                        ctx.stroke(h, with: .color(relief.highlight), lineWidth: 0.75)
                    }
                }
            }
        }
        // The value line across the cap.
        var line = Path()
        line.move(to: CGPoint(x: rect.minX + 2, y: rect.midY)); line.addLine(to: CGPoint(x: rect.maxX - 2, y: rect.midY))
        ctx.stroke(line, with: .color(palette.capLine), lineWidth: 2)
        if focused {
            ctx.stroke(Path(roundedRect: rect.insetBy(dx: -2, dy: -2), cornerRadius: palette.capRadius + 2),
                       with: .color(palette.focus), lineWidth: 2)
        }
    }
}
