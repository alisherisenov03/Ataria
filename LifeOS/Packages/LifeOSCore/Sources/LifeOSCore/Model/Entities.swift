import Foundation

// MARK: - Ссылки на сущности

/// Универсальная ссылка на любую сущность системы. Все связи строятся через ID, а не через копирование текста.
public struct EntityRef: Codable, Hashable, Sendable {
    public enum Kind: String, Codable, Sendable, CaseIterable {
        case area, project, task, note, alarm, reminder, tag
    }
    public var kind: Kind
    public var id: UUID

    public init(_ kind: Kind, _ id: UUID) {
        self.kind = kind
        self.id = id
    }
}

// MARK: - Дата выполнения

/// Дата (и, возможно, время) задачи. Хранится компонентами, а не `Date`,
/// чтобы задача «на завтра» без времени не превращалась в «завтра 00:00» и корректно
/// переносилась в `dueDateComponents` EventKit.
public struct DueDate: Codable, Hashable, Sendable {
    public var year: Int
    public var month: Int
    public var day: Int
    public var hour: Int?
    public var minute: Int?

    public init(year: Int, month: Int, day: Int, hour: Int? = nil, minute: Int? = nil) {
        self.year = year
        self.month = month
        self.day = day
        self.hour = hour
        self.minute = hour == nil ? nil : (minute ?? 0)
    }

    public init(date: Date, hasTime: Bool, calendar: Calendar) {
        let c = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: date)
        self.init(year: c.year!, month: c.month!, day: c.day!,
                  hour: hasTime ? c.hour : nil, minute: hasTime ? c.minute : nil)
    }

    public var hasTime: Bool { hour != nil }

    public var dateComponents: DateComponents {
        var c = DateComponents(year: year, month: month, day: day)
        if let hour {
            c.hour = hour
            c.minute = minute ?? 0
        }
        return c
    }

    /// Точный момент: для задач без времени — начало дня.
    public func date(in calendar: Calendar) -> Date {
        var c = DateComponents(year: year, month: month, day: day, hour: hour ?? 0, minute: minute ?? 0)
        c.timeZone = calendar.timeZone
        return calendar.date(from: c) ?? Date.distantFuture
    }

    public func startOfDay(in calendar: Calendar) -> Date {
        calendar.date(from: DateComponents(year: year, month: month, day: day)) ?? Date.distantFuture
    }

    public func withTime(hour: Int?, minute: Int?) -> DueDate {
        DueDate(year: year, month: month, day: day, hour: hour, minute: minute)
    }

    public func withDay(of other: DueDate) -> DueDate {
        DueDate(year: other.year, month: other.month, day: other.day, hour: hour, minute: minute)
    }

    public func isSameDay(as other: DueDate) -> Bool {
        year == other.year && month == other.month && day == other.day
    }
}

// MARK: - Повторение

public struct Recurrence: Codable, Hashable, Sendable {
    public enum Frequency: String, Codable, Sendable {
        case daily, weekly, monthly, yearly
    }
    public var frequency: Frequency
    public var interval: Int
    /// Дни недели в нотации `Calendar`: 1 — воскресенье … 7 — суббота. Только для `.weekly`.
    public var weekdays: [Int]

    public init(frequency: Frequency, interval: Int = 1, weekdays: [Int] = []) {
        self.frequency = frequency
        self.interval = max(1, interval)
        self.weekdays = weekdays.sorted()
    }

    public static let daily = Recurrence(frequency: .daily)
    public static let weekdaysOnly = Recurrence(frequency: .weekly, weekdays: [2, 3, 4, 5, 6])
    public static let weekends = Recurrence(frequency: .weekly, weekdays: [1, 7])

    /// Следующее наступление строго после `after` для заданного времени суток.
    public func nextOccurrence(after: Date, hour: Int, minute: Int, anchorDay: DueDate?, calendar: Calendar) -> Date? {
        let startDay = calendar.startOfDay(for: after)
        for offset in 0...400 {
            guard let day = calendar.date(byAdding: .day, value: offset, to: startDay),
                  let candidate = calendar.date(bySettingHour: hour, minute: minute, second: 0, of: day),
                  candidate > after else { continue }
            if matches(day: day, anchorDay: anchorDay, calendar: calendar) { return candidate }
        }
        return nil
    }

    public func matches(day: Date, anchorDay: DueDate?, calendar: Calendar) -> Bool {
        let weekday = calendar.component(.weekday, from: day)
        switch frequency {
        case .daily:
            guard interval > 1, let anchorDay else { return true }
            let days = calendar.dateComponents([.day], from: anchorDay.startOfDay(in: calendar), to: calendar.startOfDay(for: day)).day ?? 0
            return days >= 0 && days % interval == 0
        case .weekly:
            if weekdays.isEmpty {
                guard let anchorDay else { return true }
                return calendar.component(.weekday, from: anchorDay.startOfDay(in: calendar)) == weekday
            }
            return weekdays.contains(weekday)
        case .monthly:
            guard let anchorDay else { return true }
            return calendar.component(.day, from: day) == anchorDay.day
        case .yearly:
            guard let anchorDay else { return true }
            let c = calendar.dateComponents([.month, .day], from: day)
            return c.month == anchorDay.month && c.day == anchorDay.day
        }
    }

    /// Следующая дата (день) повторения после указанной даты задачи.
    public func nextDue(after due: DueDate, calendar: Calendar) -> DueDate? {
        let base = due.startOfDay(in: calendar)
        for offset in 1...400 {
            guard let day = calendar.date(byAdding: .day, value: offset, to: base) else { continue }
            if matches(day: day, anchorDay: due, calendar: calendar) {
                let c = calendar.dateComponents([.year, .month, .day], from: day)
                return DueDate(year: c.year!, month: c.month!, day: c.day!, hour: due.hour, minute: due.minute)
            }
        }
        return nil
    }
}

// MARK: - Направление жизни

public struct Area: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var name: String
    public var symbol: String
    /// Ключевые слова (основы) для автоматической классификации.
    public var keywords: [String]
    public var order: Int
    public var isFallback: Bool

    public init(id: UUID = UUID(), name: String, symbol: String, keywords: [String], order: Int, isFallback: Bool = false) {
        self.id = id
        self.name = name
        self.symbol = symbol
        self.keywords = keywords
        self.order = order
        self.isFallback = isFallback
    }
}

// MARK: - Проект / цель

public enum ProjectKind: String, Codable, Sendable { case goal, project }

public enum ProjectStatus: String, Codable, Sendable, CaseIterable {
    case active, completed, cancelled, archived

    public var title: String {
        switch self {
        case .active: return "Активна"
        case .completed: return "Завершена"
        case .cancelled: return "Отменена"
        case .archived: return "В архиве"
        }
    }
}

public struct Project: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var title: String
    public var kind: ProjectKind
    public var status: ProjectStatus
    public var areaID: UUID?
    public var details: String
    public var targetDate: DueDate?
    public var createdAt: Date
    public var updatedAt: Date
    public var completedAt: Date?

    public init(id: UUID = UUID(), title: String, kind: ProjectKind = .goal, status: ProjectStatus = .active,
                areaID: UUID? = nil, details: String = "", targetDate: DueDate? = nil, createdAt: Date) {
        self.id = id
        self.title = title
        self.kind = kind
        self.status = status
        self.areaID = areaID
        self.details = details
        self.targetDate = targetDate
        self.createdAt = createdAt
        self.updatedAt = createdAt
    }
}

// MARK: - Задача

public enum TaskStatus: String, Codable, Sendable, CaseIterable {
    case notStarted, inProgress, done, postponed, cancelled

    public var title: String {
        switch self {
        case .notStarted: return "Не начата"
        case .inProgress: return "В процессе"
        case .done: return "Выполнена"
        case .postponed: return "Отложена"
        case .cancelled: return "Отменена"
        }
    }

    public var isOpen: Bool { self == .notStarted || self == .inProgress || self == .postponed }
}

public enum TaskKind: String, Codable, Sendable {
    /// Обычная задача / подзадача.
    case task
    /// Запись, созданная командой «напомни …».
    case reminder
}

/// Связь задачи с записью в Apple «Напоминания» (EventKit).
public struct ReminderSyncLink: Codable, Hashable, Sendable {
    public var calendarItemIdentifier: String
    public var externalIdentifier: String?
    /// Отпечаток полей, которые читаются обратно из EventKit (название, статус, срок).
    /// Если состояние в EventKit совпадает с этим отпечатком — внешних изменений не было.
    public var remoteFingerprint: String
    /// Отпечаток всего, что было отправлено в EventKit. Совпадает — повторная запись не нужна.
    public var pushFingerprint: String

    public init(calendarItemIdentifier: String, externalIdentifier: String?, remoteFingerprint: String, pushFingerprint: String) {
        self.calendarItemIdentifier = calendarItemIdentifier
        self.externalIdentifier = externalIdentifier
        self.remoteFingerprint = remoteFingerprint
        self.pushFingerprint = pushFingerprint
    }
}

public struct LifeTask: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var title: String
    public var details: String
    public var kind: TaskKind
    public var status: TaskStatus
    /// Проект/цель, к которой относится задача (если есть — задача является этапом/подзадачей цели).
    public var projectID: UUID?
    /// Родительская задача (подзадача обычной задачи).
    public var parentID: UUID?
    public var areaID: UUID?
    public var tagIDs: [UUID]
    public var due: DueDate?
    public var recurrence: Recurrence?
    public var createdAt: Date
    public var updatedAt: Date
    public var completedAt: Date?
    public var sync: ReminderSyncLink?
    /// Пользователь удалил запись в Apple «Напоминания» — не создаём её заново автоматически.
    public var syncDetached: Bool

    public init(id: UUID = UUID(), title: String, details: String = "", kind: TaskKind = .task,
                status: TaskStatus = .notStarted, projectID: UUID? = nil, parentID: UUID? = nil,
                areaID: UUID? = nil, tagIDs: [UUID] = [], due: DueDate? = nil, recurrence: Recurrence? = nil,
                createdAt: Date) {
        self.id = id
        self.title = title
        self.details = details
        self.kind = kind
        self.status = status
        self.projectID = projectID
        self.parentID = parentID
        self.areaID = areaID
        self.tagIDs = tagIDs
        self.due = due
        self.recurrence = recurrence
        self.createdAt = createdAt
        self.updatedAt = createdAt
        self.completedAt = nil
        self.sync = nil
        self.syncDetached = false
    }
}

// MARK: - Напоминание (сигнал по задаче)

/// Сигнал-напоминание, привязанный к задаче: срабатывает за `offsetMinutes` минут до срока задачи (0 — ровно в срок).
/// В Apple «Напоминания» превращается в `EKAlarm` той же записи — задача остаётся одной сущностью.
public struct ReminderAlert: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var taskID: UUID
    public var offsetMinutes: Int
    public var createdAt: Date

    public init(id: UUID = UUID(), taskID: UUID, offsetMinutes: Int, createdAt: Date) {
        self.id = id
        self.taskID = taskID
        self.offsetMinutes = offsetMinutes
        self.createdAt = createdAt
    }
}

// MARK: - Будильник

public enum AlarmMechanism: String, Codable, Sendable {
    /// Настоящий системный будильник (AlarmKit, iOS 26+).
    case alarmKit
    /// Резервный вариант: локальное уведомление со звуком. Не гарантирует поведение будильника.
    case notification
    /// Не запланирован (нет разрешений / выключен / ошибка).
    case notScheduled
}

public struct AlarmAnchor: Codable, Hashable, Sendable {
    public var taskID: UUID
    public var offsetMinutes: Int

    public init(taskID: UUID, offsetMinutes: Int) {
        self.taskID = taskID
        self.offsetMinutes = offsetMinutes
    }
}

public struct LifeAlarm: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var label: String
    public var hour: Int
    public var minute: Int
    /// День однократного будильника. `nil` — повторяющийся (см. `repeatWeekdays`).
    public var date: DueDate?
    /// Дни недели в нотации `Calendar` (1 — вс … 7 — сб). Пусто — однократный.
    public var repeatWeekdays: [Int]
    /// Будильник «за N минут до задачи» — пересчитывается при изменении времени задачи.
    public var anchor: AlarmAnchor?
    public var enabled: Bool
    public var snoozeMinutes: Int
    public var mechanism: AlarmMechanism
    /// Идентификатор системного будильника AlarmKit / запроса уведомления.
    public var systemID: UUID?
    public var lastError: String?
    public var createdAt: Date
    public var updatedAt: Date

    public init(id: UUID = UUID(), label: String, hour: Int, minute: Int, date: DueDate?,
                repeatWeekdays: [Int] = [], anchor: AlarmAnchor? = nil, enabled: Bool = true,
                snoozeMinutes: Int = 9, createdAt: Date) {
        self.id = id
        self.label = label
        self.hour = hour
        self.minute = minute
        self.date = date.map { DueDate(year: $0.year, month: $0.month, day: $0.day) }
        self.repeatWeekdays = repeatWeekdays.sorted()
        self.anchor = anchor
        self.enabled = enabled
        self.snoozeMinutes = snoozeMinutes
        self.mechanism = .notScheduled
        self.systemID = nil
        self.lastError = nil
        self.createdAt = createdAt
        self.updatedAt = createdAt
    }

    public var isRepeating: Bool { !repeatWeekdays.isEmpty }

    /// Ближайшее срабатывание после `now` (nil — однократный будильник уже в прошлом).
    public func nextFireDate(after now: Date, calendar: Calendar) -> Date? {
        if isRepeating {
            let rule = Recurrence(frequency: .weekly, weekdays: repeatWeekdays)
            return rule.nextOccurrence(after: now, hour: hour, minute: minute, anchorDay: nil, calendar: calendar)
        }
        guard let date else { return nil }
        let fire = date.withTime(hour: hour, minute: minute).date(in: calendar)
        return fire > now ? fire : nil
    }
}

// MARK: - Заметка

public struct Note: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var title: String
    public var body: String
    public var areaIDs: [UUID]
    public var tagIDs: [UUID]
    /// Во «Входящих» — категория пока не определена пользователем.
    public var isInbox: Bool
    public var isArchived: Bool
    public var createdAt: Date
    public var updatedAt: Date

    public init(id: UUID = UUID(), title: String, body: String, areaIDs: [UUID] = [], tagIDs: [UUID] = [],
                isInbox: Bool = false, createdAt: Date) {
        self.id = id
        self.title = title
        self.body = body
        self.areaIDs = areaIDs
        self.tagIDs = tagIDs
        self.isInbox = isInbox
        self.isArchived = false
        self.createdAt = createdAt
        self.updatedAt = createdAt
    }
}

// MARK: - Тег

public struct Tag: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var name: String

    public init(id: UUID = UUID(), name: String) {
        self.id = id
        self.name = name
    }
}

// MARK: - Связь

public enum RelationKind: String, Codable, Sendable {
    /// Заметка относится к проекту/цели.
    case noteProject
    /// Заметка связана с задачей.
    case noteTask
    /// Задача создана из заметки.
    case taskFromNote
    /// Будильник дополнительно связан с задачей (по явному указанию).
    case alarmTask
}

public struct Relation: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var from: EntityRef
    public var to: EntityRef
    public var kind: RelationKind
    public var createdAt: Date

    public init(id: UUID = UUID(), from: EntityRef, to: EntityRef, kind: RelationKind, createdAt: Date) {
        self.id = id
        self.from = from
        self.to = to
        self.kind = kind
        self.createdAt = createdAt
    }
}

// MARK: - История

public enum HistoryAction: String, Codable, Sendable {
    case created, updated, completed, reopened, rescheduled, statusChanged, deleted, linked, unlinked, synced, imported, restored
}

public struct HistoryEntry: Codable, Hashable, Identifiable, Sendable {
    public var id: UUID
    public var date: Date
    public var ref: EntityRef
    public var action: HistoryAction
    public var summary: String

    public init(id: UUID = UUID(), date: Date, ref: EntityRef, action: HistoryAction, summary: String) {
        self.id = id
        self.date = date
        self.ref = ref
        self.action = action
        self.summary = summary
    }
}

// MARK: - Настройки

public struct LifeSettings: Codable, Hashable, Sendable {
    /// Синхронизация с Apple «Напоминания» включена пользователем.
    public var remindersSyncEnabled: Bool
    /// Идентификатор списка «Life OS» в Apple «Напоминания».
    public var reminderListIdentifier: String?
    public var reminderListName: String
    /// Подключаемый AI-модуль (Apple Intelligence, на устройстве). Используется только по явной команде.
    public var assistantEnabled: Bool

    public init(remindersSyncEnabled: Bool = false, reminderListIdentifier: String? = nil,
                reminderListName: String = "Life OS", assistantEnabled: Bool = true) {
        self.remindersSyncEnabled = remindersSyncEnabled
        self.reminderListIdentifier = reminderListIdentifier
        self.reminderListName = reminderListName
        self.assistantEnabled = assistantEnabled
    }
}
