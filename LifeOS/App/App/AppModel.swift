import Foundation
import Observation
import EventKit
import LifeOSCore
#if canImport(WidgetKit)
import WidgetKit
#endif

/// Навигация внутри приложения.
enum Route: Hashable {
    case section(AppSection)
    case task(UUID)
    case project(UUID)
    case note(UUID)
    case area(UUID)
}

/// Единая модель приложения: ядро `LifeSession` + хранилище + системные интеграции.
/// Порядок обработки любой команды:
/// 1) ядро разбирает и исполняет её над копией базы; 2) база сохраняется на диск;
/// 3) выполняются системные эффекты (EventKit, AlarmKit, уведомления); 4) пользователь видит итог —
/// только после этого, с честными пометками о том, что не получилось.
@MainActor
@Observable
final class AppModel {
    static let shared = AppModel()

    // Состояние для интерфейса.
    private(set) var db: LifeDatabase
    private(set) var result: CommandResult?
    private(set) var isWorking = false
    private(set) var canUndo = false
    var path: [Route] = []
    /// Увеличивается, когда нужно поставить фокус в поле ввода (ярлык «Быстрый ввод»).
    var focusRequest = 0
    /// Короткое сообщение о фоновых событиях (синхронизация, ошибки сохранения).
    var banner: String?
    var storageWarning: String?

    // Состояние интеграций (для настроек).
    private(set) var remindersAccess: RemindersSyncService.Access = .notDetermined
    private(set) var alarmAvailability: AlarmService.Availability = .unavailable
    private(set) var notificationStatus: NotificationService.Status = .notDetermined
    private(set) var assistantAvailability: AssistantService.Availability = .unavailable("")

    @ObservationIgnored let calendar: Calendar
    @ObservationIgnored let session: LifeSession
    @ObservationIgnored let store: JSONStore
    @ObservationIgnored let notifications: NotificationService
    @ObservationIgnored let reminders: RemindersSyncService
    @ObservationIgnored let alarms: AlarmService
    @ObservationIgnored let assistant: AssistantService
    @ObservationIgnored private var savedRevision = -1
    @ObservationIgnored private var storeObserver: NSObjectProtocol?
    @ObservationIgnored private var reconcileTask: Task<Void, Never>?

    init() {
        calendar = AppGroup.calendar
        store = JSONStore(directory: AppGroup.dataDirectory)
        var loaded = LifeDatabase()
        var warning: String?
        do {
            let (database, outcome) = try store.load()
            loaded = database
            if case .restoredFromBackup(let name) = outcome {
                warning = "Основной файл данных был повреждён — восстановлена резервная копия \(name)."
            }
        } catch {
            // Ничего не перезаписываем молча: повреждённый файл откладывается в сторону.
            let aside = store.directory.appendingPathComponent("database.damaged-\(Int(Date().timeIntervalSince1970)).json")
            try? FileManager.default.moveItem(at: store.databaseURL, to: aside)
            warning = "Не удалось прочитать данные (\(error.localizedDescription)). Файл сохранён как \(aside.lastPathComponent); начата пустая база. Можно восстановить копию в Настройках."
        }
        session = LifeSession(db: loaded, calendar: calendar)
        db = loaded
        storageWarning = warning
        notifications = NotificationService()
        reminders = RemindersSyncService(calendar: calendar)
        alarms = AlarmService(calendar: calendar, notifications: notifications)
        assistant = AssistantService()
        savedRevision = session.revision
        if warning == nil, !FileManager.default.fileExists(atPath: store.databaseURL.path) { persist() }
        observeReminders()
    }

    // MARK: - Текстовые команды

    func submit(_ text: String) async {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
        isWorking = true
        defer { isWorking = false }
        var r = session.submit(trimmed, now: Date())
        await finish(&r)
    }

    func choose(_ option: ClarificationOption) async {
        isWorking = true
        defer { isWorking = false }
        var r = session.choose(option, now: Date())
        await finish(&r)
    }

    /// Исполнение готовой команды (кнопки интерфейса).
    func perform(_ command: Command) async {
        isWorking = true
        defer { isWorking = false }
        var r = session.perform(command, now: Date())
        await finish(&r)
    }

    func undo() async {
        var r = session.undo(now: Date())
        await finish(&r)
    }

    func dismissResult() {
        result = nil
    }

    /// Для App Intents: выполнить команду и вернуть текст ответа.
    func run(_ text: String) async -> CommandResult {
        await submit(text)
        return result ?? .info("Готов к команде.")
    }

    private func finish(_ r: inout CommandResult) async {
        refresh()
        let saveError = persist()
        let notes = await runEffects(r.effects)
        if !notes.isEmpty { r.message += "\n" + notes.joined(separator: "\n") }
        if let request = r.assistantRequest {
            r = await runAssistant(request, fallback: r)
        }
        if let saveError {
            r.kind = .error
            r.message += "\n⚠️ Изменение не сохранено на диск: \(saveError). Не закрывай приложение и повтори."
        }
        persist()
        refresh()
        result = r
    }

    // MARK: - Изменения из интерфейса

    /// Изменение из интерфейса (отметка, редактирование). Отменяется командой «отмени».
    func mutate(_ description: String, _ change: (inout LifeDatabase) -> Void) {
        let effects = session.mutate(description, now: Date(), change)
        refresh()
        if let error = persist() { banner = "Не сохранено: \(error)" }
        guard !effects.isEmpty else { return }
        Task {
            let notes = await runEffects(effects)
            if !notes.isEmpty { banner = notes.joined(separator: "\n") }
            persist()
            refresh()
        }
    }

    func toggleDone(_ taskID: UUID) {
        guard let task = db.task(taskID) else { return }
        let now = Date()
        if task.status == .done {
            mutate("Вернуть «\(task.title)»") { $0.setStatus(taskID, .notStarted, now: now, calendar: self.calendar) }
        } else {
            mutate("Выполнить «\(task.title)»") { _ = $0.completeTask(taskID, now: now, calendar: self.calendar) }
        }
    }

    /// Контекст для разбора фраз: где пользователь находится и что открыто.
    func enter(_ section: AppSection, focused: EntityRef? = nil, listing: [EntityRef]? = nil) {
        session.context.section = section
        session.context.focused = focused
        if let listing { session.context.lastListing = listing }
    }

    private func refresh() {
        db = session.db
        canUndo = session.canUndo
    }

    // MARK: - Сохранение

    @discardableResult
    private func persist() -> String? {
        guard session.revision != savedRevision else { return nil }
        do {
            try store.save(session.db, now: Date())
            savedRevision = session.revision
            #if canImport(WidgetKit)
            WidgetCenter.shared.reloadAllTimelines()
            #endif
            return nil
        } catch {
            return error.localizedDescription
        }
    }

    func exportBackup() throws -> URL {
        try store.exportBackup(session.db, now: Date())
    }

    func importBackup(from url: URL) async {
        let accessing = url.startAccessingSecurityScopedResource()
        defer { if accessing { url.stopAccessingSecurityScopedResource() } }
        do {
            var imported = try store.importBackup(from: url)
            // Системные связи из чужой копии недействительны на этом устройстве.
            for i in imported.tasks.indices { imported.tasks[i].sync = nil }
            for i in imported.alarms.indices {
                imported.alarms[i].systemID = nil
                imported.alarms[i].mechanism = .notScheduled
            }
            imported.settings.reminderListIdentifier = session.db.settings.reminderListIdentifier
            let effects = session.replaceDatabase(imported, description: "Восстановление из копии")
            refresh()
            let saveError = persist()
            let notes = await runEffects(effects)
            persist()
            var message = "Данные восстановлены из «\(url.lastPathComponent)»: \(Fmt.count(imported.tasks.count, "задача", "задачи", "задач")), \(Fmt.count(imported.notes.count, "заметка", "заметки", "заметок")). Можно отменить командой «отмени»."
            if let saveError { message += "\n⚠️ Не сохранено: \(saveError)" }
            if !notes.isEmpty { message += "\n" + notes.joined(separator: "\n") }
            result = CommandResult(kind: saveError == nil ? .success : .error, message: message)
        } catch {
            result = .error("Не удалось восстановить: \(error.localizedDescription)")
        }
    }

    // MARK: - Системные эффекты

    private func runEffects(_ effects: [SideEffect]) async -> [String] {
        var notes: [String] = []
        for effect in effects {
            switch effect {
            case .syncTask(let id):
                if let note = await syncTask(id) { notes.append(note) }
            case .removeTaskSync(let id, let link):
                await notifications.remove(prefix: NotificationPlan.taskPrefix(id))
                if let link, db.settings.remindersSyncEnabled, reminders.isAuthorized {
                    do { try reminders.remove(link) } catch {
                        notes.append("Не удалось удалить запись из Apple «Напоминания»: \(error.localizedDescription)")
                    }
                }
            case .scheduleAlarm(let id):
                if let note = await scheduleAlarm(id) { notes.append(note) }
            case .cancelAlarm(let id, let systemID, let mechanism):
                await alarms.cancel(alarmID: id, systemID: systemID, mechanism: mechanism)
            }
        }
        var seen = Set<String>()
        return notes.filter { seen.insert($0).inserted }
    }

    private func syncTask(_ id: UUID) async -> String? {
        guard let task = session.db.task(id) else { return nil }
        // В «Напоминания» попадают все задачи (в том числе без срока — запись без даты), подзадачи — с пометкой родителя.
        let wantsSystemReminder = task.status.isOpen || task.sync != nil
        var failure: String?
        if session.db.settings.remindersSyncEnabled, reminders.isAuthorized, !task.syncDetached, wantsSystemReminder {
            do {
                let list = try reminders.ensureList(identifier: session.db.settings.reminderListIdentifier,
                                                    name: session.db.settings.reminderListName)
                if session.db.settings.reminderListIdentifier != list.calendarIdentifier {
                    session.applyExternal { $0.settings.reminderListIdentifier = list.calendarIdentifier }
                }
                switch try reminders.upsert(task, in: session.db, list: list) {
                case .saved(let link, let created):
                    session.applyExternal { db in
                        if let i = db.tasks.firstIndex(where: { $0.id == id }) { db.tasks[i].sync = link }
                    }
                    // Сигналы покажет приложение «Напоминания» — свои уведомления убираем, чтобы не было дублей.
                    await notifications.remove(prefix: NotificationPlan.taskPrefix(id))
                    return created ? "Добавлено в Apple «Напоминания» (список «\(list.title)»)." : nil
                case .unchanged:
                    await notifications.remove(prefix: NotificationPlan.taskPrefix(id))
                    return nil
                case .missing:
                    scheduleReconcile()
                    failure = nil
                }
            } catch {
                failure = "Apple «Напоминания»: не удалось сохранить (\(error.localizedDescription)) — сигнал поставлен уведомлением Life OS."
            }
        }
        let requests = NotificationPlan.requests(for: task, in: session.db, now: Date(), calendar: calendar)
        let warning = await notifications.replace(prefix: NotificationPlan.taskPrefix(id), with: requests)
        return [failure, warning].compactMap { $0 }.joined(separator: "\n").nilIfEmpty
    }

    private func scheduleAlarm(_ id: UUID) async -> String? {
        guard let alarm = session.db.alarm(id) else { return nil }
        let outcome = await alarms.schedule(alarm, in: session.db)
        session.applyExternal { db in
            guard let i = db.alarms.firstIndex(where: { $0.id == id }) else { return }
            db.alarms[i].mechanism = outcome.mechanism
            db.alarms[i].systemID = outcome.systemID
            db.alarms[i].lastError = outcome.error
        }
        alarmAvailability = alarms.availability
        return outcome.note
    }

    // MARK: - AI-модуль

    private func runAssistant(_ request: AssistantRequest, fallback: CommandResult) async -> CommandResult {
        guard db.settings.assistantEnabled else {
            return .info("AI-помощник выключен в Настройках. Можно перечислить этапы самому: «добавь этапы: первый, второй, третий».")
        }
        let existing = db.tasks(in: request.projectID).map(\.title)
        let notes = db.notes(for: request.projectID).map { $0.title + ": " + $0.body }
        do {
            let steps = try await assistant.breakdown(goal: request.projectTitle, existing: existing, notes: notes)
            var add = Command(intent: .addSubtasks, raw: "Этапы для «\(request.projectTitle)»")
            add.items = steps
            add.projectRef = request.projectID
            let options = [ClarificationOption(label: "Добавить все этапы", command: add),
                           ClarificationOption(label: "Не нужно", command: nil)]
            let question = "Предлагаю этапы для цели «\(request.projectTitle)»:\n" +
                steps.enumerated().map { "\($0.offset + 1). \($0.element)" }.joined(separator: "\n") + "\nДобавить?"
            session.context.pending = .choice(question: question, options: options)
            return CommandResult(kind: .clarification, message: question, items: [EntityRef(.project, request.projectID)], options: options)
        } catch {
            return .info("Не могу предложить этапы: \(error.localizedDescription). Перечисли их сам: «добавь этапы: …» — я добавлю их в цель «\(request.projectTitle)».")
        }
    }

    // MARK: - Синхронизация с «Напоминаниями»

    /// Включение синхронизации: разрешение запрашивается только здесь (по действию пользователя).
    func setRemindersSync(_ enabled: Bool) async {
        if enabled {
            if !reminders.isAuthorized {
                _ = await reminders.requestAccess()
            }
            refreshStatuses()
            guard reminders.isAuthorized else {
                result = .error("Нет доступа к «Напоминаниям». Разреши полный доступ: Настройки iOS → Life OS → Напоминания.")
                return
            }
            do {
                let list = try reminders.ensureList(identifier: db.settings.reminderListIdentifier, name: db.settings.reminderListName)
                session.applyExternal {
                    $0.settings.remindersSyncEnabled = true
                    $0.settings.reminderListIdentifier = list.calendarIdentifier
                }
                refresh()
                persist()
                let candidates = db.tasks.filter { $0.status.isOpen && $0.sync == nil && !$0.syncDetached }
                var notes: [String] = []
                for task in candidates { if let n = await syncTask(task.id), !n.hasPrefix("Добавлено") { notes.append(n) } }
                await reconcileNow()
                persist()
                refresh()
                var message = "Синхронизация включена: список «\(list.title)» в Apple «Напоминания», отправлено \(Fmt.count(candidates.count, "запись", "записи", "записей"))."
                if !notes.isEmpty { message += "\n" + Array(Set(notes)).joined(separator: "\n") }
                result = CommandResult(kind: .success, message: message)
            } catch {
                result = .error("Не удалось подготовить список в «Напоминаниях»: \(error.localizedDescription)")
            }
        } else {
            session.applyExternal { $0.settings.remindersSyncEnabled = false }
            refresh()
            persist()
            // Сигналы снова ставит Life OS — уведомлениями.
            for task in db.tasks where task.status.isOpen && task.due?.hasTime == true {
                let requests = NotificationPlan.requests(for: task, in: db, now: Date(), calendar: calendar)
                _ = await notifications.replace(prefix: NotificationPlan.taskPrefix(task.id), with: requests)
            }
            result = .info("Синхронизация выключена. Записи в «Напоминаниях» остались как есть; сигналы теперь присылает Life OS.")
        }
    }

    private func observeReminders() {
        storeObserver = NotificationCenter.default.addObserver(forName: .EKEventStoreChanged, object: reminders.store, queue: .main) { [weak self] _ in
            MainActor.assumeIsolated { self?.scheduleReconcile() }
        }
    }

    /// Изменения в «Напоминаниях» приходят пачками — сверяем с небольшой задержкой.
    func scheduleReconcile() {
        reconcileTask?.cancel()
        reconcileTask = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 700_000_000)
            guard !Task.isCancelled else { return }
            await self?.reconcileNow()
        }
    }

    func reconcileNow() async {
        guard db.settings.remindersSyncEnabled, reminders.isAuthorized else { return }
        guard let list = try? reminders.ensureList(identifier: db.settings.reminderListIdentifier, name: db.settings.reminderListName) else {
            banner = "Список «\(db.settings.reminderListName)» в «Напоминаниях» недоступен."
            return
        }
        let remote = await reminders.fetchAll(in: list)
        var report = ReconcileReport()
        let now = Date()
        let effects = session.applyExternal { db in
            report = ReminderReconciler.reconcile(&db, remote: remote, now: now, calendar: self.calendar, importUnknown: true)
        }
        refresh()
        persist()
        _ = await runEffects(effects)
        persist()
        refresh()
        if !report.isEmpty {
            var parts: [String] = []
            if !report.imported.isEmpty { parts.append("новых: \(report.imported.count)") }
            if !report.completed.isEmpty { parts.append("выполнено: \(report.completed.count)") }
            if !report.updated.isEmpty { parts.append("изменено: \(report.updated.count)") }
            if !report.detached.isEmpty { parts.append("удалено там: \(report.detached.count)") }
            if !parts.isEmpty { banner = "Из Apple «Напоминания» — " + parts.joined(separator: ", ") + "." }
        }
    }

    // MARK: - Жизненный цикл

    /// При открытии приложения: просроченные будильники, сверка, статусы интеграций.
    func becameActive() async {
        let now = Date()
        let effects = session.applyExternal { $0.expirePastAlarms(now: now, calendar: self.calendar) }
        refresh()
        persist()
        _ = await runEffects(effects)
        await reconcileNow()
        refreshStatuses()
        notificationStatus = await notifications.status()
    }

    func refreshStatuses() {
        remindersAccess = reminders.access
        alarmAvailability = alarms.availability
        assistantAvailability = assistant.availability
    }

    func requestAlarmAuthorization() async {
        alarmAvailability = await alarms.requestAuthorization()
        // Перепланировать будильники, поставленные резервным способом.
        for alarm in db.alarms where alarm.enabled && alarm.mechanism != .alarmKit {
            _ = await scheduleAlarm(alarm.id)
        }
        persist()
        refresh()
    }

    func refreshNotificationStatus() async {
        notificationStatus = await notifications.status()
    }

    func requestNotificationAuthorization() async {
        notificationStatus = await notifications.ensureAuthorized()
    }

    func setAssistantEnabled(_ enabled: Bool) {
        session.applyExternal { $0.settings.assistantEnabled = enabled }
        refresh()
        persist()
    }
}

extension String {
    var nilIfEmpty: String? { isEmpty ? nil : self }
}
