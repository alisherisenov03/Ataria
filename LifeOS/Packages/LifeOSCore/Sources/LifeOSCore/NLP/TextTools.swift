import Foundation

// MARK: - Нормализация

public enum TextNormalizer {
    /// Нижний регистр, «ё» → «е». Длина строки в UTF-16 сохраняется, поэтому диапазоны,
    /// найденные в нормализованном тексте, применимы к исходному.
    public static func normalize(_ text: String) -> String {
        var result = ""
        result.reserveCapacity(text.count)
        for ch in text {
            let lower = String(ch).lowercased()
            if lower.utf16.count == String(ch).utf16.count {
                result += lower == "ё" ? "е" : lower
            } else {
                result.append(ch)
            }
        }
        return result
    }

    /// Слова (буквы и цифры) в нормализованном виде.
    public static func words(_ text: String) -> [String] {
        normalize(text)
            .components(separatedBy: CharacterSet.alphanumerics.inverted)
            .filter { !$0.isEmpty }
    }

    public static func collapseSpaces(_ text: String) -> String {
        text.components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty }.joined(separator: " ")
    }

    /// Убирает пробелы и знаки препинания по краям.
    public static func trimPunctuation(_ text: String) -> String {
        let set = CharacterSet.whitespacesAndNewlines.union(CharacterSet(charactersIn: ".,;:!?-–—«»\"'()"))
        return text.trimmingCharacters(in: set)
    }

    public static func capitalizeFirst(_ text: String) -> String {
        guard let first = text.first else { return text }
        return String(first).uppercased() + text.dropFirst()
    }

    /// Текст заметки: края без мусора, первая буква заглавная, переносы строк сохраняются.
    public static func cleanBody(_ text: String) -> String {
        let set = CharacterSet.whitespacesAndNewlines.union(CharacterSet(charactersIn: ",;:—–-"))
        return capitalizeFirst(text.trimmingCharacters(in: set))
    }

    /// Аккуратно приводит фрагмент к виду названия.
    public static func cleanTitle(_ text: String) -> String {
        capitalizeFirst(trimPunctuation(collapseSpaces(text)))
    }
}

// MARK: - Стемминг

/// Упрощённый стеммер для русского языка: отбрасывает типичные окончания.
/// Его достаточно для нечёткого сопоставления «съёмку первого ролика» ↔ «Снять первый ролик».
public enum Stemmer {
    private static let endings: [String] = [
        "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими", "ией", "ость", "ости", "ться", "тся",
        "ешь", "ете", "ует", "уют", "ают", "яют", "ала", "ила", "ыла", "ела", "али", "или", "ыли", "ели",
        "ать", "ять", "ить", "еть", "уть", "ыть", "ова", "ева", "ые", "ие", "ый", "ий", "ой", "ая", "яя",
        "ое", "ее", "ую", "юю", "ах", "ях", "ов", "ев", "ей", "ом", "ем", "ам", "ям", "ешь", "ла", "ли",
        "а", "я", "о", "е", "ы", "и", "у", "ю", "ь", "й"
    ].sorted { $0.count > $1.count }

    public static func stem(_ word: String) -> String {
        let w = TextNormalizer.normalize(word)
        guard w.count > 3, w.unicodeScalars.contains(where: { $0.value >= 0x0400 && $0.value <= 0x04FF }) else { return w }
        for ending in endings where w.hasSuffix(ending) {
            let stem = String(w.dropLast(ending.count))
            if stem.count >= 3 { return stem }
        }
        return w
    }

    /// Совпадение основ: равны либо одна является началом другой (не короче 4 символов).
    public static func matches(_ a: String, _ b: String) -> Bool {
        if a == b { return true }
        let (short, long) = a.count <= b.count ? (a, b) : (b, a)
        if short.count >= 4 && long.hasPrefix(short) { return true }
        // Приставки: «смонтировать» ↔ «монтаж», «доделать» ↔ «дело» не совпадёт (слишком коротко).
        for prefix in prefixes {
            for (x, y) in [(a, b), (b, a)] where x.hasPrefix(prefix) {
                let stripped = String(x.dropFirst(prefix.count))
                if stripped.count >= 4, y.count >= 4, commonPrefixLength(stripped, y) >= 4 { return true }
            }
        }
        return false
    }

    private static let prefixes = ["пере", "под", "при", "раз", "рас", "про", "по", "вы", "за", "до", "от", "на", "об", "с"]

    static func commonPrefixLength(_ a: String, _ b: String) -> Int {
        var n = 0
        for (x, y) in zip(a, b) {
            guard x == y else { break }
            n += 1
        }
        return n
    }

    /// Слова, которые не несут смысла при сопоставлении.
    public static let stopWords: Set<String> = [
        "и", "в", "во", "на", "с", "со", "к", "ко", "по", "за", "до", "из", "от", "у", "о", "об", "про", "для", "что",
        "это", "этот", "эту", "эта", "этого", "этой", "мне", "меня", "мой", "моя", "мою", "моего", "моей", "моему",
        "я", "мы", "ты", "он", "она", "оно", "они", "его", "ее", "их", "а", "но", "или", "же", "бы", "ли", "не",
        "задачу", "задача", "задачи", "задаче", "подзадачу", "подзадача", "напоминание", "напоминания", "заметку",
        "заметка", "цель", "цели", "проект", "проекта", "проекту", "будильник", "будильника", "пожалуйста", "все",
        "всё", "как", "уже", "тоже", "также", "надо", "нужно", "чтобы", "там", "тут", "туда", "сюда"
    ]

    /// Значимые основы текста.
    public static func significantStems(_ text: String) -> [String] {
        TextNormalizer.words(text).filter { !stopWords.contains($0) }.map(stem)
    }

    /// Доля значимых основ запроса, найденных в кандидате (0…1).
    public static func similarity(query: String, candidate: String) -> Double {
        let q = significantStems(query)
        guard !q.isEmpty else { return 0 }
        let c = significantStems(candidate)
        guard !c.isEmpty else { return 0 }
        let matched = q.filter { qs in c.contains { Stemmer.matches(qs, $0) } }.count
        var score = Double(matched) / Double(q.count)
        // Небольшой бонус, если кандидат покрыт запросом целиком.
        let covered = c.filter { cs in q.contains { Stemmer.matches(cs, $0) } }.count
        if covered == c.count { score += 0.05 }
        return score
    }
}

// MARK: - Регулярные выражения

/// Результат совпадения регулярного выражения в терминах UTF-16 (`NSRange`).
public struct RegexMatch {
    public let range: NSRange
    public let groups: [NSRange]
    private let source: NSString

    init(_ result: NSTextCheckingResult, source: NSString) {
        self.range = result.range
        self.source = source
        self.groups = (0..<result.numberOfRanges).map { result.range(at: $0) }
    }

    public func group(_ i: Int) -> String? {
        guard i < groups.count, groups[i].location != NSNotFound else { return nil }
        return source.substring(with: groups[i])
    }

    public var text: String { source.substring(with: range) }
}

public enum Rx {
    private static var cache: [String: NSRegularExpression] = [:]
    private static let lock = NSLock()

    public static func regex(_ pattern: String) -> NSRegularExpression {
        lock.lock()
        defer { lock.unlock() }
        if let r = cache[pattern] { return r }
        // swiftlint:disable:next force_try
        let r = try! NSRegularExpression(pattern: pattern, options: [.caseInsensitive])
        cache[pattern] = r
        return r
    }

    public static func first(_ pattern: String, in text: String) -> RegexMatch? {
        let ns = text as NSString
        guard let m = regex(pattern).firstMatch(in: text, range: NSRange(location: 0, length: ns.length)) else { return nil }
        return RegexMatch(m, source: ns)
    }

    public static func all(_ pattern: String, in text: String) -> [RegexMatch] {
        let ns = text as NSString
        return regex(pattern).matches(in: text, range: NSRange(location: 0, length: ns.length)).map { RegexMatch($0, source: ns) }
    }

    public static func test(_ pattern: String, _ text: String) -> Bool { first(pattern, in: text) != nil }
}

/// Текст, из которого можно «вырезать» распознанные фрагменты. Нормализованная и исходная строки
/// имеют одинаковую длину в UTF-16, поэтому диапазоны совместимы.
public struct MaskedText {
    public let original: String
    public private(set) var normalized: String
    private var mask: [Bool]

    public init(_ text: String) {
        original = text
        normalized = TextNormalizer.normalize(text)
        mask = Array(repeating: true, count: (text as NSString).length)
    }

    /// Нормализованный текст, где вырезанные места заменены пробелами (диапазоны сохраняются).
    public var current: String {
        let ns = normalized as NSString
        var units: [unichar] = []
        units.reserveCapacity(ns.length)
        for i in 0..<ns.length { units.append(mask[i] ? ns.character(at: i) : 32) }
        return String(utf16CodeUnits: units, count: units.count)
    }

    public mutating func remove(_ range: NSRange) {
        guard range.location != NSNotFound else { return }
        for i in range.location..<min(range.location + range.length, mask.count) { mask[i] = false }
    }

    /// Оставшийся исходный текст (с сохранением регистра).
    public var remainingOriginal: String {
        let ns = original as NSString
        var units: [unichar] = []
        for i in 0..<ns.length { units.append(mask[i] ? ns.character(at: i) : 32) }
        return TextNormalizer.collapseSpaces(String(utf16CodeUnits: units, count: units.count))
    }

    /// Оставшийся исходный текст с сохранением переносов строк (для заметок).
    public var remainingOriginalLines: String {
        let ns = original as NSString
        var units: [unichar] = []
        for i in 0..<ns.length { units.append(mask[i] ? ns.character(at: i) : 32) }
        let text = String(utf16CodeUnits: units, count: units.count)
        return text.components(separatedBy: "\n")
            .map { line in line.components(separatedBy: CharacterSet.whitespaces).filter { !$0.isEmpty }.joined(separator: " ") }
            .filter { !$0.isEmpty }
            .joined(separator: "\n")
    }

    /// Исходный текст в диапазоне, без вырезанных частей.
    public func original(in range: NSRange) -> String {
        let ns = original as NSString
        var units: [unichar] = []
        for i in range.location..<(range.location + range.length) { units.append(mask[i] ? ns.character(at: i) : 32) }
        return TextNormalizer.collapseSpaces(String(utf16CodeUnits: units, count: units.count))
    }
}
