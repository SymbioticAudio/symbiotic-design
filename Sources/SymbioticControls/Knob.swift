// MIT licence: see LICENSE.
import AppKit
import SwiftUI
import SymbioticTokens

/// A knob's per-parameter options (README "Controls"): the geometry is the family's, these
/// only switch layers on and off. A theme may turn the value arc off (Console's
/// function-coloured caps, R-G1b) by passing `arc: .off`.
public struct KnobStyle: Sendable, Hashable {
    public enum ArcPlacement: Sendable, Hashable { case off, skirtBand, outside }
    public enum CapEmphasis: Sendable, Hashable { case plain, accent, dark }
    public enum LabelStyle: Sendable, Hashable { case text, chip }

    public var size: KnobSize
    public var arc: ArcPlacement
    public var innerRing: Bool
    public var ticks: Bool
    public var cap: CapEmphasis
    public var label: LabelStyle

    public init(
        size: KnobSize, arc: ArcPlacement = .skirtBand, innerRing: Bool = false, ticks: Bool = false,
        cap: CapEmphasis = .plain, label: LabelStyle = .text
    ) {
        self.size = size
        self.arc = arc
        self.innerRing = innerRing
        self.ticks = ticks
        self.cap = cap
        self.label = label
    }
}

/// The family knob: skirt, track and value arc in the skirt band (or outside), optional
/// inner ring and ticks, cap, indicator. Flat unless the palette's finish is `.shaded`
/// and a relief is given. Drag up/down (⌥ fine), double-click to reset, arrow keys
/// (⇧ ×10) when focused, VoiceOver adjustable. No scroll wheel in 0.2.0.
public struct Knob: View {
    public var value: Double
    public var origin: Double
    public var arcColour: Color
    public var style: KnobStyle
    public var palette: KnobPalette
    public var relief: Relief
    public var label: String?
    public var chipFill: Color?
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

    public init(
        value: Double, origin: Double = 0, arcColour: Color, style: KnobStyle, palette: KnobPalette,
        relief: Relief = .none, label: String? = nil, chipFill: Color? = nil,
        accessibilityLabel: String, accessibilityValue: String, step: Double = 0.01,
        onBegin: @escaping () -> Void, onChange: @escaping (Double) -> Void, onEnd: @escaping () -> Void,
        onReset: (() -> Void)? = nil
    ) {
        self.value = value
        self.origin = origin
        self.arcColour = arcColour
        self.style = style
        self.palette = palette
        self.relief = relief
        self.label = label
        self.chipFill = chipFill
        self.accessibilityLabel = accessibilityLabel
        self.accessibilityValue = accessibilityValue
        self.step = step
        self.onBegin = onBegin
        self.onChange = onChange
        self.onEnd = onEnd
        self.onReset = onReset
    }

    public var body: some View {
        let drawing = KnobDrawing(
            value: clampUnit(value), origin: clampUnit(origin), arcColour: arcColour, style: style,
            palette: palette, relief: palette.finish == .shaded ? relief : .none, focused: focused)
        let side = drawing.side
        let hit = ControlMetrics.hitSize(.knob(style.size))
        VStack(spacing: 2) {
            Canvas { context, _ in drawing.draw(in: &context) }
                .frame(width: side, height: side)
                .frame(width: max(hit.width, side), height: max(hit.height, side))
                .contentShape(Rectangle())
                .gesture(dragGesture)
                .simultaneousGesture(TapGesture(count: 2).onEnded {
                    var m = gesture.wrappedValue
                    m.actions = actions
                    m.doubleTapped()
                    gesture.wrappedValue = m
                })
            if let label { labelView(label) }
        }
        .opacity(isEnabled ? 1 : 0.45)
        .onChange(of: dragActive.wrappedValue) { _, active in if !active { cancelDrag() } }
        .onChange(of: activeState) { _, state in if state != .key { cancelDrag() } }
        .onDisappear { cancelDrag() }
        .focusable()
        .focused($focused)
        .focusEffectDisabled()
        .onKeyPress(keys: [.upArrow, .downArrow, .leftArrow, .rightArrow]) { press in
            let up = press.key == .upArrow || press.key == .rightArrow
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

    private var dragGesture: some Gesture {
        DragGesture(minimumDistance: 2)
            .updating(dragActive) { _, active, _ in active = true }
            .onChanged { g in
                var m = gesture.wrappedValue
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

    @ViewBuilder private func labelView(_ text: String) -> some View {
        let shown = Text(palette.labels.apply(text)).font(palette.labelFont)
            .multilineTextAlignment(.center).lineLimit(2).fixedSize(horizontal: false, vertical: true)
        switch style.label {
        case .text:
            shown.foregroundStyle(palette.label)
        case .chip:
            shown.foregroundStyle(palette.chipText)
                .padding(.horizontal, 3)
                .background(RoundedRectangle(cornerRadius: palette.chipRadius).fill(chipFill ?? arcColour))
        }
    }
}

/// The knob's drawing, apart from its behaviour. Only `Sendable` values, so the
/// `Canvas` renderer captures nothing it should not.
struct KnobDrawing: Sendable {
    var value: Double
    var origin: Double
    var arcColour: Color
    var style: KnobStyle
    var palette: KnobPalette
    var relief: Relief
    var focused: Bool

    var diameter: CGFloat { ControlMetrics.knobDiameter(style.size) }
    var outsideRing: CGFloat { style.arc == .outside ? 0.07 * diameter : 0 }
    var tickBand: CGFloat { style.ticks ? 0.08 * diameter : 0 }
    /// Room around the skirt for the focus ring, an outside arc and ticks.
    var pad: CGFloat {
        3 + (style.arc == .outside ? outsideRing + 1 : 0) + (style.ticks ? tickBand + 1 : 0)
    }
    var side: CGFloat { diameter + 2 * pad }

    /// A point at `angle` (degrees, counter-clockwise from 3 o'clock) on a circle, in y-down coordinates.
    private func point(_ c: CGPoint, _ r: CGFloat, _ degrees: Double) -> CGPoint {
        let a = degrees * .pi / 180
        return CGPoint(x: c.x + r * CGFloat(cos(a)), y: c.y - r * CGFloat(sin(a)))
    }

    /// The arc from value `a` to value `b` along the sweep.
    private func arcPath(_ c: CGPoint, _ r: CGFloat, from a: Double, to b: Double) -> Path {
        var p = Path()
        let a0 = KnobGeometry.angle(a).degrees, a1 = KnobGeometry.angle(b).degrees
        let steps = max(2, Int(abs(a1 - a0) / 4) + 1)
        for i in 0...steps {
            let pt = point(c, r, a0 + (a1 - a0) * Double(i) / Double(steps))
            if i == 0 { p.move(to: pt) } else { p.addLine(to: pt) }
        }
        return p
    }

    private func circle(_ c: CGPoint, _ r: CGFloat) -> Path {
        Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r))
    }

    func draw(in ctx: inout GraphicsContext) {
        let d = diameter, c = CGPoint(x: side / 2, y: side / 2)
        let skirtR = d / 2
        let capR = d * ControlMetrics.capRatio(style.size) / 2
        let band = KnobGeometry.band(diameter: d, size: style.size)
        let shaded = !relief.isNone
        let filled = KnobGeometry.arc(origin: origin, value: value)

        // Ticks, outermost.
        if style.ticks {
            let n = style.size == .large ? 11 : 7
            let r0 = skirtR + 1 + (style.arc == .outside ? outsideRing + 1 : 0)
            for i in 0..<n {
                let deg = KnobGeometry.angle(Double(i) / Double(n - 1)).degrees
                var p = Path()
                p.move(to: point(c, r0, deg))
                p.addLine(to: point(c, r0 + tickBand, deg))
                ctx.stroke(p, with: .color(palette.tick), lineWidth: 1)
            }
        }
        // Outside arc.
        if style.arc == .outside {
            let r = skirtR + 1 + outsideRing / 2
            let s = StrokeStyle(lineWidth: outsideRing, lineCap: .butt)
            ctx.stroke(arcPath(c, r, from: 0, to: 1), with: .color(palette.track), style: s)
            if filled.to > filled.from {
                ctx.stroke(arcPath(c, r, from: filled.from, to: filled.to), with: .color(arcColour), style: s)
            }
        }
        // Skirt.
        let skirt = circle(c, skirtR)
        ctx.fill(skirt, with: .color(palette.skirt))
        if shaded {
            ctx.fill(skirt, with: .linearGradient(
                Gradient(colors: [relief.highlight, .clear, relief.shadow]),
                startPoint: CGPoint(x: c.x, y: c.y - skirtR), endPoint: CGPoint(x: c.x, y: c.y + skirtR)))
            if palette.skirtStyle == .knurled {
                let r0 = skirtR - band * 0.15
                for i in 0..<48 {
                    let deg = Double(i) * 7.5
                    var p = Path()
                    p.move(to: point(c, r0, deg))
                    p.addLine(to: point(c, skirtR - 0.25, deg))
                    ctx.stroke(p, with: .color(i.isMultiple(of: 2) ? relief.highlight : relief.shadow), lineWidth: 0.75)
                }
            }
        }
        // Track and value arc in the skirt band.
        if style.arc == .skirtBand {
            let r = capR + band / 2
            let s = StrokeStyle(lineWidth: 0.7 * band, lineCap: .butt)
            ctx.stroke(arcPath(c, r, from: 0, to: 1), with: .color(palette.track), style: s)
            if filled.to > filled.from {
                ctx.stroke(arcPath(c, r, from: filled.from, to: filled.to), with: .color(arcColour), style: s)
            }
        }
        if style.innerRing {
            ctx.stroke(circle(c, capR + 0.075 * band), with: .color(palette.track), lineWidth: max(0.5, 0.1 * band))
        }
        // Cap.
        let cap = circle(c, capR)
        let capFill: Color
        switch style.cap {
        case .plain: capFill = palette.plainCap
        case .accent: capFill = arcColour
        case .dark: capFill = palette.darkCap
        }
        ctx.fill(cap, with: .color(capFill))
        if shaded {
            ctx.fill(cap, with: .linearGradient(
                Gradient(colors: [relief.capTop, relief.capBottom]),
                startPoint: CGPoint(x: c.x, y: c.y - capR), endPoint: CGPoint(x: c.x, y: c.y + capR)))
            ctx.stroke(cap, with: .color(relief.shadow), lineWidth: 0.75)
        }
        // Indicator.
        var r = KnobGeometry.indicator(diameter: d, size: style.size, value: value)
        r = r.offsetBy(dx: pad, dy: pad)
        var turned = ctx
        turned.translateBy(x: c.x, y: c.y)
        turned.rotate(by: .degrees(90 - KnobGeometry.angle(value).degrees))
        turned.translateBy(x: -c.x, y: -c.y)
        turned.fill(Path(roundedRect: r, cornerRadius: r.width / 2),
                    with: .color(style.cap == .dark ? palette.indicatorOnDark : palette.indicator))
        // Focus ring: 2 pt around the whole knob.
        if focused {
            ctx.stroke(circle(c, skirtR + 2), with: .color(palette.focus), lineWidth: 2)
        }
    }
}
