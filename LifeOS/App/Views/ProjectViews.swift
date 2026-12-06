import SwiftUI
import LifeOSCore

struct ProjectsView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let active = model.db.activeProjects.sorted { $0.updatedAt > $1.updatedAt }
        let finished = model.db.projects.filter { $0.status != .active }.sorted { $0.updatedAt > $1.updatedAt }
        List {
            if active.isEmpty {
                EmptyHint(title: "Целей пока нет", example: "цель: запустить YouTube-канал, этапы: придумать название, снять первый ролик")
            }
            Section("Активные") {
                ForEach(active) { project in
                    NavigationLink(value: Route.project(project.id)) { ProjectRow(project: project) }
                }
            }
            if !finished.isEmpty {
                Section("Завершённые и архив") {
                    ForEach(finished) { project in
                        NavigationLink(value: Route.project(project.id)) {
                            HStack {
                                Text(project.title).foregroundStyle(.secondary)
                                Spacer()
                                Text(project.status.title).font(.caption).foregroundStyle(.tertiary)
                            }
                        }
                    }
                }
            }
        }
        .navigationTitle("Цели и проекты")
        .onAppear { model.enter(.projects, listing: active.map { EntityRef(.project, $0.id) }) }
    }
}

struct ProjectDetailView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let projectID: UUID

    @State private var newStage = ""
    @State private var titleDraft = ""
    @State private var confirmDelete = false
    @State private var showDone = true

    var body: some View {
        if let project = model.db.project(projectID) {
            content(project)
        } else {
            ContentUnavailableView("Цель удалена", systemImage: "trash")
        }
    }

    @ViewBuilder
    private func content(_ project: Project) -> some View {
        let progress = model.db.progress(of: project.id)
        let stages = model.db.tasks(in: project.id).filter { $0.parentID == nil && (showDone || $0.status.isOpen) }
        let notes = model.db.notes(for: project.id)
        List {
            Section {
                HStack(spacing: 16) {
                    ZStack {
                        ProgressRing(fraction: progress.fraction, lineWidth: 8)
                        Text("\(progress.percent)%").font(.headline)
                    }
                    .frame(width: 72, height: 72)
                    VStack(alignment: .leading, spacing: 4) {
                        TextField("Название", text: $titleDraft, axis: .vertical)
                            .font(.title3.weight(.semibold))
                            .onSubmit { commitTitle(project) }
                        Text(progress.total > 0 ? "Выполнено \(progress.done) из \(Fmt.count(progress.total, "этапа", "этапов", "этапов"))" : "Этапов пока нет")
                            .font(.subheadline).foregroundStyle(.secondary)
                        if let area = model.db.area(project.areaID) {
                            Label(area.name, systemImage: area.symbol).font(.caption).foregroundStyle(.secondary)
                        }
                        if project.status != .active {
                            Text(project.status.title).font(.caption.weight(.semibold)).foregroundStyle(.orange)
                        }
                    }
                }
                .padding(.vertical, 4)
            }

            Section {
                ForEach(stages) { task in
                    TaskRow(task: task)
                }
                .onMove { from, to in move(stages, from: from, to: to) }
                HStack {
                    TextField("Новый этап", text: $newStage)
                        .onSubmit { addStage(project) }
                    Button { addStage(project) } label: { Image(systemName: "plus.circle.fill") }
                        .disabled(newStage.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            } header: {
                HStack {
                    Text("Этапы")
                    Spacer()
                    Button(showDone ? "Скрыть выполненные" : "Показать все") { showDone.toggle() }.font(.caption)
                }
            } footer: {
                Text("Текст в поле внизу экрана тоже станет этапом этой цели: например, «снять первый ролик до пятницы».")
            }

            if !notes.isEmpty {
                Section("Заметки") {
                    ForEach(notes) { note in
                        NavigationLink(value: Route.note(note.id)) { NoteRow(note: note) }
                    }
                }
            }

            Section("Действия") {
                Button {
                    var cmd = Command(intent: .breakdown, raw: "разбей цель на этапы")
                    cmd.targetRef = EntityRef(.project, project.id)
                    Task { await model.perform(cmd) }
                } label: { Label("Предложить этапы (AI на устройстве)", systemImage: "sparkles") }
                .disabled(!model.db.settings.assistantEnabled)

                if project.status == .active {
                    Button {
                        var cmd = Command(intent: .completeProject, raw: "заверши цель")
                        cmd.targetRef = EntityRef(.project, project.id)
                        Task { await model.perform(cmd) }
                    } label: { Label("Завершить цель", systemImage: "flag.checkered") }
                    Button {
                        setStatus(.archived, project)
                    } label: { Label("В архив", systemImage: "archivebox") }
                } else {
                    Button { setStatus(.active, project) } label: { Label("Вернуть в активные", systemImage: "arrow.uturn.left") }
                }
                Menu {
                    ForEach(model.db.areas.sorted { $0.order < $1.order }) { area in
                        Button { model.mutate("Направление цели") { $0.updateProject(project.id, now: Date()) { $0.areaID = area.id } } } label: {
                            Label(area.name, systemImage: area.symbol)
                        }
                    }
                } label: { Label("Направление", systemImage: "square.grid.2x2") }
            }

            HistorySection(ref: EntityRef(.project, project.id))

            Section {
                Button("Удалить цель", role: .destructive) { confirmDelete = true }
            }
        }
        .navigationTitle(project.kind == .goal ? "Цель" : "Проект")
        .navigationBarTitleDisplayMode(.inline)
        .toolbar { EditButton() }
        .onAppear {
            titleDraft = project.title
            model.enter(.projectDetail, focused: EntityRef(.project, project.id), listing: stages.map { EntityRef(.task, $0.id) })
        }
        .onDisappear {
            commitTitle(project)
            model.enter(.projects)
        }
        .confirmationDialog("Удалить цель «\(project.title)» и все её этапы (\(model.db.tasks(in: project.id).count))?",
                            isPresented: $confirmDelete, titleVisibility: .visible) {
            Button("Удалить", role: .destructive) {
                model.mutate("Удалить цель «\(project.title)»") { _ = $0.deleteProject(project.id, now: Date()) }
                dismiss()
            }
        }
    }

    private func addStage(_ project: Project) {
        let title = TextNormalizer.cleanTitle(newStage)
        guard !title.isEmpty else { return }
        newStage = ""
        var cmd = Command(intent: .addSubtasks, raw: "добавь этап \(title)")
        cmd.items = [title]
        cmd.projectRef = project.id
        Task { await model.perform(cmd) }
    }

    private func setStatus(_ status: ProjectStatus, _ project: Project) {
        model.mutate("Цель «\(project.title)»: \(status.title)") { db in
            db.updateProject(project.id, now: Date()) {
                $0.status = status
                $0.completedAt = status == .completed ? Date() : nil
            }
            db.record(EntityRef(.project, project.id), .statusChanged, "Цель «\(project.title)»: \(status.title)", at: Date())
        }
    }

    private func commitTitle(_ project: Project) {
        let title = TextNormalizer.cleanTitle(titleDraft)
        guard !title.isEmpty, title != project.title, model.db.project(project.id) != nil else { return }
        model.mutate("Переименовать цель") { db in
            db.updateProject(project.id, now: Date()) { $0.title = title }
            db.record(EntityRef(.project, project.id), .updated, "«\(project.title)» → «\(title)»", at: Date())
        }
    }

    /// Порядок этапов задаётся датой создания — перестановка меняет её.
    private func move(_ stages: [LifeTask], from: IndexSet, to: Int) {
        var ordered = stages
        ordered.move(fromOffsets: from, toOffset: to)
        let base = ordered.map(\.createdAt).min() ?? Date()
        model.mutate("Порядок этапов") { db in
            for (i, task) in ordered.enumerated() {
                if let idx = db.tasks.firstIndex(where: { $0.id == task.id }) {
                    db.tasks[idx].createdAt = base.addingTimeInterval(TimeInterval(i))
                }
            }
        }
    }
}
