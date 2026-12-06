import Foundation

/// Действие во внешней системе (EventKit, AlarmKit, уведомления), которое нужно выполнить после изменения данных.
/// Эффекты вычисляются сравнением базы «до» и «после», поэтому ни одно изменение не теряется.
public enum SideEffect: Hashable, Sendable {
    /// Создать/обновить запись в Apple «Напоминания» (или локальные уведомления, если синхронизация выключена).
    case syncTask(UUID)
    /// Задача удалена: убрать запись из Apple «Напоминания» и её уведомления.
    case removeTaskSync(taskID: UUID, link: ReminderSyncLink?)
    /// Запланировать/перепланировать будильник.
    case scheduleAlarm(UUID)
    /// Будильник удалён.
    case cancelAlarm(alarmID: UUID, systemID: UUID?, mechanism: AlarmMechanism)
}

public enum ResultKind: String, Codable, Hashable, Sendable {
    case success, info, clarification, error
}

/// Запрос к подключаемому AI-модулю (по явной команде «разбей цель на этапы»).
public struct AssistantRequest: Hashable, Sendable {
    public var projectID: UUID
    public var projectTitle: String
}

public struct CommandResult: Sendable {
    public var kind: ResultKind
    public var message: String
    /// Найденные/затронутые сущности для отображения списком.
    public var items: [EntityRef]
    public var options: [ClarificationOption]
    public var effects: [SideEffect]
    public var command: Command?
    public var assistantRequest: AssistantRequest?

    public init(kind: ResultKind, message: String, items: [EntityRef] = [], options: [ClarificationOption] = [],
                effects: [SideEffect] = [], command: Command? = nil) {
        self.kind = kind
        self.message = message
        self.items = items
        self.options = options
        self.effects = effects
        self.command = command
        self.assistantRequest = nil
    }

    public static func info(_ message: String, items: [EntityRef] = []) -> CommandResult {
        CommandResult(kind: .info, message: message, items: items)
    }

    public static func error(_ message: String) -> CommandResult {
        CommandResult(kind: .error, message: message)
    }
}

/// Контекст диалога: что пользователь создавал/открывал последним.
public struct ConversationContext: Codable, Hashable, Sendable {
    public var lastTaskID: UUID?
    public var lastProjectID: UUID?
    public var lastNoteID: UUID?
    public var lastAlarmID: UUID?
    public var lastListing: [EntityRef]
    public var lastActionAt: Date?
    public var pending: PendingQuestion?
    /// Сущность, открытая на экране (карточка задачи, проекта, заметки).
    public var focused: EntityRef?
    public var section: AppSection

    /// Сколько живут неявные ссылки («это», «туда»).
    public static let referenceLifetime: TimeInterval = 2 * 3600

    public init() {
        lastListing = []
        section = .home
    }

    public func isFresh(now: Date) -> Bool {
        guard let last = lastActionAt else { return false }
        return now.timeIntervalSince(last) < Self.referenceLifetime
    }
}

// MARK: - Отпечатки для синхронизации

public enum SyncFingerprint {
    /// Поля, которые читаются обратно из EventKit.
    public static func remote(title: String, isCompleted: Bool, due: DueDate?) -> String {
        let d = due.map { "\($0.year)-\($0.month)-\($0.day) \($0.hour.map(String.init) ?? "-"):\($0.minute.map(String.init) ?? "-")" } ?? "none"
        return "\(title.trimmingCharacters(in: .whitespacesAndNewlines))|\(isCompleted)|\(d)"
    }

    public static func remote(of task: LifeTask) -> String {
        remote(title: task.title, isCompleted: task.status == .done, due: task.due)
    }

    /// Всё, что отправляется в EventKit.
    public static func push(_ task: LifeTask, in db: LifeDatabase) -> String {
        let alerts = db.alerts(for: task.id).map { String($0.offsetMinutes) }.joined(separator: ",")
        let project = db.project(task.projectID)?.title ?? ""
        let parent = db.task(task.parentID)?.title ?? ""
        let rec = task.recurrence.map { "\($0.frequency.rawValue)/\($0.interval)/\($0.weekdays)" } ?? ""
        return [remote(of: task), task.details, task.status.rawValue, alerts, project, parent, rec, task.kind.rawValue]
            .joined(separator: "§")
    }

    static func alarm(_ a: LifeAlarm) -> String {
        "\(a.label)|\(a.hour):\(a.minute)|\(String(describing: a.date))|\(a.repeatWeekdays)|\(a.enabled)|\(a.snoozeMinutes)"
    }
}

// MARK: - Вычисление эффектов

public enum EffectPlanner {
    public static func effects(from old: LifeDatabase, to new: LifeDatabase) -> [SideEffect] {
        var result: [SideEffect] = []
        let oldTasks = Dictionary(old.tasks.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        for task in new.tasks {
            let before = oldTasks[task.id]
            if before == nil || SyncFingerprint.push(before!, in: old) != SyncFingerprint.push(task, in: new)
                || before?.syncDetached != task.syncDetached {
                result.append(.syncTask(task.id))
            }
        }
        let newTaskIDs = Set(new.tasks.map(\.id))
        for task in old.tasks where !newTaskIDs.contains(task.id) {
            result.append(.removeTaskSync(taskID: task.id, link: task.sync))
        }
        let oldAlarms = Dictionary(old.alarms.map { ($0.id, $0) }, uniquingKeysWith: { a, _ in a })
        for alarm in new.alarms {
            if let before = oldAlarms[alarm.id], SyncFingerprint.alarm(before) == SyncFingerprint.alarm(alarm) { continue }
            result.append(.scheduleAlarm(alarm.id))
        }
        let newAlarmIDs = Set(new.alarms.map(\.id))
        for alarm in old.alarms where !newAlarmIDs.contains(alarm.id) {
            result.append(.cancelAlarm(alarmID: alarm.id, systemID: alarm.systemID, mechanism: alarm.mechanism))
        }
        return result
    }
}
