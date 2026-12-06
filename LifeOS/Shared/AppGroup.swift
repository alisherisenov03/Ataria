import Foundation

/// Общий контейнер приложения и виджета (App Group). Идентификатор задаётся в Info.plist ключом `LifeOSAppGroup`
/// (значение берётся из build setting `APP_GROUP_ID` в project.yml).
enum AppGroup {
    static var identifier: String? {
        Bundle.main.object(forInfoDictionaryKey: "LifeOSAppGroup") as? String
    }

    /// Папка с базой. Если App Group недоступна (например, не настроена подпись) — папка приложения;
    /// в этом случае виджет не увидит данные, а приложение продолжит работать.
    static var dataDirectory: URL {
        if let id = identifier, !id.isEmpty, !id.contains("$("),
           let url = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: id) {
            return url.appendingPathComponent("LifeOS", isDirectory: true)
        }
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0]
        return base.appendingPathComponent("LifeOS", isDirectory: true)
    }

    static var isShared: Bool {
        guard let id = identifier, !id.isEmpty, !id.contains("$(") else { return false }
        return FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: id) != nil
    }

    /// Календарь пользователя: системная временная зона, понедельник — первый день недели для русской локали.
    static var calendar: Calendar {
        var c = Calendar.autoupdatingCurrent
        c.locale = Locale(identifier: "ru_RU")
        c.firstWeekday = 2
        return c
    }
}
