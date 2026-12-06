import Foundation

/// Автоматическая классификация: направления жизни, теги, подходящий проект.
public enum Classifier {
    /// Смысловые теги и их ключевые основы.
    public static let tagConcepts: [(name: String, keys: [String])] = [
        ("YouTube", ["youtube", "ютуб", "канал", "блог"]),
        ("видео", ["видео", "ролик", "монтаж", "съемк", "снять", "сниму", "снимать", "смонтир", "shorts", "reels"]),
        ("английский", ["англ", "english"]),
        ("спорт", ["спорт", "трениров", "футбол", "бег", "пробеж", "зал", "йог", "плаван", "баскетбол", "теннис"]),
        ("финансы", ["деньг", "денег", "бюджет", "финанс", "оплат", "налог", "кредит", "инвест", "зарплат"]),
        ("здоровье", ["врач", "здоров", "лекарств", "анализ", "стоматолог", "больниц", "таблет"]),
        ("покупки", ["купить", "куплю", "покупк", "магазин", "заказать"]),
        ("книги", ["книг", "прочит", "чтени"]),
        ("учёба", ["учеб", "курс", "урок", "изуч", "выучи", "лекци", "экзам"]),
        ("работа", ["работ", "клиент", "офис", "отчет", "дедлайн", "созвон"]),
        ("семья", ["мам", "пап", "семь", "родител", "брат", "сестр", "бабушк", "дедушк"]),
        ("звонки", ["позвон", "звонок", "звонк", "созвон"]),
        ("путешествия", ["путешеств", "поездк", "билет", "отпуск", "отел"])
    ]

    static func wordMatches(_ word: String, key: String) -> Bool {
        guard word.hasPrefix(key) else { return false }
        // Короткие ключи (3 буквы) — только для коротких слов, чтобы «дом» не совпадал с «домофоном» и т.п.
        return key.count >= 4 || word.count <= key.count + 3
    }

    /// Направления по ключевым словам. Возвращает до `limit` направлений, лучшие первыми.
    public static func areas(for text: String, in db: LifeDatabase, isIdea: Bool = false, limit: Int = 2) -> [UUID] {
        let words = TextNormalizer.words(text)
        var scores: [(Area, Int)] = []
        for area in db.areas where !area.isFallback {
            let keys = area.keywords.map { TextNormalizer.normalize($0) } + [TextNormalizer.normalize(area.name)].filter { !$0.contains(" ") }
            let score = words.reduce(0) { acc, w in acc + (keys.contains { wordMatches(w, key: $0) } ? 1 : 0) }
            if score > 0 { scores.append((area, score)) }
        }
        scores.sort { $0.1 != $1.1 ? $0.1 > $1.1 : $0.0.order < $1.0.order }
        var result = scores.prefix(limit).map { $0.0.id }
        if isIdea, let ideas = db.areas.first(where: { $0.name == DefaultAreas.ideas }) {
            result.removeAll { $0 == ideas.id }
            result.insert(ideas.id, at: 0)
            result = Array(result.prefix(limit))
        }
        if result.isEmpty, let fallback = db.fallbackArea { result = [fallback.id] }
        return result
    }

    public static func primaryArea(for text: String, in db: LifeDatabase) -> UUID? {
        let ids = areas(for: text, in: db, limit: 1)
        guard let id = ids.first, db.area(id)?.isFallback == false else { return nil }
        return id
    }

    /// Теги: #хэштеги, смысловые понятия и латинские названия (TikTok, Instagram…).
    public static func tags(for text: String, isIdea: Bool = false) -> [String] {
        var result: [String] = []
        func add(_ t: String) {
            if !result.contains(where: { TextNormalizer.normalize($0) == TextNormalizer.normalize(t) }) { result.append(t) }
        }
        for m in Rx.all("#([\\p{L}\\d_]+)", in: text) { if let t = m.group(1) { add(t) } }
        if isIdea { add("идея") }
        for concept in concepts(in: text) { add(concept) }
        let ignore: Set<String> = ["life", "os", "ok", "the"]
        for m in Rx.all("\\b([A-Z][A-Za-z]{2,}(?:[A-Z][a-z]+)*)\\b", in: text) {
            if let word = m.group(1), !ignore.contains(word.lowercased()),
               !result.contains(where: { $0.lowercased() == word.lowercased() }) {
                add(word)
            }
        }
        return Array(result.prefix(5))
    }

    public static func concepts(in text: String) -> Set<String> {
        let words = TextNormalizer.words(text)
        var set = Set<String>()
        for concept in tagConcepts where words.contains(where: { w in concept.keys.contains { wordMatches(w, key: $0) } }) {
            set.insert(concept.name)
        }
        return set
    }

    /// Проект, к которому по смыслу относится текст. Возвращает `nil`, если совпадение слабое или неоднозначное.
    public static func bestProject(for text: String, in db: LifeDatabase, minimumScore: Double = 1) -> Project? {
        let stems = Set(Stemmer.significantStems(text).filter { $0.count >= 4 })
        let textConcepts = concepts(in: text)
        var scored: [(Project, Double)] = []
        for project in db.activeProjects {
            let projectText = project.title + " " + project.details
            let pStems = Set(Stemmer.significantStems(projectText).filter { $0.count >= 4 })
            let stemHits = pStems.filter { ps in stems.contains { Stemmer.matches(ps, $0) } }.count
            let conceptHits = concepts(in: projectText).intersection(textConcepts).count
            let score = Double(stemHits) + Double(conceptHits)
            if score >= minimumScore { scored.append((project, score)) }
        }
        scored.sort { $0.1 > $1.1 }
        guard let best = scored.first else { return nil }
        if scored.count > 1, scored[1].1 == best.1 { return nil }
        return best.0
    }
}
