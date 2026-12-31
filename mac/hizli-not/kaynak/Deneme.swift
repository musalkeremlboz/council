import AppKit

/// Stands in for the server in the self-test; nothing leaves the machine.
final class Stub: URLProtocol {
    static var answers: [(Int, String)] = []
    static var seen: [(url: URL, auth: String, body: [String: String])] = []

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }
    override func stopLoading() {}

    override func startLoading() {
        var data = request.httpBody ?? Data()
        if data.isEmpty, let stream = request.httpBodyStream {
            stream.open()
            var buffer = [UInt8](repeating: 0, count: 4096)
            while stream.hasBytesAvailable {
                let n = stream.read(&buffer, maxLength: buffer.count)
                if n <= 0 { break }
                data.append(buffer, count: n)
            }
            stream.close()
        }
        let body = (try? JSONSerialization.jsonObject(with: data) as? [String: String]) ?? [:]
        Stub.seen.append((request.url!, request.value(forHTTPHeaderField: "Authorization") ?? "", body))
        let answer = Stub.answers.isEmpty ? (500, "") : Stub.answers.removeFirst()
        if answer.0 == 0 {
            client?.urlProtocol(self, didFailWithError: URLError(.notConnectedToInternet))
            return
        }
        let response = HTTPURLResponse(url: request.url!, statusCode: answer.0, httpVersion: "HTTP/1.1", headerFields: nil)!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: Data(answer.1.utf8))
        client?.urlProtocolDidFinishLoading(self)
    }
}

enum Deneme {
    private static var failed = 0
    private static var count = 0

    private static func check(_ name: String, _ ok: Bool) {
        count += 1
        if !ok { failed += 1 }
        print((ok ? "tamam  " : "HATA   ") + name)
    }

    private static func ok(_ wrote: String) -> (Int, String) {
        (200, #"{"state":{"wrote":"\#(wrote)","notes":[{"id":"\#(wrote)","title":"t","date":"d","time":"s","url":"https://www.notion.so/\#(wrote)"}]},"note":""}"#)
    }

    /// A sender over the stub, with its timers held back so the test fires them.
    private final class World {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent("hizli-not-dene-" + Gonderici.freshID())
        let depo: Depo
        var key: String? = "deneme"
        var sender: Gonderici!
        var timers: [(seconds: TimeInterval, run: () -> Void, live: Box)] = []
        final class Box { var on = true }

        init() {
            depo = Depo(folder: folder)
            let configuration = URLSessionConfiguration.ephemeral
            configuration.protocolClasses = [Stub.self]
            sender = Gonderici(depo: depo, base: { URL(string: "https://deneme.invalid") },
                               key: { [unowned self] in self.key }, configuration: configuration)
            sender.later = { [unowned self] seconds, run in
                let box = Box()
                timers.append((seconds, run, box))
                return { box.on = false }
            }
            Stub.answers = []
            Stub.seen = []
        }
        deinit { try? FileManager.default.removeItem(at: folder) }

        func settle() {
            let end = Date().addingTimeInterval(5)
            repeat { RunLoop.main.run(until: Date().addingTimeInterval(0.02)) } while sender.busy && Date() < end
        }
        func send(_ local: String, _ text: String) {
            depo.write(local, text: text)
            sender.flush()
            settle()
        }
        /// Fires the latest live timer and returns its waiting time.
        func fire() -> TimeInterval? {
            guard let t = timers.last(where: { $0.live.on }) else { return nil }
            t.live.on = false
            t.run()
            settle()
            return t.seconds
        }
    }

    private static func text() {
        let md = "Başlık\n- [ ] süt\n  - [x] ekmek\n- düz\n1. bir\nson satır"
        check("markdown -> editor", Metin.toEditor(md) == "Başlık\n☐ süt\n  ☑ ekmek\n- düz\n1. bir\nson satır")
        check("editor -> markdown", Metin.toMarkdown(Metin.toEditor(md)) == md)
        check("empty lines survive", Metin.toMarkdown(Metin.toEditor("a\n\n\nb\n")) == "a\n\n\nb\n")
        check("dash list continues", Metin.onReturn(line: "- süt", column: 5) == .insert("\n- "))
        check("numbered list counts on", Metin.onReturn(line: "9. a", column: 4) == .insert("\n10. "))
        check("ticked box continues unticked", Metin.onReturn(line: "  ☑ a", column: 5) == .insert("\n  ☐ "))
        check("empty item ends the list", Metin.onReturn(line: "- ", column: 2) == .endList
              && Metin.onReturn(line: "☐ ", column: 2) == .endList && Metin.onReturn(line: "3. ", column: 3) == .endList)
        check("plain line stays plain", Metin.onReturn(line: "a - b", column: 5) == .plain
              && Metin.onReturn(line: "- a", column: 0) == .plain)
        check("[] shorthand", Metin.todoShorthand("[] ") == "[] " && Metin.todoShorthand("- [] ") == "- [] " && Metin.todoShorthand("a [] ") == nil)
        check("title of a note", Metin.title("\n- [ ] \n- [ ] Süt al\nx") == "Süt al" && Metin.title("## Plan\n") == "Plan")
        check("long title is cut", Metin.title(String(repeating: "a", count: 80)).count == 49)
        check("blank notes", Metin.isBlank("") && Metin.isBlank(" \n- [ ] \n- \n1. ") && !Metin.isBlank("- a"))
    }

    /// The real text view, never put in a window.
    private static func editor() {
        let e = Editor.make(width: 300)
        func type(_ s: String) {
            for c in s {
                if c == "\n" { e.insertNewline(nil) } else { e.insertText(String(c), replacementRange: e.selectedRange()) }
            }
        }
        type("Liste\n[] süt\nekmek\n\nson")
        check("typing a to-do list", e.markdown == "Liste\n- [ ] süt\n- [ ] ekmek\nson")
        e.load("- a")
        type("\nb\n\n1. c\nd")
        check("typing dash and numbered lists", e.markdown == "- a\n- b\n1. c\n2. d")
        e.load("Başlık\nmetin")
        let size = { (i: Int) in (e.textStorage?.attribute(.font, at: i, effectiveRange: nil) as? NSFont)?.pointSize }
        check("first line is the title", size(0) == 19 && size(8) == 14)
    }

    private static func geometry() {
        let screens = [CGRect(x: 0, y: 0, width: 1512, height: 982), CGRect(x: 1512, y: 100, width: 1920, height: 1080),
                       CGRect(x: -1280, y: -200, width: 1280, height: 800)]
        check("corner of the first screen", Kose.hit(CGPoint(x: 1511, y: 1), screens: screens) == 0)
        check("corner of the second screen", Kose.hit(CGPoint(x: 3431.5, y: 100.5), screens: screens) == 1)
        check("corner of a screen at negative origin", Kose.hit(CGPoint(x: -1, y: -199), screens: screens) == 2)
        check("outside 3 pt is nothing", Kose.hit(CGPoint(x: 1508, y: 1), screens: screens) == nil
              && Kose.hit(CGPoint(x: 1511, y: 5), screens: screens) == nil)
        check("other corners are nothing", Kose.hit(CGPoint(x: 0, y: 0), screens: screens) == nil
              && Kose.hit(CGPoint(x: 1511, y: 981), screens: screens) == nil)
        check("far means more than 130 pt", !Kose.isFar(CGPoint(x: 1420, y: 90), from: screens[0])
              && Kose.isFar(CGPoint(x: 1400, y: 90), from: screens[0]))
        let f = Kose.windowFrame(size: CGSize(width: 380, height: 340), visible: screens[1])
        check("window sits bottom right", f.maxX == screens[1].maxX - 14 && f.minY == 114 && f.width == 380)
    }

    private static func store() {
        let w = World()
        let old = Date(timeIntervalSince1970: 1000)
        w.depo.write("bekleyen", text: "eski ama gitmedi", now: old)
        for i in 0..<80 {
            w.depo.write("n\(i)", text: "not \(i)", now: old.addingTimeInterval(Double(i + 1)))
            w.depo.change("n\(i)") { $0.sent = $0.text; $0.server = "s\(i)" }
        }
        check("last 50 sent ones kept", w.depo.notes.filter { !$0.unsent }.count == 50 && w.depo.note("n79") != nil && w.depo.note("n29") == nil)
        check("unsent note never dropped", w.depo.note("bekleyen") != nil)
        let again = Depo(folder: w.folder)
        check("notes survive a restart", again.notes == w.depo.notes)
        let mode = (try? FileManager.default.attributesOfItem(atPath: w.depo.file.path)[.posixPermissions] as? Int) ?? 0
        check("file mode is 600", mode == 0o600)
        let before = w.depo.notes.count
        w.depo.write("bos", text: "- [ ] ")
        check("empty note is not saved", w.depo.notes.count == before)
        w.depo.write("n79", text: "")
        check("emptied sent note keeps its text", w.depo.note("n79")?.text == "not 79")
        try? Data("bozuk".utf8).write(to: w.depo.file)
        _ = Depo(folder: w.folder)
        let kept = (try? FileManager.default.contentsOfDirectory(atPath: w.folder.path)) ?? []
        check("unreadable file is set aside", kept.contains { $0.hasPrefix("notlar.bozuk-") })
    }

    private static func sending() {
        do {
            let w = World()
            Stub.answers = [ok("srv1"), ok("srv1")]
            w.send("a", "Merhaba")
            let first = Stub.seen.first
            check("200 remembers server id and url", w.depo.note("a")?.server == "srv1" && w.depo.note("a")?.url == "https://www.notion.so/srv1")
            check("200 marks it saved", w.sender.status("a") == .saved)
            let id = first?.body["id"] ?? ""
            check("request shape", first?.url.absoluteString == "https://deneme.invalid/api/panel/note" && first?.auth == "Panel deneme"
                  && first?.body["action"] == "write" && first?.body["note"] == "" && first?.body["text"] == "Merhaba"
                  && id.range(of: "^[A-Za-z0-9_-]{8,64}$", options: .regularExpression) != nil)
            w.send("a", "Merhaba dünya")
            check("next write carries server id, new id", Stub.seen.last?.body["note"] == "srv1" && Stub.seen.last?.body["id"] != id)
        }
        do {
            let w = World()
            Stub.answers = [(500, ""), (0, ""), (503, ""), (500, ""), (500, ""), ok("srv2")]
            w.send("a", "bir")
            check("500 waits for later", w.sender.status("a") == .later && w.depo.note("a")?.unsent == true)
            var waits: [TimeInterval] = []
            for _ in 0..<5 { waits.append(w.fire() ?? -1) }
            check("retry times 5 30 120 600 600", waits == [5, 30, 120, 600, 600])
            check("same id on every retry", Stub.seen.count == 6 && Set(Stub.seen.compactMap { $0.body["id"] }).count == 1)
            check("retry succeeds in the end", w.sender.status("a") == .saved)
        }
        do {
            let w = World()
            Stub.answers = [(500, ""), ok("srv3")]
            w.send("a", "eski")
            w.send("a", "yeni")
            check("newer text replaces the queued one", Stub.seen.count == 2 && Stub.seen[1].body["text"] == "yeni"
                  && Stub.seen[0].body["id"] != Stub.seen[1].body["id"] && w.depo.note("a")?.sent == "yeni")
        }
        do {
            let w = World()
            Stub.answers = [ok("s1"), ok("s2")]
            w.depo.write("a", text: "bir", now: Date(timeIntervalSince1970: 1))
            w.depo.write("b", text: "iki", now: Date(timeIntervalSince1970: 2))
            w.sender.flush()
            check("one request at a time", w.sender.busy && Stub.seen.count <= 1)
            w.settle()
            check("then the next note", Stub.seen.map { $0.body["text"] } == ["bir", "iki"])
        }
        do {
            let w = World()
            Stub.answers = [ok("s1")]
            w.depo.write("a", text: "yaz")
            w.sender.typed("a")
            check("waits 1.5 s of quiet", Stub.seen.isEmpty && !w.sender.busy && w.timers.last?.seconds == 1.5)
            _ = w.fire()
            check("sends after the pause", Stub.seen.count == 1)
        }
        for code in [401, 404] {
            let w = World()
            Stub.answers = [(code, #"{"error":"x"}"#), ok("s1")]
            w.send("a", "bir")
            w.send("a", "iki")
            check("\(code) stops and keeps the note", Stub.seen.count == 1 && w.sender.status("a") == .offline && w.depo.note("a")?.text == "iki")
            w.key = "yenisi"
            w.sender.revive()
            w.settle()
            check("\(code): a new key starts again", w.sender.status("a") == .saved)
        }
        do {
            let w = World()
            Stub.answers = [(409, #"{"error":"Çakışma"}"#), ok("s1")]
            w.send("a", "bir")
            w.sender.revive()
            w.settle()
            check("409 is not tried in a loop", Stub.seen.count == 1 && !w.timers.contains { $0.live.on })
            check("409 keeps note and error", w.depo.note("a")?.error == "Çakışma" && w.depo.note("a")?.unsent == true)
            w.send("a", "iki")
            check("changed text is sent again", w.sender.status("a") == .saved)
        }
        do {
            let w = World()
            w.key = nil
            w.send("a", "bir")
            check("no key: kept, not sent", Stub.seen.isEmpty && w.sender.status("a") == .offline && w.depo.note("a")?.unsent == true)
        }
        do {
            let w = World()
            let plain = Gonderici(depo: w.depo, base: { URL(string: "http://deneme.invalid") }, key: { "x" })
            check("http address is refused", !plain.connected)
        }
    }

    /// What is seen every hundredth of a second for `seconds`.
    private static func watch<T>(_ seconds: Double, _ look: () -> T) -> [T] {
        var seen: [T] = []
        let end = Date().addingTimeInterval(seconds)
        while Date() < end {
            RunLoop.main.run(until: Date().addingTimeInterval(0.01))
            seen.append(look())
        }
        return seen
    }

    /// Shows the real window and card for a moment: whatever comes in must also be seen going out.
    private static func leaving() {
        _ = NSApplication.shared
        NSApp.setActivationPolicy(.accessory)
        guard let screen = NSScreen.screens.first else { return check("a screen to try on", false) }
        let window = Pencere()
        window.editor.load(Resim.sample)
        let place = Kose.windowFrame(size: Pencere.standard, visible: screen.visibleFrame)
        window.show(at: place)
        _ = watch(0.4) {}
        window.panel.performClose(nil)
        check("window gives the keyboard back at once", !window.panel.isVisible)
        let way = watch(0.7) { (window.gidis.panel.isVisible, window.gidis.panel.frame, window.gidis.panel.alphaValue) }
        let steps = way.filter { $0.0 }
        let widths = steps.map { Double($0.1.width) }
        print("       window: \(steps.count) looks, widths " + widths.map { String(Int($0)) }.joined(separator: " "))
        check("window shrinks step by step", Set(widths.map { Int($0) }).count >= 8 && zip(widths, widths.dropFirst()).allSatisfy { $0 >= $1 - 0.5 })
        check("window goes to its own corner", steps.allSatisfy { abs($0.1.maxX - place.maxX) < 1.5 && abs($0.1.minY - place.minY) < 1.5 })
        check("picture is gone afterwards", way.last?.0 == false)
        window.show(at: place)
        check("window comes back at its full size", window.panel.isVisible && !window.gidis.panel.isVisible)
        _ = watch(0.4) {}
        check("and solid", window.panel.frame == place && window.panel.alphaValue == 1)
        window.panel.performClose(nil)
        _ = watch(0.1) {}
        window.show(at: place)
        _ = watch(0.5) {}
        check("called back half way, it stays", window.panel.isVisible && !window.gidis.panel.isVisible && window.panel.alphaValue == 1)
        window.panel.orderOut(nil)

        let card = Kart()
        card.show(on: screen.frame)
        _ = watch(0.35) {}
        card.hide()
        let slide = watch(0.6) { (card.isVisible, Double(card.now.x)) }
        let xs = slide.filter { $0.0 }.map { $0.1 }
        print("       card: \(xs.count) looks, x " + xs.map { String(Int($0)) }.joined(separator: " "))
        check("card slides out step by step", Set(xs.map { Int($0) }).count >= 8 && slide.last?.0 == false)
    }

    static func run() -> Int32 {
        text()
        editor()
        geometry()
        store()
        sending()
        leaving()
        print("\(count - failed)/\(count) tamam")
        return failed == 0 ? 0 : 1
    }
}
