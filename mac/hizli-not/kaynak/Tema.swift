import AppKit

/// One purple paper family, light and dark.
enum Tema {
    static func hex(_ v: Int, _ alpha: CGFloat = 1) -> NSColor {
        NSColor(srgbRed: CGFloat(v >> 16 & 255) / 255, green: CGFloat(v >> 8 & 255) / 255,
                blue: CGFloat(v & 255) / 255, alpha: alpha)
    }
    static func dynamic(_ light: Int, _ dark: Int) -> NSColor {
        NSColor(name: nil) { a in
            hex(a.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua ? dark : light)
        }
    }
    static let paper = dynamic(0xf7f3fd, 0x211c2e)
    static let ink = dynamic(0x2b2540, 0xece7f7)
    static let accent = dynamic(0x7a52c7, 0xb397f0)
    static let line = dynamic(0xd9cdf2, 0x3a3150)
    static let edge = dynamic(0xd9cdf2, 0x62528c)
    static let fold = dynamic(0xe6dcf8, 0x342c48)
    static let faded = dynamic(0x776f92, 0x9c93b6)

    static func rounded(_ size: CGFloat, _ weight: NSFont.Weight) -> NSFont {
        let base = NSFont.systemFont(ofSize: size, weight: weight)
        guard let d = base.fontDescriptor.withDesign(.rounded) else { return base }
        return NSFont(descriptor: d, size: size) ?? base
    }

    static var reduceMotion: Bool { NSWorkspace.shared.accessibilityDisplayShouldReduceMotion }
}
