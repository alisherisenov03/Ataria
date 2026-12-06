import XCTest
@testable import LifeOSCore

/// Распознавание дат и времени (раздел 9.2). «Сейчас» — воскресенье, 6 декабря 2026, 10:00 (Москва).
final class DateTimeTests: XCTestCase {
    func schedule(_ text: String, now: Date = T.now) -> (ScheduleParse, String) {
        var mt = MaskedText(text)
        let s = DateTimeExtractor.extract(from: &mt, now: now, calendar: T.calendar)
        return (s, mt.remainingOriginal)
    }

    func testDayWords() {
        XCTAssertDue(schedule("позвонить сегодня").0.date, 2026, 12, 6)
        XCTAssertDue(schedule("позвонить завтра").0.date, 2026, 12, 7)
        XCTAssertDue(schedule("позвонить послезавтра").0.date, 2026, 12, 8)
        XCTAssertEqual(schedule("позвонить завтра").1, "позвонить")
    }

    func testRelative() {
        let (s1, rest1) = schedule("через 30 минут проверить сообщение")
        XCTAssertTrue(s1.isExactRelative)
        XCTAssertEqual(s1.hour, 10); XCTAssertEqual(s1.minute, 30)
        XCTAssertEqual(rest1, "проверить сообщение")
        let s2 = schedule("через час").0
        XCTAssertEqual(s2.hour, 11)
        let s3 = schedule("через два часа").0
        XCTAssertEqual(s3.hour, 12)
        XCTAssertDue(schedule("через неделю").0.date, 2026, 12, 13)
        XCTAssertEqual(schedule("через полчаса").0.minute, 30)
    }

    func testWeekdays() {
        XCTAssertDue(schedule("в понедельник").0.date, 2026, 12, 7)
        XCTAssertDue(schedule("в пятницу").0.date, 2026, 12, 11)
        XCTAssertDue(schedule("в следующую пятницу").0.date, 2026, 12, 11)
        XCTAssertDue(schedule("в среду").0.date, 2026, 12, 9)
        // Со среды «в следующую пятницу» — пятница следующей недели.
        let wednesday = T.date(2026, 12, 9, 10, 0)
        XCTAssertDue(schedule("в пятницу", now: wednesday).0.date, 2026, 12, 11)
        XCTAssertDue(schedule("в следующую пятницу", now: wednesday).0.date, 2026, 12, 18)
        // «окружающую среду» — не дата.
        XCTAssertNil(schedule("беречь окружающую среду").0.date)
    }

    func testEndOfWeekAndNextWeek() {
        let wednesday = T.date(2026, 12, 9, 10, 0)
        XCTAssertDue(schedule("в конце недели", now: wednesday).0.date, 2026, 12, 11)
        XCTAssertDue(schedule("на следующую неделю", now: wednesday).0.date, 2026, 12, 14)
    }

    func testTimes() {
        let a = schedule("в 21:00").0
        XCTAssertEqual(a.hour, 21); XCTAssertFalse(a.hourIsBare)
        let b = schedule("в 9 утра").0
        XCTAssertEqual(b.hour, 9); XCTAssertFalse(b.hourIsBare)
        XCTAssertEqual(schedule("в 7 вечера").0.hour, 19)
        XCTAssertEqual(schedule("в 3 часа дня").0.hour, 15)
        XCTAssertEqual(schedule("в 12 ночи").0.hour, 0)
        XCTAssertEqual(schedule("в 11 вечера").0.hour, 23)
        XCTAssertEqual(schedule("в полдень").0.hour, 12)
        XCTAssertEqual(schedule("на 18:00").0.hour, 18)
        XCTAssertEqual(schedule("в 21.30").0.minute, 30)
        let bare = schedule("в 5").0
        XCTAssertEqual(bare.hour, 5); XCTAssertTrue(bare.hourIsBare)
        XCTAssertEqual(schedule("вечером в 7").0.hour, 19)
        XCTAssertEqual(schedule("в семь утра").0.hour, 7)
        // Числа, не являющиеся временем.
        XCTAssertNil(schedule("прочитать в 2 раза больше").0.hour)
    }

    func testExplicitDates() {
        XCTAssertDue(schedule("7 декабря").0.date, 2026, 12, 7)
        XCTAssertDue(schedule("1 января").0.date, 2027, 1, 1)
        XCTAssertDue(schedule("15.12").0.date, 2026, 12, 15)
        XCTAssertDue(schedule("15.12.2027").0.date, 2027, 12, 15)
        XCTAssertNotNil(schedule("31 февраля").0.invalidReason)
    }

    func testRecurrence() {
        XCTAssertEqual(schedule("каждый день").0.recurrence, .daily)
        XCTAssertEqual(schedule("ежедневно").0.recurrence, .daily)
        XCTAssertEqual(schedule("каждую неделю").0.recurrence?.frequency, .weekly)
        XCTAssertEqual(schedule("каждый вторник и четверг").0.recurrence?.weekdays, [3, 5])
        XCTAssertEqual(schedule("каждый понедельник в 9 утра").0.recurrence?.weekdays, [2])
        XCTAssertEqual(schedule("каждый понедельник в 9 утра").0.hour, 9)
        XCTAssertEqual(schedule("по будням").0.recurrence?.weekdays, [2, 3, 4, 5, 6])
        XCTAssertEqual(schedule("по понедельникам и средам").0.recurrence?.weekdays, [2, 4])
        XCTAssertEqual(schedule("каждый месяц").0.recurrence?.frequency, .monthly)
    }

    func testNeverInventsDate() {
        let s = schedule("изучать английский").0
        XCTAssertTrue(s.isEmpty)
    }
}
