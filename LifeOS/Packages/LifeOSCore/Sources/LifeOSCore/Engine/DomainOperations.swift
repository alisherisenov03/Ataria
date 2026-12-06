import Foundation

/// Общие изменения, которые используют и движок команд, и синхронизация, и интерфейс.
/// Они поддерживают целостность связей: перенос задачи пересчитывает будильники, выполнение — отключает их.
public extension LifeDatabase {
    /// Устанавливает срок задачи и пересчитывает связанные напоминания и будильники.
    /// Возвращает описания пересчитанных будильников.
    @discardableResult
    mutating func setDue(_ taskID: UUID, to due: DueDate?, now: Date, calendar: Calendar, recordHistory: Bool = true) -> [String] {
        guard let old = task(taskID) else { return [] }
        updateTask(taskID, now: now) { $0.due = due }
        if due?.hasTime == true {
            if !reminders.contains(where: { $0.taskID == taskID && $0.offsetMinutes == 0 }) {
                reminders.append(ReminderAlert(taskID: taskID, offsetMinutes: 0, createdAt: now))
            }
        } else if due == nil || due?.hasTime == false {
            // Без времени сигналы «за N минут» не имеют смысла.
            reminders.removeAll { $0.taskID == taskID }
        }
        if recordHistory, old.due != due {
            let text = due.map { Fmt.due($0, now: now, calendar: calendar) } ?? "без срока"
            record(EntityRef(.task, taskID), .rescheduled, "Срок «\(old.title)» → \(text)", at: now)
        }
        return recalculateAlarms(for: taskID, now: now, calendar: calendar)
    }

    /// Пересчитывает будильники, привязанные к задаче «за N минут до».
    @discardableResult
    mutating func recalculateAlarms(for taskID: UUID, now: Date, calendar: Calendar) -> [String] {
        guard let task = task(taskID) else { return [] }
        var notes: [String] = []
        for alarm in alarms(anchoredTo: taskID) {
            guard let anchor = alarm.anchor else { continue }
            guard let due = task.due, due.hasTime else {
                updateAlarm(alarm.id, now: now) { $0.enabled = false }
                notes.append("Будильник отключён: у задачи больше нет времени.")
                continue
            }
            let fire = due.date(in: calendar).addingTimeInterval(TimeInterval(-anchor.offsetMinutes * 60))
            let c = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
            let isOpen = task.status.isOpen
            updateAlarm(alarm.id, now: now) {
                $0.hour = c.hour!
                $0.minute = c.minute!
                $0.date = DueDate(year: c.year!, month: c.month!, day: c.day!)
                $0.repeatWeekdays = []
                $0.enabled = isOpen && fire > now
                $0.label = task.title
            }
            if fire > now {
                notes.append("Будильник — \(Fmt.time(c.hour!, c.minute!)).")
            } else {
                notes.append("Будильник не поставлен: время \(Fmt.time(c.hour!, c.minute!)) уже прошло.")
            }
        }
        return notes
    }

    /// Отмечает задачу выполненной. Будущие связанные будильники отключаются (если не просили оставить).
    /// Повторяющаяся задача переносится на следующее повторение.
    mutating func completeTask(_ taskID: UUID, now: Date, calendar: Calendar, keepAlarms: Bool = false) -> [String] {
        guard let task = task(taskID) else { return [] }
        var notes: [String] = []
        if let rule = task.recurrence, let due = task.due, let next = rule.nextDue(after: due, calendar: calendar) {
            record(EntityRef(.task, taskID), .completed, "Выполнено повторение «\(task.title)» (\(Fmt.shortDate(due, now: now, calendar: calendar)))", at: now)
            notes += setDue(taskID, to: next, now: now, calendar: calendar, recordHistory: false)
            updateTask(taskID, now: now) { $0.status = .notStarted }
            notes.insert("Следующий раз — \(Fmt.due(next, now: now, calendar: calendar)).", at: 0)
            return notes
        }
        updateTask(taskID, now: now) {
            $0.status = .done
            $0.completedAt = now
        }
        record(EntityRef(.task, taskID), .completed, "Выполнена задача «\(task.title)»", at: now)
        if !keepAlarms {
            var cancelled = 0
            for alarm in alarms(linkedTo: taskID) where alarm.enabled && !alarm.isRepeating {
                if let fire = alarm.nextFireDate(after: now, calendar: calendar), fire > now {
                    updateAlarm(alarm.id, now: now) { $0.enabled = false }
                    cancelled += 1
                }
            }
            if cancelled > 0 { notes.append("Связанный будильник отменён.") }
        }
        return notes
    }

    mutating func setStatus(_ taskID: UUID, _ status: TaskStatus, now: Date, calendar: Calendar) {
        guard let task = task(taskID), task.status != status else { return }
        if status == .done {
            _ = completeTask(taskID, now: now, calendar: calendar)
            return
        }
        updateTask(taskID, now: now) {
            $0.status = status
            if status != .done { $0.completedAt = nil }
        }
        if status == .cancelled {
            for alarm in alarms(linkedTo: taskID) where alarm.enabled && !alarm.isRepeating {
                updateAlarm(alarm.id, now: now) { $0.enabled = false }
            }
        }
        if task.status == .done || task.status == .cancelled, status.isOpen {
            _ = recalculateAlarms(for: taskID, now: now, calendar: calendar)
            record(EntityRef(.task, taskID), .reopened, "Задача «\(task.title)» снова открыта", at: now)
        } else {
            record(EntityRef(.task, taskID), .statusChanged, "«\(task.title)»: \(status.title)", at: now)
        }
    }

    /// Удаляет проект вместе с его задачами.
    @discardableResult
    mutating func deleteProject(_ projectID: UUID, now: Date) -> Int {
        guard let project = project(projectID) else { return 0 }
        let taskIDs = tasks.filter { $0.projectID == projectID }.map(\.id)
        var count = 0
        for id in taskIDs where task(id) != nil { count += deleteTask(id, now: now).count }
        projects.removeAll { $0.id == projectID }
        removeRelations(touching: EntityRef(.project, projectID))
        record(EntityRef(.project, projectID), .deleted, "Удалена цель «\(project.title)»", at: now)
        return count
    }

    mutating func deleteNote(_ noteID: UUID, now: Date) {
        guard let note = note(noteID) else { return }
        notes.removeAll { $0.id == noteID }
        removeRelations(touching: EntityRef(.note, noteID))
        record(EntityRef(.note, noteID), .deleted, "Удалена заметка «\(note.title)»", at: now)
    }

    mutating func deleteAlarm(_ alarmID: UUID, now: Date) {
        guard let alarm = alarm(alarmID) else { return }
        alarms.removeAll { $0.id == alarmID }
        removeRelations(touching: EntityRef(.alarm, alarmID))
        record(EntityRef(.alarm, alarmID), .deleted, "Удалён будильник \(Fmt.time(alarm.hour, alarm.minute))", at: now)
    }

    /// Создаёт будильник «за N минут до задачи».
    mutating func addAnchoredAlarm(to taskID: UUID, offset: Int, now: Date, calendar: Calendar) -> Result<LifeAlarm, AnchoredAlarmError> {
        guard let task = task(taskID) else { return .failure(.noTask) }
        guard let due = task.due, due.hasTime else { return .failure(.noTime(task.title)) }
        let fire = due.date(in: calendar).addingTimeInterval(TimeInterval(-offset * 60))
        guard fire > now else { return .failure(.inPast(Fmt.time(fire, calendar: calendar))) }
        if let existing = alarms(anchoredTo: taskID).first(where: { $0.anchor?.offsetMinutes == offset }) {
            return .failure(.duplicate(existing))
        }
        let c = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
        let alarm = LifeAlarm(label: task.title, hour: c.hour!, minute: c.minute!,
                              date: DueDate(year: c.year!, month: c.month!, day: c.day!),
                              anchor: AlarmAnchor(taskID: taskID, offsetMinutes: offset), createdAt: now)
        alarms.append(alarm)
        record(EntityRef(.alarm, alarm.id), .created, "Будильник \(Fmt.time(alarm.hour, alarm.minute)) за \(Fmt.offset(offset)) до «\(task.title)»", at: now)
        return .success(alarm)
    }
}

public enum AnchoredAlarmError: Error, Hashable {
    case noTask
    case noTime(String)
    case inPast(String)
    case duplicate(LifeAlarm)

    public var message: String {
        switch self {
        case .noTask: return "Не нашёл задачу для будильника."
        case .noTime(let t): return "У задачи «\(t)» нет времени — не от чего отсчитывать будильник. Укажи время задачи или время будильника."
        case .inPast(let t): return "Будильник на \(t) уже в прошлом — не поставлен."
        case .duplicate(let a): return "Такой будильник уже есть — \(Fmt.time(a.hour, a.minute))."
        }
    }
}
