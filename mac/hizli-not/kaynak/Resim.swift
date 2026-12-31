import AppKit

/// Draws the real views off-screen into a PNG; no window is shown.
enum Resim {
    static let sample = """
    Cumartesi için
    Podcast bölümünü bitir, sonra pazara uğra.
    - [x] Bileti al
    - [ ] Kitabı kütüphaneye götür
    - [ ] Annemi ara
    - defter
    1. önce çay
    """

    private static func bitmap(_ view: NSView) -> NSImage {
        view.layoutSubtreeIfNeeded()
        let size = view.bounds.size
        let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size.width * 2), pixelsHigh: Int(size.height * 2),
                                   bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                   colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        rep.size = size
        view.cacheDisplay(in: view.bounds, to: rep)
        let image = NSImage(size: size)
        image.addRepresentation(rep)
        return image
    }

    static func make(path: String, theme: String, state: String) -> Bool {
        guard ["light", "dark"].contains(theme), ["bos", "dolu", "kart"].contains(state) else { return false }
        let look = NSAppearance(named: theme == "dark" ? .darkAqua : .aqua)!
        NSApp.appearance = look

        let canvas: NSSize
        var draw: () -> Void = {}
        if state == "kart" {
            let card = KartView(frame: NSRect(x: 0, y: 0, width: KartView.side, height: KartView.side))
            card.appearance = look
            let image = bitmap(card)
            canvas = NSSize(width: 220, height: 180)
            draw = { image.draw(in: NSRect(x: canvas.width - KartView.side, y: 0, width: KartView.side, height: KartView.side)) }
        } else {
            let window = Pencere()
            window.panel.appearance = look
            if state == "dolu" {
                window.editor.load(sample)
                window.setStatus(Durum.saved.word)
                window.setNotion(true)
            } else {
                window.setStatus(Durum.offline.word)
            }
            // The frame view holds the content and the native close button.
            let frame = window.panel.contentView!.superview!
            let image = bitmap(frame)
            let size = frame.bounds.size
            canvas = NSSize(width: size.width + 60, height: size.height + 60)
            draw = {
                let rect = NSRect(x: 30, y: 30, width: size.width, height: size.height)
                let shape = NSBezierPath(roundedRect: rect, xRadius: 16, yRadius: 16)
                NSGraphicsContext.saveGraphicsState()
                let shadow = NSShadow()
                shadow.shadowColor = NSColor.black.withAlphaComponent(0.35)
                shadow.shadowBlurRadius = 24
                shadow.shadowOffset = NSSize(width: 0, height: -10)
                shadow.set()
                NSColor.black.setFill()
                shape.fill()
                NSGraphicsContext.restoreGraphicsState()
                NSGraphicsContext.saveGraphicsState()
                shape.addClip()
                image.draw(in: rect)
                NSGraphicsContext.restoreGraphicsState()
            }
        }

        let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(canvas.width * 2), pixelsHigh: Int(canvas.height * 2),
                                   bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                   colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        rep.size = canvas
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
        Tema.hex(theme == "dark" ? 0x55565c : 0xb9bcc4).setFill()
        NSRect(origin: .zero, size: canvas).fill()
        draw()
        NSGraphicsContext.restoreGraphicsState()
        guard let data = rep.representation(using: .png, properties: [:]) else { return false }
        return (try? data.write(to: URL(fileURLWithPath: path))) != nil
    }
}
