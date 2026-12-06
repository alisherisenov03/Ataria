import XCTest
@testable import LifeOSCore

/// Обязательные тесты из раздела 17 и сценарии A–G из раздела 13.
/// Проверяется не только ответ, но и фактическое состояние данных и вычисленные системные эффекты.
final class RequiredScenarioTests: XCTestCase {
    // 1. Задача без даты.
    func test01_TaskWithoutDate() {
        let s = T.session()
        let r = s.say("Создай задачу изучать английский")
        XCTAssertEqual(r.kind, .success)
        XCTAssertEqual(s.db.tasks.count, 1)
        let t = s.db.tasks[0]
        XCTAssertEqual(t.title, "Изучать английский")
        XCTAssertNil(t.due)
        XCTAssertEqual(t.status, .notStarted)
        XCTAssertTrue(s.db.alerts(for: t.id).isEmpty)
        XCTAssertEqual(r.effects, [.syncTask(t.id)], "Задача без даты всё равно уходит в Apple «Напоминания»")
    }

    // 2. Задача с датой без времени.
    func test02_TaskWithDateNoTime() {
        let s = T.session()
        s.say("Создай задачу прочитать книгу завтра")
        let t = s.db.tasks[0]
        XCTAssertEqual(t.title, "Прочитать книгу")
        XCTAssertDue(t.due, 2026, 12, 7, nil)
        XCTAssertTrue(s.db.alerts(for: t.id).isEmpty, "Время не придумывается")
    }

    // 3. Задача с датой и временем.
    func test03_TaskWithDateAndTime() {
        let s = T.session()
        let r = s.say("Создай задачу снять видео сегодня в 21:00")
        let t = s.db.tasks[0]
        XCTAssertDue(t.due, 2026, 12, 6, 21, 0)
        XCTAssertEqual(s.db.alerts(for: t.id).map(\.offsetMinutes), [0])
        XCTAssertEqual(s.db.tasks.count, 1, "Задача с напоминанием — одна сущность")
        XCTAssertTrue(s.db.scheduledTasks.contains { $0.id == t.id }, "Видна в разделе напоминаний")
        XCTAssertTrue(r.message.contains("21:00"))
    }

    // 4. Напоминание естественным языком.
    func test04_ReminderNaturalLanguage() {
        let s = T.session()
        s.say("Напомни завтра в 10:00 позвонить")
        let t = s.db.tasks[0]
        XCTAssertEqual(t.kind, .reminder)
        XCTAssertEqual(t.title, "Позвонить")
        XCTAssertDue(t.due, 2026, 12, 7, 10, 0)

        s.say("Напомни через 30 минут проверить сообщение")
        XCTAssertDue(s.task(titled: "Проверить сообщение")?.due, 2026, 12, 6, 10, 30)

        s.say("Напомни завтра купить тетрадь")
        XCTAssertDue(s.task(titled: "Купить тетрадь")?.due, 2026, 12, 7, nil)

        let q = s.say("Напомни каждый понедельник в 9 утра")
        XCTAssertEqual(q.kind, .clarification, "Нет текста — спросить, о чём напомнить")
        s.say("позвонить маме")
        let weekly = s.task(titled: "Позвонить маме")
        XCTAssertEqual(weekly?.recurrence?.weekdays, [2])
        XCTAssertDue(weekly?.due, 2026, 12, 7, 9, 0)
    }

    // 5. Будильник естественным языком.
    func test05_AlarmNaturalLanguage() {
        let s = T.session()
        let r = s.say("Будильник завтра в 7:00")
        XCTAssertEqual(s.db.alarms.count, 1)
        let a = s.db.alarms[0]
        XCTAssertEqual([a.hour, a.minute], [7, 0])
        XCTAssertEqual(a.date, DueDate(year: 2026, month: 12, day: 7))
        XCTAssertEqual(r.effects, [.scheduleAlarm(a.id)])

        s.say("Будильник каждый день в 7:30")
        XCTAssertEqual(s.db.alarms[1].repeatWeekdays, [1, 2, 3, 4, 5, 6, 7])
        s.say("Разбуди меня по будням в 6:45")
        XCTAssertEqual(s.db.alarms[2].repeatWeekdays, [2, 3, 4, 5, 6])
        // Время уже прошло сегодня — будильник на завтра (как в «Часах»).
        s.say("Будильник в 8:00")
        XCTAssertEqual(s.db.alarms[3].date, DueDate(year: 2026, month: 12, day: 7))
    }

    // 6. Цель с несколькими подзадачами (сценарий C).
    func test06_GoalWithSubtasks() {
        let s = T.session()
        s.say("Создай цель начать снимать видео")
        s.say("Добавь подзадачу изучить оборудование")
        s.say("Добавь подзадачу подготовить сценарий")
        XCTAssertEqual(s.db.projects.count, 1)
        let p = s.db.projects[0]
        XCTAssertEqual(p.title, "Начать снимать видео")
        XCTAssertEqual(s.db.tasks(in: p.id).map(\.title), ["Изучить оборудование", "Подготовить сценарий"])
        XCTAssertEqual(s.db.progress(of: p.id).total, 2)
    }

    // 7. Привязка подзадачи к существующему проекту, уточнение при нескольких целях.
    func test07_SubtaskToExistingProject() {
        let s = T.session()
        s.say("Создай цель развивать YouTube")
        s.say("Создай цель выучить испанский")
        let later = T.now.addingTimeInterval(5 * 3600)  // контекст устарел
        let r = s.say("Добавь подзадачу купить микрофон", at: later)
        XCTAssertEqual(r.kind, .clarification)
        XCTAssertEqual(s.db.tasks.count, 0, "Пока не выбран проект — ничего не создаётся")
        let r2 = s.say("1", at: later)
        XCTAssertEqual(r2.kind, .success)
        XCTAssertEqual(s.db.project(s.db.tasks[0].projectID)?.title, "Развивать YouTube")
        // Явное название проекта.
        s.say("Добавь подзадачу купить учебник в проект испанский", at: later)
        XCTAssertEqual(s.db.project(s.task(titled: "Купить учебник")?.projectID)?.title, "Выучить испанский")
        // Однозначная близость по смыслу.
        s.say("Добавь подзадачу снять ролик про канал", at: later)
        XCTAssertEqual(s.db.project(s.task(titled: "Снять ролик про канал")?.projectID)?.title, "Развивать YouTube")
        // Контекст «туда».
        s.say("Создай цель бегать марафон", at: later)
        s.say("Добавь туда задачу купить кроссовки", at: later)
        XCTAssertEqual(s.db.project(s.task(titled: "Купить кроссовки")?.projectID)?.title, "Бегать марафон")
    }

    // 8. Напоминание, связанное с задачей.
    func test08_ReminderLinkedToTask() {
        let s = T.session()
        s.say("Создай задачу подготовить отчёт")
        s.say("Поставь напоминание на завтра в 18:00")
        XCTAssertEqual(s.db.tasks.count, 1, "Напоминание стало частью задачи, а не отдельной записью")
        let t = s.db.tasks[0]
        XCTAssertDue(t.due, 2026, 12, 7, 18, 0)
        XCTAssertEqual(s.db.alerts(for: t.id).map(\.offsetMinutes), [0])
        s.say("Напомни про отчёт за 30 минут")
        XCTAssertEqual(Set(s.db.alerts(for: t.id).map(\.offsetMinutes)), [0, 30])
    }

    // 9. Будильник за пять минут до задачи (раздел 6.2).
    func test09_AlarmFiveMinutesBeforeTask() {
        let s = T.session()
        s.say("Задача: Снимать видео про зарубежный YouTube. Снять первый ролик сегодня в 21:00.")
        XCTAssertEqual(s.db.projects.map(\.title), ["Снимать видео про зарубежный YouTube"])
        let task = s.task(titled: "Снять первый ролик")!
        XCTAssertEqual(task.projectID, s.db.projects[0].id)
        XCTAssertDue(task.due, 2026, 12, 6, 21, 0)
        let r = s.say("Добавь подходящий будильник за 5 минут до этого")
        XCTAssertEqual(r.kind, .success)
        let alarm = s.db.alarms[0]
        XCTAssertEqual([alarm.hour, alarm.minute], [20, 55])
        XCTAssertEqual(alarm.anchor, AlarmAnchor(taskID: task.id, offsetMinutes: 5))
        XCTAssertEqual(s.db.alarms(linkedTo: task.id).map(\.id), [alarm.id])
    }

    // 10. Изменение времени задачи переносит будильник (сценарий G).
    func test10_RescheduleMovesAlarm() {
        let s = scenarioD()
        let task = s.task(titled: "Съёмка первого ролика")!
        let alarmID = s.db.alarms[0].id
        let r = s.say("Перенеси первый ролик на завтра на 18:00")
        XCTAssertEqual(r.kind, .success, r.message)
        XCTAssertDue(s.db.task(task.id)?.due, 2026, 12, 7, 18, 0)
        let alarm = s.db.alarm(alarmID)!
        XCTAssertEqual([alarm.hour, alarm.minute], [17, 55])
        XCTAssertEqual(alarm.date, DueDate(year: 2026, month: 12, day: 7))
        XCTAssertTrue(alarm.enabled)
        XCTAssertTrue(r.effects.contains(.syncTask(task.id)), "Системное напоминание обновляется")
        XCTAssertTrue(r.effects.contains(.scheduleAlarm(alarmID)), "Старый будильник заменяется новым")
        // «Перенеси на пятницу» сохраняет время.
        s.say("Перенеси съёмку на пятницу")
        XCTAssertDue(s.db.task(task.id)?.due, 2026, 12, 11, 18, 0)
    }

    // 11. Выполнение задачи снимает связанный будильник.
    func test11_CompletionCancelsAlarm() {
        let s = scenarioD()
        let alarmID = s.db.alarms[0].id
        let r = s.say("Я закончил съёмку первого ролика")
        XCTAssertEqual(s.task(titled: "Съёмка первого ролика")?.status, .done)
        XCTAssertFalse(s.db.alarm(alarmID)!.enabled)
        XCTAssertTrue(r.effects.contains(.scheduleAlarm(alarmID)), "Исполнитель отменит системный будильник")
        XCTAssertTrue(r.message.contains("будильник"))

        // Если попросили оставить — будильник остаётся.
        let s2 = scenarioD()
        s2.say("Готово съёмка первого ролика, будильник оставь")
        XCTAssertTrue(s2.db.alarms[0].enabled)
    }

    // 12. Отметка выполнения внутри приложения.
    func test12_CompleteInApp() {
        let s = T.session()
        s.say("Создай задачу купить молоко")
        s.say("Создай задачу вынести мусор")
        s.say("Покажи все незавершённые задачи")
        s.say("Отметь первую задачу выполненной")
        XCTAssertEqual(s.task(titled: "Купить молоко")?.status, .done)
        XCTAssertEqual(s.task(titled: "Вынести мусор")?.status, .notStarted)
        XCTAssertTrue(s.db.history.contains { $0.action == .completed })
    }

    // 13. Выполнение в Apple «Напоминания» обновляет приложение, без циклов.
    func test13_CompletedInAppleReminders() {
        let s = scenarioD()
        let task = s.task(titled: "Съёмка первого ролика")!
        // Имитация успешной записи в EventKit исполнителем.
        s.applyExternal { db in
            db.updateTask(task.id, now: T.now) {
                $0.sync = ReminderSyncLink(calendarItemIdentifier: "EK-1", externalIdentifier: "EXT-1",
                                           remoteFingerprint: SyncFingerprint.remote(of: $0), pushFingerprint: "")
            }
        }
        let current = s.db.task(task.id)!
        let unchanged = RemoteReminder(identifier: "EK-1", externalIdentifier: "EXT-1", title: current.title, isCompleted: false, due: current.due)
        var report = ReconcileReport()
        s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [unchanged], now: T.now, calendar: T.calendar) }
        XCTAssertTrue(report.isEmpty, "Без внешних изменений ничего не меняется")

        let done = RemoteReminder(identifier: "EK-1", externalIdentifier: "EXT-1", title: current.title, isCompleted: true, due: current.due)
        let effects = s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [done], now: T.now, calendar: T.calendar) }
        XCTAssertEqual(report.completed, [task.id])
        XCTAssertEqual(s.db.task(task.id)?.status, .done)
        XCTAssertFalse(s.db.alarms[0].enabled, "Будильник снят и при выполнении в «Напоминаниях»")
        XCTAssertTrue(effects.contains(.scheduleAlarm(s.db.alarms[0].id)))
        let p = s.db.projects[0]
        XCTAssertEqual(s.db.progress(of: p.id).done, 1)
        // Повторная сверка: состояние совпадает — ни изменений, ни обратной записи.
        let before = s.db
        s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [done], now: T.now, calendar: T.calendar) }
        XCTAssertTrue(report.isEmpty)
        XCTAssertEqual(s.db, before)
        // Отпечаток для отправки совпадает — исполнитель не будет писать в EventKit повторно.
        let t = s.db.task(task.id)!
        XCTAssertEqual(t.sync?.pushFingerprint, SyncFingerprint.push(t, in: s.db))
    }

    // 14. Заметки и автоматическая категоризация (сценарий E).
    func test14_NotesCategorization() {
        let s = T.session()
        s.say("Запиши, что мне нужно изучить зарубежные YouTube-каналы и посмотреть, какие форматы сейчас популярны")
        let note = s.db.notes[0]
        XCTAssertTrue(note.title.hasPrefix("Изучить зарубежные YouTube-каналы"), note.title)
        let areas = note.areaIDs.compactMap { s.db.area($0)?.name }
        XCTAssertTrue(areas.contains(DefaultAreas.learning), "\(areas)")
        let tags = note.tagIDs.compactMap { s.db.tag($0)?.name }
        XCTAssertTrue(tags.contains("YouTube"), "\(tags)")

        s.say("Создай цель развивать YouTube")
        s.say("Идея: делать ролики с разбором интересных зарубежных каналов")
        let idea = s.db.notes.last!
        XCTAssertEqual(s.db.area(idea.areaIDs.first)?.name, DefaultAreas.ideas)
        XCTAssertEqual(s.db.projects(forNote: idea.id).map(\.title), ["Развивать YouTube"])
        XCTAssertEqual(s.db.notes.filter { $0.body == idea.body }.count, 1, "Одна заметка с несколькими связями, не копии")
        XCTAssertEqual(s.db.notes(for: s.db.projects[0].id).map(\.id), [idea.id])
    }

    // 15. Поиск по всем сущностям.
    func test15_SearchEverywhere() {
        let s = T.session()
        s.say("Создай цель развивать YouTube")
        s.say("Добавь подзадачу изучить YouTube аналитику")
        s.say("Запиши идею: шортсы для YouTube")
        s.say("Будильник завтра в 7:00 YouTube стрим")
        s.say("Создай задачу купить хлеб")
        let r = s.say("Найди YouTube")
        let kinds = Set(r.items.map(\.kind))
        XCTAssertEqual(kinds, [.project, .task, .note, .alarm])
        XCTAssertFalse(r.items.contains { s.db.title(of: $0) == "Купить хлеб" })
        // Поиск по тегу.
        XCTAssertFalse(SearchIndex.search("#идея", in: s.db).isEmpty)
    }

    // 16. Работа без интернета: вся логика локальная, без сетевых зависимостей.
    func test16_OfflineOperation() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let store = JSONStore(directory: dir)
        let s = T.session()
        s.say("Создай задачу работать без сети завтра в 9:00")
        s.say("Запиши идею: всё хранится на устройстве")
        try store.save(s.db, now: T.now)
        XCTAssertTrue(FileManager.default.fileExists(atPath: store.databaseURL.path))
        XCTAssertEqual(try store.backups().count, 1, "Ежедневная резервная копия создана локально")
    }

    // 17. Отказ в разрешении на синхронизацию: данные и напоминания сохраняются, используется резервный путь.
    func test17_PermissionDenied() {
        let s = T.session()
        XCTAssertFalse(s.db.settings.remindersSyncEnabled)
        s.say("Создай задачу снять видео сегодня в 21:00 и напомни за 30 минут")
        let t = s.db.tasks[0]
        let plan = NotificationPlan.requests(for: t, in: s.db, now: T.now, calendar: T.calendar)
        XCTAssertEqual(plan.count, 2, "Без EventKit — локальные уведомления на 20:30 и 21:00")
        let hours = plan.compactMap { req -> Int? in
            if case .once(let c) = req.trigger { return c.hour! * 100 + c.minute! }
            return nil
        }.sorted()
        XCTAssertEqual(hours, [2030, 2100])
        s.say("Будильник по будням в 7:00")
        let alarmPlan = NotificationPlan.requests(for: s.db.alarms[0], in: s.db, now: T.now, calendar: T.calendar)
        XCTAssertEqual(alarmPlan.count, 5, "Резервные будильники — по уведомлению на каждый будний день")
    }

    // 18. Повторное открытие приложения после перезапуска.
    func test18_RestartRestoresState() throws {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        let store = JSONStore(directory: dir)
        let s = scenarioD()
        s.say("Запиши идею: обложки в одном стиле")
        try store.save(s.db, now: T.now)

        let (loaded, outcome) = try store.load()
        XCTAssertEqual(outcome, .loaded)
        XCTAssertEqual(loaded, s.db)
        let restarted = T.session(loaded)
        restarted.say("Отметь съёмку первого ролика выполненной", at: T.now.addingTimeInterval(60))
        XCTAssertEqual(restarted.task(titled: "Съёмка первого ролика")?.status, .done)

        // Повреждённый файл — восстановление из резервной копии.
        try Data("{broken".utf8).write(to: store.databaseURL)
        let (recovered, outcome2) = try store.load()
        XCTAssertEqual(recovered.tasks.count, s.db.tasks.count)
        if case .restoredFromBackup = outcome2 {} else { XCTFail("Ожидалось восстановление из копии") }
    }

    // 19. Нет дублей задач и напоминаний.
    func test19_NoDuplicates() {
        let s = T.session()
        s.say("Создай задачу купить молоко завтра")
        let r = s.say("Создай задачу купить молоко завтра")
        XCTAssertEqual(r.kind, .info)
        XCTAssertEqual(s.db.tasks.count, 1)
        XCTAssertTrue(r.effects.isEmpty)

        // Сбой между записью в EventKit и сохранением связи: запись в «Напоминаниях» связывается, а не импортируется второй раз.
        let t = s.db.tasks[0]
        let remote = RemoteReminder(identifier: "EK-9", externalIdentifier: nil, title: t.title, isCompleted: false, due: t.due)
        var report = ReconcileReport()
        s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [remote], now: T.now, calendar: T.calendar) }
        XCTAssertEqual(report.relinked, [t.id])
        XCTAssertEqual(s.db.tasks.count, 1)
        // Новая запись, созданная в «Напоминаниях», импортируется один раз.
        let external = RemoteReminder(identifier: "EK-10", externalIdentifier: nil, title: "Записаться к врачу", isCompleted: false, due: nil)
        s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [remote, external], now: T.now, calendar: T.calendar) }
        s.applyExternal { report = ReminderReconciler.reconcile(&$0, remote: [remote, external], now: T.now, calendar: T.calendar) }
        XCTAssertEqual(s.db.tasks.filter { $0.title == "Записаться к врачу" }.count, 1)
        // Будильник не дублируется.
        s.say("Будильник завтра в 7:00")
        s.say("Будильник завтра в 7:00")
        XCTAssertEqual(s.db.alarms.count, 1)
    }

    // 20. Неоднозначные даты и время.
    func test20_AmbiguousDateTime() {
        let s = T.session()
        // Время уже прошло — вопрос, а не молчаливый перенос.
        let r = s.say("Напомни в 9:00 полить цветы")
        XCTAssertEqual(r.kind, .clarification)
        XCTAssertTrue(s.db.tasks.isEmpty)
        s.say("да")
        XCTAssertDue(s.task(titled: "Полить цветы")?.due, 2026, 12, 7, 9, 0)

        // «В 5» ночью — 05:00 или 17:00?
        let night = T.date(2026, 12, 6, 3, 0)
        let r2 = s.say("Напомни в 5 позвонить брату", at: night)
        XCTAssertEqual(r2.kind, .clarification)
        XCTAssertEqual(r2.options.map(\.label), ["05:00", "17:00"])
        s.say("17:00", at: night)
        XCTAssertDue(s.task(titled: "Позвонить брату")?.due, 2026, 12, 6, 17, 0)

        // Днём «в 8» — ближайшие 20:00 (08:00 уже прошло).
        s.say("Напомни в 8 выключить духовку")
        XCTAssertDue(s.task(titled: "Выключить духовку")?.due, 2026, 12, 6, 20, 0)

        // Несуществующая дата — ошибка, ничего не создано.
        let r3 = s.say("Создай задачу сдать отчёт 31 февраля")
        XCTAssertEqual(r3.kind, .error)
        XCTAssertNil(s.task(titled: "Сдать отчёт"))
    }

    // MARK: - Сценарии A–G

    func testScenarioA_Reminder() {
        let s = T.session()
        let r = s.say("Напомни завтра в 10:00 позвонить")
        XCTAssertEqual(r.kind, .success)
        XCTAssertEqual(r.effects, [.syncTask(s.db.tasks[0].id)])
    }

    func testScenarioB_TaskWithoutDate() {
        let s = T.session()
        let r = s.say("Создай задачу изучать монтаж")
        XCTAssertNil(s.db.tasks[0].due)
        XCTAssertEqual(s.db.tasks[0].title, "Изучать монтаж")
        // Задача без срока тоже уходит в «Напоминания» (запись без даты).
        XCTAssertEqual(r.effects, [.syncTask(s.db.tasks[0].id)])
    }

    func testScenarioC_ProjectWithSubtasks() {
        let s = T.session()
        XCTAssertEqual(s.say("Создай цель начать снимать видео").kind, .success)
        XCTAssertEqual(s.say("Добавь подзадачу изучить оборудование").kind, .success)
        XCTAssertEqual(s.say("Добавь подзадачу подготовить сценарий").kind, .success)
        XCTAssertEqual(s.db.projects.count, 1)
        let project = s.db.projects[0]
        let stages = s.db.tasks(in: project.id).map(\.title)
        XCTAssertEqual(Set(stages), ["Изучить оборудование", "Подготовить сценарий"])
        XCTAssertEqual(s.db.progress(of: project.id).total, 2)
    }

    /// Сценарий D: подзадача с напоминанием и будильником в одной фразе.
    @discardableResult
    func scenarioD() -> LifeSession {
        let s = T.session()
        s.say("Создай цель развивать YouTube")
        let r = s.say("Добавь к проекту съёмку первого ролика сегодня в 21:00 и поставь будильник за 5 минут")
        XCTAssertEqual(r.kind, .success, r.message)
        return s
    }

    func testScenarioD_SubtaskWithReminderAndAlarm() {
        let s = scenarioD()
        let t = s.task(titled: "Съёмка первого ролика")!
        XCTAssertEqual(s.db.project(t.projectID)?.title, "Развивать YouTube")
        XCTAssertDue(t.due, 2026, 12, 6, 21, 0)
        XCTAssertEqual(s.db.alerts(for: t.id).map(\.offsetMinutes), [0])
        XCTAssertEqual(s.db.alarms.count, 1)
        XCTAssertEqual([s.db.alarms[0].hour, s.db.alarms[0].minute], [20, 55])
    }

    func testScenarioE_Idea() {
        let s = T.session()
        s.say("Создай цель развивать YouTube")
        let r = s.say("Запиши идею: сделать канал с разбором зарубежных YouTube-каналов")
        let note = s.db.notes[0]
        XCTAssertEqual(s.db.area(note.areaIDs.first)?.name, DefaultAreas.ideas)
        XCTAssertFalse(s.db.projects(forNote: note.id).isEmpty)
        XCTAssertTrue(r.message.contains("Связана с целью"))
    }

    func testScenarioF_Completion() {
        let s = scenarioD()
        s.say("Добавь подзадачу смонтировать видео")
        s.say("Я закончил съёмку первого ролика")
        let p = s.db.projects[0]
        XCTAssertEqual(s.db.progress(of: p.id).done, 1)
        XCTAssertTrue(s.db.history.contains { $0.action == .completed && $0.summary.contains("Съёмка первого ролика") })
        let r = s.say("Закончил монтаж")
        XCTAssertEqual(s.task(titled: "Смонтировать видео")?.status, .done)
        XCTAssertEqual(r.kind, .clarification, "Все этапы выполнены — предложить завершить цель")
        XCTAssertEqual(s.db.projects[0].status, .active, "Крупная цель не завершается без подтверждения")
        s.say("да")
        XCTAssertEqual(s.db.projects[0].status, .completed)
    }

    func testScenarioG_Reschedule() {
        let s = scenarioD()
        let oldAlarm = s.db.alarms[0]
        let r = s.say("Перенеси первый ролик на завтра на 18:00")
        XCTAssertTrue(r.message.contains("17:55"), r.message)
        XCTAssertEqual(s.db.alarms.count, 1, "Старый будильник заменён, а не продублирован")
        XCTAssertEqual(s.db.alarms[0].id, oldAlarm.id)
    }
}
