import Foundation

/// Единая модель данных приложения. Значимый тип: снимок можно сохранить, сравнить, откатить (undo).
public struct LifeDatabase: Codable, Hashable, Sendable {
    public static let currentSchemaVersion = 1

    public var schemaVersion: Int
    public var areas: [Area]
    public var projects: [Project]
    public var tasks: [LifeTask]
    public var reminders: [ReminderAlert]
    public var alarms: [LifeAlarm]
    public var notes: [Note]
    public var tags: [Tag]
    public var relations: [Relation]
    public var history: [HistoryEntry]
    public var settings: LifeSettings

    public init(areas: [Area] = DefaultAreas.make()) {
        schemaVersion = Self.currentSchemaVersion
        self.areas = areas
        projects = []
        tasks = []
        reminders = []
        alarms = []
        notes = []
        tags = []
        relations = []
        history = []
        settings = LifeSettings()
    }

    /// Максимум записей истории (старые удаляются).
    public static let historyLimit = 3000
}

// MARK: - Поиск по ID

public extension LifeDatabase {
    func task(_ id: UUID?) -> LifeTask? { id.flatMap { id in tasks.first { $0.id == id } } }
    func project(_ id: UUID?) -> Project? { id.flatMap { id in projects.first { $0.id == id } } }
    func note(_ id: UUID?) -> Note? { id.flatMap { id in notes.first { $0.id == id } } }
    func alarm(_ id: UUID?) -> LifeAlarm? { id.flatMap { id in alarms.first { $0.id == id } } }
    func area(_ id: UUID?) -> Area? { id.flatMap { id in areas.first { $0.id == id } } }
    func tag(_ id: UUID?) -> Tag? { id.flatMap { id in tags.first { $0.id == id } } }

    func title(of ref: EntityRef) -> String {
        switch ref.kind {
        case .task: return task(ref.id)?.title ?? "—"
        case .project: return project(ref.id)?.title ?? "—"
        case .note: return note(ref.id)?.title ?? "—"
        case .alarm: return alarm(ref.id)?.label ?? "—"
        case .area: return area(ref.id)?.name ?? "—"
        case .tag: return tag(ref.id)?.name ?? "—"
        case .reminder:
            guard let alert = reminders.first(where: { $0.id == ref.id }) else { return "—" }
            return task(alert.taskID)?.title ?? "—"
        }
    }

    func exists(_ ref: EntityRef) -> Bool {
        switch ref.kind {
        case .task: return task(ref.id) != nil
        case .project: return project(ref.id) != nil
        case .note: return note(ref.id) != nil
        case .alarm: return alarm(ref.id) != nil
        case .area: return area(ref.id) != nil
        case .tag: return tag(ref.id) != nil
        case .reminder: return reminders.contains { $0.id == ref.id }
        }
    }

    var fallbackArea: Area? { areas.first { $0.isFallback } ?? areas.last }
}

// MARK: - Запросы

public extension LifeDatabase {
    var openTasks: [LifeTask] { tasks.filter { $0.status.isOpen } }
    var activeProjects: [Project] { projects.filter { $0.status == .active } }

    func tasks(in projectID: UUID) -> [LifeTask] {
        tasks.filter { $0.projectID == projectID }.sorted(by: Self.taskOrder)
    }

    func subtasks(of taskID: UUID) -> [LifeTask] {
        tasks.filter { $0.parentID == taskID }.sorted(by: Self.taskOrder)
    }

    func alerts(for taskID: UUID) -> [ReminderAlert] {
        reminders.filter { $0.taskID == taskID }.sorted { $0.offsetMinutes > $1.offsetMinutes }
    }

    func alarms(anchoredTo taskID: UUID) -> [LifeAlarm] {
        alarms.filter { $0.anchor?.taskID == taskID }
    }

    /// Будильники, связанные с задачей (якорные и явно привязанные).
    func alarms(linkedTo taskID: UUID) -> [LifeAlarm] {
        let extra = Set(relations.filter { $0.kind == .alarmTask && $0.to == EntityRef(.task, taskID) }.map { $0.from.id })
        return alarms.filter { $0.anchor?.taskID == taskID || extra.contains($0.id) }
    }

    func relations(of ref: EntityRef) -> [Relation] {
        relations.filter { $0.from == ref || $0.to == ref }
    }

    func related(_ ref: EntityRef, kind: EntityRef.Kind) -> [EntityRef] {
        relations(of: ref).compactMap { r -> EntityRef? in
            let other = r.from == ref ? r.to : r.from
            return other.kind == kind ? other : nil
        }
    }

    func notes(for projectID: UUID) -> [Note] {
        let ids = Set(related(EntityRef(.project, projectID), kind: .note).map(\.id))
        return notes.filter { ids.contains($0.id) }.sorted { $0.updatedAt > $1.updatedAt }
    }

    func notes(forTask taskID: UUID) -> [Note] {
        let ids = Set(related(EntityRef(.task, taskID), kind: .note).map(\.id))
        return notes.filter { ids.contains($0.id) }
    }

    func projects(forNote noteID: UUID) -> [Project] {
        let ids = Set(related(EntityRef(.note, noteID), kind: .project).map(\.id))
        return projects.filter { ids.contains($0.id) }
    }

    struct Progress: Hashable, Sendable {
        public var done: Int
        public var total: Int
        public var fraction: Double { total == 0 ? 0 : Double(done) / Double(total) }
        public var percent: Int { Int((fraction * 100).rounded()) }
    }

    /// Прогресс цели: отменённые этапы не учитываются.
    func progress(of projectID: UUID) -> Progress {
        let relevant = tasks.filter { $0.projectID == projectID && $0.status != .cancelled }
        return Progress(done: relevant.filter { $0.status == .done }.count, total: relevant.count)
    }

    func tasksDue(on day: DueDate) -> [LifeTask] {
        tasks.filter { $0.due.map { $0.isSameDay(as: day) } ?? false }.sorted(by: Self.taskOrder)
    }

    func overdueTasks(now: Date, calendar: Calendar) -> [LifeTask] {
        let today = calendar.startOfDay(for: now)
        return openTasks.filter { task in
            guard let due = task.due else { return false }
            return due.hasTime ? due.date(in: calendar) < now && due.startOfDay(in: calendar) < today
                               : due.startOfDay(in: calendar) < today
        }.sorted(by: Self.taskOrder)
    }

    /// Задачи на сегодня (включая выполненные сегодня) + просроченные открытые.
    func todayTasks(now: Date, calendar: Calendar) -> [LifeTask] {
        let today = DueDate(date: now, hasTime: false, calendar: calendar)
        let todays = tasksDue(on: today).filter { $0.status != .cancelled }
        let overdue = overdueTasks(now: now, calendar: calendar)
        return overdue + todays
    }

    /// Задачи с датой/временем — раздел «Напоминания».
    var scheduledTasks: [LifeTask] {
        tasks.filter { $0.status.isOpen && ($0.due != nil || $0.kind == .reminder) }.sorted(by: Self.taskOrder)
    }

    static func taskOrder(_ a: LifeTask, _ b: LifeTask) -> Bool {
        switch (a.due, b.due) {
        case let (x?, y?):
            let lx = [x.year, x.month, x.day, x.hour ?? 99, x.minute ?? 0]
            let ly = [y.year, y.month, y.day, y.hour ?? 99, y.minute ?? 0]
            if lx != ly { return lx.lexicographicallyPrecedes(ly) }
            return a.createdAt < b.createdAt
        case (.some, .none): return true
        case (.none, .some): return false
        case (.none, .none): return a.createdAt < b.createdAt
        }
    }
}

// MARK: - Изменения с записью истории

public extension LifeDatabase {
    mutating func record(_ ref: EntityRef, _ action: HistoryAction, _ summary: String, at date: Date) {
        history.append(HistoryEntry(date: date, ref: ref, action: action, summary: summary))
        if history.count > Self.historyLimit {
            history.removeFirst(history.count - Self.historyLimit)
        }
    }

    mutating func updateTask(_ id: UUID, now: Date, _ change: (inout LifeTask) -> Void) {
        guard let i = tasks.firstIndex(where: { $0.id == id }) else { return }
        change(&tasks[i])
        tasks[i].updatedAt = now
    }

    mutating func updateProject(_ id: UUID, now: Date, _ change: (inout Project) -> Void) {
        guard let i = projects.firstIndex(where: { $0.id == id }) else { return }
        change(&projects[i])
        projects[i].updatedAt = now
    }

    mutating func updateNote(_ id: UUID, now: Date, _ change: (inout Note) -> Void) {
        guard let i = notes.firstIndex(where: { $0.id == id }) else { return }
        change(&notes[i])
        notes[i].updatedAt = now
    }

    mutating func updateAlarm(_ id: UUID, now: Date, _ change: (inout LifeAlarm) -> Void) {
        guard let i = alarms.firstIndex(where: { $0.id == id }) else { return }
        change(&alarms[i])
        alarms[i].updatedAt = now
    }

    /// Добавляет связь, если такой ещё нет.
    @discardableResult
    mutating func link(_ from: EntityRef, _ to: EntityRef, kind: RelationKind, now: Date) -> Bool {
        if relations.contains(where: { $0.kind == kind && (($0.from == from && $0.to == to) || ($0.from == to && $0.to == from)) }) {
            return false
        }
        relations.append(Relation(from: from, to: to, kind: kind, createdAt: now))
        return true
    }

    mutating func removeRelations(touching ref: EntityRef) {
        relations.removeAll { $0.from == ref || $0.to == ref }
    }

    /// Тег по имени (создаётся при необходимости).
    mutating func tagID(named name: String) -> UUID {
        let key = TextNormalizer.normalize(name)
        if let existing = tags.first(where: { TextNormalizer.normalize($0.name) == key }) {
            return existing.id
        }
        let tag = Tag(name: name)
        tags.append(tag)
        return tag.id
    }

    /// Удаляет задачу вместе с подзадачами, сигналами и связями. Возвращает удалённые задачи.
    @discardableResult
    mutating func deleteTask(_ id: UUID, now: Date) -> [LifeTask] {
        var removed: [LifeTask] = []
        var queue = [id]
        while let current = queue.popLast() {
            guard let task = task(current) else { continue }
            removed.append(task)
            queue.append(contentsOf: tasks.filter { $0.parentID == current }.map(\.id))
        }
        let ids = Set(removed.map(\.id))
        tasks.removeAll { ids.contains($0.id) }
        reminders.removeAll { ids.contains($0.taskID) }
        for i in alarms.indices where alarms[i].anchor.map({ ids.contains($0.taskID) }) ?? false {
            alarms[i].anchor = nil
        }
        for id in ids { removeRelations(touching: EntityRef(.task, id)) }
        for task in removed { record(EntityRef(.task, task.id), .deleted, "Удалена задача «\(task.title)»", at: now) }
        return removed
    }

    /// Однократные будильники, время которых прошло, выключаются.
    mutating func expirePastAlarms(now: Date, calendar: Calendar) {
        for i in alarms.indices where alarms[i].enabled && !alarms[i].isRepeating {
            if alarms[i].nextFireDate(after: now, calendar: calendar) == nil {
                alarms[i].enabled = false
                alarms[i].updatedAt = now
            }
        }
    }
}
