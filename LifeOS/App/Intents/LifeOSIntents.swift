import AppIntents
import LifeOSCore

/// «Команда Life OS»: любая фраза, как в поле ввода приложения. Работает из Siri, «Команд»,
/// кнопки действия и виджета «Команды». Выполняется без открытия приложения.
struct RunCommandIntent: AppIntent {
    static var title: LocalizedStringResource = "Команда Life OS"
    static var description = IntentDescription("Создать задачу, заметку, напоминание, цель или будильник одной фразой на русском.")
    static var openAppWhenRun = false

    @Parameter(title: "Что сделать", requestValueDialog: IntentDialog("Что сделать?"))
    var text: String

    static var parameterSummary: some ParameterSummary {
        Summary("Life OS: \(\.$text)")
    }

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog & ReturnsValue<String> {
        let result = await AppModel.shared.run(text)
        var message = result.message
        if result.kind == .clarification {
            let options = result.options.enumerated().map { "\($0.offset + 1). \($0.element.label)" }
            if !options.isEmpty { message += "\n" + options.joined(separator: "\n") }
            message += "\nОтветь в приложении Life OS."
        }
        return .result(value: message, dialog: IntentDialog(stringLiteral: message))
    }
}

/// Открывает приложение с курсором в поле ввода.
struct OpenQuickInputIntent: AppIntent {
    static var title: LocalizedStringResource = "Быстрый ввод Life OS"
    static var description = IntentDescription("Открыть Life OS сразу с полем ввода.")
    static var openAppWhenRun = true

    @MainActor
    func perform() async throws -> some IntentResult {
        AppModel.shared.path = []
        AppModel.shared.focusRequest += 1
        return .result()
    }
}

/// «Что у меня на сегодня» — ответ голосом/текстом без открытия приложения.
struct TodayIntent: AppIntent {
    static var title: LocalizedStringResource = "Что на сегодня"
    static var description = IntentDescription("Задачи на сегодня и просроченные.")
    static var openAppWhenRun = false

    @MainActor
    func perform() async throws -> some IntentResult & ProvidesDialog {
        let model = AppModel.shared
        let tasks = model.db.todayTasks(now: Date(), calendar: model.calendar).filter { $0.status.isOpen }
        guard !tasks.isEmpty else { return .result(dialog: "На сегодня задач нет.") }
        let lines = tasks.prefix(8).map { task -> String in
            let time = task.due?.hour.map { Fmt.time($0, task.due?.minute ?? 0) + " — " } ?? ""
            return time + task.title
        }
        let head = "На сегодня \(Fmt.count(tasks.count, "задача", "задачи", "задач")):"
        return .result(dialog: IntentDialog(stringLiteral: ([head] + lines).joined(separator: "\n")))
    }
}

struct LifeOSShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: RunCommandIntent(),
                    phrases: ["Запиши в \(.applicationName)", "Добавь в \(.applicationName)", "Команда \(.applicationName)"],
                    shortTitle: "Команда",
                    systemImageName: "text.bubble")
        AppShortcut(intent: TodayIntent(),
                    phrases: ["Что на сегодня в \(.applicationName)", "Мои задачи в \(.applicationName)"],
                    shortTitle: "Что на сегодня",
                    systemImageName: "checklist")
        AppShortcut(intent: OpenQuickInputIntent(),
                    phrases: ["Быстрый ввод \(.applicationName)", "Открой ввод в \(.applicationName)"],
                    shortTitle: "Быстрый ввод",
                    systemImageName: "square.and.pencil")
    }
}
