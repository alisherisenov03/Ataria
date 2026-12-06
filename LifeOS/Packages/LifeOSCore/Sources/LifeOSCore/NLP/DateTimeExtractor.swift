import Foundation

public enum PartOfDay: String, Codable, Hashable, Sendable {
    case morning, day, evening, night
}

/// Результат распознавания даты/времени/повторения во фразе. Ничего не придумывает:
/// если дата не названа — `date == nil`.
public struct ScheduleParse: Codable, Hashable, Sendable {
    /// Названный день (без времени).
    public var date: DueDate?
    public var hour: Int?
    public var minute: Int?
    public var recurrence: Recurrence?
    /// Время задано относительно текущего момента («через 30 минут») — оно точное.
    public var isExactRelative: Bool = false
    /// Час без уточнения («в 5»): может быть и 05:00, и 17:00.
    public var hourIsBare: Bool = false
    public var partOfDay: PartOfDay?
    /// Сообщение об ошибке распознавания (например, «31 февраля»).
    public var invalidReason: String?
    /// Распознанные фрагменты в исходном виде — для отладки и подтверждений.
    public var fragments: [String] = []

    public init() {}

    public var hasTime: Bool { hour != nil }
    public var isEmpty: Bool { date == nil && hour == nil && recurrence == nil && invalidReason == nil }
}

public enum DateTimeExtractor {
    static let numberWords: [String: Int] = [
        "один": 1, "одну": 1, "одна": 1, "два": 2, "две": 2, "пару": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6,
        "семь": 7, "восемь": 8, "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12, "пятнадцать": 15,
        "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50
    ]
    static let num = "(\\d{1,3}|одну|один|одна|две|два|пару|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать|пятнадцать|двадцать|тридцать|сорок|пятьдесят)"
    static let hourWord = "(\\d{1,2}|один|два|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать)"

    static let months: [String: Int] = [
        "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6, "июля": 7, "августа": 8,
        "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12
    ]

    /// Дни недели в нотации Calendar (1 — воскресенье).
    static func weekday(from word: String) -> Int? {
        let w = TextNormalizer.normalize(word)
        if w.hasPrefix("понедельник") { return 2 }
        if w.hasPrefix("вторник") { return 3 }
        if w.hasPrefix("сред") { return 4 }
        if w.hasPrefix("четверг") { return 5 }
        if w.hasPrefix("пятниц") { return 6 }
        if w.hasPrefix("суббот") { return 7 }
        if w.hasPrefix("воскресен") { return 1 }
        return nil
    }

    static func number(_ s: String?) -> Int? {
        guard let s else { return nil }
        if let n = Int(s) { return n }
        return numberWords[TextNormalizer.normalize(s)]
    }

    static let weekdayAlt = "(?:понедельник(?:ам|и)?|вторник(?:ам|и)?|сред[ауы]|средам|четверг(?:ам|и)?|пятниц[аую]|пятницам|суббот[аую]|субботам|воскресень[ея]|воскресеньям)"

    /// Извлекает дату/время из текста и вырезает найденные фрагменты.
    public static func extract(from text: inout MaskedText, now: Date, calendar: Calendar) -> ScheduleParse {
        var result = ScheduleParse()
        let today = calendar.startOfDay(for: now)

        func cut(_ m: RegexMatch) {
            result.fragments.append(text.original(in: m.range))
            text.remove(m.range)
        }
        func dayDue(_ date: Date) -> DueDate { DueDate(date: date, hasTime: false, calendar: calendar) }
        func setDate(_ date: Date) { if result.date == nil { result.date = dayDue(date) } }

        // 1. Повторения.
        if let m = Rx.first("\\b(?:каждый|каждую|каждое)\\s+(?:день|утро|вечер|ночь)\\b|\\bежедневно\\b", in: text.current) {
            result.recurrence = .daily
            if m.text.contains("утро") { result.partOfDay = .morning }
            if m.text.contains("вечер") { result.partOfDay = .evening }
            cut(m)
        } else if let m = Rx.first("\\bпо\\s+будн(?:ям|ним\\s+дням)\\b|\\bкаждый\\s+будний\\s+день\\b|\\bпо\\s+рабочим\\s+дням\\b", in: text.current) {
            result.recurrence = .weekdaysOnly
            cut(m)
        } else if let m = Rx.first("\\bпо\\s+выходным\\b|\\bкаждые\\s+выходные\\b", in: text.current) {
            result.recurrence = .weekends
            cut(m)
        } else if let m = Rx.first("\\b(?:каждый|каждую|каждое|по)\\s+\(weekdayAlt)(?:\\s*(?:,|и)\\s*(?:(?:каждый|каждую|каждое|по)\\s+)?\(weekdayAlt))*\\b", in: text.current) {
            let days = Rx.all(weekdayAlt, in: m.text).compactMap { weekday(from: $0.text) }
            result.recurrence = Recurrence(frequency: .weekly, weekdays: Array(Set(days)))
            cut(m)
        } else if let m = Rx.first("\\bкаждые\\s+\(num)\\s+(?:дня|дней)\\b", in: text.current) {
            result.recurrence = Recurrence(frequency: .daily, interval: number(m.group(1)) ?? 1)
            cut(m)
        } else if let m = Rx.first("\\b(?:каждую\\s+неделю|еженедельно|раз\\s+в\\s+неделю)\\b", in: text.current) {
            result.recurrence = Recurrence(frequency: .weekly)
            cut(m)
        } else if let m = Rx.first("\\b(?:каждый\\s+месяц|ежемесячно|раз\\s+в\\s+месяц)\\b", in: text.current) {
            result.recurrence = Recurrence(frequency: .monthly)
            cut(m)
        } else if let m = Rx.first("\\b(?:каждый\\s+год|ежегодно|раз\\s+в\\s+год)\\b", in: text.current) {
            result.recurrence = Recurrence(frequency: .yearly)
            cut(m)
        }

        // 2. Относительное время: «через 30 минут», «через час», «через 2 дня».
        if let m = Rx.first("\\bчерез\\s+полчаса\\b", in: text.current) {
            applyExact(now.addingTimeInterval(30 * 60), &result, calendar)
            cut(m)
        } else if let m = Rx.first("\\bчерез\\s+полтора\\s+часа\\b", in: text.current) {
            applyExact(now.addingTimeInterval(90 * 60), &result, calendar)
            cut(m)
        } else if let m = Rx.first("\\bчерез\\s+(?:\(num)\\s+)?(минуту|минуты|минут|мин|час|часа|часов|день|дня|дней|сутки|неделю|недели|недель|месяц|месяца|месяцев)\\b", in: text.current) {
            let n = number(m.group(1)) ?? 1
            let unit = TextNormalizer.normalize(m.group(2) ?? "")
            if unit.hasPrefix("мин") {
                applyExact(now.addingTimeInterval(Double(n) * 60), &result, calendar)
            } else if unit.hasPrefix("час") {
                applyExact(now.addingTimeInterval(Double(n) * 3600), &result, calendar)
            } else if unit.hasPrefix("д") || unit == "сутки" {
                setDate(calendar.date(byAdding: .day, value: n, to: today)!)
            } else if unit.hasPrefix("нед") {
                setDate(calendar.date(byAdding: .day, value: 7 * n, to: today)!)
            } else {
                setDate(calendar.date(byAdding: .month, value: n, to: today)!)
            }
            cut(m)
        }

        // 3. Время с двоеточием (в т.ч. «на 18:00», «к 9:30 утра»).
        if result.hour == nil, let m = Rx.first("(?:\\b(?:в|во|к|на|до|около)\\s+)?\\b(\\d{1,2}):(\\d{2})\\b(?:\\s*(утра|дня|вечера|ночи)\\b)?", in: text.current) {
            setTime(hour: Int(m.group(1)!)!, minute: Int(m.group(2)!)!, part: m.group(3), bare: false, &result)
            cut(m)
        } else if result.hour == nil, let m = Rx.first("\\b(?:в|во|к|на|около)\\s+(\\d{1,2})\\.(\\d{2})\\b(?:\\s*(утра|дня|вечера|ночи)\\b)?", in: text.current) {
            setTime(hour: Int(m.group(1)!)!, minute: Int(m.group(2)!)!, part: m.group(3), bare: false, &result)
            cut(m)
        }

        // 4. Даты с названием месяца: «7 декабря», «1-го января 2027».
        if result.date == nil, let m = Rx.first("\\b(?:(?:на|к|до)\\s+)?(\\d{1,2})(?:-?го)?\\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)(?:\\s+(\\d{4})(?:\\s*(?:г\\.?|года))?)?", in: text.current) {
            let day = Int(m.group(1)!)!
            let month = months[TextNormalizer.normalize(m.group(2)!)]!
            makeDate(day: day, month: month, year: m.group(3).flatMap(Int.init), &result, today: today, calendar: calendar)
            cut(m)
        }
        // ISO: 2026-12-07
        if result.date == nil, let m = Rx.first("\\b(\\d{4})-(\\d{2})-(\\d{2})\\b", in: text.current) {
            makeDate(day: Int(m.group(3)!)!, month: Int(m.group(2)!)!, year: Int(m.group(1)!)!, &result, today: today, calendar: calendar)
            cut(m)
        }
        // Числовая дата: 07.12 или 07.12.2026
        if result.date == nil, let m = Rx.first("\\b(?:(?:на|к|до)\\s+)?(\\d{1,2})[./](\\d{1,2})(?:[./](\\d{2,4}))?\\b", in: text.current) {
            var year = m.group(3).flatMap(Int.init)
            if let y = year, y < 100 { year = 2000 + y }
            makeDate(day: Int(m.group(1)!)!, month: Int(m.group(2)!)!, year: year, &result, today: today, calendar: calendar)
            cut(m)
        }

        // 5. Слова-дни.
        if let m = Rx.first("\\b(?:на\\s+)?(послезавтра|завтра|сегодня)\\b", in: text.current) {
            let word = TextNormalizer.normalize(m.group(1)!)
            let offset = word == "сегодня" ? 0 : (word == "завтра" ? 1 : 2)
            setDate(calendar.date(byAdding: .day, value: offset, to: today)!)
            cut(m)
        }

        // 6. Дни недели: «в пятницу», «на следующую субботу», «во вторник».
        if result.date == nil, result.recurrence == nil,
           let m = Rx.first("\\b(?:в|во|на|к|до)\\s+(?:(эт(?:у|от|о))\\s+|(следующ(?:ую|ий|ее))\\s+|(ближайш(?:ую|ий|ее))\\s+)?(понедельник|вторник|среду|четверг|пятницу|субботу|воскресенье)\\b", in: text.current) {
            let target = weekday(from: m.group(4)!)!
            let isNext = m.group(2) != nil
            setDate(dateForWeekday(target, next: isNext, today: today, calendar: calendar))
            cut(m)
        } else if result.date == nil, result.recurrence != nil, result.recurrence?.frequency == .weekly, result.recurrence?.weekdays.isEmpty == true,
                  let m = Rx.first("\\b(?:в|во|по)\\s+(понедельник|вторник|среду|четверг|пятницу|субботу|воскресенье)\\b", in: text.current) {
            // «каждую неделю в пятницу»
            result.recurrence = Recurrence(frequency: .weekly, weekdays: [weekday(from: m.group(1)!)!])
            cut(m)
        }

        // 7. Недели и месяцы.
        if result.date == nil {
            if let m = Rx.first("\\b(?:в|к|до)\\s+конц[уеа]\\s+недели\\b", in: text.current) {
                setDate(endOfWeek(today: today, calendar: calendar))
                cut(m)
            } else if let m = Rx.first("\\b(?:на\\s+)?выходных\\b|\\bна\\s+выходные\\b", in: text.current) {
                setDate(dateForWeekday(7, next: false, today: today, calendar: calendar, allowToday: true))
                cut(m)
            } else if let m = Rx.first("\\bна\\s+следующ(?:ей|ую)\\s+недел[юе]\\b", in: text.current) {
                setDate(nextMonday(today: today, calendar: calendar))
                cut(m)
            } else if let m = Rx.first("\\b(?:в|к|до)\\s+конц[уеа]\\s+месяца\\b", in: text.current) {
                let range = calendar.range(of: .day, in: .month, for: today)!
                var c = calendar.dateComponents([.year, .month], from: today)
                c.day = range.count
                setDate(calendar.date(from: c)!)
                cut(m)
            }
        }

        // 8. Час с указанием части суток: «в 9 утра», «7 вечера», «в 3 часа дня».
        if result.hour == nil, let m = Rx.first("\\b(?:(?:в|во|к|на|около)\\s+)?\(hourWord)(?:\\s+(?:час|часа|часов))?\\s+(утра|дня|вечера|ночи)\\b", in: text.current) {
            if let h = number(m.group(1)) {
                setTime(hour: h, minute: 0, part: m.group(2), bare: false, &result)
                cut(m)
            }
        }
        // «в полдень», «в полночь»
        if result.hour == nil, let m = Rx.first("\\b(?:в\\s+|к\\s+)?(полдень|полночь)\\b", in: text.current) {
            setTime(hour: TextNormalizer.normalize(m.group(1)!) == "полдень" ? 12 : 0, minute: 0, part: nil, bare: false, &result)
            cut(m)
        }

        // 9. Часть суток словом: «утром», «вечером».
        if let m = Rx.first("\\b(утром|днем|вечером|ночью)\\b", in: text.current) {
            switch TextNormalizer.normalize(m.group(1)!) {
            case "утром": result.partOfDay = .morning
            case "днем": result.partOfDay = .day
            case "вечером": result.partOfDay = .evening
            default: result.partOfDay = .night
            }
            cut(m)
        }

        // 10. «Голый» час: «в 7», «к 18», «в 5 часов».
        if result.hour == nil, let m = Rx.first("\\b(?:в|во|к|около)\\s+\(hourWord)(?:\\s+(?:час|часа|часов))?\\b(?!\\s*(?:минут|мин|дн|день|недел|раз|штук|шт|глав|страниц|км|кг|%|числа|-го|года|лет|человек|утра|вечера|дня|ночи))", in: text.current),
           let h = number(m.group(1)), h <= 23 {
            setTime(hour: h, minute: 0, part: nil, bare: true, &result)
            cut(m)
        }

        // Часть суток уточняет «голый» час: «вечером в 7» → 19:00.
        if result.hourIsBare, let h = result.hour, let part = result.partOfDay {
            result.hour = convert(hour: h, part: part)
            result.hourIsBare = false
        }
        return result
    }

    // MARK: - Помощники

    static func applyExact(_ date: Date, _ result: inout ScheduleParse, _ calendar: Calendar) {
        let c = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: date)
        result.date = DueDate(year: c.year!, month: c.month!, day: c.day!)
        result.hour = c.hour
        result.minute = c.minute
        result.isExactRelative = true
    }

    static func convert(hour: Int, part: PartOfDay) -> Int {
        switch part {
        case .morning: return hour == 12 ? 0 : hour
        case .day: return hour <= 5 ? hour + 12 : hour
        case .evening: return hour < 12 ? hour + 12 : hour
        case .night: return hour == 12 ? 0 : (hour >= 9 && hour < 12 ? hour + 12 : hour)
        }
    }

    static func setTime(hour: Int, minute: Int, part: String?, bare: Bool, _ result: inout ScheduleParse) {
        guard hour >= 0, hour <= 24, minute >= 0, minute <= 59 else {
            result.invalidReason = "Не понял время «\(hour):\(String(format: "%02d", minute))»"
            return
        }
        var h = hour == 24 ? 0 : hour
        var isBare = bare
        if let part {
            let p: PartOfDay
            switch TextNormalizer.normalize(part) {
            case "утра": p = .morning
            case "дня": p = .day
            case "вечера": p = .evening
            default: p = .night
            }
            h = convert(hour: h, part: p)
            isBare = false
        }
        if isBare && (h == 0 || h >= 13) { isBare = false }
        result.hour = h
        result.minute = minute
        result.hourIsBare = isBare
    }

    static func makeDate(day: Int, month: Int, year: Int?, _ result: inout ScheduleParse, today: Date, calendar: Calendar) {
        let currentYear = calendar.component(.year, from: today)
        var y = year ?? currentYear
        func valid(_ y: Int) -> Date? {
            var c = DateComponents(year: y, month: month, day: day)
            c.timeZone = calendar.timeZone
            guard month >= 1, month <= 12, day >= 1, let d = calendar.date(from: c),
                  calendar.component(.day, from: d) == day, calendar.component(.month, from: d) == month else { return nil }
            return d
        }
        guard var date = valid(y) else {
            result.invalidReason = "Такой даты не существует: \(day).\(month)"
            return
        }
        if year == nil, date < today, let next = valid(y + 1) {
            y += 1
            date = next
        }
        result.date = DueDate(date: date, hasTime: false, calendar: calendar)
    }

    /// Ближайший указанный день недели. Если сегодня этот же день — через неделю (кроме `allowToday`).
    static func dateForWeekday(_ weekday: Int, next: Bool, today: Date, calendar: Calendar, allowToday: Bool = false) -> Date {
        let current = calendar.component(.weekday, from: today)
        var delta = (weekday - current + 7) % 7
        if delta == 0 && !allowToday { delta = 7 }
        var date = calendar.date(byAdding: .day, value: delta, to: today)!
        if next {
            // «в следующую пятницу» — пятница следующей календарной недели (неделя с понедельника).
            let monday = nextMonday(today: today, calendar: calendar)
            if date < monday {
                date = calendar.date(byAdding: .day, value: 7, to: date)!
            }
            let sundayAfter = calendar.date(byAdding: .day, value: 7, to: monday)!
            while date >= sundayAfter { date = calendar.date(byAdding: .day, value: -7, to: date)! }
        }
        return date
    }

    static func nextMonday(today: Date, calendar: Calendar) -> Date {
        let current = calendar.component(.weekday, from: today)
        let delta = ((2 - current + 7) % 7 == 0) ? 7 : (2 - current + 7) % 7
        return calendar.date(byAdding: .day, value: delta, to: today)!
    }

    /// «В конце недели»: пятница текущей недели; если пятница уже наступила — воскресенье.
    static func endOfWeek(today: Date, calendar: Calendar) -> Date {
        let current = calendar.component(.weekday, from: today)
        if current >= 2 && current <= 5 { return dateForWeekday(6, next: false, today: today, calendar: calendar) }
        return dateForWeekday(1, next: false, today: today, calendar: calendar, allowToday: true)
    }
}
