// IOS15Shims.swift — se copia en la app y en cada módulo de BitChordKit.
// Sustitutos iOS 15 de Duration/ContinuousClock (iOS 16) y
// OSAllocatedUnfairLock (iOS 16). Tipos internos de cada módulo.

import Foundation

/// Reloj continuo monotónico (cuenta también con el sistema dormido),
/// como ContinuousClock. Instantes y duraciones son TimeInterval (segundos).
enum CompatClock {
    static var now: TimeInterval {
        var info = mach_timebase_info_data_t()
        mach_timebase_info(&info)
        let ticks = mach_continuous_time()
        let nanos = Double(ticks) * Double(info.numer) / Double(info.denom)
        return nanos / 1_000_000_000
    }
}

extension TimeInterval {
    /// Duration.components (iOS 16) sobre segundos en coma flotante.
    var components: (seconds: Int64, attoseconds: Int64) {
        let whole = Int64(self)
        let fraction = self - Double(whole)
        return (whole, Int64(fraction * 1_000_000_000_000_000_000))
    }
}

extension URL {
    /// URL.applicationSupportDirectory y hermanas (iOS 16) vía FileManager.
    static var compatApplicationSupportDirectory: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
    }
    static var compatCachesDirectory: URL {
        FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0]
    }
    static var compatDocumentsDirectory: URL {
        FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
    }
    static var compatTemporaryDirectory: URL {
        FileManager.default.temporaryDirectory
    }

    /// URL.host(percentEncoded:) (iOS 16). Sin argumento, codificado.
    func compatHost(percentEncoded: Bool = true) -> String? {
        guard let host else { return nil }
        return percentEncoded
            ? host.addingPercentEncoding(withAllowedCharacters: .urlHostAllowed) ?? host
            : host.removingPercentEncoding ?? host
    }

    /// URL.path(percentEncoded:) (iOS 16).
    func compatPath(percentEncoded: Bool) -> String {
        if percentEncoded {
            return URLComponents(url: self, resolvingAgainstBaseURL: false)?.percentEncodedPath ?? path
        }
        return path
    }
}

extension Task where Success == Never, Failure == Never {
    /// Task.sleep(for:) con duración en segundos (iOS 15).
    static func sleep(for seconds: TimeInterval) async throws {
        let clamped = max(0, seconds)
        try await Task.sleep(nanoseconds: UInt64(clamped * 1_000_000_000))
    }
}

/// OSAllocatedUnfairLock (iOS 16) sobre NSLock.
final class OSAllocatedUnfairLock<State>: @unchecked Sendable {
    private let lock = NSLock()
    private var state: State

    init(initialState: State) {
        state = initialState
    }

    func withLock<Result>(_ body: (inout State) throws -> Result) rethrows -> Result {
        lock.lock()
        defer { lock.unlock() }
        return try body(&state)
    }

    func withLockIfAvailable<Result>(_ body: (inout State) throws -> Result) rethrows -> Result? {
        guard lock.try() else { return nil }
        defer { lock.unlock() }
        return try body(&state)
    }
}

extension OSAllocatedUnfairLock where State == Void {
    convenience init() {
        self.init(initialState: ())
    }

    func withLock<Result>(_ body: () throws -> Result) rethrows -> Result {
        lock.lock()
        defer { lock.unlock() }
        return try body()
    }
}

extension NSLocking {
    func withLock<Result>(_ body: () throws -> Result) rethrows -> Result {
        lock()
        defer { unlock() }
        return try body()
    }
}
