import XCTest
@testable import LifeOSCore

/// Распознавание намерений (раздел 9.1) на примерах из технического задания.
final class ParserTests: XCTestCase {
    func testIntents() {
        let cases: [(String, Intent)] = [
            ("Напомни завтра в 15:00 позвонить", .createReminder),
            ("Создай задачу изучить монтаж видео", .createTask),
            ("Запиши, что мне нужно изучить зарубежный YouTube", .createNote),
            ("Добавь будильник за 10 минут до футбола", .createAlarm),
            ("Перенеси съёмку на пятницу", .reschedule),
            ("Отметь первую задачу выполненной", .complete),
            ("Закончил монтаж", .complete),
            ("Добавь ещё одну подзадачу к проекту", .createSubtask),
            ("Покажи все незавершённые задачи", .query),
            ("Какие задачи у меня на сегодня?", .query),
            ("Отложи эту задачу на следующую неделю", .postpone),
            ("Удали отменённый проект", .delete),
            ("Хочу изучать зарубежный YouTube. Это моя цель", .createProject),
            ("Создай цель начать снимать видео", .createProject),
            ("Будильник завтра в 7:00", .createAlarm),
            ("Будильник каждый день в 7:30", .createAlarm),
            ("Отмени напоминание про тренировку", .cancel),
            ("Выдели задачи из этой заметки", .extractTasks),
            ("Создай задачи по этому плану", .extractTasks),
            ("Привяжи эту заметку к моему проекту", .link),
            ("Запиши идею: сделать канал с разбором зарубежных YouTube-каналов", .createNote),
            ("Я закончил съёмку первого ролика", .complete),
            ("Перенеси первый ролик на завтра на 18:00", .reschedule),
            ("Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут", .createSubtask),
            ("Добавь подходящий будильник за 5 минут до этого", .createAlarm),
            ("Поставь напоминание на завтра в 18:00", .addReminderToTask),
            ("Найди YouTube", .search),
            ("Отмени последнее действие", .undo),
            ("Разбей цель YouTube на этапы", .breakdown),
            ("Выключи будильник на 7:00", .disableAlarm),
            ("Добавь туда задачу изучить конкурентов", .createSubtask),
        ]
        for (text, intent) in cases {
            XCTAssertEqual(T.parse(text).intent, intent, text)
        }
    }

    func testTitles() {
        XCTAssertEqual(T.parse("Создай задачу изучать английский").title, "Изучать английский")
        XCTAssertEqual(T.parse("Создай задачу прочитать книгу завтра").title, "Прочитать книгу")
        XCTAssertEqual(T.parse("Напомни в 21:00 пойти на футбол").title, "Пойти на футбол")
        XCTAssertEqual(T.parse("Напомни через 30 минут проверить сообщение").title, "Проверить сообщение")
        let d = T.parse("Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут")
        XCTAssertEqual(d.title, "Съёмка первого ролика")
        XCTAssertEqual(d.alarmOffset, 5)
        XCTAssertTrue(d.projectFromContext)
        XCTAssertEqual(T.parse("Хочу изучать зарубежный YouTube. Это моя цель").title, "Изучать зарубежный YouTube")
    }

    func testTargets() {
        let c = T.parse("Отметь первую задачу выполненной")
        XCTAssertEqual(c.ordinal, 1)
        XCTAssertNil(c.targetText)
        let r = T.parse("Перенеси первый ролик на завтра на 18:00")
        XCTAssertEqual(r.targetText, "первый ролик")
        XCTAssertNil(r.ordinal)
        XCTAssertDue(r.schedule.date, 2026, 12, 7)
        XCTAssertEqual(r.schedule.hour, 18)
        let x = T.parse("Отмени напоминание про тренировку")
        XCTAssertEqual(x.targetKind, .reminder)
        XCTAssertEqual(x.targetText, "тренировку")
        let a = T.parse("Добавь будильник за 10 минут до футбола")
        XCTAssertEqual(a.alarmOffset, 10)
        XCTAssertEqual(a.targetText, "футбола")
        let p = T.parse("Удали отменённый проект")
        XCTAssertEqual(p.targetKind, .project)
        XCTAssertEqual(p.targetStatusHint?.hasPrefix("отмен"), true)
    }

    func testSectionDefaults() {
        XCTAssertEqual(T.parse("Купить молоко и хлеб", section: .notes).intent, .createNote)
        XCTAssertEqual(T.parse("Купить молоко", section: .tasks).intent, .createTask)
        // Явная команда важнее текущего раздела.
        XCTAssertEqual(T.parse("Создай задачу купить молоко", section: .notes).intent, .createTask)
        XCTAssertEqual(T.parse("в 7:00", section: .alarms).intent, .createAlarm)
    }

    func testTwoSentenceTaskForm() {
        let c = T.parse("Задача: Снимать видео про зарубежный YouTube. Снять первый ролик сегодня в 21:00.")
        XCTAssertEqual(c.intent, .createSubtask)
        XCTAssertEqual(c.projectText, "Снимать видео про зарубежный YouTube")
        XCTAssertEqual(c.title, "Снять первый ролик")
        XCTAssertTrue(c.createMissingProject)
        XCTAssertEqual(c.schedule.hour, 21)
    }

    func testNominativeGuess() {
        XCTAssertEqual(CommandParser.nominativeGuess("съёмку первого ролика"), "съёмка первого ролика")
        XCTAssertEqual(CommandParser.nominativeGuess("первую встречу"), "первая встреча")
        XCTAssertEqual(CommandParser.nominativeGuess("изучить оборудование"), "изучить оборудование")
    }
}
