import Foundation

/// Описание локального уведомления (резервный механизм, когда EventKit/AlarmKit недоступны).
/// Приложение превращает его в `UNNotificationRequest` с `UNCalendarNotificationTrigger`.
public struct LocalNotificationRequest: Hashable, Sendable {
    public enum Trigger: Hashable, Sendable {
        /// Однократно: полная дата.
        case once(DateComponents)
        /// Каждый день в указанное время.
        case daily(hour: Int, minute: Int)
        /// Каждую неделю в указанный день (1 — вс … 7 — сб).
        case weekly(weekday: Int, hour: Int, minute: Int)
    }

    public var identifier: String
    public var title: String
    public var body: String
    public var trigger: Trigger
    /// Звук будильника (для резервных будильников).
    public var isAlarm: Bool
}

public enum NotificationPlan {
    public static func taskPrefix(_ id: UUID) -> String { "task.\(id.uuidString)" }
    public static func alarmPrefix(_ id: UUID) -> String { "alarm.\(id.uuidString)" }

    /// Уведомления для сигналов задачи. Пусто, если задача закрыта, без времени или все сигналы в прошлом.
    public static func requests(for task: LifeTask, in db: LifeDatabase, now: Date, calendar: Calendar) -> [LocalNotificationRequest] {
        guard task.status.isOpen, let due = task.due, due.hasTime else { return [] }
        let project = db.project(task.projectID)?.title
        var result: [LocalNotificationRequest] = []
        for alert in db.alerts(for: task.id) {
            let fire = due.date(in: calendar).addingTimeInterval(TimeInterval(-alert.offsetMinutes * 60))
            let c = calendar.dateComponents([.hour, .minute], from: fire)
            let body: String = {
                var parts: [String] = []
                if alert.offsetMinutes > 0 { parts.append("Через \(Fmt.offset(alert.offsetMinutes))") }
                if let project { parts.append("Цель: \(project)") }
                return parts.isEmpty ? "Напоминание Life OS" : parts.joined(separator: " · ")
            }()
            let base = "\(taskPrefix(task.id)).\(alert.id.uuidString)"
            if let rule = task.recurrence, alert.offsetMinutes < 24 * 60 {
                switch rule.frequency {
                case .daily where rule.interval == 1:
                    result.append(LocalNotificationRequest(identifier: base + ".daily", title: task.title, body: body,
                                                           trigger: .daily(hour: c.hour!, minute: c.minute!), isAlarm: false))
                    continue
                case .weekly where !rule.weekdays.isEmpty:
                    for wd in rule.weekdays {
                        // Сдвиг на предыдущий день, если сигнал «за N минут» переходит через полночь.
                        let dayShift = calendar.component(.day, from: fire) != due.day ? -1 : 0
                        let weekday = ((wd - 1 + dayShift + 7) % 7) + 1
                        result.append(LocalNotificationRequest(identifier: base + ".w\(wd)", title: task.title, body: body,
                                                               trigger: .weekly(weekday: weekday, hour: c.hour!, minute: c.minute!), isAlarm: false))
                    }
                    continue
                default:
                    break
                }
            }
            guard fire > now else { continue }
            let full = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
            result.append(LocalNotificationRequest(identifier: base, title: task.title, body: body, trigger: .once(full), isAlarm: false))
        }
        return result
    }

    /// Резервные уведомления для будильника.
    public static func requests(for alarm: LifeAlarm, in db: LifeDatabase, now: Date, calendar: Calendar) -> [LocalNotificationRequest] {
        guard alarm.enabled else { return [] }
        let title = "⏰ " + (alarm.label.isEmpty ? "Будильник" : alarm.label)
        let body = alarm.anchor.flatMap { db.task($0.taskID) }.map { "Через \(Fmt.offset(alarm.anchor!.offsetMinutes)): \($0.title)" } ?? "Будильник Life OS"
        if alarm.isRepeating {
            if alarm.repeatWeekdays.count == 7 {
                return [LocalNotificationRequest(identifier: "\(alarmPrefix(alarm.id)).daily", title: title, body: body,
                                                 trigger: .daily(hour: alarm.hour, minute: alarm.minute), isAlarm: true)]
            }
            return alarm.repeatWeekdays.map { wd in
                LocalNotificationRequest(identifier: "\(alarmPrefix(alarm.id)).w\(wd)", title: title, body: body,
                                         trigger: .weekly(weekday: wd, hour: alarm.hour, minute: alarm.minute), isAlarm: true)
            }
        }
        guard let fire = alarm.nextFireDate(after: now, calendar: calendar) else { return [] }
        let c = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
        return [LocalNotificationRequest(identifier: "\(alarmPrefix(alarm.id)).once", title: title, body: body, trigger: .once(c), isAlarm: true)]
    }
}
