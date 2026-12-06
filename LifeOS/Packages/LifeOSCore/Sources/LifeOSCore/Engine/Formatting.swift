import Foundation

/// Русские формулировки дат, времени и чисел для подтверждений и интерфейса.
public enum Fmt {
    static let monthsGenitive = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа",
                                 "сентября", "октября", "ноября", "декабря"]
    /// Индекс — `Calendar.weekday` - 1.
    static let weekdaysAccusative = ["воскресенье", "понедельник", "вторник", "среду", "четверг", "пятницу", "субботу"]
    static let weekdaysShort = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"]
    public static let weekdaysShortMondayFirst: [(Int, String)] = [(2, "Пн"), (3, "Вт"), (4, "Ср"), (5, "Чт"), (6, "Пт"), (7, "Сб"), (1, "Вс")]

    public static func time(_ hour: Int, _ minute: Int) -> String {
        String(format: "%02d:%02d", hour, minute)
    }

    public static func time(_ date: Date, calendar: Calendar) -> String {
        let c = calendar.dateComponents([.hour, .minute], from: date)
        return time(c.hour ?? 0, c.minute ?? 0)
    }

    /// «сегодня», «завтра», «в пятницу, 11 декабря», «1 января 2027».
    public static func day(_ due: DueDate, now: Date, calendar: Calendar) -> String {
        let today = calendar.startOfDay(for: now)
        let day = due.startOfDay(in: calendar)
        let diff = calendar.dateComponents([.day], from: today, to: day).day ?? 0
        switch diff {
        case 0: return "сегодня"
        case 1: return "завтра"
        case 2: return "послезавтра"
        case -1: return "вчера"
        default:
            let weekday = calendar.component(.weekday, from: day)
            let base = "\(due.day) \(monthsGenitive[due.month - 1])"
            let withYear = due.year != calendar.component(.year, from: today) ? base + " \(due.year)" : base
            if diff > 0 && diff < 7 {
                return "в \(weekdaysAccusative[weekday - 1]), \(withYear)"
            }
            return withYear
        }
    }

    /// «сегодня в 21:00», «завтра», «в пятницу, 11 декабря в 10:00».
    public static func due(_ due: DueDate, now: Date, calendar: Calendar) -> String {
        let d = day(due, now: now, calendar: calendar)
        guard let h = due.hour else { return d }
        return "\(d) в \(time(h, due.minute ?? 0))"
    }

    /// После предлога «на»: «на завтра в 18:00», «на субботу, 12 декабря в 21:00».
    public static func dueAfterNa(_ due: DueDate, now: Date, calendar: Calendar) -> String {
        let text = self.due(due, now: now, calendar: calendar)
        return text.hasPrefix("в ") ? String(text.dropFirst(2)) : text
    }

    public static func shortDate(_ due: DueDate, now: Date, calendar: Calendar) -> String {
        let d = day(due, now: now, calendar: calendar)
        let cleaned = d.hasPrefix("в ") ? String(d.dropFirst(2)) : d
        guard let h = due.hour else { return cleaned }
        return "\(cleaned), \(time(h, due.minute ?? 0))"
    }

    public static func recurrence(_ r: Recurrence) -> String {
        switch r.frequency {
        case .daily: return r.interval > 1 ? "каждые \(r.interval) \(plural(r.interval, "день", "дня", "дней"))" : "каждый день"
        case .weekly: return weekdays(r.weekdays) ?? "каждую неделю"
        case .monthly: return "каждый месяц"
        case .yearly: return "каждый год"
        }
    }

    public static func weekdays(_ days: [Int]) -> String? {
        let set = Set(days)
        if set.isEmpty { return nil }
        if set.count == 7 { return "каждый день" }
        if set == [2, 3, 4, 5, 6] { return "по будням" }
        if set == [1, 7] { return "по выходным" }
        if set.count == 1, let d = set.first {
            let every = [1: "каждое", 2: "каждый", 3: "каждый", 4: "каждую", 5: "каждый", 6: "каждую", 7: "каждую"][d]!
            return "\(every) \(weekdaysAccusative[d - 1])"
        }
        let ordered = weekdaysShortMondayFirst.filter { set.contains($0.0) }.map { $0.1.lowercased() }
        return "по дням: " + ordered.joined(separator: ", ")
    }

    public static func alarm(_ alarm: LifeAlarm, now: Date, calendar: Calendar) -> String {
        let t = time(alarm.hour, alarm.minute)
        if alarm.isRepeating { return "\(weekdays(alarm.repeatWeekdays) ?? "") в \(t)" }
        if let date = alarm.date { return "\(day(date, now: now, calendar: calendar)) в \(t)" }
        return t
    }

    public static func plural(_ n: Int, _ one: String, _ few: String, _ many: String) -> String {
        let n10 = n % 10, n100 = n % 100
        if n10 == 1 && n100 != 11 { return one }
        if (2...4).contains(n10) && !(12...14).contains(n100) { return few }
        return many
    }

    public static func count(_ n: Int, _ one: String, _ few: String, _ many: String) -> String {
        "\(n) \(plural(n, one, few, many))"
    }

    public static func offset(_ minutes: Int) -> String {
        if minutes % 60 == 0 && minutes >= 60 {
            let h = minutes / 60
            return h == 1 ? "час" : count(h, "час", "часа", "часов")
        }
        return count(minutes, "минуту", "минуты", "минут")
    }

    public static func quoted(_ s: String) -> String { "«\(s)»" }
}
