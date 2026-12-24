#!/usr/bin/env python3
"""Retroporta BitChord iOS (deployment 17) a iOS 15.

Uso: backport_ios15.py <upstream-dir> <compat-dir>
Transforma el árbol clonado in situ. Idempotente en lo posible.
"""
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve()
COMPAT = pathlib.Path(sys.argv[2]).resolve()
stats = {}


def bump(key, n=1):
    stats[key] = stats.get(key, 0) + n


def read(p):
    return p.read_text(errors="replace")


def write(p, s):
    p.write_text(s)


# ---------------------------------------------------------------- pbxproj
def patch_pbxproj():
    p = ROOT / "App/BitChord.xcodeproj/project.pbxproj"
    s = read(p)
    s, n = re.subn(r"IPHONEOS_DEPLOYMENT_TARGET = 17\.0;", "IPHONEOS_DEPLOYMENT_TARGET = 15.0;", s)
    bump("pbxproj deployment", n)
    # Quitar dependencias de extensiones y fase Embed del target app (fase 1).
    for dep in ("BC000000000000000000001F", "BC000000000000000000004A"):
        s, n = re.subn(rf"\n\t\t\t\t{dep} /\* PBXTargetDependency \*/,", "", s)
        bump("pbxproj ext dep removed", n)
    s, n = re.subn(r"\n\t\t\t\tBC0000000000000000000017 /\* Embed Foundation Extensions \*/,", "", s)
    bump("pbxproj embed removed", n)
    # Perception como paquete remoto del target app.
    if "swift-perception" not in s:
        s = s.replace(
            "\t\t\tpackageReferences = (\n\t\t\t\tBC000000000000000000000B /* XCLocalSwiftPackageReference \"../BitChordKit\" */,\n\t\t\t);",
            "\t\t\tpackageReferences = (\n\t\t\t\tBC000000000000000000000B /* XCLocalSwiftPackageReference \"../BitChordKit\" */,\n"
            "\t\t\t\tBC0000000000000000000060 /* XCRemoteSwiftPackageReference \"swift-perception\" */,\n\t\t\t);",
        )
        s = s.replace(
            "\t\t\tpackageProductDependencies = (\n\t\t\t\tBC000000000000000000000C /* BitChordKit */,\n\t\t\t);",
            "\t\t\tpackageProductDependencies = (\n\t\t\t\tBC000000000000000000000C /* BitChordKit */,\n"
            "\t\t\t\tBC0000000000000000000061 /* Perception */,\n\t\t\t);",
            1,
        )
        s = s.replace(
            "/* Begin XCSwiftPackageProductDependency section */",
            "/* Begin XCRemoteSwiftPackageReference section */\n"
            "\t\tBC0000000000000000000060 /* XCRemoteSwiftPackageReference \"swift-perception\" */ = {\n"
            "\t\t\tisa = XCRemoteSwiftPackageReference;\n"
            "\t\t\trepositoryURL = \"https://github.com/pointfreeco/swift-perception\";\n"
            "\t\t\trequirement = {\n"
            "\t\t\t\tkind = exactVersion;\n"
            "\t\t\t\tversion = 2.0.12;\n"
            "\t\t\t};\n"
            "\t\t};\n"
            "/* End XCRemoteSwiftPackageReference section */\n\n"
            "/* Begin XCSwiftPackageProductDependency section */",
        )
        s = s.replace(
            "\t\tBC000000000000000000000C /* BitChordKit */ = {\n\t\t\tisa = XCSwiftPackageProductDependency;\n\t\t\tproductName = BitChordKit;\n\t\t};",
            "\t\tBC000000000000000000000C /* BitChordKit */ = {\n\t\t\tisa = XCSwiftPackageProductDependency;\n\t\t\tproductName = BitChordKit;\n\t\t};\n"
            "\t\tBC0000000000000000000061 /* Perception */ = {\n\t\t\tisa = XCSwiftPackageProductDependency;\n"
            "\t\t\tpackage = BC0000000000000000000060 /* XCRemoteSwiftPackageReference \"swift-perception\" */;\n"
            "\t\t\tproductName = Perception;\n\t\t};",
        )
        # PBXBuildFile para Perception en la fase Frameworks del target app.
        # Localiza el build file de BitChordKit y añade el nuestro junto a él.
        m = re.search(r"(\t\tBC[0-9A-F]+ /\* BitChordKit in Frameworks \*/ = \{[^}]*\};)", s)
        if m and "Perception in Frameworks" not in s:
            s = s.replace(
                m.group(1),
                m.group(1)
                + "\n\t\tBC0000000000000000000062 /* Perception in Frameworks */ = {isa = PBXBuildFile; productRef = BC0000000000000000000061 /* Perception */; };",
            )
            bf_id = re.match(r"\t\t(BC[0-9A-F]+)", m.group(1)).group(1)
            s = s.replace(
                f"\t\t\t\t{bf_id} /* BitChordKit in Frameworks */,",
                f"\t\t\t\t{bf_id} /* BitChordKit in Frameworks */,\n\t\t\t\tBC0000000000000000000062 /* Perception in Frameworks */,",
                1,
            )
        bump("pbxproj perception added")
    write(p, s)


# ---------------------------------------------------------------- Package.swift
PERCEPTION_MODULES = [
    "BitChordCore", "InnerTube", "PlaybackQueue", "AudioCache", "PlaybackPolicy",
    "Playback", "Lyrics", "Downloads", "Sources", "ListenTogether", "Theming",
]


def patch_package():
    p = ROOT / "BitChordKit/Package.swift"
    s = read(p)
    s = s.replace("platforms: [.iOS(.v17), .macOS(.v14)]", "platforms: [.iOS(.v15), .macOS(.v12)]")
    if "swift-perception" not in s:
        s = s.replace(
            '        .package(url: "https://github.com/amosavian/AMSMB2.git", from: "4.0.0"),',
            '        .package(url: "https://github.com/amosavian/AMSMB2.git", from: "4.0.0"),\n'
            '        .package(url: "https://github.com/pointfreeco/swift-perception", exact: "2.0.12"),',
        )
        # Añade Perception a los módulos que usan Observation: se suma a la
        # lista de dependencias de cada tupla en `modules`.
        for mod in PERCEPTION_MODULES:
            pattern = re.compile(r'(\("' + mod + r'", \[)([^\]]*)(\]\))')

            def repl(m):
                deps = m.group(2).strip()
                add = '.product(name: "Perception", package: "swift-perception")'
                if "Perception" in deps:
                    return m.group(0)
                new = f"{deps}, {add}" if deps else add
                return f"{m.group(1)}{new}{m.group(3)}"

            s, n = pattern.subn(repl, s, count=1)
            bump(f"package perception {mod}", n)
    write(p, s)


# ---------------------------------------------------------------- utilidades Swift
def balanced(s, start):
    """start apunta a '{'; devuelve índice tras la '}' que lo cierra.
    Respeta strings básicos e interpolaciones de forma aproximada."""
    depth = 0
    i = start
    in_str = False
    esc = False
    while i < len(s):
        c = s[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return len(s)


def wrap_bodies(s):
    """Cada `var body: some View { INNER }` pasa a:
        var body: some View { WithPerceptionTracking { ios15TrackedBodyN } }
        private var ios15TrackedBodyN: some View { INNER }
    Así el cuerpo original (sentencias, @Bindable locales, returns) no cambia."""
    out = []
    pos = 0
    counter = 0
    for m in re.finditer(r"var body: some View \{", s):
        if m.start() < pos:
            continue
        brace = m.end() - 1
        end = balanced(s, brace)
        inner = s[brace + 1 : end - 1]
        if "WithPerceptionTracking" in inner[:120]:
            continue
        counter += 1
        name = f"ios15TrackedBody{counter}"
        out.append(s[pos : m.start()])
        out.append(
            f"var body: some View {{ WithPerceptionTracking {{ {name} }} }}\n"
            f"    private var {name}: some View {{"
        )
        out.append(inner)
        out.append("}")
        pos = end
        bump("body wrapped")
    out.append(s[pos:])
    return "".join(out)


def ensure_import(s, module):
    if re.search(rf"(?m)^import {module}\b", s):
        return s
    # Inserta tras el último import inicial.
    imports = list(re.finditer(r"(?m)^import [A-Za-z0-9_.]+.*$", s))
    if imports:
        at = imports[-1].end()
        return s[:at] + f"\nimport {module}" + s[at:]
    return f"import {module}\n" + s


# ---------------------------------------------------------------- transforms
def transform_swift(path, s):
    orig = s
    rel = str(path.relative_to(ROOT))

    # Observation -> Perception
    s, n = re.subn(r"(?m)^import Observation$", "import Perception", s)
    bump("import Perception", n)
    s, n = re.subn(r"@Observable\b", "@Perceptible", s)
    bump("@Perceptible", n)
    s, n = re.subn(r"@ObservationIgnored\b", "@PerceptionIgnored", s)
    bump("@PerceptionIgnored", n)
    s, n = re.subn(r"@Bindable\b", "@Perception.Bindable", s)
    bump("@Perception.Bindable", n)
    s, n = re.subn(r"\bwithObservationTracking\b", "withPerceptionTracking", s)
    bump("withPerceptionTracking", n)
    s, n = re.subn(r"\bObservationRegistrar\b", "PerceptionRegistrar", s)
    bump("PerceptionRegistrar", n)
    s, n = re.subn(r"(:\s*(?:[A-Za-z0-9_.]+,\s*)*)Observable\b", r"\1Perceptible", s)
    bump(": Perceptible", n)
    s, n = re.subn(r"\bObservable\s*&\s*", "Perceptible & ", s)
    s, n = re.subn(r"&\s*Observable\b", "& Perceptible", s)

    # onChange de dos parámetros (iOS 17) -> uno (iOS 14+)
    # .onChange(of: X) { _, nuevo in  /  { viejo, nuevo in
    def on_change_repl(m):
        return f"{m.group(1)} {{ {m.group(3)} in"

    s, n = re.subn(
        r"(\.onChange\(of:\s*[^)]*(?:\([^)]*\)[^)]*)*\))\s*\{\s*([A-Za-z_][A-Za-z0-9_]*|_)\s*,\s*([A-Za-z_][A-Za-z0-9_]*)\s+in",
        on_change_repl,
        s,
    )
    bump("onChange 1 param", n)


    # Duration / ContinuousClock (iOS 16) -> TimeInterval + CompatClock
    s, n = re.subn(r"\bContinuousClock\.now\b", "CompatClock.now", s); bump("CompatClock.now", n)
    s, n = re.subn(r"\bContinuousClock\.Instant\b", "TimeInterval", s); bump("Instant->TimeInterval", n)
    s, n = re.subn(r"\bSuspendingClock\.now\b", "CompatClock.now", s)
    s, n = re.subn(r"(:\s*)Duration\b", r"\1TimeInterval", s); bump("Duration type", n)
    s, n = re.subn(r"(->\s*)Duration\b", r"\1TimeInterval", s)
    s, n = re.subn(r"\[Duration\]", "[TimeInterval]", s)
    s, n = re.subn(r"\bDuration\.zero\b", "0", s)
    # Literales .seconds(x) / .milliseconds(x) de Duration (no DetailText.seconds),
    # con paréntesis anidados a cualquier profundidad: escáner balanceado.
    s = transform_duration_literals(s)

    # Foundation iOS 16
    s = transform_appending_path(s)
    s, n = re.subn(r"\.path\(percentEncoded:", ".compatPath(percentEncoded:", s); bump("path percentEncoded", n)
    s, n = re.subn(r"\.host\(percentEncoded:", ".compatHost(percentEncoded:", s); bump("host percentEncoded", n)
    s, n = re.subn(r"\.host\(\)", ".compatHost()", s); bump("host()", n)
    # Instant.duration(to: .now) -> resta de instantes TimeInterval.
    s, n = re.subn(r"([A-Za-z_][A-Za-z0-9_.]*)\.duration\(to:\s*\.now\)", r"(CompatClock.now - \1)", s); bump("duration(to: .now)", n)
    s, n = re.subn(r"([A-Za-z_][A-Za-z0-9_.]*)\.duration\(to:\s*CompatClock\.now\)", r"(CompatClock.now - \1)", s)
    s, n = re.subn(r"\bTimeZone\.gmt\b", "TimeZone(secondsFromGMT: 0)!", s)
    # Directorios estáticos de URL (iOS 16) -> shims FileManager.
    for name in ("applicationSupportDirectory", "cachesDirectory", "documentsDirectory", "temporaryDirectory"):
        s, n = re.subn(rf"\bURL\.{name}\b", f"URL.compat{name[0].upper()}{name[1:]}", s)
        bump(f"URL.{name}", n)
    s, n = re.subn(r"Locale\.Language\(identifier:\s*([^)]+)\)\.characterDirection", r"Locale(identifier: \1).characterDirection", s)
    # Locale.Language + languageCode?.identifier se resuelve en el sitio concreto si aparece.

    # SwiftUI suelto iOS 16/17
    s, n = re.subn(r"\.topBarTrailing\b", ".navigationBarTrailing", s); bump("topBarTrailing", n)
    s, n = re.subn(r"\.topBarLeading\b", ".navigationBarLeading", s)
    s, n = re.subn(r"\.coordinateSpace\(\.named\(([^)]+)\)\)", r".coordinateSpace(name: \1)", s); bump("coordinateSpace named", n)
    s, n = re.subn(r"\.safeAreaInsets\b", ".compatSafeAreaInsets", s); bump("safeAreaInsets", n)
    s, n = re.subn(r"\bContentUnavailableView\b", "CompatContentUnavailableView", s); bump("ContentUnavailableView", n)
    s, n = re.subn(r"\bLabeledContent\(", "CompatLabeledContent(", s)
    s, n = re.subn(r"\.snappy\b", ".bcSnappy", s); bump("snappy", n)
    s, n = re.subn(r"\.smooth\b", ".bcSmooth", s)
    s, n = re.subn(r"\.spring\(duration:", ".bcSpring(duration:", s); bump("spring duration", n)
    s, n = re.subn(r"AnyLayout\(VStackLayout\(alignment:\s*\.([a-z]+),\s*spacing:\s*([0-9.]+)\)\)", r"CompatAnyLayout.vertical(alignment: .\1, spacing: \2)", s); bump("AnyLayout V", n)
    s, n = re.subn(r"AnyLayout\(VStackLayout\(spacing:\s*([0-9.]+)\)\)", r"CompatAnyLayout.vertical(spacing: \1)", s)
    s, n = re.subn(r"AnyLayout\(HStackLayout\(alignment:\s*\.([a-z]+),\s*spacing:\s*([0-9.]+)\)\)", r"CompatAnyLayout.horizontal(alignment: .\1, spacing: \2)", s); bump("AnyLayout H", n)
    s, n = re.subn(r"AnyLayout\(HStackLayout\(spacing:\s*([0-9.]+)\)\)", r"CompatAnyLayout.horizontal(spacing: \1)", s)
    s, n = re.subn(r"\bSpatialTapGesture\(coordinateSpace:\s*\.local\)", "DragGesture(minimumDistance: 0, coordinateSpace: .local)", s); bump("SpatialTapGesture", n)

    # NavigationStack simple -> NavigationView
    s, n = re.subn(r"\bNavigationStack\s*\{", "NavigationView {", s)
    bump("NavigationView", n)

    # ShareLink -> CompatShareLink (formas usadas en el proyecto)
    s = transform_sharelink(s)

    # visualEffect: se retira el modificador (efecto de estirado al tirar).
    s = strip_modifier_closure(s, ".visualEffect")

    if s != orig:
        # Archivos que usan tipos perceptibles necesitan el import.
        if re.search(r"@Perceptible|@Perception|PerceptionRegistrar|withPerceptionTracking|@Environment\([A-Z][A-Za-z0-9]*\.self\)|\.environment\([a-z]", s):
            if "App/BitChord" in rel or "BitChordKit/Sources" in rel:
                s = ensure_import(s, "Perception")
    return s


def transform_duration_literals(s):
    """`.seconds(x)` -> `(x)`, `.milliseconds(x)` -> `((x) / 1000)`, etc.
    Solo cuando el punto no va pegado a un identificador (DetailText.seconds
    y ReplayText.minutes quedan intactos)."""
    factors = {"seconds": None, "milliseconds": "1000", "microseconds": "1000000", "nanoseconds": "1000000000"}
    out = []
    pos = 0
    for m in re.finditer(r"(?<![A-Za-z0-9_.])\.(seconds|milliseconds|microseconds|nanoseconds)\(", s):
        if m.start() < pos:
            continue
        open_paren = m.end() - 1
        depth = 0
        i = open_paren
        in_str = False
        esc = False
        while i < len(s):
            c = s[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        break
            i += 1
        inner = s[open_paren + 1 : i]
        factor = factors[m.group(1)]
        out.append(s[pos : m.start()])
        out.append(f"({inner})" if factor is None else f"(({inner}) / {factor})")
        pos = i + 1
        bump(f".{m.group(1)} literal")
    out.append(s[pos:])
    return "".join(out)


def transform_appending_path(s):
    """`.appending(path: X, directoryHint: .isDirectory)` ->
    `.appendingPathComponent(X, isDirectory: true)`; sin hint, sin isDirectory.
    X puede llevar interpolaciones y paréntesis anidados."""
    out = []
    pos = 0
    for m in re.finditer(r"\.appending\(path:\s*", s):
        if m.start() < pos:
            continue
        # Argumentos hasta el paréntesis que cierra la llamada.
        depth = 1
        i = m.end()
        in_str = False
        esc = False
        comma = None
        while i < len(s) and depth > 0:
            c = s[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c in "([{":
                    depth += 1
                elif c in ")]}":
                    depth -= 1
                    if depth == 0:
                        break
                elif c == "," and depth == 1 and comma is None:
                    comma = i
            i += 1
        if comma is not None:
            expr = s[m.end() : comma].strip()
            rest = s[comma + 1 : i]
            hint = re.search(r"directoryHint:\s*\.(isDirectory|notDirectory)", rest)
            is_dir = "true" if hint and hint.group(1) == "isDirectory" else "false"
            replacement = f".appendingPathComponent({expr}, isDirectory: {is_dir})"
        else:
            expr = s[m.end() : i].strip()
            replacement = f".appendingPathComponent({expr})"
        out.append(s[pos : m.start()])
        out.append(replacement)
        pos = i + 1
        bump("appending path")
    out.append(s[pos:])
    return "".join(out)


def transform_sharelink(s):
    # ShareLink(item: X, subject: Text(Y)) { label }
    # ShareLink(item: X) { label }  /  ShareLink(items: X) { label }
    # ShareLink(item: Image(uiImage: x), preview: ...) { label }
    out = []
    pos = 0
    for m in re.finditer(r"\bShareLink\s*\(", s):
        if m.start() < pos:
            continue
        # argumentos entre paréntesis balanceados
        depth = 0
        i = m.end() - 1
        while i < len(s):
            if s[i] == "(":
                depth += 1
            elif s[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        args = s[m.end() : i]
        # etiqueta: closure siguiente
        j = i + 1
        while j < len(s) and s[j] in " \t\n":
            j += 1
        if j >= len(s) or s[j] != "{":
            continue
        label_end = balanced(s, j)
        label = s[j + 1 : label_end - 1]
        item = None
        subject = None
        mi = re.search(r"item:\s*", args)
        mis = re.search(r"items:\s*", args)
        if mis:
            item = extract_arg(args, mis.end())
            items_expr = item
        elif mi:
            item = extract_arg(args, mi.end())
            # Image(uiImage:) no es compartible tal cual: se comparte el UIImage si se puede
            mimg = re.match(r"Image\(uiImage:\s*(.+)\)$", item.strip(), re.S)
            if mimg:
                item = mimg.group(1).strip()
            items_expr = f"[{item}]"
        else:
            continue
        msub = re.search(r"subject:\s*Text\(([^)]*)\)", args)
        if msub:
            subject = msub.group(1)
        out.append(s[pos : m.start()])
        if subject:
            out.append(f"CompatShareLink(items: {items_expr}, subject: {subject}) {{{label}}}")
        else:
            out.append(f"CompatShareLink(items: {items_expr}) {{{label}}}")
        pos = label_end
        bump("ShareLink")
    out.append(s[pos:])
    return "".join(out)


def extract_arg(args, start):
    """Extrae una expresión hasta la coma de nivel 0 o el final."""
    depth = 0
    i = start
    in_str = False
    while i < len(args):
        c = args[i]
        if in_str:
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c in "([{":
                depth += 1
            elif c in ")]}":
                if depth == 0:
                    break
                depth -= 1
            elif c == "," and depth == 0:
                break
        i += 1
    return args[start:i].strip()


def strip_modifier_closure(s, name):
    out = []
    pos = 0
    for m in re.finditer(re.escape(name) + r"\s*\{", s):
        if m.start() < pos:
            continue
        brace = s.index("{", m.start())
        end = balanced(s, brace)
        out.append(s[pos : m.start()])
        pos = end
        bump(f"strip {name}")
    out.append(s[pos:])
    return "".join(out)


# ---------------------------------------------------------------- archivos especiales
def patch_special_files():
    # App Intents (iOS 16/17): fuera en iOS 15. SiriKit sigue.
    p = ROOT / "App/BitChord/Intents/PlayMusicIntents.swift"
    if p.exists():
        write(p, "// App Intents / App Shortcuts no existen en iOS 15: retirado en el retroport.\n// La voz sigue por SiriKit (PlayMediaIntentHandler).\nimport Foundation\n")
        bump("PlayMusicIntents stub")
    # SystemIntents: conservar enum/protocolo/bridge, quitar los AudioPlaybackIntent.
    p = ROOT / "App/Shared/SystemIntents.swift"
    if p.exists():
        s = read(p)
        s = s.replace("import AppIntents\n", "")
        cut = s.find("/// Play / pause")
        if cut > 0:
            s = s[:cut].rstrip() + "\n"
        write(p, s)
        bump("SystemIntents trimmed")
    # Regex de Swift (iOS 16) -> NSRegularExpression en los 3 sitios que lo usan.
    p = ROOT / "BitChordKit/Sources/BitChordCore/Models/Song.swift"
    if p.exists():
        s = read(p)
        s = s.replace(
            """    public static func resized(_ url: String?, to px: Int) -> String? {
        guard let url else { return nil }
        return url.replacing(sizeHint, with: "w\\(px)-h\\(px)")
    }""",
            """    public static func resized(_ url: String?, to px: Int) -> String? {
        guard let url else { return nil }
        return sizeHint.stringByReplacingMatches(
            in: url, range: NSRange(url.startIndex..., in: url),
            withTemplate: "w\\(px)-h\\(px)")
    }""",
        )
        s = s.replace(
            "    nonisolated(unsafe) private static let sizeHint = #/w\\d+-h\\d+/#",
            "    private static let sizeHint = try! NSRegularExpression(pattern: \"w\\\\d+-h\\\\d+\")",
        )
        s = s.replace(
            """        let separator = #/\\s*,\\s*|\\s+&\\s+|\\s+＆\\s+/#
        guard let match = credit.firstMatch(of: separator) else {
            return blankFallback(credit.trimmingCharacters(in: .whitespaces), credit)
        }
        let first = credit[..<match.range.lowerBound].trimmingCharacters(in: .whitespaces)""",
            """        let separator = try! NSRegularExpression(pattern: "\\\\s*,\\\\s*|\\\\s+&\\\\s+|\\\\s+＆\\\\s+")
        guard let match = separator.firstMatch(
            in: credit, range: NSRange(credit.startIndex..., in: credit)),
            let range = Range(match.range, in: credit) else {
            return blankFallback(credit.trimmingCharacters(in: .whitespaces), credit)
        }
        let first = credit[..<range.lowerBound].trimmingCharacters(in: .whitespaces)""",
        )
        write(p, s)
        bump("Song.swift regex")
    p = ROOT / "App/BitChord/Features/Onboarding/WelcomeCovers.swift"
    if p.exists():
        s = read(p)
        s = s.replace(
            """        let template = #/(https://is\\d-ssl\\.mzstatic\\.com/image/thumb/Music[^"\\\\]+?)/\\{w\\}x\\{h\\}[a-z]*\\.\\{f\\}/#
        var seen = Set<Substring>()
        return html.matches(of: template).compactMap { match in
            guard seen.insert(match.output.1).inserted else { return nil }
            return URL(string: "\\(match.output.1)/\\(pixels)x\\(pixels)bb.jpg")
        }""",
            """        let template = try! NSRegularExpression(
            pattern: "(https://is\\\\d-ssl\\\\.mzstatic\\\\.com/image/thumb/Music[^\\"\\\\\\\\]+?)/\\\\{w\\\\}x\\\\{h\\\\}[a-z]*\\\\.\\\\{f\\\\}")
        var seen = Set<Substring>()
        return template.matches(in: html, range: NSRange(html.startIndex..., in: html)).compactMap { match in
            guard match.numberOfRanges > 1, let range = Range(match.range(at: 1), in: html) else { return nil }
            let base = html[range]
            guard seen.insert(base).inserted else { return nil }
            return URL(string: "\\(base)/\\(pixels)x\\(pixels)bb.jpg")
        }""",
        )
        write(p, s)
        bump("WelcomeCovers regex")
    # Vistas de widget: fuera de la app en fase 1 (sin extensión).
    for name in ("WidgetViews.swift", "LockScreenWidgetViews.swift"):
        p = ROOT / "App/Shared" / name
        if p.exists():
            s = read(p)
            if not s.startswith("#if false"):
                write(p, "#if false // Widget: se reintroduce adaptado a iOS 15 en una fase posterior.\n" + s + "\n#endif\n")
                bump(f"{name} disabled")


def patch_root_tab_view():
    """TabStack: NavigationStack(path:) -> NavigationView con enlaces encadenados."""
    p = ROOT / "App/BitChord/Navigation/RootTabView.swift"
    s = read(p)
    old = """    var body: some View {
        NavigationStack(path: pathBinding) {
            root
                .appTopBar(TopBarPlacement(tab: tab, route: nil, path: router.path(for: tab)))
                .navigationDestination(for: AppRoute.self) { route in
                    RouteDestination(route: route)
                        .appTopBar(TopBarPlacement(tab: tab, route: route, path: router.path(for: tab)))
                }
        }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            BottomAccessory(tab: tab)
        }
    }"""
    new = """    var body: some View {
        NavigationView {
            TabStackLevel(tab: tab, depth: 0)
        }
        .navigationViewStyle(.stack)
        .safeAreaInset(edge: .bottom, spacing: 0) {
            BottomAccessory(tab: tab)
        }
    }"""
    if old in s:
        s = s.replace(old, new)
        bump("TabStack NavigationView")
        # Añade el nivel recursivo al final del archivo.
        s += """

/// iOS 15: un nivel de la pila de una pestaña. El nivel 0 es la raíz; el nivel n
/// es la ruta n-1 del path del router. Un NavigationLink oculto empuja el
/// siguiente nivel cuando el path crece, y volver atrás lo trunca.
struct TabStackLevel: View {
    let tab: AppTab
    let depth: Int
    @Environment(AppRouter.self) private var router

    var body: some View {
        WithPerceptionTracking {
            content
                .background(
                    NavigationLink(
                        destination: TabStackLevel(tab: tab, depth: depth + 1),
                        isActive: nextIsActive
                    ) { EmptyView() }
                    .hidden()
                )
        }
    }

    private var nextIsActive: Binding<Bool> {
        Binding(
            get: { router.path(for: tab).count > depth },
            set: { active in
                if !active, router.path(for: tab).count > depth {
                    router.setPath(Array(router.path(for: tab).prefix(depth)), for: tab)
                }
            }
        )
    }

    @ViewBuilder
    private var content: some View {
        if depth == 0 {
            root
                .appTopBar(TopBarPlacement(tab: tab, route: nil, path: router.path(for: tab)))
        } else if router.path(for: tab).count >= depth {
            let route = router.path(for: tab)[depth - 1]
            RouteDestination(route: route)
                .appTopBar(TopBarPlacement(tab: tab, route: route, path: router.path(for: tab)))
        } else {
            Color.clear
        }
    }

    @ViewBuilder
    private var root: some View {
        switch tab {
        case .home: HomeScreen()
        case .explore: ExploreScreen()
        case .library: LibraryScreen()
        case .search: SearchScreen()
        }
    }
}
"""
        write(p, s)
    else:
        print("WARN: TabStack no encontrado tal cual en RootTabView.swift")


def patch_navigation_destination():
    """navigationDestination(isPresented:/item:) -> NavigationLink oculto en background."""
    for p in (ROOT / "App/BitChord").rglob("*.swift"):
        s = read(p)
        orig = s
        # .navigationDestination(isPresented: $x) { Destino }
        s = replace_nav_dest(s, r"\.navigationDestination\(isPresented:\s*(\$[A-Za-z0-9_.]+)\)\s*\{")
        # .navigationDestination(item: $x) { valor in Destino }
        s = replace_nav_dest_item(s)
        if s != orig:
            write(p, s)


def replace_nav_dest(s, pattern):
    out = []
    pos = 0
    for m in re.finditer(pattern, s):
        if m.start() < pos:
            continue
        brace = s.index("{", m.start())
        end = balanced(s, brace)
        inner = s[brace + 1 : end - 1]
        out.append(s[pos : m.start()])
        out.append(
            f".background(NavigationLink(destination: Group {{{inner}}}, isActive: {m.group(1)}) {{ EmptyView() }}.hidden())"
        )
        pos = end
        bump("navigationDestination isPresented")
    out.append(s[pos:])
    return "".join(out)


def replace_nav_dest_item(s):
    pattern = r"\.navigationDestination\(item:\s*(\$[A-Za-z0-9_.]+)\)\s*\{\s*([A-Za-z_][A-Za-z0-9_]*)\s+in"
    out = []
    pos = 0
    for m in re.finditer(pattern, s):
        if m.start() < pos:
            continue
        brace = s.index("{", m.start())
        end = balanced(s, brace)
        inner = s[m.end() : end - 1]
        binding = m.group(1)
        var = m.group(2)
        out.append(s[pos : m.start()])
        out.append(
            ".background(Group { if let "
            + var
            + " = "
            + binding[1:]
            + " { NavigationLink(destination: Group {"
            + inner
            + "}, isActive: Binding(get: { "
            + binding[1:]
            + " != nil }, set: { if !$0 { "
            + binding[1:]
            + " = nil } })) { EmptyView() }.hidden() } })"
        )
        pos = end
        bump("navigationDestination item")
    out.append(s[pos:])
    return "".join(out)


def patch_mesh_gradient():
    """MeshGradient (iOS 18) en Theming/ArtworkMesh.swift -> degradado equivalente."""
    p = ROOT / "BitChordKit/Sources/Theming/ArtworkMesh.swift"
    if not p.exists():
        return
    s = read(p)
    if "MeshGradient(" not in s:
        return
    print("WARN: MeshGradient presente en ArtworkMesh.swift; revisar a mano")
    # Se deja al compilador señalarlo si la forma no es la esperada.
    bump("MeshGradient seen")


def main():
    patch_pbxproj()
    patch_package()
    patch_special_files()
    patch_root_tab_view()
    patch_navigation_destination()
    patch_mesh_gradient()

    swift_roots = [
        ROOT / "App/BitChord",
        ROOT / "App/Shared",
        ROOT / "BitChordKit/Sources",
    ]
    for base in swift_roots:
        for p in sorted(base.rglob("*.swift")):
            s = read(p)
            s2 = transform_swift(p, s)
            if "App/BitChord" in str(p) or "App/Shared" in str(p):
                if "var body: some View" in s2:
                    s2 = wrap_bodies(s2)
                    if "WithPerceptionTracking" in s2:
                        s2 = ensure_import(s2, "Perception")
            if s2 != s:
                write(p, s2)

    # Capa de compatibilidad dentro del target app (grupo sincronizado).
    compat_src = COMPAT / "IOS15Compat.swift"
    if compat_src.exists():
        shutil.copy(compat_src, ROOT / "App/BitChord/IOS15Compat.swift")
        bump("compat copied")
    shims_src = COMPAT / "IOS15Shims.swift"
    if shims_src.exists():
        shutil.copy(shims_src, ROOT / "App/BitChord/IOS15Shims.swift")
        bump("shims app")
        for module_dir in sorted((ROOT / "BitChordKit/Sources").iterdir()):
            # AutomixAnalyzer es C++: un .swift ahí rompe la resolución SPM
            # ("mixed language source files"). No necesita shims Swift.
            if module_dir.is_dir() and module_dir.name != "AutomixAnalyzer":
                shutil.copy(shims_src, module_dir / "IOS15Shims.swift")
                bump("shims kit module")

    print("== codemod stats ==")
    for k in sorted(stats):
        print(f"{stats[k]:6d}  {k}")


if __name__ == "__main__":
    main()
