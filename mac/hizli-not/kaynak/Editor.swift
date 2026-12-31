import AppKit

/// Plain text editor: title line, lists, to-do boxes.
final class Editor: NSTextView {
    static let body = NSFont.systemFont(ofSize: 14)
    static let titleFont = Tema.rounded(19, .bold)
    var onText: () -> Void = {}
    var onEscape: () -> Void = {}

    static func make(width: CGFloat) -> Editor {
        let storage = NSTextStorage()
        let manager = NSLayoutManager()
        storage.addLayoutManager(manager)
        let container = NSTextContainer(size: NSSize(width: width, height: .greatestFiniteMagnitude))
        container.widthTracksTextView = true
        manager.addTextContainer(container)
        let v = Editor(frame: NSRect(x: 0, y: 0, width: width, height: 100), textContainer: container)
        v.isRichText = false
        v.importsGraphics = false
        v.allowsUndo = true
        v.drawsBackground = false
        v.isVerticallyResizable = true
        v.autoresizingMask = [.width]
        v.maxSize = NSSize(width: CGFloat.greatestFiniteMagnitude, height: CGFloat.greatestFiniteMagnitude)
        v.textContainerInset = NSSize(width: 15, height: 12)
        v.insertionPointColor = Tema.accent
        v.selectedTextAttributes = [.backgroundColor: Tema.line]
        v.isContinuousSpellCheckingEnabled = true
        v.isAutomaticDashSubstitutionEnabled = false
        v.isAutomaticQuoteSubstitutionEnabled = false
        v.isAutomaticTextReplacementEnabled = false
        v.restyle()
        return v
    }

    var markdown: String { Metin.toMarkdown(string) }

    /// Replaces everything when another note is shown; nothing to undo across notes.
    func load(_ markdown: String) {
        string = Metin.toEditor(markdown)
        undoManager?.removeAllActions()
        restyle()
        setSelectedRange(NSRange(location: (string as NSString).length, length: 0))
        needsDisplay = true
    }

    private static func attributes(title: Bool) -> [NSAttributedString.Key: Any] {
        let p = NSMutableParagraphStyle()
        p.lineSpacing = 3
        p.paragraphSpacing = title ? 7 : 2
        return [.font: title ? titleFont : body, .foregroundColor: Tema.ink, .paragraphStyle: p]
    }

    func restyle() {
        guard let storage = textStorage, !hasMarkedText() else { return }
        let text = storage.string as NSString
        storage.beginEditing()
        var at = 0
        while at < text.length {
            let range = text.lineRange(for: NSRange(location: at, length: 0))
            let title = at == 0
            storage.setAttributes(Editor.attributes(title: title), range: range)
            let line = text.substring(with: range).trimmingCharacters(in: .newlines)
            let p = Metin.split(line)
            let start = at + p.indent.utf16.count
            if let m = Metin.marker(p.rest) {
                let box = p.rest.hasPrefix(Metin.open) || p.rest.hasPrefix(Metin.done)
                let mark = NSRange(location: start, length: box ? 1 : m.now.utf16.count - 1)
                storage.addAttribute(.foregroundColor, value: Tema.accent, range: mark)
                if box {
                    storage.addAttribute(.font, value: NSFont.systemFont(ofSize: title ? 20 : 17), range: mark)
                    storage.addAttribute(.cursor, value: NSCursor.pointingHand, range: mark)
                }
                if p.rest.hasPrefix(Metin.done + " ") {
                    let rest = NSRange(location: start + 2, length: line.utf16.count - p.indent.utf16.count - 2)
                    storage.addAttributes([.foregroundColor: Tema.faded, .strikethroughColor: Tema.faded,
                                           .strikethroughStyle: NSUnderlineStyle.single.rawValue], range: rest)
                }
            }
            at = NSMaxRange(range)
        }
        storage.endEditing()
        let caret = selectedRange().location
        let first = text.length == 0 || text.lineRange(for: NSRange(location: min(caret, text.length), length: 0)).location == 0
        typingAttributes = Editor.attributes(title: first)
    }

    override func didChangeText() {
        super.didChangeText()
        restyle()
        needsDisplay = true
        onText()
    }

    private func replace(_ range: NSRange, with s: String) {
        guard shouldChangeText(in: range, replacementString: s) else { return }
        textStorage?.replaceCharacters(in: range, with: s)
        setSelectedRange(NSRange(location: range.location + s.utf16.count, length: 0))
        didChangeText()
    }

    private func currentLine() -> (start: Int, text: String, column: Int) {
        let ns = string as NSString
        let caret = selectedRange().location
        let range = ns.lineRange(for: NSRange(location: caret, length: 0))
        return (range.location, ns.substring(with: range).trimmingCharacters(in: .newlines), caret - range.location)
    }

    override func insertText(_ insertString: Any, replacementRange: NSRange) {
        super.insertText(insertString, replacementRange: replacementRange)
        guard (insertString as? String) == " " else { return }
        let line = currentLine()
        let upTo = (line.text as NSString).substring(to: min(line.column, line.text.utf16.count))
        guard let typed = Metin.todoShorthand(upTo) else { return }
        let indent = Metin.split(upTo).indent.utf16.count
        breakUndoCoalescing()
        replace(NSRange(location: line.start + indent, length: typed.utf16.count), with: Metin.open + " ")
    }

    override func insertNewline(_ sender: Any?) {
        let line = currentLine()
        switch selectedRange().length == 0 ? Metin.onReturn(line: line.text, column: line.column) : .plain {
        case .plain: super.insertNewline(sender)
        case .insert(let s): replace(selectedRange(), with: s)
        case .endList: replace(NSRange(location: line.start, length: line.text.utf16.count), with: "")
        }
    }

    /// The character index of a to-do box under the point, if any.
    private func box(at point: NSPoint) -> Int? {
        guard let manager = layoutManager, let container = textContainer else { return nil }
        let p = NSPoint(x: point.x - textContainerOrigin.x, y: point.y - textContainerOrigin.y)
        let glyph = manager.glyphIndex(for: p, in: container)
        let index = manager.characterIndexForGlyph(at: glyph)
        let ns = string as NSString
        guard index < ns.length, [Metin.open, Metin.done].contains(ns.substring(with: NSRange(location: index, length: 1))) else { return nil }
        let rect = manager.boundingRect(forGlyphRange: NSRange(location: glyph, length: 1), in: container)
        return rect.insetBy(dx: -4, dy: -2).contains(p) ? index : nil
    }

    override func mouseDown(with event: NSEvent) {
        guard let i = box(at: convert(event.locationInWindow, from: nil)) else { return super.mouseDown(with: event) }
        let range = NSRange(location: i, length: 1)
        let caret = selectedRange()
        let next = (string as NSString).substring(with: range) == Metin.open ? Metin.done : Metin.open
        replace(range, with: next)
        setSelectedRange(caret)
    }

    override func paste(_ sender: Any?) {
        guard let s = NSPasteboard.general.string(forType: .string) else { return }
        insertText(Metin.toEditor(s), replacementRange: selectedRange())
    }

    override func cancelOperation(_ sender: Any?) { onEscape() }

    override func draw(_ dirtyRect: NSRect) {
        super.draw(dirtyRect)
        guard string.isEmpty, !hasMarkedText() else { return }
        let origin = NSPoint(x: textContainerOrigin.x + (textContainer?.lineFragmentPadding ?? 0), y: textContainerOrigin.y)
        ("Not al…" as NSString).draw(at: origin, withAttributes: [.font: Editor.titleFont, .foregroundColor: Tema.faded.withAlphaComponent(0.6)])
    }
}
