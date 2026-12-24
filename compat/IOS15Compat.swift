// IOS15Compat.swift
// Capa de compatibilidad iOS 15 para el retroport de BitChord.
// Sustitutos reales o degradaciones visuales de APIs SwiftUI iOS 16+.
// Este archivo se copia a App/BitChord/ durante el build (grupo sincronizado).

import SwiftUI
import UIKit

// MARK: - Tipos marcador para modificadores sin equivalente en iOS 15

struct CompatPresentationDetent: Hashable {
    static let medium = CompatPresentationDetent()
    static let large = CompatPresentationDetent()
    static func height(_ height: CGFloat) -> CompatPresentationDetent { CompatPresentationDetent() }
    static func fraction(_ fraction: CGFloat) -> CompatPresentationDetent { CompatPresentationDetent() }
}

enum CompatVisibility { case visible, hidden, automatic }

struct CompatSymbolEffect {
    struct VariableColor { var iterative: CompatSymbolEffect { CompatSymbolEffect() } }
    static var variableColor: VariableColor { VariableColor() }
    static var pulse: CompatSymbolEffect { CompatSymbolEffect() }
    static var bounce: CompatSymbolEffect { CompatSymbolEffect() }
    static var appear: CompatSymbolEffect { CompatSymbolEffect() }
    static var disappear: CompatSymbolEffect { CompatSymbolEffect() }
    struct Options {
        static var repeating: Options { Options() }
        static var nonRepeating: Options { Options() }
        func speed(_ speed: Double) -> Options { self }
        func repeat(_ count: Int) -> Options { self }
    }
}

struct CompatContentTransition {
    static func symbolEffect(_ effect: CompatSymbolEffect.Replace) -> CompatContentTransition { CompatContentTransition() }
    static func numericText(value: Double) -> CompatContentTransition { CompatContentTransition() }
    static var numericText: CompatContentTransition { CompatContentTransition() }
    static var opacity: CompatContentTransition { CompatContentTransition() }
    static var identity: CompatContentTransition { CompatContentTransition() }
    static var interpolate: CompatContentTransition { CompatContentTransition() }
}

extension CompatSymbolEffect {
    struct Replace {
        static var replace: Replace { Replace() }
        static var downUp: Replace { Replace() }
        static var upUp: Replace { Replace() }
        static var offUp: Replace { Replace() }
    }
}

enum CompatScrollDismissesKeyboard { case immediately, interactively, never, automatic }
enum CompatScrollBounceBehavior { case automatic, always, basedOnSize }
enum CompatContentMarginPlacement { case scrollContent, scrollIndicators }
struct CompatScrollTargetBehavior {
    static var viewAligned: CompatScrollTargetBehavior { CompatScrollTargetBehavior() }
    static var paging: CompatScrollTargetBehavior { CompatScrollTargetBehavior() }
}
enum CompatSensoryFeedback { case selection, success, warning, error, impact, increase, decrease, start, stop, alignment, levelChange }

// MARK: - Modificadores degradados (visuales) o equivalentes

extension View {
    // Sheets en iOS 15: altura completa estándar. Se pierde el detent medio.
    func presentationDetents(_ detents: Set<CompatPresentationDetent>) -> some View { self }
    func presentationDragIndicator(_ visibility: CompatVisibility) -> some View { self }
    func presentationCornerRadius(_ radius: CGFloat) -> some View { self }
    func presentationBackground(_ style: Material) -> some View { self }
    func presentationBackground(_ color: Color) -> some View { self }
    func presentationBackground(_ style: AnyShapeStyle) -> some View { self }
    func presentationBackgroundInteraction(_ interaction: CompatPresentationBackgroundInteraction) -> some View { self }
    func presentationCompactAdaptation(_ adaptation: CompatPresentationAdaptation) -> some View { self }

    func scrollContentBackground(_ visibility: CompatVisibility) -> some View { self }
    func scrollIndicators(_ visibility: CompatVisibility) -> some View { self }
    func scrollIndicators(_ visibility: CompatVisibility, axes: Axis.Set) -> some View { self }
    func scrollClipDisabled(_ disabled: Bool = true) -> some View { self }
    func scrollDismissesKeyboard(_ mode: CompatScrollDismissesKeyboard) -> some View { self }
    func scrollBounceBehavior(_ behavior: CompatScrollBounceBehavior) -> some View { self }
    func scrollBounceBehavior(_ behavior: CompatScrollBounceBehavior, axes: Axis.Set) -> some View { self }
    func scrollTargetBehavior(_ behavior: CompatScrollTargetBehavior) -> some View { self }
    func defaultScrollAnchor(_ anchor: UnitPoint) -> some View { self }

    func contentMargins(_ edges: Edge.Set, _ length: CGFloat?, for placement: CompatContentMarginPlacement) -> some View { self }
    func contentMargins(_ length: CGFloat, for placement: CompatContentMarginPlacement) -> some View { self }

    func toolbarBackground(_ visibility: CompatVisibility, for bars: ToolbarPlacement...) -> some View { self }
    func toolbarBackground(_ style: Material, for bars: ToolbarPlacement...) -> some View { self }
    func toolbarColorScheme(_ colorScheme: ColorScheme?, for bars: ToolbarPlacement...) -> some View { self }

    func symbolEffect(_ effect: CompatSymbolEffect, options: CompatSymbolEffect.Options = .nonRepeating, isActive: Bool = true) -> some View { self }
    func symbolEffect(_ effect: CompatSymbolEffect, options: CompatSymbolEffect.Options = .nonRepeating, value: some Equatable) -> some View { self }
    func contentTransition(_ transition: CompatContentTransition) -> some View { self }

    func listRowSpacing(_ spacing: CGFloat) -> some View { self }
    func listSectionSpacing(_ spacing: CGFloat) -> some View { self }
    func listSectionSpacing(_ spacing: CompatListSectionSpacing) -> some View { self }

    // sensoryFeedback: equivalente real con generadores UIKit al cambiar el trigger.
    func sensoryFeedback<T: Equatable>(_ feedback: CompatSensoryFeedback, trigger: T) -> some View {
        self.onChange(of: trigger) { _ in
            switch feedback {
            case .selection, .alignment, .levelChange, .increase, .decrease:
                UISelectionFeedbackGenerator().selectionChanged()
            case .success:
                UINotificationFeedbackGenerator().notificationOccurred(.success)
            case .warning:
                UINotificationFeedbackGenerator().notificationOccurred(.warning)
            case .error:
                UINotificationFeedbackGenerator().notificationOccurred(.error)
            case .impact, .start, .stop:
                UIImpactFeedbackGenerator(style: .light).impactOccurred()
            }
        }
    }
}

enum CompatPresentationBackgroundInteraction { case automatic, enabled, disabled }
enum CompatPresentationAdaptation { case automatic, none, popover, sheet, fullScreenCover }
enum CompatListSectionSpacing { case `default`, compact }

// MARK: - onGeometryChange (iOS 16) sobre GeometryReader + PreferenceKey

private struct CompatGeometryKey<Value: Equatable>: PreferenceKey {
    static var defaultValue: Value? { nil }
    static func reduce(value: inout Value?, nextValue: () -> Value?) {
        if let next = nextValue() { value = next }
    }
}

extension View {
    func onGeometryChange<Value: Equatable>(
        for type: Value.Type,
        of transform: @escaping (GeometryProxy) -> Value,
        action: @escaping (Value) -> Void
    ) -> some View {
        self.background(
            GeometryReader { proxy in
                Color.clear.preference(key: CompatGeometryKey<Value>.self, value: transform(proxy))
            }
        )
        .onPreferenceChange(CompatGeometryKey<Value>.self) { value in
            if let value { action(value) }
        }
    }

    // Forma con closure final: onGeometryChange(for:of:) { valor in ... }
    func onGeometryChange<Value: Equatable>(
        for type: Value.Type,
        of transform: @escaping (GeometryProxy) -> Value,
        _ action: @escaping (Value) -> Void
    ) -> some View {
        onGeometryChange(for: type, of: transform, action: action)
    }
}

// MARK: - ShareLink (iOS 16) sobre UIActivityViewController

struct CompatShareLink<Label: View>: View {
    let items: [Any]
    let subject: String?
    let label: () -> Label
    @State private var presented = false

    init(items: [Any], subject: String? = nil, @ViewBuilder label: @escaping () -> Label) {
        self.items = items
        self.subject = subject
        self.label = label
    }

    var body: some View {
        Button { presented = true } label: { label() }
            .sheet(isPresented: $presented) {
                CompatActivityView(items: items, subject: subject)
            }
    }
}

struct CompatActivityView: UIViewControllerRepresentable {
    let items: [Any]
    let subject: String?

    func makeUIViewController(context: Context) -> UIActivityViewController {
        let controller = UIActivityViewController(activityItems: items, applicationActivities: nil)
        if let subject {
            controller.setValue(subject, forKey: "subject")
        }
        return controller
    }

    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}

// MARK: - Más modificadores iOS 16+

extension View {
    func presentationCompactAdaptation(
        horizontal: CompatPresentationAdaptation,
        vertical: CompatPresentationAdaptation
    ) -> some View { self }

    func scrollTargetLayout(isEnabled: Bool = true) -> some View { self }

    // safeAreaPadding con EdgeInsets: equivalente real con padding.
    func safeAreaPadding(_ insets: EdgeInsets) -> some View { self.padding(insets) }
    func safeAreaPadding(_ edges: Edge.Set = .all, _ length: CGFloat? = nil) -> some View {
        self.padding(edges, length ?? 16)
    }

    // containerRelativeFrame: aproximación con GeometryReader sobre el espacio ofrecido.
    func containerRelativeFrame(
        _ axes: Axis.Set,
        alignment: Alignment = .center,
        _ transform: @escaping (CGFloat, Axis) -> CGFloat
    ) -> some View {
        self.background(
            GeometryReader { proxy in
                Color.clear
                    .preference(
                        key: CompatGeometryKey<CGFloat>.self,
                        value: axes.contains(.horizontal) ? proxy.size.width : proxy.size.height
                    )
            }
        )
        .modifier(CompatContainerRelativeFrame(axes: axes, alignment: alignment, transform: transform))
    }

}

private struct CompatContainerRelativeFrame: ViewModifier {
    let axes: Axis.Set
    let alignment: Alignment
    let transform: (CGFloat, Axis) -> CGFloat
    @State private var measured: CGFloat = 0

    func body(content: Content) -> some View {
        content
            .frame(
                width: axes.contains(.horizontal) && measured > 0
                    ? transform(measured, .horizontal) : nil,
                height: axes.contains(.vertical) && measured > 0
                    ? transform(measured, .vertical) : nil,
                alignment: alignment
            )
            .onPreferenceChange(CompatGeometryKey<CGFloat>.self) { value in
                if let value, value > 0 { measured = value }
            }
    }
}

// MARK: - onChange iOS 17 (sin parámetros / con initial:)

extension View {
    func onChange<Value: Equatable>(of value: Value, perform action: @escaping () -> Void) -> some View {
        self.onChange(of: value) { _ in action() }
    }

    func onChange<Value: Equatable>(
        of value: Value,
        initial: Bool,
        perform action: @escaping () -> Void
    ) -> some View {
        self.onChange(of: value) { _ in action() }
            .onAppear { if initial { action() } }
    }

    func onChange<Value: Equatable>(
        of value: Value,
        initial: Bool,
        perform action: @escaping (Value, Value) -> Void
    ) -> some View {
        self.modifier(CompatOnChangeInitial(value: value, initial: initial, action: action))
    }
}

private struct CompatOnChangeInitial<Value: Equatable>: ViewModifier {
    let value: Value
    let initial: Bool
    let action: (Value, Value) -> Void
    @State private var previous: Value?

    func body(content: Content) -> some View {
        content
            .onAppear {
                if initial { action(value, value) }
                previous = value
            }
            .onChange(of: value) { newValue in
                action(previous ?? newValue, newValue)
                previous = newValue
            }
    }
}

// MARK: - Animaciones iOS 17

extension Animation {
    static func bcSnappy(duration: Double = 0.35) -> Animation {
        .spring(response: duration, dampingFraction: 0.85)
    }
    static var bcSnappy: Animation { bcSnappy() }
    static func bcSmooth(duration: Double = 0.45) -> Animation {
        .spring(response: duration, dampingFraction: 1.0)
    }
    static var bcSmooth: Animation { bcSmooth() }
    static func bcSpring(duration: Double, bounce: Double = 0) -> Animation {
        .spring(response: duration, dampingFraction: max(0.5, 1.0 - bounce))
    }
}

// MARK: - ContentUnavailableView (iOS 17) y LabeledContent (iOS 16)

struct CompatContentUnavailableView<Label: View, Description: View, Actions: View>: View {
    let label: () -> Label
    let description: () -> Description
    let actions: () -> Actions

    init(
        @ViewBuilder label: @escaping () -> Label,
        @ViewBuilder description: @escaping () -> Description = { EmptyView() },
        @ViewBuilder actions: @escaping () -> Actions = { EmptyView() }
    ) {
        self.label = label
        self.description = description
        self.actions = actions
    }

    var body: some View {
        VStack(spacing: 12) {
            label()
                .font(.title3.weight(.semibold))
            description()
                .font(.subheadline)
                .foregroundColor(.secondary)
                .multilineTextAlignment(.center)
            actions()
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

struct CompatLabeledContent: View {
    let title: String
    let value: String
    init(_ title: String, value: String) {
        self.title = title
        self.value = value
    }
    var body: some View {
        HStack {
            Text(title)
            Spacer()
            Text(value).foregroundColor(.secondary)
        }
    }
}

// MARK: - AnyLayout (iOS 16) mínimo: pila vertical u horizontal

struct CompatAnyLayout {
    enum Kind { case vertical, horizontal }
    let kind: Kind
    let alignment: Alignment
    let spacing: CGFloat?

    static func vertical(alignment: HorizontalAlignment = .center, spacing: CGFloat? = nil) -> CompatAnyLayout {
        CompatAnyLayout(kind: .vertical, alignment: Alignment(horizontal: alignment, vertical: .center), spacing: spacing)
    }
    static func horizontal(alignment: VerticalAlignment = .center, spacing: CGFloat? = nil) -> CompatAnyLayout {
        CompatAnyLayout(kind: .horizontal, alignment: Alignment(horizontal: .center, vertical: alignment), spacing: spacing)
    }

    func callAsFunction<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        Group {
            if kind == .vertical {
                VStack(alignment: alignment.horizontal, spacing: spacing) { content() }
            } else {
                HStack(alignment: alignment.vertical, spacing: spacing) { content() }
            }
        }
    }
}

// MARK: - GeometryProxy.safeAreaInsets (iOS 17)

extension GeometryProxy {
    var compatSafeAreaInsets: EdgeInsets {
        let window = UIApplication.shared.windows.first { $0.isKeyWindow }
            ?? UIApplication.shared.windows.first
        guard let insets = window?.safeAreaInsets else { return EdgeInsets() }
        return EdgeInsets(top: insets.top, leading: insets.left, bottom: insets.bottom, trailing: insets.right)
    }
}
