import AppKit

private final class Paper: NSView {
    static let bar: CGFloat = 34
    override var isFlipped: Bool { true }
    override func draw(_ dirtyRect: NSRect) {
        Tema.paper.setFill()
        bounds.fill()
        Tema.line.setFill()
        NSRect(x: 0, y: Paper.bar, width: bounds.width, height: 1).fill()
    }
}

/// The turned-up corner of the sheet; lies on top and lets clicks through.
private final class Fold: NSView {
    override var isFlipped: Bool { true }
    override func hitTest(_ point: NSPoint) -> NSView? { nil }
    override func draw(_ dirtyRect: NSRect) {
        let w = bounds.width, h = bounds.height
        let flap = NSBezierPath()
        flap.move(to: NSPoint(x: w, y: 0))
        flap.line(to: NSPoint(x: 0, y: h))
        flap.line(to: NSPoint(x: 0, y: 6))
        flap.curve(to: NSPoint(x: 6, y: 0), controlPoint1: NSPoint(x: 0, y: 2), controlPoint2: NSPoint(x: 2, y: 0))
        flap.close()
        NSGraphicsContext.saveGraphicsState()
        let shadow = NSShadow()
        shadow.shadowColor = Tema.hex(0x1a1030, 0.22)
        shadow.shadowBlurRadius = 5
        shadow.shadowOffset = NSSize(width: -1, height: -1)
        shadow.set()
        Tema.fold.setFill()
        flap.fill()
        NSGraphicsContext.restoreGraphicsState()
    }
}

final class NotePanel: NSPanel {
    var onNew: () -> Void = {}
    override var canBecomeKey: Bool { true }

    /// The app is never active, so the usual shortcuts are handled here.
    override func performKeyEquivalent(with event: NSEvent) -> Bool {
        let flags = event.modifierFlags.intersection([.command, .shift, .option, .control])
        let key = event.charactersIgnoringModifiers?.lowercased() ?? ""
        let editor = firstResponder as? NSTextView
        if flags == .command {
            switch key {
            case "w": performClose(nil)
            case "n": onNew()
            case "c": editor?.copy(nil)
            case "x": editor?.cut(nil)
            case "v": editor?.paste(nil)
            case "a": editor?.selectAll(nil)
            case "z": editor?.undoManager?.undo()
            default: return super.performKeyEquivalent(with: event)
            }
            return true
        }
        if flags == [.command, .shift], key == "z" {
            editor?.undoManager?.redo()
            return true
        }
        return super.performKeyEquivalent(with: event)
    }

    override func cancelOperation(_ sender: Any?) { performClose(nil) }
}

/// The note window and its bar.
final class Pencere: NSObject, NSWindowDelegate {
    static let standard = NSSize(width: 380, height: 340)
    static let smallest = NSSize(width: 280, height: 220)

    let panel: NotePanel
    let editor: Editor
    let gidis = Gidis()
    private let status = NSTextField(labelWithString: "")
    private let earlier = NSButton(), fresh = NSButton(), notion = NSButton()

    var onText: () -> Void = {}
    var onClose: () -> Void = {}
    var onNew: () -> Void = {}
    var onNotion: () -> Void = {}
    var notesMenu: () -> NSMenu = { NSMenu() }

    init(size: NSSize = Pencere.standard) {
        panel = NotePanel(contentRect: NSRect(origin: .zero, size: size),
                          styleMask: [.titled, .closable, .resizable, .fullSizeContentView, .nonactivatingPanel],
                          backing: .buffered, defer: false)
        editor = Editor.make(width: size.width)
        super.init()

        panel.titleVisibility = .hidden
        panel.titlebarAppearsTransparent = true
        panel.title = "Hızlı Not"
        panel.standardWindowButton(.miniaturizeButton)?.isHidden = true
        panel.standardWindowButton(.zoomButton)?.isHidden = true
        panel.isFloatingPanel = true
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        panel.hidesOnDeactivate = false
        panel.isReleasedWhenClosed = false
        panel.animationBehavior = .none
        panel.minSize = Pencere.smallest
        panel.backgroundColor = Tema.paper
        panel.delegate = self
        panel.onNew = { [weak self] in self?.onNew() }

        let root = Paper(frame: NSRect(origin: .zero, size: size))
        panel.contentView = root

        let scroll = NSScrollView(frame: NSRect(x: 0, y: Paper.bar + 1, width: size.width, height: size.height - Paper.bar - 1))
        scroll.autoresizingMask = [.width, .height]
        scroll.drawsBackground = false
        scroll.hasVerticalScroller = true
        scroll.autohidesScrollers = true
        scroll.scrollerStyle = .overlay
        scroll.documentView = editor
        editor.minSize = NSSize(width: 0, height: scroll.contentSize.height)
        editor.frame = NSRect(origin: .zero, size: scroll.contentSize)
        root.addSubview(scroll)

        let fold = Fold(frame: NSRect(x: size.width - 24, y: size.height - 24, width: 24, height: 24))
        fold.autoresizingMask = [.minXMargin, .minYMargin]
        root.addSubview(fold)

        status.font = .systemFont(ofSize: 11.5, weight: .medium)
        status.textColor = Tema.faded
        status.lineBreakMode = .byTruncatingTail
        status.frame = NSRect(x: 38, y: 9, width: size.width - 38 - 108, height: 16)
        status.autoresizingMask = [.width]
        root.addSubview(status)

        let buttons: [(NSButton, String, String, Selector)] = [
            (earlier, "clock.arrow.circlepath", "Son notlar", #selector(showEarlier)),
            (fresh, "square.and.pencil", "Yeni not (⌘N)", #selector(newNote)),
            (notion, "arrow.up.forward.square", "Notion'da aç", #selector(openNotion)),
        ]
        for (i, (button, symbol, tip, action)) in buttons.enumerated() {
            let config = NSImage.SymbolConfiguration(pointSize: 13, weight: .medium)
            button.image = NSImage(systemSymbolName: symbol, accessibilityDescription: tip)?.withSymbolConfiguration(config)
            button.isBordered = false
            button.contentTintColor = Tema.accent
            button.imagePosition = .imageOnly
            button.toolTip = tip
            button.target = self
            button.action = action
            button.frame = NSRect(x: size.width - 100 + CGFloat(i) * 30, y: 5, width: 28, height: 24)
            button.autoresizingMask = [.minXMargin]
            root.addSubview(button)
        }
        setNotion(false)

        editor.onText = { [weak self] in self?.onText() }
        editor.onEscape = { [weak self] in self?.panel.performClose(nil) }
        panel.initialFirstResponder = editor
    }

    func setStatus(_ text: String) {
        status.stringValue = text
        status.toolTip = text.isEmpty ? nil : text
    }

    /// Without an address the button is gone and the other two move right.
    func setNotion(_ available: Bool) {
        notion.isHidden = !available
        let width = panel.contentView!.bounds.width
        let right: CGFloat = available ? 100 : 70
        earlier.frame.origin.x = width - right
        fresh.frame.origin.x = width - right + 30
    }

    @objc private func showEarlier() {
        notesMenu().popUp(positioning: nil, at: NSPoint(x: 0, y: earlier.bounds.height + 4), in: earlier)
    }
    @objc private func newNote() { onNew() }
    @objc private func openNotion() { onNotion() }

    /// Shows the window at `target`, growing out of the bottom right corner.
    func show(at target: NSRect) {
        let visible = panel.isVisible
        gidis.stop()
        if !visible {
            if Tema.reduceMotion {
                panel.setFrame(target, display: true)
            } else {
                let w = target.width * 0.7, h = target.height * 0.7
                panel.setFrame(NSRect(x: target.maxX - w, y: target.minY, width: w, height: h), display: true)
            }
            panel.alphaValue = 0
        }
        panel.makeKeyAndOrderFront(nil)
        panel.makeFirstResponder(editor)
        guard !visible else { return }
        NSAnimationContext.runAnimationGroup { context in
            context.duration = 0.18
            context.timingFunction = CAMediaTimingFunction(name: .easeOut)
            panel.animator().alphaValue = 1
            if !Tema.reduceMotion { panel.animator().setFrame(target, display: true) }
        }
    }

    func windowDidEndLiveResize(_ notification: Notification) {
        UserDefaults.standard.set([Double(panel.frame.width), Double(panel.frame.height)], forKey: "boyut")
    }

    func windowShouldClose(_ sender: NSWindow) -> Bool {
        if panel.isVisible { gidis.leave(from: panel) }
        return true
    }

    func windowWillClose(_ notification: Notification) { onClose() }
}
