import Foundation

enum Durum: Equatable {
    case none, saved, saving, later, offline

    var word: String {
        switch self {
        case .none: return ""
        case .saved: return "Kaydedildi"
        case .saving: return "Kaydediliyor"
        case .later: return "Sonra gönderilecek"
        case .offline: return "Notion'a bağlı değil"
        }
    }
}

/// Sends unsent notes, one request at a time. Main thread only.
final class Gonderici: NSObject, URLSessionTaskDelegate {
    static let delays: [TimeInterval] = [5, 30, 120, 600]
    static func delay(_ failures: Int) -> TimeInterval { delays[min(max(failures, 0), delays.count - 1)] }
    static let pause: TimeInterval = 1.5

    private let depo: Depo
    private let base: () -> URL?
    private let key: () -> String?
    private var session: URLSession!
    /// Runs a block later and returns a way to cancel it (replaced in tests).
    var later: (TimeInterval, @escaping () -> Void) -> (() -> Void) = { seconds, block in
        let item = DispatchWorkItem(block: block)
        DispatchQueue.main.asyncAfter(deadline: .now() + seconds, execute: item)
        return { item.cancel() }
    }
    var onChange: () -> Void = {}

    private(set) var busy = false
    private var failures = 0
    private var failing = false
    private var refused: String?
    private var typing: [String: () -> Void] = [:]
    private var cancelRetry: (() -> Void)?

    init(depo: Depo, base: @escaping () -> URL?, key: @escaping () -> String?,
         configuration: URLSessionConfiguration = .ephemeral) {
        self.depo = depo
        self.base = base
        self.key = key
        super.init()
        configuration.httpCookieStorage = nil
        configuration.httpShouldSetCookies = false
        configuration.urlCache = nil
        configuration.requestCachePolicy = .reloadIgnoringLocalCacheData
        configuration.urlCredentialStorage = nil
        configuration.timeoutIntervalForRequest = 20
        configuration.timeoutIntervalForResource = 40
        session = URLSession(configuration: configuration, delegate: self, delegateQueue: .main)
    }

    /// The key and address now in use, or nil when nothing can be sent.
    private func target() -> (url: URL, key: String, mark: String)? {
        guard let base = base(), base.scheme == "https", base.host != nil,
              let key = key(), !key.isEmpty else { return nil }
        let url = base.appendingPathComponent("api/panel/note")
        return (url, key, url.absoluteString + "\n" + key)
    }

    var connected: Bool {
        guard let t = target() else { return false }
        return t.mark != refused
    }

    func status(_ local: String) -> Durum {
        if !connected { return .offline }
        guard let n = depo.note(local) else { return .none }
        if !n.unsent { return .saved }
        if n.rejected == n.text || (failing && !busy) { return .later }
        return .saving
    }

    /// The note changed; it is sent after a short pause.
    func typed(_ local: String) {
        typing[local]?()
        typing[local] = later(Gonderici.pause) { [weak self] in
            self?.typing[local] = nil
            self?.kick()
        }
        onChange()
    }

    /// Send now (close, quit, key change).
    func flush() {
        typing.values.forEach { $0() }
        typing = [:]
        kick()
    }

    /// Wake or network back: start the waiting times over.
    func revive() {
        failures = 0
        failing = false
        flush()
    }

    private func next() -> Not? {
        depo.notes
            .filter { $0.unsent && $0.rejected != $0.text && typing[$0.local] == nil && !Metin.isBlank($0.text) }
            .min { $0.changed < $1.changed }
    }

    static func freshID() -> String {
        UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    }

    func kick() {
        defer { onChange() }
        guard !busy, let t = target(), t.mark != refused, let n = next() else { return }
        cancelRetry?()
        cancelRetry = nil

        var attempt = n.attempt ?? Not.Attempt(id: "", text: "", note: "")
        if attempt.id.isEmpty || attempt.text != n.text || attempt.note != n.server {
            attempt = Not.Attempt(id: Gonderici.freshID(), text: n.text, note: n.server)
        }
        depo.change(n.local) { $0.attempt = attempt }

        var request = URLRequest(url: t.url)
        request.httpMethod = "POST"
        request.httpShouldHandleCookies = false
        request.setValue("Panel " + t.key, forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try? JSONSerialization.data(withJSONObject: [
            "id": attempt.id, "action": "write", "note": attempt.note, "text": attempt.text, "draft": n.local,
        ])
        busy = true
        session.dataTask(with: request) { [weak self] data, response, _ in
            self?.answered(n.local, attempt, t.mark, (response as? HTTPURLResponse)?.statusCode, data)
        }.resume()
    }

    private func answered(_ local: String, _ attempt: Not.Attempt, _ mark: String, _ code: Int?, _ data: Data?) {
        busy = false
        let body = data.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] }
        let state = body?["state"] as? [String: Any]

        if code == 200, let wrote = state?["wrote"] as? String, !wrote.isEmpty {
            let list = state?["notes"] as? [[String: Any]] ?? []
            let url = list.first { $0["id"] as? String == wrote }?["url"] as? String
            depo.change(local) {
                $0.server = wrote
                $0.sent = attempt.text
                $0.attempt = nil
                $0.rejected = nil
                $0.error = nil
                if let url { $0.url = url }
            }
            failures = 0
            failing = false
            kick()
        } else if code == 401 || code == 404 {
            refused = mark
            failing = false
            onChange()
        } else if let code, (400..<500).contains(code), code != 408, code != 429 {
            let message = body?["error"] as? String ?? "Gönderilemedi"
            depo.change(local) {
                $0.rejected = attempt.text
                $0.error = message
                $0.attempt = nil
            }
            failing = false
            kick()
        } else {
            failing = true
            cancelRetry?()
            cancelRetry = later(Gonderici.delay(failures)) { [weak self] in
                self?.cancelRetry = nil
                self?.kick()
            }
            failures += 1
            onChange()
        }
    }

    /// Redirects are followed only to the same host over https.
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        let from = task.originalRequest?.url
        let ok = request.url?.scheme == "https" && request.url?.host == from?.host && request.url?.port == from?.port
        completionHandler(ok ? request : nil)
    }
}
