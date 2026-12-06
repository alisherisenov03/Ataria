import Foundation
import XCTest
@testable import LifeOSCore

enum T {
    static var calendar: Calendar = {
        var c = Calendar(identifier: .gregorian)
        c.timeZone = TimeZone(identifier: "Europe/Moscow")!
        c.locale = Locale(identifier: "ru_RU")
        c.firstWeekday = 2
        return c
    }()

    /// Воскресенье, 6 декабря 2026.
    static func date(_ y: Int = 2026, _ m: Int = 12, _ d: Int = 6, _ h: Int = 10, _ min: Int = 0) -> Date {
        calendar.date(from: DateComponents(timeZone: calendar.timeZone, year: y, month: m, day: d, hour: h, minute: min))!
    }

    static let now = date()

    static func session(_ db: LifeDatabase = LifeDatabase()) -> LifeSession {
        LifeSession(db: db, calendar: calendar)
    }

    static func parse(_ text: String, section: AppSection = .home, now: Date = T.now) -> Command {
        CommandParser(calendar: calendar).parse(text, section: section, now: now)
    }
}

extension LifeSession {
    @discardableResult
    func say(_ text: String, at now: Date = T.now, file: StaticString = #filePath, line: UInt = #line) -> CommandResult {
        let r = submit(text, now: now)
        print("› \(text)\n  ‹ [\(r.kind.rawValue)] \(r.message)" + (r.options.isEmpty ? "" : " " + r.options.map { "[\($0.label)]" }.joined(separator: " ")))
        return r
    }

    func task(titled title: String) -> LifeTask? {
        db.tasks.first { $0.title == title }
    }
}

func XCTAssertDue(_ due: DueDate?, _ y: Int, _ m: Int, _ d: Int, _ h: Int? = nil, _ min: Int? = nil, file: StaticString = #filePath, line: UInt = #line) {
    guard let due else { return XCTFail("Нет даты", file: file, line: line) }
    XCTAssertEqual([due.year, due.month, due.day], [y, m, d], "дата", file: file, line: line)
    XCTAssertEqual(due.hour, h, "час", file: file, line: line)
    if let min { XCTAssertEqual(due.minute, min, "минуты", file: file, line: line) }
}
