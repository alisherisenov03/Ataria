import Foundation

enum Find<T> {
    case found(T)
    case ask(CommandResult)
    case none(String?)
}

extension CommandEngine {
    // MARK: - Поиск задачи

    func taskLabel(_ t: LifeTask, db: LifeDatabase, now: Date) -> String {
        var label = t.title
        if let due = t.due { label += " — " + Fmt.shortDate(due, now: now, calendar: calendar) }
        else if let p = db.project(t.projectID) { label += " — " + p.title }
        if !t.status.isOpen { label += " (\(t.status.title.lowercased()))" }
        return label
    }

    func findTask(_ cmd: Command, db: LifeDatabase, ctx: ConversationContext, now: Date,
                  includeDone: Bool, preferTimed: Bool = false, reminderLike: Bool = false) -> Find<LifeTask> {
        if let ref = cmd.targetRef, ref.kind == .task {
            return db.task(ref.id).map { .found($0) } ?? .none("Задача не найдена — возможно, она удалена.")
        }
        var pool = db.tasks.filter { includeDone ? $0.status != .cancelled || cmd.intent == .delete : $0.status.isOpen }
        if reminderLike || cmd.targetKind == .reminder {
            let filtered = pool.filter { $0.kind == .reminder || $0.due != nil || !db.alerts(for: $0.id).isEmpty }
            if !filtered.isEmpty { pool = filtered }
        }
        if let n = cmd.ordinal {
            var list: [LifeTask] = ctx.lastListing.filter { $0.kind == .task }.compactMap { db.task($0.id) }
            if list.isEmpty {
                list = (cmd.targetKind == .reminder ? db.scheduledTasks : db.openTasks.sorted(by: LifeDatabase.taskOrder))
            }
            let index = n > 0 ? n - 1 : list.count + n
            guard index >= 0, index < list.count else { return .none("В списке нет пункта №\(n > 0 ? n : list.count + n + 1).") }
            return .found(list[index])
        }
        guard let text = cmd.targetText, !text.isEmpty, !cmd.refersToContext else {
            if let t = contextTask(ctx, db: db, now: now) { return .found(t) }
            return .none("Не понял, о какой задаче речь. Назови её, например: «перенеси съёмку на завтра».")
        }
        let tieBreak: (LifeTask, LifeTask) -> Bool = { a, b in
            if a.status.isOpen != b.status.isOpen { return a.status.isOpen }
            if preferTimed, (a.due?.hasTime ?? false) != (b.due?.hasTime ?? false) { return a.due?.hasTime ?? false }
            return false
        }
        switch Resolver.best(text, among: pool, text: { $0.title }, tieBreak: tieBreak) {
        case .found(let t): return .found(t)
        case .ambiguous(let list):
            return .ask(ask("Какую именно задачу?", list.prefix(6).map { t in
                var c = cmd
                c.targetRef = EntityRef(.task, t.id)
                return ClarificationOption(label: taskLabel(t, db: db, now: now), command: c)
            } + [ClarificationOption(label: "Отмена", command: nil)]))
        case .notFound:
            if !includeDone, let done = db.tasks.first(where: { !$0.status.isOpen && Stemmer.similarity(query: text, candidate: $0.title) >= Resolver.threshold }) {
                return .none("Задача «\(done.title)» уже \(done.status == .done ? "выполнена" : "отменена").")
            }
            return .none("Не нашёл задачу «\(text)».")
        }
    }

    func findProject(_ cmd: Command, db: LifeDatabase, ctx: ConversationContext, now: Date, statuses: Set<ProjectStatus> = [.active]) -> Find<Project> {
        if let id = cmd.projectRef, let p = db.project(id) { return .found(p) }
        if let ref = cmd.targetRef, ref.kind == .project, let p = db.project(ref.id) { return .found(p) }
        var pool = db.projects.filter { statuses.contains($0.status) }
        if let hint = cmd.targetStatusHint {
            if hint.hasPrefix("отмен") { pool = db.projects.filter { $0.status == .cancelled } }
            else if hint.hasPrefix("заверш") || hint.hasPrefix("выполн") { pool = db.projects.filter { $0.status == .completed } }
            else if hint.hasPrefix("архив") { pool = db.projects.filter { $0.status == .archived } }
        }
        let name = cmd.projectText ?? cmd.targetText
        if let name, !name.isEmpty {
            switch Resolver.best(name, among: pool, text: { $0.title }) {
            case .found(let p): return .found(p)
            case .ambiguous(let list):
                return .ask(ask("Какая цель?", list.map { p in
                    var c = cmd
                    c.projectRef = p.id
                    return ClarificationOption(label: p.title, command: c)
                }))
            case .notFound: return .none("Не нашёл цель «\(name)».")
            }
        }
        if cmd.targetStatusHint != nil {
            if pool.count == 1 { return .found(pool[0]) }
            if pool.isEmpty { return .none("Таких целей нет.") }
            return .ask(ask("Какую цель?", pool.map { p in
                var c = cmd
                c.projectRef = p.id
                return ClarificationOption(label: p.title, command: c)
            }))
        }
        if let p = contextProject(ctx, db: db, now: now) { return .found(p) }
        let active = pool
        if active.count == 1 { return .found(active[0]) }
        if active.isEmpty { return .none("Нет подходящих целей.") }
        return .ask(ask("Какую цель?", active.map { p in
            var c = cmd
            c.projectRef = p.id
            return ClarificationOption(label: p.title, command: c)
        }))
    }

    func findNote(_ cmd: Command, db: LifeDatabase, ctx: ConversationContext, now: Date) -> Find<Note> {
        if let ref = cmd.targetRef, ref.kind == .note, let n = db.note(ref.id) { return .found(n) }
        if let f = ctx.focused, f.kind == .note, let n = db.note(f.id), cmd.targetText == nil { return .found(n) }
        if let n = cmd.ordinal {
            let list = ctx.lastListing.filter { $0.kind == .note }.compactMap { db.note($0.id) }
            let all = list.isEmpty ? db.notes.sorted { $0.updatedAt > $1.updatedAt } : list
            let i = n > 0 ? n - 1 : all.count + n
            guard i >= 0, i < all.count else { return .none("Нет заметки №\(n).") }
            return .found(all[i])
        }
        if let text = cmd.targetText, !text.isEmpty {
            switch Resolver.best(text, among: db.notes, text: { $0.title + " " + $0.body }) {
            case .found(let n): return .found(n)
            case .ambiguous(let list):
                return .ask(ask("Какую заметку?", list.prefix(6).map { n in
                    var c = cmd
                    c.targetRef = EntityRef(.note, n.id)
                    return ClarificationOption(label: n.title, command: c)
                }))
            case .notFound: return .none("Не нашёл заметку «\(text)».")
            }
        }
        if ctx.isFresh(now: now), let n = db.note(ctx.lastNoteID) { return .found(n) }
        return .none("Не понял, о какой заметке речь. Открой её или назови.")
    }

    func findAlarm(_ cmd: Command, db: LifeDatabase, ctx: ConversationContext, now: Date) -> Find<[LifeAlarm]> {
        if let ref = cmd.targetRef, ref.kind == .alarm, let a = db.alarm(ref.id) { return .found([a]) }
        if let t = cmd.targetText, Rx.test("^(?:все|всё)(?:\\s|$)", TextNormalizer.normalize(t)) { return .found(db.alarms) }
        if let n = cmd.ordinal {
            let list = db.alarms.sorted { ($0.hour, $0.minute) < ($1.hour, $1.minute) }
            let i = n > 0 ? n - 1 : list.count + n
            guard i >= 0, i < list.count else { return .none("Нет будильника №\(n).") }
            return .found([list[i]])
        }
        if let text = cmd.targetText, !text.isEmpty {
            if let (h, m) = Resolver.time(in: text) {
                let matches = db.alarms.filter { $0.hour == h && $0.minute == m }
                if !matches.isEmpty { return .found(matches) }
                return .none("Будильника на \(Fmt.time(h, m)) нет.")
            }
            let labeled = db.alarms.map { a -> (LifeAlarm, String) in
                let taskTitle = a.anchor.flatMap { db.task($0.taskID)?.title } ?? ""
                return (a, a.label + " " + taskTitle)
            }
            switch Resolver.best(text, among: labeled, text: { $0.1 }) {
            case .found(let a): return .found([a.0])
            case .ambiguous(let list):
                return .ask(ask("Какой будильник?", list.map { a in
                    var c = cmd
                    c.targetRef = EntityRef(.alarm, a.0.id)
                    return ClarificationOption(label: Fmt.alarm(a.0, now: now, calendar: calendar) + " — " + a.0.label, command: c)
                }))
            case .notFound: return .none("Не нашёл будильник «\(text)».")
            }
        }
        if let f = ctx.focused, f.kind == .alarm, let a = db.alarm(f.id) { return .found([a]) }
        if ctx.isFresh(now: now), let a = db.alarm(ctx.lastAlarmID) { return .found([a]) }
        if db.alarms.count == 1 { return .found(db.alarms) }
        if db.alarms.isEmpty { return .none("Будильников пока нет.") }
        return .ask(ask("Какой будильник?", db.alarms.map { a in
            var c = cmd
            c.targetRef = EntityRef(.alarm, a.id)
            return ClarificationOption(label: Fmt.alarm(a, now: now, calendar: calendar) + " — " + a.label, command: c)
        }))
    }

    // MARK: - Выполнение и статусы

    func complete(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if cmd.targetKind == .project { return completeProject(cmd, db: &db, ctx: &ctx, now: now) }
        if cmd.targetKind == .alarm { return toggleAlarm(cmd, enabled: false, db: &db, ctx: &ctx, now: now) }
        let task: LifeTask
        switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: false) {
        case .found(let t): task = t
        case .ask(let r): return r
        case .none(let msg):
            if let text = cmd.targetText, case .found(let p) = findProject(cmd, db: db, ctx: ctx, now: now),
               Stemmer.similarity(query: text, candidate: p.title) >= 0.8 {
                var c = cmd
                c.projectRef = p.id
                return completeProject(c, db: &db, ctx: &ctx, now: now)
            }
            return .error(msg ?? "Не нашёл задачу.")
        }
        let notes = db.completeTask(task.id, now: now, calendar: calendar, keepAlarms: cmd.keepAlarms)
        ctx.lastTaskID = task.id
        var parts = [task.recurrence != nil && task.due != nil ? "Готово: «\(task.title)»." : "Готово: «\(task.title)» выполнена."]
        parts += notes
        var result = CommandResult(kind: .success, message: "", items: [EntityRef(.task, task.id)])
        if let p = db.project(task.projectID) {
            let progress = db.progress(of: p.id)
            parts.append("Прогресс цели «\(p.title)»: \(progress.done) из \(progress.total) (\(progress.percent)%).")
            ctx.lastProjectID = p.id
            if progress.total > 0, progress.done == progress.total, p.status == .active {
                var finish = Command(intent: .completeProject, raw: "заверши цель")
                finish.projectRef = p.id
                parts.append("Все этапы выполнены. Завершить цель?")
                result.kind = .clarification
                result.options = [ClarificationOption(label: "Завершить цель", command: finish),
                                  ClarificationOption(label: "Пока нет", command: nil)]
                ctx.lastActionAt = now
            }
        }
        result.message = parts.joined(separator: " ")
        return result
    }

    func changeStatus(_ cmd: Command, to status: TaskStatus, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: true) {
        case .found(let t):
            db.setStatus(t.id, status, now: now, calendar: calendar)
            ctx.lastTaskID = t.id
            return CommandResult(kind: .success, message: "«\(t.title)» — \(status.title.lowercased()).", items: [EntityRef(.task, t.id)])
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл задачу.")
        }
    }

    func completeProject(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        switch findProject(cmd, db: db, ctx: ctx, now: now) {
        case .found(let p):
            db.updateProject(p.id, now: now) {
                $0.status = .completed
                $0.completedAt = now
            }
            db.record(EntityRef(.project, p.id), .completed, "Цель «\(p.title)» завершена", at: now)
            let progress = db.progress(of: p.id)
            let open = progress.total - progress.done
            var msg = "Цель «\(p.title)» завершена."
            if open > 0 { msg += " Невыполненных этапов: \(open) — они остались в списке задач." }
            return CommandResult(kind: .success, message: msg, items: [EntityRef(.project, p.id)])
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл цель.")
        }
    }

    // MARK: - Перенос

    func reschedule(_ cmd: Command, postpone: Bool, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if cmd.targetKind == .alarm { return rescheduleAlarm(cmd, db: &db, ctx: &ctx, now: now) }
        let task: LifeTask
        switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: false, reminderLike: cmd.targetKind == .reminder) {
        case .found(let t): task = t
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл задачу.")
        }
        ctx.lastTaskID = task.id
        if cmd.schedule.isEmpty && cmd.resolvedDue == nil {
            if postpone {
                db.setStatus(task.id, .postponed, now: now, calendar: calendar)
                return CommandResult(kind: .success, message: "«\(task.title)» отложена без новой даты.", items: [EntityRef(.task, task.id)])
            }
            var c = cmd
            c.targetRef = EntityRef(.task, task.id)
            c.raw = "перенеси"
            return askText("На когда перенести «\(task.title)»?", c, ctx: &ctx)
        }
        var merged = cmd
        merged.schedule = mergeSchedule(cmd.schedule, into: task.due)
        let newDue: DueDate
        var newRule: Recurrence?
        switch resolveDue(merged, forAlarm: false, now: now) {
        case .due(let d, let r): newDue = d; newRule = r
        case .ask(let r): return r
        case .invalid(let m): return .error(m)
        case .none: return .error("Не понял новую дату.")
        }
        if task.due == newDue, !postpone { return .info("«\(task.title)» уже стоит на \(Fmt.due(newDue, now: now, calendar: calendar)).") }
        var parts = ["«\(task.title)» \(postpone ? "отложена" : "перенесена") на \(Fmt.dueAfterNa(newDue, now: now, calendar: calendar))."]
        let alarmNotes = db.setDue(task.id, to: newDue, now: now, calendar: calendar)
        if let r = newRule { db.updateTask(task.id, now: now) { $0.recurrence = r } }
        if postpone { db.setStatus(task.id, .postponed, now: now, calendar: calendar) }
        else if task.status == .postponed { db.setStatus(task.id, .notStarted, now: now, calendar: calendar) }
        if newDue.hasTime { parts.append("Напоминание обновлено.") }
        parts += alarmNotes
        return CommandResult(kind: .success, message: parts.joined(separator: " "), items: [EntityRef(.task, task.id)])
    }

    func rescheduleAlarm(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        var c = cmd
        // Время в фразе — это новое время, а не указатель на будильник.
        c.targetText = cmd.targetText.flatMap { Resolver.time(in: $0) == nil ? $0 : nil }
        let alarms: [LifeAlarm]
        switch findAlarm(c, db: db, ctx: ctx, now: now) {
        case .found(let a): alarms = a
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл будильник.")
        }
        guard let alarm = alarms.first, alarms.count == 1 else { return .error("Уточни, какой будильник перенести.") }
        switch resolveDue(cmd, forAlarm: true, now: now) {
        case .due(let d, let r):
            guard let h = d.hour else { return .error("Укажи новое время будильника.") }
            db.updateAlarm(alarm.id, now: now) {
                $0.hour = h
                $0.minute = d.minute ?? 0
                $0.anchor = nil
                $0.enabled = true
                if let r {
                    $0.repeatWeekdays = r.frequency == .daily ? [1, 2, 3, 4, 5, 6, 7] : r.weekdays
                    $0.date = nil
                } else if !$0.isRepeating || cmd.schedule.date != nil {
                    $0.repeatWeekdays = []
                    $0.date = DueDate(year: d.year, month: d.month, day: d.day)
                }
            }
            let updated = db.alarm(alarm.id)!
            db.record(EntityRef(.alarm, alarm.id), .rescheduled, "Будильник → \(Fmt.alarm(updated, now: now, calendar: calendar))", at: now)
            ctx.lastAlarmID = alarm.id
            return CommandResult(kind: .success, message: "Будильник перенесён: \(Fmt.alarm(updated, now: now, calendar: calendar)).", items: [EntityRef(.alarm, alarm.id)])
        case .ask(let r): return r
        case .invalid(let m): return .error(m)
        case .none: return .error("Укажи новое время будильника.")
        }
    }

    // MARK: - Отмена, удаление, переименование

    func cancel(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if cmd.targetKind == .alarm { return toggleAlarm(cmd, enabled: false, db: &db, ctx: &ctx, now: now) }
        if cmd.targetKind == .project {
            switch findProject(cmd, db: db, ctx: ctx, now: now) {
            case .found(let p):
                db.updateProject(p.id, now: now) { $0.status = .cancelled }
                var cancelled = 0
                for t in db.tasks where t.projectID == p.id && t.status.isOpen {
                    db.setStatus(t.id, .cancelled, now: now, calendar: calendar)
                    cancelled += 1
                }
                db.record(EntityRef(.project, p.id), .statusChanged, "Цель «\(p.title)» отменена", at: now)
                var msg = "Цель «\(p.title)» отменена."
                if cancelled > 0 { msg += " Открытые этапы (\(cancelled)) тоже отменены, их напоминания сняты." }
                return CommandResult(kind: .success, message: msg, items: [EntityRef(.project, p.id)])
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл цель.")
            }
        }
        let isReminder = cmd.targetKind == .reminder
        switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: false, reminderLike: isReminder) {
        case .found(let t):
            ctx.lastTaskID = t.id
            if isReminder && t.kind == .task {
                db.reminders.removeAll { $0.taskID == t.id }
                db.updateTask(t.id, now: now) { _ in }
                db.record(EntityRef(.task, t.id), .updated, "Сняты напоминания для «\(t.title)»", at: now)
                return CommandResult(kind: .success, message: "Напоминания для «\(t.title)» отменены. Сама задача осталась.", items: [EntityRef(.task, t.id)])
            }
            db.setStatus(t.id, .cancelled, now: now, calendar: calendar)
            let noun = t.kind == .reminder ? "Напоминание" : "Задача"
            return CommandResult(kind: .success, message: "\(noun) «\(t.title)» отменен\(t.kind == .reminder ? "о" : "а").", items: [EntityRef(.task, t.id)])
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл, что отменить.")
        }
    }

    func delete(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        switch cmd.targetKind {
        case .alarm?:
            switch findAlarm(cmd, db: db, ctx: ctx, now: now) {
            case .found(let list):
                for a in list { db.deleteAlarm(a.id, now: now) }
                return CommandResult(kind: .success, message: list.count == 1 ? "Будильник \(Fmt.time(list[0].hour, list[0].minute)) удалён." : "Удалено будильников: \(list.count).")
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл будильник.")
            }
        case .note?:
            switch findNote(cmd, db: db, ctx: ctx, now: now) {
            case .found(let n):
                db.deleteNote(n.id, now: now)
                return CommandResult(kind: .success, message: "Заметка «\(n.title)» удалена.")
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл заметку.")
            }
        case .project?:
            switch findProject(cmd, db: db, ctx: ctx, now: now, statuses: [.active, .completed, .cancelled, .archived]) {
            case .found(let p):
                let n = db.deleteProject(p.id, now: now)
                return CommandResult(kind: .success, message: "Цель «\(p.title)» удалена" + (n > 0 ? " вместе с этапами (\(n))." : "."))
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл цель.")
            }
        default:
            break
        }
        // Задача / напоминание; без явного типа — ищем по всем разделам.
        if cmd.targetKind == nil, let text = cmd.targetText, !cmd.refersToContext, cmd.ordinal == nil {
            var candidates: [(EntityRef, String)] = db.tasks.map { (EntityRef(.task, $0.id), $0.title) }
            candidates += db.projects.map { (EntityRef(.project, $0.id), $0.title) }
            candidates += db.notes.map { (EntityRef(.note, $0.id), $0.title) }
            candidates += db.alarms.map { (EntityRef(.alarm, $0.id), $0.label) }
            switch Resolver.best(text, among: candidates, text: { $0.1 }) {
            case .found(let (ref, _)):
                var c = cmd
                c.targetKind = ref.kind
                c.targetRef = ref
                c.projectRef = ref.kind == .project ? ref.id : nil
                if ref.kind != .task { return delete(c, db: &db, ctx: &ctx, now: now) }
                return deleteTask(c, db: &db, ctx: &ctx, now: now)
            case .ambiguous(let list):
                return ask("Что именно удалить?", list.prefix(6).map { item in
                    var c = cmd
                    c.targetKind = item.0.kind
                    c.targetRef = item.0
                    c.projectRef = item.0.kind == .project ? item.0.id : nil
                    return ClarificationOption(label: "\(kindName(item.0.kind)): \(item.1)", command: c)
                } + [ClarificationOption(label: "Отмена", command: nil)])
            case .notFound:
                return .error("Не нашёл «\(text)».")
            }
        }
        return deleteTask(cmd, db: &db, ctx: &ctx, now: now)
    }

    func kindName(_ kind: EntityRef.Kind) -> String {
        switch kind {
        case .task: return "Задача"
        case .project: return "Цель"
        case .note: return "Заметка"
        case .alarm: return "Будильник"
        case .reminder: return "Напоминание"
        case .area: return "Направление"
        case .tag: return "Тег"
        }
    }

    func deleteTask(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        let isReminder = cmd.targetKind == .reminder
        switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: true, reminderLike: isReminder) {
        case .found(let t):
            if isReminder && t.kind == .task {
                db.reminders.removeAll { $0.taskID == t.id }
                db.updateTask(t.id, now: now) { _ in }
                return CommandResult(kind: .success, message: "Напоминания для «\(t.title)» удалены. Сама задача осталась.")
            }
            for a in db.alarms(anchoredTo: t.id) { db.deleteAlarm(a.id, now: now) }
            let removed = db.deleteTask(t.id, now: now)
            if ctx.lastTaskID == t.id { ctx.lastTaskID = nil }
            let extra = removed.count > 1 ? " (вместе с подзадачами: \(removed.count - 1))" : ""
            return CommandResult(kind: .success, message: "Удалено: «\(t.title)»\(extra).")
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл, что удалить.")
        }
    }

    func rename(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard let newTitle = cmd.newTitle, !newTitle.isEmpty else {
            return .error("Напиши так: «переименуй съёмку в Снять трейлер».")
        }
        switch cmd.targetKind {
        case .project?:
            switch findProject(cmd, db: db, ctx: ctx, now: now) {
            case .found(let p):
                db.updateProject(p.id, now: now) { $0.title = newTitle }
                db.record(EntityRef(.project, p.id), .updated, "Цель «\(p.title)» → «\(newTitle)»", at: now)
                return CommandResult(kind: .success, message: "Цель переименована: «\(newTitle)».", items: [EntityRef(.project, p.id)])
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл цель.")
            }
        case .note?:
            switch findNote(cmd, db: db, ctx: ctx, now: now) {
            case .found(let n):
                db.updateNote(n.id, now: now) { $0.title = newTitle }
                return CommandResult(kind: .success, message: "Заметка переименована: «\(newTitle)».", items: [EntityRef(.note, n.id)])
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл заметку.")
            }
        default:
            switch findTask(cmd, db: db, ctx: ctx, now: now, includeDone: true) {
            case .found(let t):
                db.updateTask(t.id, now: now) { $0.title = newTitle }
                for a in db.alarms(anchoredTo: t.id) { db.updateAlarm(a.id, now: now) { $0.label = newTitle } }
                db.record(EntityRef(.task, t.id), .updated, "«\(t.title)» → «\(newTitle)»", at: now)
                ctx.lastTaskID = t.id
                return CommandResult(kind: .success, message: "Переименовано: «\(newTitle)».", items: [EntityRef(.task, t.id)])
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл задачу.")
            }
        }
    }

    func toggleAlarm(_ cmd: Command, enabled: Bool, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        switch findAlarm(cmd, db: db, ctx: ctx, now: now) {
        case .found(let list):
            var changed = 0
            for a in list where a.enabled != enabled {
                if enabled, !a.isRepeating, a.nextFireDate(after: now, calendar: calendar) == nil {
                    continue
                }
                db.updateAlarm(a.id, now: now) { $0.enabled = enabled }
                db.record(EntityRef(.alarm, a.id), .statusChanged, "Будильник \(Fmt.time(a.hour, a.minute)) \(enabled ? "включён" : "выключен")", at: now)
                changed += 1
            }
            if changed == 0 {
                if enabled, list.contains(where: { !$0.isRepeating && $0.nextFireDate(after: now, calendar: calendar) == nil }) {
                    return .error("Время этого будильника уже прошло. Скажи новое время: «перенеси будильник на 7:30».")
                }
                return .info(enabled ? "Будильник уже включён." : "Будильник уже выключен.")
            }
            if let a = list.first { ctx.lastAlarmID = a.id }
            let what = list.count == 1 ? "Будильник \(Fmt.alarm(list[0], now: now, calendar: calendar))" : "Будильники (\(changed))"
            return CommandResult(kind: .success, message: "\(what) \(enabled ? "включен" : "выключен")\(list.count == 1 ? "" : "ы").", items: list.map { EntityRef(.alarm, $0.id) })
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл будильник.")
        }
    }

    // MARK: - Связи

    func link(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if cmd.targetKind == .task { return move(cmd, db: &db, ctx: &ctx, now: now) }
        let note: Note
        switch findNote(cmd, db: db, ctx: ctx, now: now) {
        case .found(let n): note = n
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл заметку.")
        }
        var pc = cmd
        pc.targetText = nil
        pc.targetRef = nil
        let project: Project
        if cmd.projectText == nil, cmd.projectRef == nil, let best = Classifier.bestProject(for: note.title + " " + note.body, in: db),
           db.activeProjects.count > 1 {
            project = best
        } else {
            switch findProject(pc, db: db, ctx: ctx, now: now) {
            case .found(let p): project = p
            case .ask(var r):
                r.options = r.options.map { o in
                    var o = o
                    o.command?.targetRef = EntityRef(.note, note.id)
                    return o
                }
                return r
            case .none(let m): return .error(m ?? "Не нашёл цель.")
            }
        }
        let added = db.link(EntityRef(.note, note.id), EntityRef(.project, project.id), kind: .noteProject, now: now)
        if added {
            db.updateNote(note.id, now: now) { $0.isInbox = false }
            db.record(EntityRef(.note, note.id), .linked, "Заметка «\(note.title)» → цель «\(project.title)»", at: now)
        }
        ctx.lastNoteID = note.id
        ctx.lastProjectID = project.id
        return CommandResult(kind: added ? .success : .info,
                             message: added ? "Заметка «\(note.title)» привязана к цели «\(project.title)»." : "Заметка уже привязана к «\(project.title)».",
                             items: [EntityRef(.note, note.id), EntityRef(.project, project.id)])
    }

    func move(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        if cmd.targetKind == .note { return link(cmd, db: &db, ctx: &ctx, now: now) }
        let task: LifeTask
        var tc = cmd
        tc.projectText = nil
        switch findTask(tc, db: db, ctx: ctx, now: now, includeDone: true) {
        case .found(let t): task = t
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл задачу.")
        }
        var pc = cmd
        pc.targetText = nil
        pc.targetRef = nil
        switch findProject(pc, db: db, ctx: ctx, now: now) {
        case .found(let p):
            db.updateTask(task.id, now: now) {
                $0.projectID = p.id
                $0.parentID = nil
                if $0.areaID == nil { $0.areaID = p.areaID }
            }
            db.record(EntityRef(.task, task.id), .linked, "«\(task.title)» → цель «\(p.title)»", at: now)
            ctx.lastTaskID = task.id
            ctx.lastProjectID = p.id
            let progress = db.progress(of: p.id)
            return CommandResult(kind: .success, message: "«\(task.title)» теперь в цели «\(p.title)». Прогресс: \(progress.done) из \(progress.total).",
                                 items: [EntityRef(.task, task.id)])
        case .ask(var r):
            r.options = r.options.map { o in
                var o = o
                o.command?.targetRef = EntityRef(.task, task.id)
                return o
            }
            return r
        case .none(let m): return .error(m ?? "Не нашёл цель.")
        }
    }

    // MARK: - Задачи из заметки, декомпозиция

    func extractTasks(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        let note: Note
        switch findNote(cmd, db: db, ctx: ctx, now: now) {
        case .found(let n): note = n
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Открой заметку или назови её.")
        }
        let lines = Self.actionLines(from: note.body, planMode: Rx.test("план", TextNormalizer.normalize(cmd.raw)))
        guard !lines.isEmpty else { return .info("В заметке «\(note.title)» не нашёл пунктов-действий. Разбей план на строки или пункты.") }
        let project = db.projects(forNote: note.id).first(where: { $0.status == .active })
        var created: [EntityRef] = []
        for line in lines {
            let key = TextNormalizer.normalize(line)
            if db.tasks.contains(where: { $0.status.isOpen && TextNormalizer.normalize($0.title) == key }) { continue }
            let task = LifeTask(title: line, projectID: project?.id,
                                areaID: project?.areaID ?? note.areaIDs.first ?? Classifier.primaryArea(for: line, in: db), createdAt: now)
            db.tasks.append(task)
            db.link(EntityRef(.task, task.id), EntityRef(.note, note.id), kind: .taskFromNote, now: now)
            db.record(EntityRef(.task, task.id), .created, "Задача «\(line)» из заметки «\(note.title)»", at: now)
            created.append(EntityRef(.task, task.id))
            ctx.lastTaskID = task.id
        }
        ctx.lastNoteID = note.id
        if created.isEmpty { return .info("Задачи из этой заметки уже созданы.") }
        var msg = "Из заметки «\(note.title)» создано: \(Fmt.count(created.count, "задача", "задачи", "задач"))."
        if let project { msg += " Добавлены в цель «\(project.title)»." }
        return CommandResult(kind: .success, message: msg, items: created)
    }

    /// Строки-действия: пункты списка, строки, предложения с глаголом.
    public static func actionLines(from body: String, planMode: Bool) -> [String] {
        var raw = body.components(separatedBy: CharacterSet(charactersIn: "\n;"))
        if raw.count <= 1 {
            raw = body.components(separatedBy: CharacterSet(charactersIn: ".!?"))
        }
        if raw.count <= 1 {
            raw = body.components(separatedBy: ",")
        }
        let cleaned = raw.filter { !$0.trimmingCharacters(in: .whitespaces).hasSuffix(":") }.map { line -> String in
            var l = line.trimmingCharacters(in: .whitespacesAndNewlines)
            if let m = Rx.first("^(?:[-•*–—]|\\d+[.)]|\\[\\s?[xх ]?\\])\\s*", in: l) { l = (l as NSString).substring(from: m.range.length) }
            l = CommandParser.stripLeadingNoise(l)
            if let m = Rx.first("^(?:мне\\s+)?(?:нужно|надо|необходимо|стоит|хочу)\\s+", in: TextNormalizer.normalize(l)) {
                l = (l as NSString).substring(from: m.range.length)
            }
            return TextNormalizer.cleanTitle(l)
        }.filter { $0.count >= 3 }
        if planMode { return cleaned }
        let actionable = cleaned.filter { line in
            guard let first = TextNormalizer.words(line).first else { return false }
            return first.hasSuffix("ть") || first.hasSuffix("ться") || first.hasSuffix("ти") || first.hasSuffix("чь")
                || first.hasSuffix("й") || first.hasSuffix("и")
        }
        return actionable.isEmpty ? cleaned : actionable
    }

    func breakdown(_ cmd: Command, db: inout LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        switch findProject(cmd, db: db, ctx: ctx, now: now) {
        case .found(let p):
            ctx.lastProjectID = p.id
            var r = CommandResult(kind: .info, message: "Составляю этапы для цели «\(p.title)»…", items: [EntityRef(.project, p.id)])
            r.assistantRequest = AssistantRequest(projectID: p.id, projectTitle: p.title)
            return r
        case .ask(let r): return r
        case .none(let m): return .error(m ?? "Не нашёл цель.")
        }
    }

    // MARK: - Запросы и поиск

    func query(_ cmd: Command, db: LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        func list(_ tasks: [LifeTask], _ title: String, empty: String) -> CommandResult {
            let refs = tasks.map { EntityRef(.task, $0.id) }
            ctx.lastListing = refs
            if tasks.isEmpty { return .info(empty) }
            return CommandResult(kind: .info, message: title, items: refs)
        }
        switch cmd.query ?? .openTasks {
        case .today:
            let tasks = db.todayTasks(now: now, calendar: calendar).filter { $0.status.isOpen }
            return list(tasks, "На сегодня — \(Fmt.count(tasks.count, "дело", "дела", "дел")):", empty: "На сегодня дел нет.")
        case .tomorrow:
            let day = cmd.resolvedDue ?? DueDate(date: calendar.date(byAdding: .day, value: 1, to: calendar.startOfDay(for: now))!, hasTime: false, calendar: calendar)
            let tasks = db.tasksDue(on: day).filter { $0.status.isOpen }
            return list(tasks, "На \(Fmt.day(day, now: now, calendar: calendar).replacingOccurrences(of: "в ", with: "")) — \(Fmt.count(tasks.count, "дело", "дела", "дел")):",
                        empty: "На \(Fmt.day(day, now: now, calendar: calendar)) ничего не запланировано.")
        case .openTasks:
            let tasks = db.openTasks.sorted(by: LifeDatabase.taskOrder)
            return list(tasks, "Незавершённые задачи — \(tasks.count):", empty: "Все задачи выполнены.")
        case .overdue:
            let tasks = db.overdueTasks(now: now, calendar: calendar)
            return list(tasks, "Просрочено — \(tasks.count):", empty: "Просроченных задач нет.")
        case .completed:
            let tasks = db.tasks.filter { $0.status == .done }.sorted { ($0.completedAt ?? .distantPast) > ($1.completedAt ?? .distantPast) }
            return list(Array(tasks.prefix(50)), "Выполнено — \(tasks.count):", empty: "Выполненных задач пока нет.")
        case .reminders:
            let tasks = db.scheduledTasks
            return list(tasks, "Напоминания — \(tasks.count):", empty: "Запланированных напоминаний нет.")
        case .alarms:
            let alarms = db.alarms.sorted { ($0.hour, $0.minute) < ($1.hour, $1.minute) }
            ctx.lastListing = alarms.map { EntityRef(.alarm, $0.id) }
            if alarms.isEmpty { return .info("Будильников нет.") }
            return CommandResult(kind: .info, message: "Будильники — \(alarms.count):", items: ctx.lastListing)
        case .notes:
            var notes = db.notes.filter { !$0.isArchived }
            if let text = cmd.targetText, !text.isEmpty {
                notes = notes.filter { Stemmer.similarity(query: text, candidate: $0.title + " " + $0.body) >= Resolver.threshold }
            }
            notes.sort { $0.updatedAt > $1.updatedAt }
            ctx.lastListing = notes.map { EntityRef(.note, $0.id) }
            if notes.isEmpty { return .info("Заметок не найдено.") }
            return CommandResult(kind: .info, message: "Заметки — \(notes.count):", items: ctx.lastListing)
        case .inbox:
            let items = db.notes.filter { $0.isInbox }
            ctx.lastListing = items.map { EntityRef(.note, $0.id) }
            if items.isEmpty { return .info("Во «Входящих» пусто.") }
            return CommandResult(kind: .info, message: "Во «Входящих» — \(items.count):", items: ctx.lastListing)
        case .projects:
            let projects = db.activeProjects
            ctx.lastListing = projects.map { EntityRef(.project, $0.id) }
            if projects.isEmpty { return .info("Активных целей нет. Создай: «создай цель …».") }
            let lines = projects.map { p -> String in
                let pr = db.progress(of: p.id)
                return "\(p.title) — \(pr.done)/\(pr.total) (\(pr.percent)%)"
            }
            return CommandResult(kind: .info, message: "Цели:\n" + lines.joined(separator: "\n"), items: ctx.lastListing)
        case .projectTasks:
            var c = cmd
            c.targetText = nil
            switch findProject(c, db: db, ctx: ctx, now: now, statuses: [.active, .completed]) {
            case .found(let p):
                let tasks = db.tasks(in: p.id)
                let pr = db.progress(of: p.id)
                ctx.lastProjectID = p.id
                return list(tasks, "«\(p.title)»: выполнено \(pr.done) из \(pr.total) (\(pr.percent)%).", empty: "В цели «\(p.title)» пока нет этапов.")
            case .ask(let r): return r
            case .none(let m): return .error(m ?? "Не нашёл цель.")
            }
        case .all:
            return search(cmd, db: db, ctx: &ctx, now: now)
        }
    }

    func search(_ cmd: Command, db: LifeDatabase, ctx: inout ConversationContext, now: Date) -> CommandResult {
        guard let text = cmd.targetText, !text.isEmpty else { return .info("Что найти?") }
        let refs = SearchIndex.search(text, in: db)
        ctx.lastListing = refs
        if refs.isEmpty { return .info("По запросу «\(text)» ничего не найдено.") }
        return CommandResult(kind: .info, message: "Найдено — \(refs.count):", items: refs)
    }
}

/// Поиск по всем сущностям: задачи, цели, заметки, напоминания, будильники, теги, направления.
public enum SearchIndex {
    public static func search(_ query: String, in db: LifeDatabase, limit: Int = 60) -> [EntityRef] {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { return [] }
        let nq = TextNormalizer.normalize(q)
        var scored: [(EntityRef, Double)] = []
        func score(_ text: String) -> Double {
            let nt = TextNormalizer.normalize(text)
            if nt.contains(nq) { return 1.0 }
            return Stemmer.similarity(query: q, candidate: text)
        }
        let tagHits = Set(db.tags.filter { TextNormalizer.normalize($0.name).contains(nq.replacingOccurrences(of: "#", with: "")) }.map(\.id))
        let areaHits = Set(db.areas.filter { TextNormalizer.normalize($0.name).contains(nq) }.map(\.id))
        for t in db.tasks {
            var s = score(t.title + " " + t.details)
            if !tagHits.isDisjoint(with: t.tagIDs) || t.areaID.map(areaHits.contains) == true { s = max(s, 0.8) }
            if s >= Resolver.threshold { scored.append((EntityRef(.task, t.id), s + (t.status.isOpen ? 0.01 : 0))) }
        }
        for p in db.projects {
            let s = max(score(p.title + " " + p.details), p.areaID.map(areaHits.contains) == true ? 0.8 : 0)
            if s >= Resolver.threshold { scored.append((EntityRef(.project, p.id), s + 0.02)) }
        }
        for n in db.notes {
            var s = score(n.title + " " + n.body)
            if !tagHits.isDisjoint(with: n.tagIDs) || !areaHits.isDisjoint(with: n.areaIDs) { s = max(s, 0.8) }
            if s >= Resolver.threshold { scored.append((EntityRef(.note, n.id), s)) }
        }
        for a in db.alarms {
            let s = score(a.label + " " + Fmt.time(a.hour, a.minute))
            if s >= Resolver.threshold { scored.append((EntityRef(.alarm, a.id), s)) }
        }
        return scored.sorted { $0.1 > $1.1 }.prefix(limit).map(\.0)
    }
}
