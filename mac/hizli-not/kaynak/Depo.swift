import Foundation

struct Not: Codable, Equatable {
    struct Attempt: Codable, Equatable {
        var id: String
        var text: String
        var note: String
    }
    var local: String
    var server = ""
    var text = ""
    /// The text the server last confirmed.
    var sent = ""
    var url: String?
    var changed = Date()
    /// The request being tried, so that a retry of the same text keeps its id.
    var attempt: Attempt?
    /// Text the server refused; it is not sent again until it changes.
    var rejected: String?
    var error: String?

    var unsent: Bool { text != sent }
}

/// Every note on disk, written at once on each change.
final class Depo {
    static let keptSent = 50
    private(set) var notes: [Not] = []
    let file: URL

    static var standardFolder: URL {
        FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("Hizli Not", isDirectory: true)
    }

    init(folder: URL = Depo.standardFolder) {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true,
                                                 attributes: [.posixPermissions: 0o700])
        file = folder.appendingPathComponent("notlar.json")
        guard FileManager.default.fileExists(atPath: file.path) else { return }
        if let data = try? Data(contentsOf: file), let list = try? JSONDecoder().decode([Not].self, from: data) {
            notes = list
        } else {
            // Unreadable: set it aside instead of writing over it.
            let aside = folder.appendingPathComponent("notlar.bozuk-\(Int(Date().timeIntervalSince1970)).json")
            try? FileManager.default.moveItem(at: file, to: aside)
        }
    }

    func note(_ local: String) -> Not? { notes.first { $0.local == local } }

    var recent: [Not] { notes.sorted { $0.changed > $1.changed } }

    /// Takes the editor's current Markdown for a note.
    func write(_ local: String, text: String, now: Date = Date()) {
        let i = notes.firstIndex { $0.local == local }
        if Metin.isBlank(text) {
            guard let i else { return }
            if notes[i].server.isEmpty && notes[i].attempt == nil {
                notes.remove(at: i)
            } else if !notes[i].sent.isEmpty {
                // An emptied note is not sent; the last confirmed text stays.
                notes[i].text = notes[i].sent
            }
        } else if let i {
            guard notes[i].text != text else { return }
            notes[i].text = text
            notes[i].changed = now
        } else {
            notes.append(Not(local: local, text: text, changed: now))
        }
        save()
    }

    func change(_ local: String, _ edit: (inout Not) -> Void) {
        guard let i = notes.firstIndex(where: { $0.local == local }) else { return }
        edit(&notes[i])
        save()
    }

    private func trim() {
        let sent = notes.filter { !$0.unsent }.sorted { $0.changed > $1.changed }
        guard sent.count > Depo.keptSent else { return }
        let drop = Set(sent.dropFirst(Depo.keptSent).map(\.local))
        notes.removeAll { drop.contains($0.local) }
    }

    @discardableResult
    func save() -> Bool {
        trim()
        guard let data = try? JSONEncoder().encode(notes) else { return false }
        // Created with mode 600 from the start, then moved over the old file in one step.
        let temp = file.path + ".yeni"
        unlink(temp)
        let fd = open(temp, O_WRONLY | O_CREAT | O_EXCL, 0o600)
        guard fd >= 0 else { return false }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: false)
        var ok = (try? handle.write(contentsOf: data)) != nil
        ok = fsync(fd) == 0 && ok
        close(fd)
        return ok && rename(temp, file.path) == 0
    }
}
