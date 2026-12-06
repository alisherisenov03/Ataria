import Foundation

/// Что хочет сделать пользователь.
public enum Intent: String, Codable, Hashable, Sendable {
    case createTask, createSubtask, addSubtasks, createProject, createNote, createInbox, createReminder, createAlarm
    case addReminderToTask
    case complete, start, reschedule, postpone, cancel, delete, rename
    case disableAlarm, enableAlarm
    case link, move, extractTasks, breakdown, completeProject
    case query, search, undo
    case unknown
}

/// Раздел приложения, в котором пользователь вводит текст. Определяет действие по умолчанию.
public enum AppSection: String, Codable, Hashable, Sendable {
    case home, today, tasks, reminders, notes, alarms, projects, projectDetail, areas, archive, inbox, search, settings
}

/// Что показать по запросу «покажи …».
public enum QueryKind: String, Codable, Hashable, Sendable {
    case today, tomorrow, openTasks, overdue, completed, projects, reminders, alarms, notes, inbox, projectTasks, all
}

/// Структурированная операция — результат разбора фразы. Именно она исполняется движком.
public struct Command: Codable, Hashable, Sendable {
    public var intent: Intent
    public var raw: String
    /// Название создаваемой сущности.
    public var title: String?
    /// Полный текст (для заметок).
    public var body: String?
    /// Фраза, по которой ищется существующая сущность («съёмку первого ролика»).
    public var targetText: String?
    /// Тип искомой сущности, если он назван («будильник», «заметку», «проект»).
    public var targetKind: EntityRef.Kind?
    /// Сущность уже определена (например, выбрана при уточнении).
    public var targetRef: EntityRef?
    /// «Первую задачу» = 1, «последнюю» = -1.
    public var ordinal: Int?
    /// Указатель на предыдущий контекст: «эту задачу», «до этого», «к ней».
    public var refersToContext: Bool
    /// Название проекта, к которому относится действие («в проект YouTube»).
    public var projectText: String?
    public var projectRef: UUID?
    /// «туда», «к проекту», «в цель» без названия — использовать проект из контекста.
    public var projectFromContext: Bool
    /// Явно указано, что это подзадача/этап.
    public var explicitSubtask: Bool
    public var schedule: ScheduleParse
    /// Уже разрешённая дата (после уточнения).
    public var resolvedDue: DueDate?
    public var dueConfirmed: Bool
    /// «за 5 минут» — будильник до события.
    public var alarmOffset: Int?
    /// «и напомни за 30 минут» — дополнительный сигнал.
    public var reminderOffset: Int?
    /// «оставь будильник» при выполнении.
    public var keepAlarms: Bool
    public var query: QueryKind?
    /// Элементы списка: «добавь этапы: A, B, C».
    public var items: [String]
    /// Подсказка для заметки: это идея.
    public var isIdea: Bool
    /// Новый текст при переименовании.
    public var newTitle: String?
    /// Задача без проекта (выбрано при уточнении).
    public var skipProject: Bool
    /// Создать цель с названием `projectText`, если не найдена.
    public var createMissingProject: Bool
    /// Статус-фильтр цели («отменённый проект»).
    public var targetStatusHint: String?
    /// Тип определён по разделу/эвристике, а не явным словом.
    public var fallback: Bool

    public init(intent: Intent, raw: String) {
        self.intent = intent
        self.raw = raw
        refersToContext = false
        projectFromContext = false
        explicitSubtask = false
        schedule = ScheduleParse()
        dueConfirmed = false
        keepAlarms = false
        items = []
        isIdea = false
        skipProject = false
        createMissingProject = false
        fallback = false
    }
}

/// Вариант ответа на уточняющий вопрос: подпись и готовая к исполнению команда.
public struct ClarificationOption: Codable, Hashable, Sendable, Identifiable {
    public var id: UUID
    public var label: String
    public var command: Command?

    public init(label: String, command: Command?) {
        self.id = UUID()
        self.label = label
        self.command = command
    }
}

/// Состояние ожидания ответа пользователя.
public enum PendingQuestion: Codable, Hashable, Sendable {
    /// Выбор из вариантов.
    case choice(question: String, options: [ClarificationOption])
    /// Ожидание текста (например, «О чём напомнить?»): ответ подставляется в `title`.
    case awaitingTitle(question: String, command: Command)
}
