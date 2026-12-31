import Foundation

/// Corner geometry, in global screen coordinates (origin bottom left).
enum Kose {
    static let reach: CGFloat = 3
    static let leave: CGFloat = 130

    static func corner(of screen: CGRect) -> CGPoint { CGPoint(x: screen.maxX, y: screen.minY) }

    /// The screen whose bottom right corner the pointer is touching, if any.
    static func hit(_ p: CGPoint, screens: [CGRect]) -> Int? {
        screens.firstIndex { s in
            s.insetBy(dx: -0.5, dy: -0.5).contains(p) && s.maxX - p.x <= reach && p.y - s.minY <= reach
        }
    }

    static func isFar(_ p: CGPoint, from screen: CGRect) -> Bool {
        let c = corner(of: screen)
        return hypot(p.x - c.x, p.y - c.y) > leave
    }

    /// The screen under the pointer (edges included); falls back to the first one.
    static func screen(at p: CGPoint, screens: [CGRect]) -> Int {
        screens.firstIndex { $0.insetBy(dx: -1, dy: -1).contains(p) } ?? 0
    }

    /// Frame of the note window in the bottom right of the usable area.
    static func windowFrame(size: CGSize, visible: CGRect, margin: CGFloat = 14) -> CGRect {
        let w = min(size.width, visible.width - 2 * margin)
        let h = min(size.height, visible.height - 2 * margin)
        return CGRect(x: visible.maxX - margin - w, y: visible.minY + margin, width: w, height: h)
    }
}
