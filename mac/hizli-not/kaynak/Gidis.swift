import AppKit

/// The way back: a picture of the window shrinks into its bottom right corner. The window itself is gone at once,
/// so the keyboard is in the app underneath again before the picture has left.
final class Gidis {
    static let seconds = 0.36
    let panel: NSPanel
    private let picture = NSView()
    private var generation = 0

    init() {
        panel = NSPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.ignoresMouseEvents = true
        panel.hidesOnDeactivate = false
        panel.isReleasedWhenClosed = false
        panel.animationBehavior = .none
        picture.wantsLayer = true
        picture.layer?.contentsGravity = .resize
        panel.contentView = picture
    }

    static func end(of frame: NSRect) -> NSRect {
        let w = frame.width * 0.3, h = frame.height * 0.3
        return NSRect(x: frame.maxX - w, y: frame.minY, width: w, height: h)
    }

    /// Call while `window` is still on screen.
    func leave(from window: NSWindow) {
        guard let image = Gidis.photo(of: window) else { return }
        generation += 1
        let mine = generation
        let still = Tema.reduceMotion
        picture.layer?.contents = image
        panel.level = window.level
        panel.collectionBehavior = window.collectionBehavior
        panel.setFrame(window.frame, display: true)
        panel.alphaValue = 1
        panel.orderFrontRegardless()
        NSAnimationContext.runAnimationGroup({ context in
            context.duration = Gidis.seconds
            context.timingFunction = CAMediaTimingFunction(controlPoints: 0.45, 0, 0.75, 0.55)
            if !still { panel.animator().setFrame(Gidis.end(of: window.frame), display: true) }
        }, completionHandler: { [weak self] in
            if self?.generation == mine { self?.stop() }
        })
        // Stays solid for most of the way, so that the eye can follow it.
        NSAnimationContext.runAnimationGroup { context in
            context.duration = Gidis.seconds
            context.timingFunction = still ? CAMediaTimingFunction(name: .linear) : CAMediaTimingFunction(controlPoints: 0.7, 0, 0.9, 0.6)
            panel.animator().alphaValue = 0
        }
    }

    func stop() {
        generation += 1
        panel.orderOut(nil)
        picture.layer?.contents = nil
    }

    /// The window as it looks, native close button and round corners included.
    static func photo(of window: NSWindow) -> CGImage? {
        guard let frame = window.contentView?.superview, let rep = frame.bitmapImageRepForCachingDisplay(in: frame.bounds) else { return nil }
        frame.cacheDisplay(in: frame.bounds, to: rep)
        guard let square = rep.cgImage,
              let cg = CGContext(data: nil, width: square.width, height: square.height, bitsPerComponent: 8, bytesPerRow: 0,
                                 space: square.colorSpace ?? CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        let all = CGRect(x: 0, y: 0, width: square.width, height: square.height)
        let r = 16 * CGFloat(square.width) / max(frame.bounds.width, 1)
        cg.addPath(CGPath(roundedRect: all, cornerWidth: r, cornerHeight: r, transform: nil))
        cg.clip()
        cg.draw(square, in: all)
        return cg.makeImage()
    }
}
