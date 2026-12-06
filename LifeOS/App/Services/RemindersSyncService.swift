import Foundation
import EventKit
import LifeOSCore

/// Синхронизация с Apple «Напоминания» через EventKit (публичный API, iOS 17+).
/// Все записи Life OS живут в отдельном списке (по умолчанию «Life OS»), чужие списки не трогаются.
/// Логика сопоставления и защиты от циклов — в `ReminderReconciler` (ядро, покрыто тестами).
@MainActor
final class RemindersSyncService {
    let store = EKEventStore()
    private let calendar: Calendar

    init(calendar: Calendar) {
        self.calendar = calendar
    }

    enum Access: Equatable { case notDetermined, denied, writeOnly, fullAccess }

    var access: Access {
        switch EKEventStore.authorizationStatus(for: .reminder) {
        case .notDetermined: return .notDetermined
        case .fullAccess: return .fullAccess
        case .writeOnly: return .writeOnly
        default: return .denied
        }
    }

    var isAuthorized: Bool { access == .fullAccess }

    /// Запрос полного доступа к напоминаниям. Вызывается только при включении синхронизации.
    func requestAccess() async -> Bool {
        do {
            return try await store.requestFullAccessToReminders()
        } catch {
            return false
        }
    }

    enum SyncError: LocalizedError {
        case noSource
        case noList
        var errorDescription: String? {
            switch self {
            case .noSource: return "Не найдено хранилище для нового списка напоминаний (проверь iCloud → Напоминания)."
            case .noList: return "Список «Life OS» в «Напоминаниях» недоступен."
            }
        }
    }

    /// Находит или создаёт список Life OS. Возвращает его идентификатор.
    func ensureList(identifier: String?, name: String) throws -> EKCalendar {
        if let identifier, let existing = store.calendar(withIdentifier: identifier), existing.allowsContentModifications {
            return existing
        }
        if let byName = store.calendars(for: .reminder).first(where: { $0.title == name && $0.allowsContentModifications }) {
            return byName
        }
        let list = EKCalendar(for: .reminder, eventStore: store)
        list.title = name
        if let source = store.defaultCalendarForNewReminders()?.source {
            list.source = source
        } else if let source = store.sources.first(where: { $0.sourceType == .calDAV || $0.sourceType == .local }) {
            list.source = source
        } else {
            throw SyncError.noSource
        }
        try store.saveCalendar(list, commit: true)
        return list
    }

    enum UpsertOutcome {
        /// Запись создана/обновлена; новая связь.
        case saved(ReminderSyncLink, created: Bool)
        /// Изменений для отправки нет.
        case unchanged
        /// Связанная запись исчезла из «Напоминаний» — не пересоздаём, это решит сверка.
        case missing
    }

    func upsert(_ task: LifeTask, in db: LifeDatabase, list: EKCalendar) throws -> UpsertOutcome {
        let push = SyncFingerprint.push(task, in: db)
        var existing: EKReminder?
        if let link = task.sync {
            existing = store.calendarItem(withIdentifier: link.calendarItemIdentifier) as? EKReminder
            if existing == nil, let ext = link.externalIdentifier {
                existing = store.calendarItems(withExternalIdentifier: ext).compactMap { $0 as? EKReminder }.first
            }
            if existing == nil { return .missing }
            if link.pushFingerprint == push { return .unchanged }
        }
        let reminder = existing ?? EKReminder(eventStore: store)
        if existing == nil { reminder.calendar = list }
        reminder.title = task.title
        reminder.notes = notes(for: task, in: db)
        reminder.isCompleted = !task.status.isOpen
        if let due = task.due {
            var comps = DateComponents(calendar: calendar, timeZone: calendar.timeZone, year: due.year, month: due.month, day: due.day)
            if let h = due.hour {
                comps.hour = h
                comps.minute = due.minute ?? 0
            }
            reminder.dueDateComponents = comps
        } else {
            reminder.dueDateComponents = nil
        }
        for alarm in reminder.alarms ?? [] { reminder.removeAlarm(alarm) }
        if let due = task.due, due.hasTime, task.status.isOpen {
            let base = due.date(in: calendar)
            for alert in db.alerts(for: task.id) {
                reminder.addAlarm(EKAlarm(absoluteDate: base.addingTimeInterval(TimeInterval(-alert.offsetMinutes * 60))))
            }
        }
        try store.save(reminder, commit: true)
        let remote = Self.remote(from: reminder, calendar: calendar)
        let link = ReminderSyncLink(calendarItemIdentifier: reminder.calendarItemIdentifier,
                                    externalIdentifier: reminder.calendarItemExternalIdentifier,
                                    remoteFingerprint: remote.fingerprint, pushFingerprint: push)
        return .saved(link, created: existing == nil)
    }

    func remove(_ link: ReminderSyncLink) throws {
        guard let reminder = store.calendarItem(withIdentifier: link.calendarItemIdentifier) as? EKReminder else { return }
        try store.remove(reminder, commit: true)
    }

    /// Все записи списка Life OS (включая выполненные) в нейтральном виде для сверки.
    func fetchAll(in list: EKCalendar) async -> [RemoteReminder] {
        let predicate = store.predicateForReminders(in: [list])
        let calendar = self.calendar
        return await withCheckedContinuation { continuation in
            store.fetchReminders(matching: predicate) { reminders in
                let result = (reminders ?? []).map { Self.remote(from: $0, calendar: calendar) }
                continuation.resume(returning: result)
            }
        }
    }

    nonisolated static func remote(from reminder: EKReminder, calendar: Calendar) -> RemoteReminder {
        var due: DueDate?
        if let c = reminder.dueDateComponents {
            if let y = c.year, let m = c.month, let d = c.day {
                due = DueDate(year: y, month: m, day: d, hour: c.hour, minute: c.hour == nil ? nil : (c.minute ?? 0))
            } else if let date = c.date ?? calendar.date(from: c) {
                due = DueDate(date: date, hasTime: c.hour != nil, calendar: calendar)
            }
        }
        return RemoteReminder(identifier: reminder.calendarItemIdentifier,
                              externalIdentifier: reminder.calendarItemExternalIdentifier,
                              title: reminder.title ?? "",
                              isCompleted: reminder.isCompleted,
                              due: due)
    }

    /// В EventKit нет подзадач и целей — переносим контекст в заметку записи.
    private func notes(for task: LifeTask, in db: LifeDatabase) -> String? {
        var lines: [String] = []
        if !task.details.isEmpty { lines.append(task.details) }
        if let parent = db.task(task.parentID) { lines.append("Подзадача: \(parent.title)") }
        if let project = db.project(task.projectID) { lines.append("Цель: \(project.title)") }
        if let r = task.recurrence { lines.append("Повтор: \(Fmt.recurrence(r)) (ведётся в Life OS)") }
        if task.status == .cancelled { lines.append("Отменена в Life OS") }
        return lines.isEmpty ? nil : lines.joined(separator: "\n")
    }
}
