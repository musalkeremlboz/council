import Carbon.HIToolbox

/// Global ⌃⌥N through Carbon; needs no permission.
enum KisaYol {
    private static var action: () -> Void = {}
    private static var ref: EventHotKeyRef?

    @discardableResult
    static func register(_ run: @escaping () -> Void) -> Bool {
        action = run
        var type = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in
            KisaYol.action()
            return noErr
        }, 1, &type, nil, nil)
        let id = EventHotKeyID(signature: OSType(0x484E_4F54), id: 1)
        return RegisterEventHotKey(UInt32(kVK_ANSI_N), UInt32(controlKey | optionKey), id,
                                   GetApplicationEventTarget(), 0, &ref) == noErr
    }
}
