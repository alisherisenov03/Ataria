import Foundation

/// Сеанс работы с данными: разбор → исполнение → эффекты, отмена, уточнения, внешние изменения.
/// Единственная точка изменения базы — поэтому эффекты для iOS-интеграций не теряются.
public final class LifeSession {
    public private(set) var db: LifeDatabase
    public var context: ConversationContext
    public let parser: CommandParser
    public let engine: CommandEngine
    public let calendar: Calendar
    /// Увеличивается при каждом изменении базы (для сохранения и обновления интерфейса).
    public private(set) var revision: Int = 0

    private struct UndoEntry {
        var snapshot: LifeDatabase
        var description: String
    }
    private var undoStack: [UndoEntry] = []
    public static let undoLimit = 30

    public init(db: LifeDatabase, calendar: Calendar) {
        self.db = db
        self.calendar = calendar
        self.context = ConversationContext()
        self.parser = CommandParser(calendar: calendar)
        self.engine = CommandEngine(calendar: calendar)
    }

    public var canUndo: Bool { !undoStack.isEmpty }

    /// Открыта карточка цели — ввод по умолчанию становится её этапом.
    var effectiveSection: AppSection {
        if context.focused?.kind == .project, context.section == .projects || context.section == .projectDetail { return .projectDetail }
        return context.section
    }

    // MARK: - Текстовые команды

    /// Обрабатывает фразу пользователя. Учитывает незавершённые уточнения.
    public func submit(_ text: String, now: Date = Date()) -> CommandResult {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return .info("Напиши, что нужно сделать или сохранить.") }

        if let pending = context.pending {
            context.pending = nil
            switch pending {
            case .choice(_, let options):
                if let answer = Self.match(answer: trimmed, options: options) {
                    switch answer {
                    case .option(let option): return choose(option, now: now)
                    case .declined: return .info("Хорошо, ничего не меняю.")
                    }
                }
            case .awaitingTitle(_, let stored):
                let fresh = parser.parse(trimmed, section: effectiveSection, now: now)
                if fresh.isFallback {
                    var combined = parser.parse(stored.raw + " " + trimmed, section: effectiveSection, now: now)
                    if combined.intent != stored.intent, stored.intent != .addReminderToTask {
                        combined.intent = stored.intent
                    }
                    if combined.targetRef == nil { combined.targetRef = stored.targetRef }
                    if combined.projectRef == nil { combined.projectRef = stored.projectRef }
                    if combined.projectText == nil { combined.projectText = stored.projectText }
                    combined.projectFromContext = combined.projectFromContext || stored.projectFromContext
                    combined.explicitSubtask = combined.explicitSubtask || stored.explicitSubtask
                    combined.skipProject = stored.skipProject
                    combined.createMissingProject = stored.createMissingProject
                    if combined.alarmOffset == nil { combined.alarmOffset = stored.alarmOffset }
                    if combined.reminderOffset == nil { combined.reminderOffset = stored.reminderOffset }
                    if combined.title == nil, stored.intent == .createReminder || stored.intent == .createTask || stored.intent == .createSubtask {
                        combined.title = TextNormalizer.cleanTitle(trimmed)
                    }
                    return perform(combined, now: now)
                }
                if fresh.intent == .undo { return undo(now: now) }
                return perform(fresh, now: now)
            }
        }
        let cmd = parser.parse(trimmed, section: effectiveSection, now: now)
        if cmd.intent == .undo { return undo(now: now) }
        return perform(cmd, now: now)
    }

    /// Выбор варианта в уточнении.
    public func choose(_ option: ClarificationOption, now: Date = Date()) -> CommandResult {
        context.pending = nil
        guard let cmd = option.command else { return .info("Хорошо, ничего не меняю.") }
        return perform(cmd, now: now)
    }

    /// Исполняет готовую команду (из текста, уточнения или кнопки интерфейса).
    public func perform(_ cmd: Command, now: Date = Date()) -> CommandResult {
        let before = db
        var working = db
        var result = engine.execute(cmd, db: &working, context: &context, now: now)
        result.effects = commit(working, previous: before, description: cmd.raw)
        return result
    }

    // MARK: - Изменения из интерфейса и синхронизации

    /// Изменение из интерфейса (отметка, редактирование). Попадает в историю отмены.
    @discardableResult
    public func mutate(_ description: String, now: Date = Date(), _ change: (inout LifeDatabase) -> Void) -> [SideEffect] {
        let before = db
        var working = db
        change(&working)
        return commit(working, previous: before, description: description)
    }

    /// Изменение, пришедшее извне (EventKit, системные идентификаторы). Не попадает в отмену.
    @discardableResult
    public func applyExternal(_ change: (inout LifeDatabase) -> Void) -> [SideEffect] {
        let before = db
        change(&db)
        guard db != before else { return [] }
        revision += 1
        return EffectPlanner.effects(from: before, to: db)
    }

    /// Полная замена базы (восстановление из резервной копии).
    @discardableResult
    public func replaceDatabase(_ newDB: LifeDatabase, description: String) -> [SideEffect] {
        commit(newDB, previous: db, description: description)
    }

    private func commit(_ working: LifeDatabase, previous: LifeDatabase, description: String) -> [SideEffect] {
        guard working != previous else { return [] }
        undoStack.append(UndoEntry(snapshot: previous, description: description))
        if undoStack.count > Self.undoLimit { undoStack.removeFirst() }
        db = working
        revision += 1
        return EffectPlanner.effects(from: previous, to: working)
    }

    public func undo(now: Date = Date()) -> CommandResult {
        guard let entry = undoStack.popLast() else { return .info("Отменять нечего.") }
        let before = db
        // Сохраняем связи с системными записями, полученные после снимка, чтобы не плодить дубликаты.
        var restored = entry.snapshot
        for i in restored.tasks.indices {
            if let current = before.task(restored.tasks[i].id), let link = current.sync {
                restored.tasks[i].sync = link
            }
        }
        for i in restored.alarms.indices {
            if let current = before.alarm(restored.alarms[i].id) {
                restored.alarms[i].systemID = current.systemID
                restored.alarms[i].mechanism = current.mechanism
            }
        }
        db = restored
        revision += 1
        context.pending = nil
        var result = CommandResult(kind: .success, message: "Отменено: «\(entry.description)».")
        result.effects = EffectPlanner.effects(from: before, to: db)
        return result
    }

    // MARK: - Ответы на уточнения

    enum Answer {
        case option(ClarificationOption)
        case declined
    }

    static func match(answer: String, options: [ClarificationOption]) -> Answer? {
        let a = TextNormalizer.trimPunctuation(TextNormalizer.normalize(answer))
        if let n = Int(a), n >= 1, n <= options.count { return .option(options[n - 1]) }
        let ordinals = ["перв": 1, "втор": 2, "трет": 3, "четверт": 4, "пят": 5, "шест": 6]
        for (stem, n) in ordinals where a.hasPrefix(stem) && a.count <= stem.count + 3 && n <= options.count {
            return .option(options[n - 1])
        }
        if Rx.test("^(?:да|ага|угу|конечно|давай|ок|окей|хорошо|верно|yes|да,?\\s+.*)$", a) {
            if let first = options.first(where: { $0.command != nil }) { return .option(first) }
        }
        if Rx.test("^(?:нет|не\\s+надо|не\\s+нужно|отмена|отмени|пока\\s+нет|no|никакой|ничего)$", a) {
            return .declined
        }
        if let exact = options.first(where: { TextNormalizer.normalize($0.label) == a }) { return .option(exact) }
        let scored = options.map { ($0, Stemmer.similarity(query: a, candidate: $0.label)) }.filter { $0.1 >= 0.6 }.sorted { $0.1 > $1.1 }
        if let best = scored.first, scored.count == 1 || scored[1].1 < best.1 { return .option(best.0) }
        return nil
    }
}

extension Command {
    /// Команда распознана «по умолчанию» (без явного глагола/типа).
    public var isFallback: Bool { fallback }
}
