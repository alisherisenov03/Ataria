import Foundation

/// Исполняет структурированные команды над базой. Чистая логика без iOS-зависимостей:
/// внешние действия (EventKit, AlarmKit) вычисляются отдельно как `SideEffect`.
public struct CommandEngine {
    public var calendar: Calendar

    public init(calendar: Calendar) {
        self.calendar = calendar
    }

    // MARK: - Вход

    public func execute(_ cmd: Command, db: inout LifeDatabase, context: inout ConversationContext, now: Date) -> CommandResult {
        var result: CommandResult
        switch cmd.intent {
        case .createTask, .createSubtask: result = createTask(cmd, kind: .task, db: &db, ctx: &context, now: now)
        case .createReminder: result = createTask(cmd, kind: .reminder, db: &db, ctx: &context, now: now)
        case .addSubtasks: result = addSubtasks(cmd, db: &db, ctx: &context, now: now)
        case .createProject: result = createProject(cmd, db: &db, ctx: &context, now: now)
        case .createNote: result = createNote(cmd, inbox: false, db: &db, ctx: &context, now: now)
        case .createInbox: result = createNote(cmd, inbox: true, db: &db, ctx: &context, now: now)
        case .createAlarm: result = createAlarm(cmd, db: &db, ctx: &context, now: now)
        case .addReminderToTask: result = addReminder(cmd, db: &db, ctx: &context, now: now)
        case .complete: result = complete(cmd, db: &db, ctx: &context, now: now)
        case .start: result = changeStatus(cmd, to: .inProgress, db: &db, ctx: &context, now: now)
        case .reschedule: result = reschedule(cmd, postpone: false, db: &db, ctx: &context, now: now)
        case .postpone: result = reschedule(cmd, postpone: true, db: &db, ctx: &context, now: now)
        case .cancel: result = cancel(cmd, db: &db, ctx: &context, now: now)
        case .delete: result = delete(cmd, db: &db, ctx: &context, now: now)
        case .rename: result = rename(cmd, db: &db, ctx: &context, now: now)
        case .disableAlarm: result = toggleAlarm(cmd, enabled: false, db: &db, ctx: &context, now: now)
        case .enableAlarm: result = toggleAlarm(cmd, enabled: true, db: &db, ctx: &context, now: now)
        case .link: result = link(cmd, db: &db, ctx: &context, now: now)
        case .move: result = move(cmd, db: &db, ctx: &context, now: now)
        case .extractTasks: result = extractTasks(cmd, db: &db, ctx: &context, now: now)
        case .breakdown: result = breakdown(cmd, db: &db, ctx: &context, now: now)
        case .completeProject: result = completeProject(cmd, db: &db, ctx: &context, now: now)
        case .query: result = query(cmd, db: db, ctx: &context, now: now)
        case .search: result = search(cmd, db: db, ctx: &context, now: now)
        case .undo, .unknown: result = .info("Не понял команду. Попробуй, например: «Напомни завтра в 10:00 позвонить».")
        }
        result.command = cmd
        if result.kind != .clarification { context.lastActionAt = now }
        if result.kind == .clarification, !result.options.isEmpty {
            context.pending = .choice(question: result.message, options: result.options)
        }
        return result
    }

    // MARK: - Уточнения

    func ask(_ question: String, _ options: [ClarificationOption]) -> CommandResult {
        CommandResult(kind: .clarification, message: question, options: options)
    }

    func askText(_ question: String, _ cmd: Command, ctx: inout ConversationContext) -> CommandResult {
        ctx.pending = .awaitingTitle(question: question, command: cmd)
        return CommandResult(kind: .clarification, message: question)
    }

    // MARK: - Дата

    enum DueResolution {
        case none
        case due(DueDate, Recurrence?)
        case ask(CommandResult)
        case invalid(String)
    }

    /// Превращает распознанные фрагменты в конкретную дату. Никогда не придумывает дату:
    /// названо только время — сегодня (если ещё не прошло), иначе — вопрос.
    func resolveDue(_ cmd: Command, forAlarm: Bool, now: Date) -> DueResolution {
        if let resolved = cmd.resolvedDue { return .due(resolved, cmd.schedule.recurrence) }
        let s = cmd.schedule
        if let reason = s.invalidReason { return .invalid(reason + ". Уточни, пожалуйста.") }
        let today = DueDate(date: now, hasTime: false, calendar: calendar)
        let tomorrow = DueDate(date: calendar.date(byAdding: .day, value: 1, to: calendar.startOfDay(for: now))!, hasTime: false, calendar: calendar)

        func option(_ label: String, _ due: DueDate) -> ClarificationOption {
            var c = cmd
            c.resolvedDue = due
            c.dueConfirmed = true
            return ClarificationOption(label: label, command: c)
        }

        if let rule = s.recurrence {
            let anchor = s.date ?? today
            var first = anchor
            var dayDate = anchor.startOfDay(in: calendar)
            for _ in 0..<400 {
                let candidate = DueDate(date: dayDate, hasTime: false, calendar: calendar).withTime(hour: s.hour, minute: s.minute)
                let okDay = rule.matches(day: dayDate, anchorDay: anchor, calendar: calendar)
                let notPast = !candidate.hasTime ? dayDate >= calendar.startOfDay(for: now) : candidate.date(in: calendar) > now
                if okDay && notPast { first = candidate; break }
                dayDate = calendar.date(byAdding: .day, value: 1, to: dayDate)!
            }
            var r = rule
            if r.frequency == .weekly, r.weekdays.isEmpty {
                r.weekdays = [calendar.component(.weekday, from: first.startOfDay(in: calendar))]
            }
            return .due(first, r)
        }

        guard var hour = s.hour else {
            if let date = s.date { return .due(date, nil) }
            return .none
        }
        let minute = s.minute ?? 0
        if s.isExactRelative, let date = s.date { return .due(date.withTime(hour: hour, minute: minute), nil) }

        let baseDay = s.date ?? today
        if s.hourIsBare && !forAlarm && !cmd.dueConfirmed {
            if (1...6).contains(hour) {
                let am = baseDay.withTime(hour: hour, minute: minute)
                let pm = baseDay.withTime(hour: hour + 12, minute: minute)
                var options: [ClarificationOption] = []
                if am.date(in: calendar) > now || s.date != nil { options.append(option(Fmt.time(hour, minute), am)) }
                if pm.date(in: calendar) > now { options.append(option(Fmt.time(hour + 12, minute), pm)) }
                if options.isEmpty {
                    options = [option("Завтра в \(Fmt.time(hour, minute))", tomorrow.withTime(hour: hour, minute: minute)),
                               option("Завтра в \(Fmt.time(hour + 12, minute))", tomorrow.withTime(hour: hour + 12, minute: minute))]
                }
                if options.count == 1, let only = options.first?.command?.resolvedDue { return .due(only, nil) }
                return .ask(ask("«В \(hour)» — это \(Fmt.time(hour, minute)) или \(Fmt.time(hour + 12, minute))?", options))
            }
            if (7...11).contains(hour), s.date == nil {
                let am = today.withTime(hour: hour, minute: minute).date(in: calendar)
                let pm = today.withTime(hour: hour + 12, minute: minute).date(in: calendar)
                if am <= now && pm > now { hour += 12 }
            }
        }
        if let part = s.partOfDay, s.hourIsBare, !forAlarm {
            hour = DateTimeExtractor.convert(hour: hour, part: part)
        }

        let candidate = baseDay.withTime(hour: hour, minute: minute)
        if candidate.date(in: calendar) > now { return .due(candidate, nil) }
        if forAlarm {
            if s.date == nil { return .due(tomorrow.withTime(hour: hour, minute: minute), nil) }
            return .invalid("Время \(Fmt.time(hour, minute)) \(Fmt.day(baseDay, now: now, calendar: calendar)) уже прошло.")
        }
        if cmd.dueConfirmed { return .due(candidate, nil) }
        let tomorrowDue = tomorrow.withTime(hour: hour, minute: minute)
        let question = s.date == nil || baseDay.isSameDay(as: today)
            ? "Время \(Fmt.time(hour, minute)) сегодня уже прошло. Поставить на завтра?"
            : "Дата \(Fmt.due(candidate, now: now, calendar: calendar)) уже в прошлом. Поставить на завтра?"
        return .ask(ask(question, [
            option("Да, на завтра в \(Fmt.time(hour, minute))", tomorrowDue),
            ClarificationOption(label: "Отмена", command: nil)
        ]))
    }

    // MARK: - Поиск проекта

    enum ProjectResolution {
        case project(Project)
        case parentTask(LifeTask)
        case none
        case ask(CommandResult)
    }

    func contextProject(_ ctx: ConversationContext, db: LifeDatabase, now: Date) -> Project? {
        if let f = ctx.focused {
            if f.kind == .project, let p = db.project(f.id) { return p }
            if f.kind == .task, let p = db.project(db.task(f.id)?.projectID) { return p }
        }
        guard ctx.isFresh(now: now) else { return nil }
        if let p = db.project(ctx.lastProjectID), p.status == .active { return p }
        return nil
    }

    func contextTask(_ ctx: ConversationContext, db: LifeDatabase, now: Date) -> LifeTask? {
        if let f = ctx.focused, f.kind == .task, let t = db.task(f.id) { return t }
        guard ctx.isFresh(now: now) else { return nil }
        return db.task(ctx.lastTaskID)
    }

    func resolveProject(for cmd: Command, title: String, db: inout LifeDatabase, ctx: ConversationContext, now: Date) -> ProjectResolution {
        if cmd.skipProject { return .none }
        if let id = cmd.projectRef, let p = db.project(id) { return .project(p) }
        if let name = cmd.projectText {
            switch Resolver.best(name, among: db.projects.filter { $0.status == .active }, text: { $0.title }) {
            case .found(let p): return .project(p)
            case .ambiguous(let list):
                return .ask(ask("Какая цель имеется в виду?", list.map { p in
                    var c = cmd
                    c.projectRef = p.id
                    c.projectText = nil
                    return ClarificationOption(label: p.title, command: c)
                }))
            case .notFound:
                if cmd.createMissingProject {
                    let p = makeProject(title: name, db: &db, now: now)
                    return .project(p)
                }
                var create = cmd
                create.createMissingProject = true
                var without = cmd
                without.skipProject = true
                without.projectText = nil
                return .ask(ask("Не нашёл цель «\(name)». Создать её?", [
                    ClarificationOption(label: "Создать цель «\(name)»", command: create),
                    ClarificationOption(label: "Без цели", command: without)
                ]))
            }
        }
        guard cmd.projectFromContext || cmd.explicitSubtask || cmd.intent == .createSubtask || cmd.intent == .addSubtasks else {
            if let p = contextProject(ctx, db: db, now: now), ctx.focused?.kind == .project { return .project(p) }
            return .none
        }
        if let f = ctx.focused, f.kind == .project, let p = db.project(f.id) { return .project(p) }
        if cmd.explicitSubtask, !cmd.projectFromContext, let f = ctx.focused, f.kind == .task, let t = db.task(f.id) {
            return .parentTask(t)
        }
        let active = db.activeProjects
        // Явный указатель («туда», «к проекту») — контекст важнее смысла; иначе сначала смысловое совпадение.
        if cmd.projectFromContext, let p = contextProject(ctx, db: db, now: now) { return .project(p) }
        if active.count > 1, let best = Classifier.bestProject(for: title, in: db, minimumScore: 1) { return .project(best) }
        if let p = contextProject(ctx, db: db, now: now) { return .project(p) }
        if active.count == 1 { return .project(active[0]) }
        if active.isEmpty {
            if cmd.explicitSubtask, let t = contextTask(ctx, db: db, now: now) { return .parentTask(t) }
            return .none
        }
        var options = active.map { p -> ClarificationOption in
            var c = cmd
            c.projectRef = p.id
            return ClarificationOption(label: p.title, command: c)
        }
        var without = cmd
        without.skipProject = true
        options.append(ClarificationOption(label: "Без цели", command: without))
        return .ask(ask("К какой цели добавить «\(title)»?", options))
    }

    @discardableResult
    func makeProject(title: String, db: inout LifeDatabase, now: Date) -> Project {
        let area = Classifier.primaryArea(for: title, in: db)
        let p = Project(title: title, kind: .goal, areaID: area, createdAt: now)
        db.projects.append(p)
        db.record(EntityRef(.project, p.id), .created, "Создана цель «\(title)»", at: now)
        return p
    }

    // MARK: - Создание задачи / напоминания

    func createTask(_ cmd: Command, kind: TaskKind, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard let title = cmd.title, !title.isEmpty else {
            let q: String
            switch (kind, cmd.intent) {
            case (.reminder, _): q = "О чём напомнить?"
            case (_, .createSubtask): q = "Как назвать подзадачу?"
            default: q = "Как назвать задачу?"
            }
            return askText(q, cmd, ctx: &ctx)
        }

        // Дата.
        var due: DueDate?
        var recurrence: Recurrence?
        switch resolveDue(cmd, forAlarm: false, now: now) {
        case .none: break
        case .due(let d, let r): due = d; recurrence = r
        case .ask(let r): return r
        case .invalid(let msg): return .error(msg)
        }
        if kind == .reminder, due == nil, recurrence == nil, cmd.reminderOffset == nil {
            // «Напомни купить хлеб» без даты — запись без срока, как просили; дату не придумываем.
        }

        // Проект / родительская задача.
        var projectID: UUID?
        var parentID: UUID?
        switch resolveProject(for: cmd, title: title, db: &db, ctx: ctx, now: now) {
        case .project(let p): projectID = p.id
        case .parentTask(let t): parentID = t.id; projectID = t.projectID
        case .none: break
        case .ask(let r): return r
        }

        // Защита от дублей.
        let key = TextNormalizer.normalize(title)
        if let existing = db.tasks.first(where: { $0.status.isOpen && TextNormalizer.normalize($0.title) == key
                                                   && $0.due == due && $0.projectID == projectID && $0.parentID == parentID }) {
            ctx.lastTaskID = existing.id
            return .info("Такая задача уже есть: «\(existing.title)». Дубликат не создан.", items: [EntityRef(.task, existing.id)])
        }

        let areaID = db.project(projectID)?.areaID ?? Classifier.primaryArea(for: title, in: db)
        var task = LifeTask(title: title, kind: kind, projectID: projectID, parentID: parentID, areaID: areaID,
                            due: due, recurrence: recurrence, createdAt: now)
        task.tagIDs = Classifier.tags(for: title).prefix(3).map { db.tagID(named: $0) }
        db.tasks.append(task)
        db.record(EntityRef(.task, task.id), .created, (kind == .reminder ? "Создано напоминание «" : "Создана задача «") + title + "»", at: now)

        var parts: [String] = []
        let noun = kind == .reminder ? "Создано напоминание" : (projectID != nil || parentID != nil ? "Создана подзадача" : "Создана задача")
        parts.append("\(noun) «\(title)».")
        if let due {
            if due.hasTime {
                db.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: 0, createdAt: now))
                parts.append(kind == .reminder ? "Когда — \(Fmt.due(due, now: now, calendar: calendar))." :
                             "Срок — \(Fmt.day(due, now: now, calendar: calendar)). Напоминание — \(Fmt.time(due.hour!, due.minute ?? 0)).")
            } else {
                parts.append("Срок — \(Fmt.day(due, now: now, calendar: calendar)), без времени.")
            }
        } else if kind == .task {
            parts.append("Без срока.")
        }
        if let r = recurrence { parts.append("Повтор — \(Fmt.recurrence(r)).") }
        if let offset = cmd.reminderOffset {
            if due?.hasTime == true {
                db.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: offset, createdAt: now))
                parts.append("Ещё напоминание — за \(Fmt.offset(offset)).")
            } else {
                parts.append("Напоминание «за \(Fmt.offset(offset))» не добавлено: у задачи нет времени.")
            }
        }
        if let offset = cmd.alarmOffset {
            switch db.addAnchoredAlarm(to: task.id, offset: offset, now: now, calendar: calendar) {
            case .success(let alarm):
                ctx.lastAlarmID = alarm.id
                parts.append("Будильник — \(Fmt.time(alarm.hour, alarm.minute)).")
            case .failure(let e):
                parts.append(e.message)
            }
        }
        if let p = db.project(projectID) {
            parts.append("Связано с целью «\(p.title)».")
            ctx.lastProjectID = p.id
        } else if let parent = db.task(parentID) {
            parts.append("Входит в задачу «\(parent.title)».")
        }
        ctx.lastTaskID = task.id
        return CommandResult(kind: .success, message: parts.joined(separator: " "), items: [EntityRef(.task, task.id)])
    }

    func addSubtasks(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard !cmd.items.isEmpty else { return askText("Перечисли этапы через запятую.", cmd, ctx: &ctx) }
        var projectID: UUID?
        var parentID: UUID?
        switch resolveProject(for: cmd, title: cmd.items.joined(separator: " "), db: &db, ctx: ctx, now: now) {
        case .project(let p): projectID = p.id
        case .parentTask(let t): parentID = t.id; projectID = t.projectID
        case .none: break
        case .ask(let r): return r
        }
        var created: [EntityRef] = []
        for item in cmd.items {
            let key = TextNormalizer.normalize(item)
            if db.tasks.contains(where: { $0.projectID == projectID && $0.parentID == parentID && TextNormalizer.normalize($0.title) == key && $0.status != .cancelled }) { continue }
            let task = LifeTask(title: item, projectID: projectID, parentID: parentID,
                                areaID: db.project(projectID)?.areaID ?? Classifier.primaryArea(for: item, in: db), createdAt: now)
            db.tasks.append(task)
            db.record(EntityRef(.task, task.id), .created, "Создан этап «\(item)»", at: now)
            created.append(EntityRef(.task, task.id))
            ctx.lastTaskID = task.id
        }
        let owner = db.project(projectID).map { "цель «\($0.title)»" } ?? db.task(parentID).map { "задачу «\($0.title)»" } ?? "задачи"
        if let p = projectID { ctx.lastProjectID = p }
        if created.isEmpty { return .info("Все эти этапы уже есть.") }
        return CommandResult(kind: .success, message: "В \(owner) добавлено: \(Fmt.count(created.count, "этап", "этапа", "этапов")).", items: created)
    }

    // MARK: - Цель

    func createProject(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard let title = cmd.title, !title.isEmpty else { return askText("Как назвать цель?", cmd, ctx: &ctx) }
        let key = TextNormalizer.normalize(title)
        if let existing = db.projects.first(where: { $0.status == .active && TextNormalizer.normalize($0.title) == key }) {
            ctx.lastProjectID = existing.id
            return .info("Цель «\(existing.title)» уже есть.", items: [EntityRef(.project, existing.id)])
        }
        var project = makeProject(title: title, db: &db, now: now)
        if cmd.targetKind == .project {
            db.updateProject(project.id, now: now) { $0.kind = .project }
            project.kind = .project
        }
        if let date = cmd.schedule.date {
            db.updateProject(project.id, now: now) { $0.targetDate = date }
        }
        ctx.lastProjectID = project.id
        ctx.lastTaskID = nil
        var msg = "\(project.kind == .project ? "Проект" : "Цель") «\(title)» создан\(project.kind == .project ? "" : "а")."
        if let area = db.area(project.areaID) { msg += " Направление — \(area.name)." }
        if let date = cmd.schedule.date { msg += " Срок — \(Fmt.day(date, now: now, calendar: calendar))." }
        msg += " Добавляй этапы: «добавь подзадачу …»."
        return CommandResult(kind: .success, message: msg, items: [EntityRef(.project, project.id)])
    }

    // MARK: - Заметка

    func createNote(_ cmd: Command, inbox: Bool, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard let body = cmd.body, !body.isEmpty else {
            return askText(inbox ? "Что добавить во «Входящие»?" : "Что записать?", cmd, ctx: &ctx)
        }
        let title = cmd.title ?? CommandParser.shortTitle(from: body)
        if let dup = db.notes.first(where: { TextNormalizer.normalize($0.body) == TextNormalizer.normalize(body) && now.timeIntervalSince($0.createdAt) < 600 }) {
            ctx.lastNoteID = dup.id
            return .info("Эта заметка уже сохранена: «\(dup.title)».", items: [EntityRef(.note, dup.id)])
        }
        var note = Note(title: title, body: body, isInbox: inbox, createdAt: now)
        if !inbox {
            note.areaIDs = Classifier.areas(for: body, in: db, isIdea: cmd.isIdea)
            note.tagIDs = Classifier.tags(for: body, isIdea: cmd.isIdea).map { db.tagID(named: $0) }
        }
        db.notes.append(note)
        db.record(EntityRef(.note, note.id), .created, inbox ? "Во «Входящие»: «\(title)»" : "Создана заметка «\(title)»", at: now)
        ctx.lastNoteID = note.id
        if inbox {
            return CommandResult(kind: .success, message: "Добавлено во «Входящие»: «\(title)».", items: [EntityRef(.note, note.id)])
        }
        var parts = ["Заметка «\(title)» сохранена."]
        let areaNames = note.areaIDs.compactMap { db.area($0)?.name }
        if !areaNames.isEmpty { parts.append("Направление — \(areaNames.joined(separator: ", ")).") }
        let tagNames = note.tagIDs.compactMap { db.tag($0)?.name }
        if !tagNames.isEmpty { parts.append("Теги: \(tagNames.map { "#" + $0 }.joined(separator: " ")).") }
        // Связь с проектом: открытый проект или совпадение по смыслу.
        var project: Project?
        if let f = ctx.focused, f.kind == .project { project = db.project(f.id) }
        if project == nil { project = Classifier.bestProject(for: body, in: db) }
        if let project {
            db.link(EntityRef(.note, note.id), EntityRef(.project, project.id), kind: .noteProject, now: now)
            db.record(EntityRef(.note, note.id), .linked, "Заметка «\(title)» связана с целью «\(project.title)»", at: now)
            parts.append("Связана с целью «\(project.title)».")
        }
        return CommandResult(kind: .success, message: parts.joined(separator: " "), items: [EntityRef(.note, note.id)])
    }

    // MARK: - Будильник

    func createAlarm(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if let offset = cmd.alarmOffset {
            let taskRes = findTask(cmd, db: db, ctx: ctx, now: now, includeDone: false, preferTimed: true)
            switch taskRes {
            case .found(let task):
                switch db.addAnchoredAlarm(to: task.id, offset: offset, now: now, calendar: calendar) {
                case .success(let alarm):
                    ctx.lastAlarmID = alarm.id
                    ctx.lastTaskID = task.id
                    return CommandResult(kind: .success,
                                         message: "Будильник — \(Fmt.alarm(alarm, now: now, calendar: calendar)), за \(Fmt.offset(offset)) до «\(task.title)». Связан с задачей.",
                                         items: [EntityRef(.alarm, alarm.id)])
                case .failure(let e):
                    return e == .noTask ? .error(e.message) : (isDuplicate(e) ? .info(e.message) : .error(e.message))
                }
            case .ask(let r): return r
            case .none(let msg): return .error(msg ?? "Не понял, до какой задачи поставить будильник.")
            }
        }
        var due: DueDate?
        var recurrence: Recurrence?
        switch resolveDue(cmd, forAlarm: true, now: now) {
        case .none:
            return askText("На какое время поставить будильник?", cmd, ctx: &ctx)
        case .due(let d, let r): due = d; recurrence = r
        case .ask(let r): return r
        case .invalid(let msg): return .error(msg)
        }
        guard let fire = due, let hour = fire.hour else {
            return askText("На какое время поставить будильник?", cmd, ctx: &ctx)
        }
        var weekdays: [Int] = []
        if let r = recurrence {
            switch r.frequency {
            case .daily: weekdays = [1, 2, 3, 4, 5, 6, 7]
            case .weekly: weekdays = r.weekdays.isEmpty ? [calendar.component(.weekday, from: fire.startOfDay(in: calendar))] : r.weekdays
            case .monthly, .yearly:
                return .error("Будильник может повторяться по дням недели. Для ежемесячных событий используй напоминание.")
            }
        }
        let minute = fire.minute ?? 0
        if let dup = db.alarms.first(where: { $0.enabled && $0.hour == hour && $0.minute == minute
                                             && $0.repeatWeekdays == weekdays.sorted() && (weekdays.isEmpty ? $0.date == DueDate(year: fire.year, month: fire.month, day: fire.day) : true) }) {
            return .info("Такой будильник уже есть — \(Fmt.alarm(dup, now: now, calendar: calendar)).", items: [EntityRef(.alarm, dup.id)])
        }
        let alarm = LifeAlarm(label: cmd.title ?? "Будильник", hour: hour, minute: minute,
                              date: weekdays.isEmpty ? fire : nil, repeatWeekdays: weekdays, createdAt: now)
        db.alarms.append(alarm)
        db.record(EntityRef(.alarm, alarm.id), .created, "Будильник \(Fmt.alarm(alarm, now: now, calendar: calendar))", at: now)
        ctx.lastAlarmID = alarm.id
        return CommandResult(kind: .success, message: "Будильник — \(Fmt.alarm(alarm, now: now, calendar: calendar)).", items: [EntityRef(.alarm, alarm.id)])
    }

    private func isDuplicate(_ e: AnchoredAlarmError) -> Bool {
        if case .duplicate = e { return true }
        return false
    }

    // MARK: - Напоминание к существующей задаче

    func addReminder(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        let res = findTask(cmd, db: db, ctx: ctx, now: now, includeDone: false, preferTimed: cmd.reminderOffset != nil)
        let task: LifeTask
        switch res {
        case .found(let t): task = t
        case .ask(let r): return r
        case .none:
            if cmd.title == nil, cmd.targetText == nil {
                var c = cmd
                c.intent = .createReminder
                c.refersToContext = false
                return askText("О чём напомнить?", c, ctx: &ctx)
            }
            var c = cmd
            c.intent = .createReminder
            if c.title == nil { c.title = c.targetText.map(TextNormalizer.cleanTitle) }
            return createTask(c, kind: .reminder, db: &db, ctx: &ctx, now: now)
        }
        var parts: [String] = []
        if !cmd.schedule.isEmpty || cmd.resolvedDue != nil {
            var merged = cmd
            merged.schedule = mergeSchedule(cmd.schedule, into: task.due)
            switch resolveDue(merged, forAlarm: false, now: now) {
            case .due(let d, let r):
                parts += db.setDue(task.id, to: d, now: now, calendar: calendar)
                if let r { db.updateTask(task.id, now: now) { $0.recurrence = r } }
                parts.insert("Напоминание для «\(task.title)» — \(Fmt.due(d, now: now, calendar: calendar)).", at: 0)
            case .ask(let r): return r
            case .invalid(let m): return .error(m)
            case .none: break
            }
        }
        if let offset = cmd.reminderOffset {
            guard let due = db.task(task.id)?.due, due.hasTime else {
                return .error("У задачи «\(task.title)» нет времени — не от чего отсчитать «за \(Fmt.offset(offset))». Скажи, например: «перенеси \(task.title.lowercased()) на завтра в 18:00».")
            }
            if !db.reminders.contains(where: { $0.taskID == task.id && $0.offsetMinutes == offset }) {
                db.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: offset, createdAt: now))
                db.updateTask(task.id, now: now) { _ in }
                db.record(EntityRef(.task, task.id), .updated, "Напоминание за \(Fmt.offset(offset)) до «\(task.title)»", at: now)
            }
            let fire = due.date(in: calendar).addingTimeInterval(TimeInterval(-offset * 60))
            parts.append("Напоминание за \(Fmt.offset(offset)) до «\(task.title)» — в \(Fmt.time(fire, calendar: calendar)).")
        }
        if parts.isEmpty {
            if let due = task.due, due.hasTime {
                if !db.reminders.contains(where: { $0.taskID == task.id && $0.offsetMinutes == 0 }) {
                    db.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: 0, createdAt: now))
                    db.updateTask(task.id, now: now) { _ in }
                }
                parts.append("Напоминание для «\(task.title)» — \(Fmt.due(due, now: now, calendar: calendar)).")
            } else {
                var c = cmd
                c.targetRef = EntityRef(.task, task.id)
                c.raw = "напомни об этом"
                ctx.lastTaskID = task.id
                return askText("Когда напомнить о «\(task.title)»?", c, ctx: &ctx)
            }
        }
        ctx.lastTaskID = task.id
        return CommandResult(kind: .success, message: parts.joined(separator: " "), items: [EntityRef(.task, task.id)])
    }

    /// Дополняет новую дату/время данными задачи: «перенеси на пятницу» сохраняет время, «на 18:00» — день.
    func mergeSchedule(_ s: ScheduleParse, into current: DueDate?) -> ScheduleParse {
        var r = s
        guard let current else { return r }
        if r.isExactRelative || r.recurrence != nil { return r }
        if r.date == nil && r.hour != nil { r.date = DueDate(year: current.year, month: current.month, day: current.day) }
        if r.hour == nil, r.date != nil, let h = current.hour {
            r.hour = h
            r.minute = current.minute
            r.hourIsBare = false
        }
        return r
    }
}
