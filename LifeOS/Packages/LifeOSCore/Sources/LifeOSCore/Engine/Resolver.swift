import Foundation

public enum Resolution<T> {
    case found(T)
    case ambiguous([T])
    case notFound
}

/// Поиск существующих сущностей по фразе. Никогда не выбирает наугад: при равных вариантах — уточнение.
public enum Resolver {
    public static let threshold = 0.5

    public static func best<T>(_ query: String, among items: [T], text: (T) -> String, tieBreak: ((T, T) -> Bool)? = nil) -> Resolution<T> {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return .notFound }
        let nq = TextNormalizer.normalize(q)
        var scored: [(T, Double)] = items.map { item in
            let t = text(item)
            var s = Stemmer.similarity(query: q, candidate: t)
            let nt = TextNormalizer.normalize(t)
            if nt == nq { s += 1 } else if nt.contains(nq) && nq.count >= 3 { s = max(s, 0.9) }
            return (item, s)
        }
        scored = scored.filter { $0.1 >= threshold }.sorted { $0.1 > $1.1 }
        guard let top = scored.first else { return .notFound }
        let ties = scored.filter { abs($0.1 - top.1) < 0.001 }
        if ties.count == 1 { return .found(top.0) }
        if let tieBreak {
            let sorted = ties.map(\.0).sorted(by: tieBreak)
            // Если правило предпочтения однозначно выделяет один вариант (например, единственная открытая задача).
            if sorted.count >= 2, tieBreak(sorted[0], sorted[1]), !tieBreak(sorted[1], sorted[0]) {
                return .found(sorted[0])
            }
        }
        return .ambiguous(ties.map(\.0))
    }

    /// Время в тексте («7:00», «7.30») — для поиска будильника.
    public static func time(in text: String) -> (Int, Int)? {
        guard let m = Rx.first("(\\d{1,2})[:.](\\d{2})", in: text) ?? Rx.first("^\\s*(?:на\\s+)?(\\d{1,2})\\s*$", in: text) else { return nil }
        let h = Int(m.group(1)!)!
        let mm = m.groups.count > 2 && m.groups[2].location != NSNotFound ? Int(m.group(2)!)! : 0
        return (h, mm)
    }
}
