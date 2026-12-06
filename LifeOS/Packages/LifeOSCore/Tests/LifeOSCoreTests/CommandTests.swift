import XCTest
@testable import LifeOSCore

/// Остальные команды из раздела 4.5, 5, 6, 7, 9.3.
final class CommandTests: XCTestCase {
    func testContextReferences() {
        let s = T.session()
        s.say("Создай цель развивать YouTube")
        s.say("Добавь туда задачу изучить конкурентов")
        let t = s.task(titled: "Изучить конкурентов")!
        XCTAssertEqual(s.db.project(t.projectID)?.title, "Развивать YouTube")
        s.say("Поставь напоминание на завтра в 18:00")
        XCTAssertDue(s.db.task(t.id)?.due, 2026, 12, 7, 18, 0)
        // Через 3 часа контекст устарел — уточнение вместо случайного изменения.
        let r = s.say("Поставь напоминание на завтра в 19:00", at: T.now.addingTimeInterval(3 * 3600))
        XCTAssertEqual(r.kind, .clarification)
        XCTAssertDue(s.db.task(t.id)?.due, 2026, 12, 7, 18, 0)
    }

    func testPostponeAndQueries() {
        let s = T.session()
        s.say("Создай задачу разобрать почту сегодня в 15:00")
        s.say("Отложи эту задачу на следующую неделю")
        let t = s.db.tasks[0]
        XCTAssertEqual(t.status, .postponed)
        XCTAssertDue(t.due, 2026, 12, 7, 15, 0)

        s.say("Создай задачу позвонить в банк сегодня")
        let today = s.say("Какие задачи у меня на сегодня?")
        XCTAssertEqual(today.items.map { s.db.title(of: $0) }, ["Позвонить в банк"])
        let open = s.say("Покажи все незавершённые задачи")
        XCTAssertEqual(open.items.count, 2)
    }

    func testCancelReminderAndDeleteProject() {
        let s = T.session()
        s.say("Напомни завтра в 19:00 про тренировку")
        let r = s.say("Отмени напоминание про тренировку")
        XCTAssertEqual(r.kind, .success, r.message)
        XCTAssertEqual(s.db.tasks[0].status, .cancelled)
        XCTAssertTrue(r.effects.contains(.syncTask(s.db.tasks[0].id)))

        s.say("Создай цель выучить японский")
        s.say("Добавь подзадачу выучить хирагану")
        s.say("Отмени цель японский")
        XCTAssertEqual(s.db.projects[0].status, .cancelled)
        XCTAssertEqual(s.task(titled: "Выучить хирагану")?.status, .cancelled)
        let d = s.say("Удали отменённый проект")
        XCTAssertEqual(d.kind, .success, d.message)
        XCTAssertTrue(s.db.projects.isEmpty)
        XCTAssertNil(s.task(titled: "Выучить хирагану"))
        XCTAssertTrue(d.effects.contains { if case .removeTaskSync = $0 { return true }; return false })
    }

    func testRescheduleByKeyword() {
        let s = T.session()
        s.say("Напомни в 21:00 пойти на футбол")
        s.say("Перенеси футбол на субботу")
        XCTAssertDue(s.db.tasks[0].due, 2026, 12, 12, 21, 0)
        s.say("Добавь будильник за 10 минут до футбола")
        XCTAssertEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [20, 50])
        XCTAssertEqual(s.db.alarms[0].date, DueDate(year: 2026, month: 12, day: 12))
    }

    func testAmbiguousTargetAsks() {
        let s = T.session()
        s.say("Создай задачу позвонить маме")
        s.say("Создай задачу позвонить папе")
        s.say("Создай задачу позвонить врачу")
        let r = s.say("Отметь позвонить выполненной", at: T.now.addingTimeInterval(4 * 3600))
        XCTAssertEqual(r.kind, .clarification)
        XCTAssertTrue(s.db.tasks.allSatisfy { $0.status == .notStarted }, "Ничего не изменено до уточнения")
        s.say("2", at: T.now.addingTimeInterval(4 * 3600))
        XCTAssertEqual(s.db.tasks.filter { $0.status == .done }.count, 1)
    }

    func testAlarmManagement() {
        let s = T.session()
        s.say("Будильник каждый день в 7:30")
        s.say("Выключи будильник на 7:30")
        XCTAssertFalse(s.db.alarms[0].enabled)
        s.say("Включи будильник на 7:30")
        XCTAssertTrue(s.db.alarms[0].enabled)
        s.say("Перенеси будильник на 8:15")
        XCTAssertEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [8, 15])
        XCTAssertEqual(s.db.alarms[0].repeatWeekdays.count, 7, "Повтор сохраняется")
        let r = s.say("Удали будильник")
        XCTAssertTrue(s.db.alarms.isEmpty)
        XCTAssertTrue(r.effects.contains { if case .cancelAlarm = $0 { return true }; return false })
    }

    func testExtractTasksFromNote() {
        let s = T.session()
        s.say("Создай цель запустить подкаст")
        s.say("Запиши план подкаста:\n- купить микрофон\n- придумать название\n- записать пилот")
        let note = s.db.notes[0]
        s.say("Привяжи эту заметку к моему проекту")
        XCTAssertEqual(s.db.projects(forNote: note.id).first?.title, "Запустить подкаст")
        let r = s.say("Создай задачи по этому плану")
        XCTAssertEqual(r.kind, .success, r.message)
        let titles = Set(s.db.tasks.map(\.title))
        XCTAssertTrue(titles.isSuperset(of: ["Купить микрофон", "Придумать название", "Записать пилот"]), "\(titles)")
        XCTAssertTrue(s.db.tasks.allSatisfy { $0.projectID == s.db.projects[0].id })
        XCTAssertEqual(s.db.relations.filter { $0.kind == .taskFromNote }.count, 3)
        // Повтор не плодит дубли.
        s.say("Создай задачи по этому плану")
        XCTAssertEqual(s.db.tasks.count, 3)
    }

    func testAddSubtaskList() {
        let s = T.session()
        s.say("Создай цель переезд")
        s.say("Добавь этапы: найти квартиру, собрать вещи, заказать грузчиков")
        XCTAssertEqual(s.db.tasks(in: s.db.projects[0].id).map(\.title), ["Найти квартиру", "Собрать вещи", "Заказать грузчиков"])
    }

    func testUndo() {
        let s = T.session()
        s.say("Создай задачу полить цветы")
        let id = s.db.tasks[0].id
        let r = s.say("Отмени последнее действие")
        XCTAssertTrue(s.db.tasks.isEmpty)
        XCTAssertEqual(r.effects, [.removeTaskSync(taskID: id, link: nil)])
    }

    func testRecurringCompletionAdvances() {
        let s = T.session()
        s.say("Напомни каждый день в 21:00 выпить витамины")
        let t = s.db.tasks[0]
        XCTAssertDue(t.due, 2026, 12, 6, 21, 0)
        s.say("Выполнил выпить витамины")
        XCTAssertEqual(s.db.tasks[0].status, .notStarted)
        XCTAssertDue(s.db.tasks[0].due, 2026, 12, 7, 21, 0)
    }

    func testInboxAndSectionContext() {
        let s = T.session()
        s.context.section = .inbox
        s.say("Может стоит попробовать вести дневник благодарности")
        XCTAssertTrue(s.db.notes[0].isInbox)
        s.context.section = .notes
        s.say("Создай задачу купить ежедневник")
        XCTAssertEqual(s.db.tasks.count, 1, "Явная команда важнее раздела")
        s.context.section = .projects
        s.say("Научиться плавать")
        XCTAssertEqual(s.db.projects.map(\.title), ["Научиться плавать"])
        // Открыт экран цели — ввод становится её подзадачей.
        s.context.section = .projects
        s.context.focused = EntityRef(.project, s.db.projects[0].id)
        s.say("Купить очки для плавания")
        XCTAssertEqual(s.task(titled: "Купить очки для плавания")?.projectID, s.db.projects[0].id)
    }

    func testRename() {
        let s = T.session()
        s.say("Создай задачу съёмка трейлера")
        s.say("Переименуй съёмку трейлера в Снять трейлер канала")
        XCTAssertEqual(s.db.tasks[0].title, "Снять трейлер канала")
    }

    func testMissingProjectAsks() {
        let s = T.session()
        let r = s.say("Добавь подзадачу купить гантели в проект спортзал")
        XCTAssertEqual(r.kind, .clarification)
        s.say("1")
        XCTAssertEqual(s.db.projects.map(\.title), ["Спортзал"])
        XCTAssertEqual(s.task(titled: "Купить гантели")?.projectID, s.db.projects[0].id)
    }
}
