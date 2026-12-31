import Foundation

/// Pure text rules: Markdown <-> editor text, lists, titles.
enum Metin {
    static let open = "☐"
    static let done = "☑"

    static func split(_ line: String) -> (indent: String, rest: String) {
        let indent = line.prefix { $0 == " " || $0 == "\t" }
        return (String(indent), String(line.dropFirst(indent.count)))
    }

    private static func mapLines(_ text: String, _ change: (String) -> String) -> String {
        text.replacingOccurrences(of: "\r\n", with: "\n")
            .split(separator: "\n", omittingEmptySubsequences: false)
            .map { line in
                let p = split(String(line))
                return p.indent + change(p.rest)
            }
            .joined(separator: "\n")
    }

    static func toEditor(_ markdown: String) -> String {
        mapLines(markdown) { s in
            if s.hasPrefix("- [ ] ") { return open + " " + s.dropFirst(6) }
            if s.hasPrefix("- [x] ") || s.hasPrefix("- [X] ") { return done + " " + s.dropFirst(6) }
            return s
        }
    }

    static func toMarkdown(_ editor: String) -> String {
        mapLines(editor) { s in
            if s.hasPrefix(open + " ") { return "- [ ] " + s.dropFirst(2) }
            if s.hasPrefix(done + " ") { return "- [x] " + s.dropFirst(2) }
            return s
        }
    }

    /// The list marker at the start of a line (after its indent) and the marker the next line gets.
    static func marker(_ rest: String) -> (now: String, next: String)? {
        if rest.hasPrefix(open + " ") || rest.hasPrefix(done + " ") { return (String(rest.prefix(2)), open + " ") }
        if rest.hasPrefix("- ") { return ("- ", "- ") }
        let digits = rest.prefix { $0.isASCII && $0.isNumber }
        if !digits.isEmpty, digits.count < 6, rest.dropFirst(digits.count).hasPrefix(". "), let n = Int(digits) {
            return (digits + ". ", "\(n + 1). ")
        }
        return nil
    }

    enum Return: Equatable {
        case plain
        case insert(String)
        /// Empty list item: the whole line becomes empty.
        case endList
    }

    /// `column` is the caret position inside `line`, in UTF-16 units.
    static func onReturn(line: String, column: Int) -> Return {
        let p = split(line)
        guard let m = marker(p.rest), column >= p.indent.utf16.count + m.now.utf16.count else { return .plain }
        if p.rest.dropFirst(m.now.count).allSatisfy({ $0.isWhitespace }) { return .endList }
        return .insert("\n" + p.indent + m.next)
    }

    /// What typing a space turns into a to-do box: the typed prefix, or nil.
    static func todoShorthand(_ lineUpToCaret: String) -> String? {
        let rest = split(lineUpToCaret).rest
        return ["[] ", "[ ] ", "- [] ", "- [ ] "].contains(rest) ? rest : nil
    }

    private static func content(_ markdownLine: String) -> String {
        var s = split(toEditor(markdownLine)).rest
        if let m = marker(s) { s = String(s.dropFirst(m.now.count)) }
        while s.hasPrefix("#") { s.removeFirst() }
        s = s.trimmingCharacters(in: .whitespaces)
        return ["-", open, done].contains(s) ? "" : s
    }

    /// True when there is nothing but blank lines and empty list markers.
    static func isBlank(_ markdown: String) -> Bool {
        markdown.split(whereSeparator: \.isNewline).allSatisfy { content(String($0)).isEmpty }
    }

    static func title(_ markdown: String, limit: Int = 48) -> String {
        for line in markdown.split(whereSeparator: \.isNewline) {
            let s = content(String(line))
            if s.isEmpty { continue }
            return s.count > limit ? s.prefix(limit).trimmingCharacters(in: .whitespaces) + "…" : s
        }
        return ""
    }
}
