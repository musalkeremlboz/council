import AppKit

/// The app and menu bar icons, drawn by code.
enum Ikon {
    static func menuBar() -> NSImage {
        let image = NSImage(size: NSSize(width: 18, height: 18), flipped: false) { _ in
            NSColor.black.setStroke()
            let sheet = NSBezierPath()
            sheet.move(to: NSPoint(x: 7, y: 15.5))
            sheet.line(to: NSPoint(x: 13.5, y: 15.5))
            sheet.appendArc(from: NSPoint(x: 15.5, y: 15.5), to: NSPoint(x: 15.5, y: 13.5), radius: 2)
            sheet.appendArc(from: NSPoint(x: 15.5, y: 2.5), to: NSPoint(x: 13.5, y: 2.5), radius: 2)
            sheet.appendArc(from: NSPoint(x: 2.5, y: 2.5), to: NSPoint(x: 2.5, y: 4.5), radius: 2)
            sheet.line(to: NSPoint(x: 2.5, y: 11))
            sheet.close()
            sheet.move(to: NSPoint(x: 2.5, y: 11))
            sheet.line(to: NSPoint(x: 7, y: 11))
            sheet.line(to: NSPoint(x: 7, y: 15.5))
            sheet.move(to: NSPoint(x: 5.5, y: 6.5))
            sheet.curve(to: NSPoint(x: 12.5, y: 7), controlPoint1: NSPoint(x: 8, y: 10.5), controlPoint2: NSPoint(x: 9.5, y: 3.5))
            sheet.lineWidth = 1.3
            sheet.lineJoinStyle = .round
            sheet.lineCapStyle = .round
            sheet.stroke()
            return true
        }
        image.isTemplate = true
        return image
    }

    /// Drawn on a 1024 canvas.
    private static func drawApp() {
        let tile = NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 186, yRadius: 186)
        NSGradient(starting: Tema.hex(0x9a74e0), ending: Tema.hex(0x5c38a3))?.draw(in: tile, angle: -90)

        let cg = NSGraphicsContext.current!.cgContext
        cg.saveGState()
        cg.translateBy(x: 512, y: 508)
        cg.rotate(by: -5 * .pi / 180)
        let s: CGFloat = 270, r: CGFloat = 44, f: CGFloat = 150
        let sheet = NSBezierPath()
        sheet.move(to: NSPoint(x: -s + f, y: s))
        sheet.appendArc(from: NSPoint(x: s, y: s), to: NSPoint(x: s, y: -s), radius: r)
        sheet.appendArc(from: NSPoint(x: s, y: -s), to: NSPoint(x: -s, y: -s), radius: r)
        sheet.appendArc(from: NSPoint(x: -s, y: -s), to: NSPoint(x: -s, y: s), radius: r)
        sheet.line(to: NSPoint(x: -s, y: s - f))
        sheet.close()
        NSGraphicsContext.saveGraphicsState()
        let shadow = NSShadow()
        shadow.shadowColor = Tema.hex(0x1a0b3d, 0.4)
        shadow.shadowBlurRadius = 46
        // Shadow offsets are in pixels, not canvas units.
        shadow.shadowOffset = NSSize(width: 0, height: -cg.ctm.d * 20)
        shadow.shadowBlurRadius = abs(cg.ctm.a) * 46
        shadow.set()
        Tema.hex(0xf7f3fd).setFill()
        sheet.fill()
        NSGraphicsContext.restoreGraphicsState()

        let flap = NSBezierPath()
        flap.move(to: NSPoint(x: -s + f, y: s))
        flap.appendArc(from: NSPoint(x: -s + f, y: s - f), to: NSPoint(x: -s, y: s - f), radius: 36)
        flap.line(to: NSPoint(x: -s, y: s - f))
        flap.close()
        Tema.hex(0xcfbdf0).setFill()
        flap.fill()

        func line(_ a: NSPoint, _ b: NSPoint) {
            let p = NSBezierPath()
            p.move(to: a)
            p.line(to: b)
            p.lineWidth = 34
            p.lineCapStyle = .round
            Tema.hex(0xd9cdf2).setStroke()
            p.stroke()
        }
        line(NSPoint(x: -170, y: 30), NSPoint(x: 165, y: 30))
        line(NSPoint(x: -170, y: -62), NSPoint(x: 80, y: -62))

        let stroke = NSBezierPath()
        stroke.move(to: NSPoint(x: -168, y: -166))
        stroke.curve(to: NSPoint(x: -40, y: -160), controlPoint1: NSPoint(x: -135, y: -90), controlPoint2: NSPoint(x: -85, y: -215))
        stroke.curve(to: NSPoint(x: 100, y: -158), controlPoint1: NSPoint(x: 5, y: -100), controlPoint2: NSPoint(x: 30, y: -205))
        stroke.lineWidth = 36
        stroke.lineCapStyle = .round
        Tema.hex(0x7a52c7).setStroke()
        stroke.stroke()
        cg.restoreGState()
    }

    static func png(pixels: Int) -> Data? {
        guard let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels, bitsPerSample: 8,
                                         samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                         colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0),
              let context = NSGraphicsContext(bitmapImageRep: rep) else { return nil }
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = context
        context.cgContext.scaleBy(x: CGFloat(pixels) / 1024, y: CGFloat(pixels) / 1024)
        drawApp()
        NSGraphicsContext.restoreGraphicsState()
        return rep.representation(using: .png, properties: [:])
    }

    static func writeIconset(to folder: URL) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        for size in [16, 32, 128, 256, 512] {
            for scale in [1, 2] {
                let name = "icon_\(size)x\(size)\(scale == 2 ? "@2x" : "").png"
                try png(pixels: size * scale)?.write(to: folder.appendingPathComponent(name))
            }
        }
    }
}
