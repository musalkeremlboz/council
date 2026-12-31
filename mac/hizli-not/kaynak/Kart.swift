import AppKit

/// The small sheet that peeks out of the corner.
final class KartView: NSView {
    static let side: CGFloat = 128
    var onClick: () -> Void = {}

    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) { onClick() }
    override func resetCursorRects() { addCursorRect(bounds, cursor: .pointingHand) }

    /// Sheet coordinates: origin at its bottom left, 100 x 100, tilted into the corner.
    override func draw(_ dirtyRect: NSRect) {
        guard let cg = NSGraphicsContext.current?.cgContext else { return }
        cg.saveGState()
        cg.translateBy(x: KartView.side - 84, y: -4)
        cg.rotate(by: 9 * .pi / 180)

        let s: CGFloat = 100, r: CGFloat = 9, f: CGFloat = 24
        let sheet = NSBezierPath()
        sheet.move(to: NSPoint(x: r, y: 0))
        sheet.line(to: NSPoint(x: s - r, y: 0))
        sheet.appendArc(from: NSPoint(x: s, y: 0), to: NSPoint(x: s, y: r), radius: r)
        sheet.line(to: NSPoint(x: s, y: s - r))
        sheet.appendArc(from: NSPoint(x: s, y: s), to: NSPoint(x: s - r, y: s), radius: r)
        sheet.line(to: NSPoint(x: f, y: s))
        sheet.line(to: NSPoint(x: 0, y: s - f))
        sheet.line(to: NSPoint(x: 0, y: r))
        sheet.appendArc(from: NSPoint(x: 0, y: 0), to: NSPoint(x: r, y: 0), radius: r)
        sheet.close()

        NSGraphicsContext.saveGraphicsState()
        let shadow = NSShadow()
        shadow.shadowColor = Tema.hex(0x140a2e, 0.38)
        shadow.shadowBlurRadius = 11
        shadow.shadowOffset = NSSize(width: -2, height: -1)
        shadow.set()
        Tema.paper.setFill()
        sheet.fill()
        NSGraphicsContext.restoreGraphicsState()
        Tema.edge.setStroke()
        sheet.lineWidth = 1
        sheet.stroke()

        // Folded top left corner.
        let flap = NSBezierPath()
        flap.move(to: NSPoint(x: f, y: s))
        flap.line(to: NSPoint(x: f, y: s - f + 6))
        flap.appendArc(from: NSPoint(x: f, y: s - f), to: NSPoint(x: f - 6, y: s - f), radius: 6)
        flap.line(to: NSPoint(x: 0, y: s - f))
        flap.close()
        Tema.line.setFill()
        flap.fill()

        // Two ruled lines and a pencil stroke still being drawn.
        Tema.line.setStroke()
        for (y, end) in [(CGFloat(60), CGFloat(68)), (47, 58)] {
            let rule = NSBezierPath()
            rule.move(to: NSPoint(x: 16, y: y))
            rule.line(to: NSPoint(x: end, y: y))
            rule.lineWidth = 3
            rule.lineCapStyle = .round
            rule.stroke()
        }
        let stroke = NSBezierPath()
        stroke.move(to: NSPoint(x: 16, y: 30))
        stroke.curve(to: NSPoint(x: 34, y: 32), controlPoint1: NSPoint(x: 21, y: 40), controlPoint2: NSPoint(x: 28, y: 22))
        stroke.curve(to: NSPoint(x: 49, y: 31), controlPoint1: NSPoint(x: 40, y: 42), controlPoint2: NSPoint(x: 42, y: 24))
        stroke.lineWidth = 3
        stroke.lineCapStyle = .round
        Tema.accent.setStroke()
        stroke.stroke()
        cg.restoreGState()
    }
}

/// Watches the pointer and slides the card in and out. No permission needed.
final class Kart {
    private let panel: NSPanel
    private let card = KartView(frame: NSRect(x: 0, y: 0, width: KartView.side, height: KartView.side))
    private var timer: Timer?
    private var screen: NSRect?
    private var farSince: Date?
    private var generation = 0
    /// After a click: wait until the pointer has left the corner.
    private var clicked = false
    var onClick: (NSPoint) -> Void = { _ in }

    init() {
        panel = NSPanel(contentRect: card.frame, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = false
        panel.level = .popUpMenu
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
        panel.hidesOnDeactivate = false
        panel.animationBehavior = .none
        let holder = NSView(frame: card.frame)
        holder.wantsLayer = true
        holder.addSubview(card)
        panel.contentView = holder
        card.onClick = { [weak self] in
            // On its way out it takes no click.
            guard let self, self.screen != nil else { return }
            let p = NSEvent.mouseLocation
            self.hide()
            self.clicked = true
            self.onClick(p)
        }
        let t = Timer(timeInterval: 0.1, repeats: true) { [weak self] _ in self?.tick() }
        t.tolerance = 0.04
        RunLoop.main.add(t, forMode: .common)
        timer = t
    }

    private func tick() {
        let p = NSEvent.mouseLocation
        let screens = NSScreen.screens.map(\.frame)
        let touched = Kose.hit(p, screens: screens)
        if touched == nil { clicked = false }
        if let i = touched, !clicked, screens[i] != screen {
            // Not while a button is held: that is a drag passing by.
            if NSEvent.pressedMouseButtons == 0 { show(on: screens[i]) }
            return
        }
        guard let screen else { return }
        if !Kose.isFar(p, from: screen) {
            farSince = nil
        } else if let since = farSince {
            if Date().timeIntervalSince(since) >= 0.5 { hide() }
        } else {
            farSince = Date()
        }
    }

    private var hidden: NSPoint { NSPoint(x: KartView.side * 0.75, y: -KartView.side * 0.75) }

    /// Where the card is right now, also half way.
    var now: NSPoint { card.layer?.presentation()?.frame.origin ?? card.frame.origin }
    var isVisible: Bool { panel.isVisible }

    func show(on frame: NSRect) {
        generation += 1
        screen = frame
        farSince = nil
        panel.setFrame(NSRect(x: frame.maxX - KartView.side, y: frame.minY, width: KartView.side, height: KartView.side), display: false)
        let still = Tema.reduceMotion
        // Called back half way out, it turns round where it is.
        card.setFrameOrigin(still ? .zero : panel.isVisible ? now : hidden)
        panel.alphaValue = still ? 0 : 1
        panel.orderFrontRegardless()
        NSAnimationContext.runAnimationGroup { context in
            context.duration = 0.22
            context.timingFunction = CAMediaTimingFunction(controlPoints: 0.2, 0.9, 0.3, 1.15)
            if still { panel.animator().alphaValue = 1 } else { card.animator().setFrameOrigin(.zero) }
        }
    }

    func hide() {
        guard screen != nil else { return }
        generation += 1
        let mine = generation
        screen = nil
        farSince = nil
        NSAnimationContext.runAnimationGroup({ context in
            context.duration = 0.34
            context.timingFunction = CAMediaTimingFunction(controlPoints: 0.45, 0, 0.75, 0.55)
            if Tema.reduceMotion { panel.animator().alphaValue = 0 } else { card.animator().setFrameOrigin(hidden) }
        }, completionHandler: { [weak self] in
            guard let self, self.generation == mine else { return }
            self.panel.orderOut(nil)
        })
    }
}
