import SwiftUI
import LifeOSCore

// MARK: - Список задач

struct TasksView: View {
    enum Filter: String, CaseIterable, Identifiable {
        case today = "Сегодня", open = "Открытые", overdue = "Просрочено", done = "Выполнено"
        var id: String { rawValue }
    }

    @Environment(AppModel.self) private var model
    @State private var filter: Filter

    init(initialFilter: Filter) {
        _filter = State(initialValue: initialFilter)
    }

    var body: some View {
        let tasks = filtered
        List {
            Picker("Фильтр", selection: $filter) {
                ForEach(Filter.allCases) { Text($0.rawValue).tag($0) }
            }
            .pickerStyle(.segmented)
            .listRowBackground(Color.clear)
            .listRowInsets(EdgeInsets())

            if tasks.isEmpty {
                EmptyHint(title: emptyText, example: "купить продукты завтра в 18:00")
            } else if filter == .open {
                let groups = Dictionary(grouping: tasks) { $0.projectID }
                let projectIDs = groups.keys.compactMap { $0 }.sorted { (model.db.project($0)?.title ?? "") < (model.db.project($1)?.title ?? "") }
                if let loose = groups[nil] {
                    Section("Без цели") { rows(loose) }
                }
                ForEach(projectIDs, id: \.self) { pid in
                    Section(model.db.project(pid)?.title ?? "Цель") { rows(groups[pid] ?? []) }
                }
            } else {
                rows(tasks)
            }
        }
        .navigationTitle(filter == .today ? "Сегодня" : "Задачи")
        .onAppear { updateContext(tasks) }
        .onChange(of: filter) { _, _ in updateContext(filtered) }
    }

    @ViewBuilder
    private func rows(_ tasks: [LifeTask]) -> some View {
        ForEach(tasks) { task in
            TaskRow(task: task)
                .swipeActions(edge: .trailing) {
                    Button(role: .destructive) {
                        model.mutate("Удалить «\(task.title)»") { _ = $0.deleteTask(task.id, now: Date()) }
                    } label: { Label("Удалить", systemImage: "trash") }
                    if task.status.isOpen {
                        Button {
                            model.mutate("Отложить «\(task.title)»") { $0.setStatus(task.id, .postponed, now: Date(), calendar: model.calendar) }
                        } label: { Label("Отложить", systemImage: "moon.zzz") }
                        .tint(.indigo)
                    }
                }
                .swipeActions(edge: .leading) {
                    if task.status == .notStarted || task.status == .postponed {
                        Button {
                            model.mutate("Начать «\(task.title)»") { $0.setStatus(task.id, .inProgress, now: Date(), calendar: model.calendar) }
                        } label: { Label("Начать", systemImage: "play") }
                        .tint(.blue)
                    }
                }
        }
    }

    private var filtered: [LifeTask] {
        let now = Date()
        switch filter {
        case .today: return model.db.todayTasks(now: now, calendar: model.calendar)
        case .open: return model.db.openTasks.filter { $0.parentID == nil }.sorted(by: LifeDatabase.taskOrder)
        case .overdue: return model.db.overdueTasks(now: now, calendar: model.calendar)
        case .done:
            return model.db.tasks.filter { $0.status == .done }.sorted { ($0.completedAt ?? $0.updatedAt) > ($1.completedAt ?? $1.updatedAt) }
        }
    }

    private var emptyText: String {
        switch filter {
        case .today: return "На сегодня задач нет"
        case .open: return "Открытых задач нет"
        case .overdue: return "Просроченных задач нет"
        case .done: return "Выполненных задач пока нет"
        }
    }

    private func updateContext(_ tasks: [LifeTask]) {
        model.enter(filter == .today ? .today : .tasks, listing: tasks.map { EntityRef(.task, $0.id) })
    }
}

// MARK: - Напоминания

struct RemindersView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let items = model.db.scheduledTasks
        List {
            Section {
                syncStatus
            }
            if items.isEmpty {
                EmptyHint(title: "Напоминаний нет", example: "напомни завтра в 9 оплатить интернет")
            } else {
                ForEach(items) { task in
                    TaskRow(task: task)
                }
            }
        }
        .navigationTitle("Напоминания")
        .onAppear { model.enter(.reminders, listing: items.map { EntityRef(.task, $0.id) }) }
    }

    @ViewBuilder
    private var syncStatus: some View {
        if model.db.settings.remindersSyncEnabled && model.remindersAccess == .fullAccess {
            Label("Синхронизируется с Apple «Напоминания» (список «\(model.db.settings.reminderListName)»)", systemImage: "checkmark.icloud")
                .font(.footnote)
                .foregroundStyle(.secondary)
        } else {
            VStack(alignment: .leading, spacing: 8) {
                Label("Сигналы присылает Life OS (локальные уведомления).", systemImage: "bell.badge")
                    .font(.footnote)
                Button("Подключить Apple «Напоминания»") {
                    Task { await model.setRemindersSync(true) }
                }
                .font(.footnote.weight(.semibold))
            }
        }
    }
}

// MARK: - Карточка задачи

struct TaskDetailView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let taskID: UUID

    @State private var titleDraft = ""
    @State private var detailsDraft = ""
    @State private var newSubtask = ""
    @State private var showDueEditor = false
    @State private var confirmDelete = false
    @State private var alarmError: String?

    var body: some View {
        if let task = model.db.task(taskID) {
            content(task)
        } else {
            ContentUnavailableView("Задача удалена", systemImage: "trash")
        }
    }

    @ViewBuilder
    private func content(_ task: LifeTask) -> some View {
        let subtasks = model.db.subtasks(of: task.id)
        List {
            Section {
                TextField("Название", text: $titleDraft, axis: .vertical)
                    .font(.title3.weight(.semibold))
                    .onSubmit { commitTitle(task) }
                Picker("Статус", selection: Binding(get: { task.status }, set: { setStatus($0, task) })) {
                    ForEach(TaskStatus.allCases, id: \.self) { Text($0.title).tag($0) }
                }
            }

            Section("Срок") {
                Button {
                    showDueEditor = true
                } label: {
                    HStack {
                        Label(task.due.map { model.dueText($0) } ?? "Без срока", systemImage: "calendar")
                        Spacer()
                        if let r = task.recurrence { Text(Fmt.recurrence(r)).font(.caption).foregroundStyle(.secondary) }
                    }
                }
                if task.due?.hasTime == true {
                    ForEach(model.db.alerts(for: task.id)) { alert in
                        Label(alert.offsetMinutes == 0 ? "Напоминание в момент срока" : "Напоминание за \(Fmt.offset(alert.offsetMinutes))",
                              systemImage: "bell")
                            .swipeActions {
                                Button(role: .destructive) {
                                    model.mutate("Убрать напоминание") { db in db.reminders.removeAll { $0.id == alert.id } }
                                } label: { Label("Убрать", systemImage: "trash") }
                            }
                    }
                    Menu {
                        ForEach([0, 5, 15, 30, 60, 120, 1440], id: \.self) { offset in
                            Button(offset == 0 ? "В момент срока" : "За \(Fmt.offset(offset))") { addAlert(offset, task) }
                        }
                    } label: { Label("Добавить напоминание", systemImage: "bell.badge.fill") }
                }
                syncLine(task)
            }

            Section("Будильники") {
                let linked = model.db.alarms(linkedTo: task.id)
                ForEach(linked) { alarm in
                    AlarmRow(alarm: alarm)
                }
                if task.due?.hasTime == true {
                    Menu {
                        ForEach([5, 10, 15, 30, 60], id: \.self) { offset in
                            Button("За \(Fmt.offset(offset))") { addAlarm(offset, task) }
                        }
                    } label: { Label("Будильник до задачи", systemImage: "alarm") }
                } else if linked.isEmpty {
                    Text("Будильник «за N минут» можно поставить, когда у задачи есть время.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
                if let alarmError {
                    Text(alarmError).font(.footnote).foregroundStyle(.red)
                }
            }

            Section("Подзадачи") {
                ForEach(subtasks) { TaskRow(task: $0) }
                HStack {
                    TextField("Новая подзадача", text: $newSubtask)
                        .onSubmit { addSubtask(task) }
                    Button { addSubtask(task) } label: { Image(systemName: "plus.circle.fill") }
                        .disabled(newSubtask.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            }

            Section("Связи") {
                Menu {
                    Button("Без цели") { setProject(nil, task) }
                    ForEach(model.db.activeProjects) { p in Button(p.title) { setProject(p.id, task) } }
                } label: {
                    LabeledContent("Цель", value: model.db.project(task.projectID)?.title ?? "—")
                }
                Menu {
                    ForEach(model.db.areas.sorted { $0.order < $1.order }) { area in
                        Button { setArea(area.id, task) } label: { Label(area.name, systemImage: area.symbol) }
                    }
                } label: {
                    LabeledContent("Направление", value: model.db.area(task.areaID)?.name ?? "—")
                }
                if let parent = model.db.task(task.parentID) {
                    NavigationLink(value: Route.task(parent.id)) { LabeledContent("Входит в", value: parent.title) }
                }
                ForEach(model.db.notes(forTask: task.id)) { note in
                    NavigationLink(value: Route.note(note.id)) { Label(note.title, systemImage: "note.text") }
                }
                if !task.tagIDs.isEmpty {
                    Text(task.tagIDs.compactMap { model.db.tag($0)?.name }.map { "#" + $0 }.joined(separator: " "))
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }

            Section("Описание") {
                TextField("Подробности", text: $detailsDraft, axis: .vertical)
                    .lineLimit(3...10)
                if detailsDraft != task.details {
                    Button("Сохранить описание") {
                        let text = detailsDraft
                        model.mutate("Описание «\(task.title)»") { $0.updateTask(task.id, now: Date()) { $0.details = text } }
                    }
                }
            }

            HistorySection(ref: EntityRef(.task, task.id))

            Section {
                Button("Удалить задачу", role: .destructive) { confirmDelete = true }
            }
        }
        .navigationTitle(task.kind == .reminder ? "Напоминание" : "Задача")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            titleDraft = task.title
            detailsDraft = task.details
            model.enter(.tasks, focused: EntityRef(.task, task.id))
        }
        .onDisappear { commitTitle(task) }
        .sheet(isPresented: $showDueEditor) {
            DueEditor(task: task)
        }
        .confirmationDialog("Удалить «\(task.title)»\(subtasks.isEmpty ? "" : " вместе с подзадачами")?", isPresented: $confirmDelete, titleVisibility: .visible) {
            Button("Удалить", role: .destructive) {
                model.mutate("Удалить «\(task.title)»") { _ = $0.deleteTask(task.id, now: Date()) }
                dismiss()
            }
        }
    }

    @ViewBuilder
    private func syncLine(_ task: LifeTask) -> some View {
        if task.sync != nil {
            Label("В Apple «Напоминания»", systemImage: "checkmark.icloud").font(.footnote).foregroundStyle(.secondary)
        } else if task.syncDetached {
            Label("Запись удалена в «Напоминаниях» — сигналы присылает Life OS", systemImage: "icloud.slash")
                .font(.footnote).foregroundStyle(.secondary)
        }
    }

    private func commitTitle(_ task: LifeTask) {
        let title = TextNormalizer.cleanTitle(titleDraft)
        guard !title.isEmpty, title != task.title, model.db.task(task.id) != nil else { return }
        model.mutate("Переименовать «\(task.title)»") { db in
            db.updateTask(task.id, now: Date()) { $0.title = title }
            db.record(EntityRef(.task, task.id), .updated, "«\(task.title)» → «\(title)»", at: Date())
        }
    }

    private func setStatus(_ status: TaskStatus, _ task: LifeTask) {
        model.mutate("Статус «\(task.title)»") { $0.setStatus(task.id, status, now: Date(), calendar: model.calendar) }
    }

    private func addSubtask(_ task: LifeTask) {
        let title = TextNormalizer.cleanTitle(newSubtask)
        guard !title.isEmpty else { return }
        newSubtask = ""
        model.mutate("Подзадача «\(title)»") { db in
            let sub = LifeTask(title: title, projectID: task.projectID, parentID: task.id, areaID: task.areaID, createdAt: Date())
            db.tasks.append(sub)
            db.record(EntityRef(.task, sub.id), .created, "Подзадача «\(title)» в «\(task.title)»", at: Date())
        }
    }

    private func setProject(_ projectID: UUID?, _ task: LifeTask) {
        model.mutate("Цель для «\(task.title)»") { db in
            db.updateTask(task.id, now: Date()) {
                $0.projectID = projectID
                if let pid = projectID, let area = db.project(pid)?.areaID { $0.areaID = area }
            }
            for sub in db.subtasks(of: task.id) { db.updateTask(sub.id, now: Date()) { $0.projectID = projectID } }
            db.record(EntityRef(.task, task.id), .linked, "«\(task.title)» → \(db.project(projectID)?.title ?? "без цели")", at: Date())
        }
    }

    private func setArea(_ areaID: UUID, _ task: LifeTask) {
        model.mutate("Направление «\(task.title)»") { $0.updateTask(task.id, now: Date()) { $0.areaID = areaID } }
    }

    private func addAlert(_ offset: Int, _ task: LifeTask) {
        guard !model.db.alerts(for: task.id).contains(where: { $0.offsetMinutes == offset }) else { return }
        model.mutate("Напоминание для «\(task.title)»") { $0.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: offset, createdAt: Date())) }
    }

    private func addAlarm(_ offset: Int, _ task: LifeTask) {
        var probe = model.db
        switch probe.addAnchoredAlarm(to: task.id, offset: offset, now: Date(), calendar: model.calendar) {
        case .success:
            alarmError = nil
            model.mutate("Будильник для «\(task.title)»") { _ = $0.addAnchoredAlarm(to: task.id, offset: offset, now: Date(), calendar: model.calendar) }
        case .failure(let error):
            alarmError = error.message
        }
    }
}

/// Редактор срока: дата, время, повтор. Изменения применяются одним действием (одна запись в истории отмены).
struct DueEditor: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let task: LifeTask

    @State private var hasDue = false
    @State private var hasTime = false
    @State private var date = Date()
    @State private var repeatMode = 0
    @State private var weekdays: Set<Int> = []

    var body: some View {
        NavigationStack {
            Form {
                Toggle("Срок", isOn: $hasDue)
                if hasDue {
                    DatePicker("Дата", selection: $date, displayedComponents: .date)
                        .environment(\.locale, Locale(identifier: "ru_RU"))
                    Toggle("Время", isOn: $hasTime)
                    if hasTime {
                        DatePicker("Время", selection: $date, displayedComponents: .hourAndMinute)
                            .environment(\.locale, Locale(identifier: "ru_RU"))
                    }
                    Picker("Повтор", selection: $repeatMode) {
                        Text("Нет").tag(0)
                        Text("Каждый день").tag(1)
                        Text("По дням недели").tag(2)
                        Text("Каждый месяц").tag(3)
                        Text("Каждый год").tag(4)
                    }
                    if repeatMode == 2 {
                        WeekdayPicker(selection: $weekdays)
                    }
                }
            }
            .navigationTitle("Срок")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Отмена") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) { Button("Сохранить") { save() } }
            }
            .onAppear(perform: load)
        }
        .presentationDetents([.medium, .large])
    }

    private func load() {
        if let due = task.due {
            hasDue = true
            hasTime = due.hasTime
            date = due.date(in: model.calendar)
        } else {
            let next = model.calendar.date(byAdding: .hour, value: 1, to: Date()) ?? Date()
            date = model.calendar.date(bySetting: .minute, value: 0, of: next) ?? next
        }
        if let r = task.recurrence {
            switch r.frequency {
            case .daily: repeatMode = 1
            case .weekly: repeatMode = 2; weekdays = Set(r.weekdays)
            case .monthly: repeatMode = 3
            case .yearly: repeatMode = 4
            }
        }
    }

    private func save() {
        let due: DueDate? = hasDue ? DueDate(date: date, hasTime: hasTime, calendar: model.calendar) : nil
        var recurrence: Recurrence?
        if hasDue {
            switch repeatMode {
            case 1: recurrence = .daily
            case 2: recurrence = weekdays.isEmpty ? nil : Recurrence(frequency: .weekly, weekdays: weekdays.sorted())
            case 3: recurrence = Recurrence(frequency: .monthly)
            case 4: recurrence = Recurrence(frequency: .yearly)
            default: recurrence = nil
            }
        }
        let taskID = task.id
        model.mutate("Срок «\(task.title)»") { db in
            db.setDue(taskID, to: due, now: Date(), calendar: model.calendar)
            db.updateTask(taskID, now: Date()) { $0.recurrence = recurrence }
        }
        dismiss()
    }
}

/// История изменений сущности.
struct HistorySection: View {
    @Environment(AppModel.self) private var model
    let ref: EntityRef

    var body: some View {
        let entries = model.db.history.filter { $0.ref == ref }.suffix(8).reversed()
        if !entries.isEmpty {
            Section("История") {
                ForEach(Array(entries)) { entry in
                    VStack(alignment: .leading, spacing: 2) {
                        Text(entry.summary).font(.footnote)
                        Text(entry.date.formatted(date: .abbreviated, time: .shortened)).font(.caption2).foregroundStyle(.secondary)
                    }
                }
            }
        }
    }
}
