import AppKit
import Network
import ServiceManagement

let keyChangedNotice = Notification.Name("systems.council.hizlinot.anahtar")
let newNoteNotice = Notification.Name("systems.council.hizlinot.yeni")

final class Uygulama: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private let depo = Depo()
    private var gonderici: Gonderici!
    private var pencere: Pencere!
    private var kart: Kart!
    private var item: NSStatusItem!
    private let recentMenu = NSMenu()
    private let loginItem = NSMenuItem(title: "Girişte aç", action: #selector(toggleLogin), keyEquivalent: "")
    private let network = NWPathMonitor()
    private var online = true
    private var activity: NSObjectProtocol?
    private var terminate: DispatchSourceSignal?
    private var key: String?
    private var current = Gonderici.freshID()
    private var shownError: (local: String, text: String)?

    func applicationDidFinishLaunching(_ notification: Notification) {
        // Keeps App Nap from slowing the corner timer.
        activity = ProcessInfo.processInfo.beginActivity(options: .userInitiatedAllowingIdleSystemSleep, reason: "Köşe")
        key = Anahtar.read()
        gonderici = Gonderici(depo: depo, base: {
            URL(string: UserDefaults.standard.string(forKey: "adres") ?? "https://council.systems")
        }, key: { [weak self] in self?.key })
        gonderici.onChange = { [weak self] in self?.refresh() }

        let saved = UserDefaults.standard.array(forKey: "boyut") as? [Double]
        let size = saved.map { NSSize(width: max($0[0], Pencere.smallest.width), height: max($0[1], Pencere.smallest.height)) }
        pencere = Pencere(size: size ?? Pencere.standard)
        pencere.onText = { [weak self] in self?.textChanged() }
        pencere.onClose = { [weak self] in
            self?.shownError = nil
            self?.gonderici.flush()
        }
        pencere.onNew = { [weak self] in self?.open(.new) }
        pencere.onNotion = { [weak self] in self?.openInNotion() }
        pencere.notesMenu = { [weak self] in
            let menu = NSMenu()
            self?.fillRecent(menu)
            return menu
        }

        kart = Kart()
        kart.onClick = { [weak self] point in self?.open(.usual, at: point) }
        KisaYol.register { [weak self] in self?.open(.new) }
        buildMenu()

        NSWorkspace.shared.notificationCenter.addObserver(forName: NSWorkspace.didWakeNotification, object: nil, queue: .main) { [weak self] _ in
            self?.gonderici.revive()
        }
        network.pathUpdateHandler = { [weak self] path in
            DispatchQueue.main.async {
                guard let self else { return }
                let now = path.status == .satisfied
                if now && !self.online { self.gonderici.revive() }
                self.online = now
            }
        }
        network.start(queue: DispatchQueue(label: "ag"))

        let center = DistributedNotificationCenter.default()
        center.addObserver(forName: keyChangedNotice, object: nil, queue: .main) { [weak self] _ in
            self?.key = Anahtar.read()
            self?.gonderici.revive()
        }
        center.addObserver(forName: newNoteNotice, object: nil, queue: .main) { [weak self] _ in self?.open(.usual) }

        signal(SIGTERM, SIG_IGN)
        terminate = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
        terminate?.setEventHandler { NSApp.terminate(nil) }
        terminate?.resume()

        gonderici.flush()
    }

    enum Open {
        /// A new note, unless the last one was touched in the last two minutes.
        case usual
        case new
        case note(String)
    }

    private func open(_ what: Open, at point: NSPoint = NSEvent.mouseLocation) {
        if key == nil { key = Anahtar.read() }
        let wasVisible = pencere.panel.isVisible
        var target: String?
        switch what {
        case .usual:
            if !wasVisible {
                let last = depo.recent.first
                target = last.map { Date().timeIntervalSince($0.changed) < 120 ? $0.local : Gonderici.freshID() } ?? Gonderici.freshID()
            }
        case .new:
            // An empty note on screen is already new.
            if !wasVisible || !Metin.isBlank(pencere.editor.markdown) { target = Gonderici.freshID() }
        case .note(let local):
            target = local
        }
        if let target { load(target) }

        var frame = pencere.panel.frame
        if !wasVisible {
            let screens = NSScreen.screens
            if !screens.isEmpty {
                let screen = screens[Kose.screen(at: point, screens: screens.map(\.frame))]
                frame = Kose.windowFrame(size: frame.size, visible: screen.visibleFrame)
            }
        }
        pencere.show(at: frame)
        refresh()
    }

    private func load(_ local: String) {
        if local != current { gonderici.flush() }
        current = local
        shownError = nil
        pencere.editor.load(depo.note(local)?.text ?? "")
    }

    private func textChanged() {
        depo.write(current, text: pencere.editor.markdown)
        shownError = nil
        gonderici.typed(current)
    }

    private func refresh() {
        let note = depo.note(current)
        // A refusal is shown once, the first time its note is on screen.
        if let note, let error = note.error, note.rejected == note.text, pencere.panel.isVisible {
            shownError = (note.local, error)
            depo.change(note.local) { $0.error = nil }
        }
        if let shownError, shownError.local == current {
            pencere.setStatus(shownError.text)
        } else {
            pencere.setStatus(gonderici.status(current).word)
        }
        pencere.setNotion(notionURL() != nil)
    }

    private func notionURL() -> URL? {
        guard let s = depo.note(current)?.url, let url = URL(string: s), url.scheme == "https" else { return nil }
        return url
    }

    private func openInNotion() {
        if let url = notionURL() { NSWorkspace.shared.open(url) }
    }

    // MARK: Menu bar

    private func buildMenu() {
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item.button?.image = Ikon.menuBar()
        item.button?.toolTip = "Hızlı Not"
        let menu = NSMenu()
        menu.delegate = self
        let new = NSMenuItem(title: "Yeni not", action: #selector(menuNew), keyEquivalent: "n")
        new.keyEquivalentModifierMask = [.control, .option]
        let recent = NSMenuItem(title: "Son notlar", action: nil, keyEquivalent: "")
        recent.submenu = recentMenu
        let quit = NSMenuItem(title: "Çık", action: #selector(menuQuit), keyEquivalent: "")
        for entry in [new, recent, loginItem, quit] {
            entry.target = self
            menu.addItem(entry)
        }
        item.menu = menu
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        fillRecent(recentMenu)
        switch SMAppService.mainApp.status {
        case .enabled: loginItem.state = .on
        case .requiresApproval: loginItem.state = .mixed
        default: loginItem.state = .off
        }
    }

    private func fillRecent(_ menu: NSMenu) {
        menu.removeAllItems()
        let notes = depo.recent.prefix(8)
        if notes.isEmpty {
            menu.addItem(NSMenuItem(title: "Henüz not yok", action: nil, keyEquivalent: ""))
        }
        for note in notes {
            let entry = NSMenuItem(title: Metin.title(note.text), action: #selector(menuNote(_:)), keyEquivalent: "")
            entry.target = self
            entry.representedObject = note.local
            entry.state = note.local == current && pencere.panel.isVisible ? .on : .off
            menu.addItem(entry)
        }
    }

    @objc private func menuNew() { open(.new) }
    @objc private func menuNote(_ sender: NSMenuItem) {
        if let local = sender.representedObject as? String { open(.note(local)) }
    }
    @objc private func menuQuit() { NSApp.terminate(nil) }

    @objc private func toggleLogin() {
        let service = SMAppService.mainApp
        do {
            if service.status == .enabled {
                try service.unregister()
            } else if service.status == .requiresApproval {
                SMAppService.openSystemSettingsLoginItems()
            } else {
                try service.register()
            }
        } catch {
            NSSound.beep()
        }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        open(.usual)
        return false
    }

    /// Gives a send in progress up to two seconds; the notes are already on disk.
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        gonderici.flush()
        guard gonderici.busy else { return .terminateNow }
        let deadline = Date().addingTimeInterval(2)
        let timer = Timer(timeInterval: 0.05, repeats: true) { [weak self] timer in
            if self?.gonderici.busy != true || Date() > deadline {
                timer.invalidate()
                NSApp.reply(toApplicationShouldTerminate: true)
            }
        }
        RunLoop.main.add(timer, forMode: .common)
        return .terminateLater
    }
}
