import AppKit
import ServiceManagement

let arguments = Array(CommandLine.arguments.dropFirst())

switch arguments.first {
case "--dene":
    exit(Deneme.run())

case "--anahtar":
    let key = Anahtar.readFromInput()
    guard !key.isEmpty, key.allSatisfy({ $0.isASCII && !$0.isWhitespace }) else {
        FileHandle.standardError.write(Data("anahtar okunamadı\n".utf8))
        exit(1)
    }
    let status = Anahtar.store(key)
    guard status == errSecSuccess else {
        FileHandle.standardError.write(Data("anahtar saklanamadı (\(status))\n".utf8))
        exit(1)
    }
    DistributedNotificationCenter.default().postNotificationName(keyChangedNotice, object: nil, userInfo: nil, deliverImmediately: true)
    print("tamam")
    exit(0)

case "--giris":
    // Opens with the Mac from now on, as the menu's "Girişte aç" does.
    do { try SMAppService.mainApp.register() } catch {
        FileHandle.standardError.write(Data("girişe eklenemedi: \(error.localizedDescription)\n".utf8))
        exit(1)
    }
    print(SMAppService.mainApp.status == .enabled ? "tamam" : "Sistem Ayarları'nda onay bekliyor")
    exit(0)

case "--resim" where arguments.count == 4:
    _ = NSApplication.shared
    NSApp.setActivationPolicy(.prohibited)
    exit(Resim.make(path: arguments[1], theme: arguments[2], state: arguments[3]) ? 0 : 1)

case "--ikon" where arguments.count == 2:
    exit((try? Ikon.writeIconset(to: URL(fileURLWithPath: arguments[1]))) == nil ? 1 : 0)

default:
    // One instance only: the lock is held for as long as the app lives.
    try? FileManager.default.createDirectory(at: Depo.standardFolder, withIntermediateDirectories: true,
                                             attributes: [.posixPermissions: 0o700])
    let lock = open(Depo.standardFolder.appendingPathComponent("kilit").path, O_CREAT | O_RDWR, 0o600)
    if lock < 0 || flock(lock, LOCK_EX | LOCK_NB) != 0 {
        DistributedNotificationCenter.default().postNotificationName(newNoteNotice, object: nil, userInfo: nil, deliverImmediately: true)
        exit(0)
    }
    let app = NSApplication.shared
    let delegate = Uygulama()
    app.delegate = delegate
    app.setActivationPolicy(.accessory)
    app.run()
}
