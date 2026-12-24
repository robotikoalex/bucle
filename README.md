# BitChord para iPadOS 15 (retroport)

Este repo no contiene el código de BitChord: contiene el workflow de GitHub
Actions y los codemods que retroportan
[maanya145/BitChord-iOS](https://github.com/maanya145/BitChord-iOS)
(GPL, cliente de YouTube Music) desde iOS 17 a **iPadOS 15**, para un
iPad mini 4 (A8, 2 GB RAM) con TrollStore/Dopamine.

En cada push, Actions:

1. Clona el upstream fijado (`c6affaf`).
2. Aplica `tools/backport_ios15.py` + la capa `compat/IOS15Compat.swift`.
3. Compila Release sin firmar con Xcode 27 (deployment target 15.0).
4. Publica una Release con el IPA ad-hoc (si compila) y el log de errores.

## Qué se adapta

- **Observation → [Perception](https://github.com/pointfreeco/swift-perception)**
  (`@Perceptible`, `@Perception.Bindable`, `WithPerceptionTracking` en cada
  `body`, `withPerceptionTracking`, `PerceptionRegistrar`).
- **Navegación**: `NavigationStack(path:)` → `NavigationView` con niveles
  encadenados según el path del router; `navigationDestination` → enlaces
  programáticos ocultos.
- **SwiftUI iOS 16+**: `presentationDetents` (sheet completa), `ShareLink`
  (share sheet clásico), `onGeometryChange` (GeometryReader + PreferenceKey),
  `onChange` de 2 parámetros / `initial:`, `symbolEffect`,
  `contentTransition`, `scrollContentBackground`, `toolbarBackground`,
  `sensoryFeedback` (háptica real con UIKit), `containerRelativeFrame`,
  `safeAreaPadding`, etc.
- **App Intents / App Shortcuts**: fuera (iOS 16/17). Siri sigue por SiriKit.
- **Extensiones** (widget/share): fuera en la primera fase; el widget se
  reintroducirá adaptado (sin botones interactivos ni pantalla de bloqueo).

El resultado se instala con TrollStore. No está verificado en hardware hasta
probarlo en el iPad.

<!-- run 2 murió sin runner (internal server error); este commit relanza el build. -->

<!-- run 5 murió sin runner macOS (capacidad); este commit relanza el build. -->
<!-- run 6 tampoco consiguió runner macOS; relanzando. -->
