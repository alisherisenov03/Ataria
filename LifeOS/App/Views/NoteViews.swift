import SwiftUI
import LifeOSCore

struct NotesView: View {
    @Environment(AppModel.self) private var model
    @State private var areaFilter: UUID?

    var body: some View {
        let notes = model.db.notes
            .filter { !$0.isArchived && (areaFilter == nil || $0.areaIDs.contains(areaFilter!)) }
            .sorted { $0.updatedAt > $1.updatedAt }
        List {
            ScrollView(.horizontal, showsIndicators: false) {
                HStack {
                    FilterChip(title: "Все", isOn: areaFilter == nil) { areaFilter = nil }
                    ForEach(model.db.areas.sorted { $0.order < $1.order }.filter { a in model.db.notes.contains { $0.areaIDs.contains(a.id) } }) { area in
                        FilterChip(title: area.name, isOn: areaFilter == area.id) { areaFilter = area.id }
                    }
                }
            }
            .listRowBackground(Color.clear)
            .listRowInsets(EdgeInsets(top: 4, leading: 0, bottom: 4, trailing: 0))

            if notes.isEmpty {
                EmptyHint(title: "Заметок нет", example: "заметка: идея для ролика про утренние привычки")
            }
            ForEach(notes) { note in
                NavigationLink(value: Route.note(note.id)) { NoteRow(note: note) }
                    .swipeActions {
                        Button(role: .destructive) {
                            model.mutate("Удалить заметку «\(note.title)»") { $0.deleteNote(note.id, now: Date()) }
                        } label: { Label("Удалить", systemImage: "trash") }
                        Button {
                            model.mutate("В архив «\(note.title)»") { $0.updateNote(note.id, now: Date()) { $0.isArchived = true } }
                        } label: { Label("В архив", systemImage: "archivebox") }
                        .tint(.gray)
                    }
            }
        }
        .navigationTitle("Заметки")
        .onAppear { model.enter(.notes, listing: notes.map { EntityRef(.note, $0.id) }) }
    }
}

struct FilterChip: View {
    let title: String
    let isOn: Bool
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(.footnote.weight(.medium))
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
                .background(isOn ? Color.accentColor : Color.secondary.opacity(0.12), in: Capsule())
                .foregroundStyle(isOn ? Color.white : Color.primary)
        }
        .buttonStyle(.plain)
    }
}

struct NoteRow: View {
    @Environment(AppModel.self) private var model
    let note: Note

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack(spacing: 4) {
                if note.isInbox { Image(systemName: "tray").font(.caption).foregroundStyle(.orange) }
                Text(note.title).font(.body.weight(.medium)).lineLimit(1)
            }
            if !note.body.isEmpty, note.body != note.title {
                Text(note.body).font(.footnote).foregroundStyle(.secondary).lineLimit(2)
            }
            let areas = note.areaIDs.compactMap { model.db.area($0)?.name }
            if !areas.isEmpty {
                Text(areas.joined(separator: " · ")).font(.caption2).foregroundStyle(.tertiary)
            }
        }
        .padding(.vertical, 2)
    }
}

struct NoteDetailView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let noteID: UUID

    @State private var titleDraft = ""
    @State private var bodyDraft = ""
    @State private var loaded = false
    @State private var confirmDelete = false

    var body: some View {
        if let note = model.db.note(noteID) {
            content(note)
        } else {
            ContentUnavailableView("Заметка удалена", systemImage: "trash")
        }
    }

    @ViewBuilder
    private func content(_ note: Note) -> some View {
        List {
            Section {
                TextField("Заголовок", text: $titleDraft, axis: .vertical)
                    .font(.title3.weight(.semibold))
                TextEditor(text: $bodyDraft)
                    .frame(minHeight: 180)
                if isDirty(note) {
                    Button("Сохранить изменения") { commit(note) }
                }
            }

            Section("Действия") {
                Button {
                    commit(note)
                    var cmd = Command(intent: .extractTasks, raw: "создай задачи из заметки")
                    cmd.targetRef = EntityRef(.note, note.id)
                    Task { await model.perform(cmd) }
                } label: { Label("Создать задачи из заметки", systemImage: "checklist") }

                ShareLink(item: shareText(note), subject: Text(note.title)) {
                    Label("Поделиться (например, в Apple Заметки)", systemImage: "square.and.arrow.up")
                }

                Button {
                    model.mutate(note.isArchived ? "Вернуть из архива" : "В архив «\(note.title)»") {
                        $0.updateNote(note.id, now: Date()) { $0.isArchived.toggle(); $0.isInbox = false }
                    }
                } label: {
                    Label(note.isArchived ? "Вернуть из архива" : "В архив", systemImage: "archivebox")
                }
                if note.isInbox {
                    Button {
                        model.mutate("Разобрано «\(note.title)»") { $0.updateNote(note.id, now: Date()) { $0.isInbox = false } }
                    } label: { Label("Убрать из «Входящих»", systemImage: "tray.and.arrow.up") }
                }
            }

            Section("Связи") {
                Menu {
                    ForEach(model.db.areas.sorted { $0.order < $1.order }) { area in
                        Button {
                            model.mutate("Направление заметки") { db in
                                db.updateNote(note.id, now: Date()) { n in
                                    if n.areaIDs.contains(area.id) { n.areaIDs.removeAll { $0 == area.id } } else { n.areaIDs.append(area.id) }
                                }
                            }
                        } label: {
                            Label(area.name, systemImage: note.areaIDs.contains(area.id) ? "checkmark" : area.symbol)
                        }
                    }
                } label: {
                    LabeledContent("Направления", value: note.areaIDs.compactMap { model.db.area($0)?.name }.joined(separator: ", ").nilIfEmpty ?? "—")
                }
                ForEach(model.db.projects(forNote: note.id)) { p in
                    NavigationLink(value: Route.project(p.id)) { Label(p.title, systemImage: "target") }
                }
                Menu {
                    ForEach(model.db.activeProjects) { p in
                        Button(p.title) {
                            model.mutate("Связать заметку с «\(p.title)»") {
                                _ = $0.link(EntityRef(.note, note.id), EntityRef(.project, p.id), kind: .noteProject, now: Date())
                            }
                        }
                    }
                } label: { Label("Связать с целью", systemImage: "link") }
                .disabled(model.db.activeProjects.isEmpty)
                ForEach(model.db.related(EntityRef(.note, note.id), kind: .task), id: \.self) { ref in
                    NavigationLink(value: Route.task(ref.id)) { EntityLine(ref: ref) }
                }
                if !note.tagIDs.isEmpty {
                    Text(note.tagIDs.compactMap { model.db.tag($0)?.name }.map { "#" + $0 }.joined(separator: " "))
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }

            HistorySection(ref: EntityRef(.note, note.id))

            Section {
                Button("Удалить заметку", role: .destructive) { confirmDelete = true }
            }
        }
        .navigationTitle("Заметка")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            if !loaded {
                titleDraft = note.title
                bodyDraft = note.body
                loaded = true
            }
            model.enter(.notes, focused: EntityRef(.note, note.id))
        }
        .onDisappear { if model.db.note(note.id) != nil { commit(note) } }
        .confirmationDialog("Удалить заметку «\(note.title)»?", isPresented: $confirmDelete, titleVisibility: .visible) {
            Button("Удалить", role: .destructive) {
                model.mutate("Удалить заметку «\(note.title)»") { $0.deleteNote(note.id, now: Date()) }
                dismiss()
            }
        }
    }

    private func isDirty(_ note: Note) -> Bool {
        loaded && (TextNormalizer.cleanTitle(titleDraft) != note.title || bodyDraft != note.body)
    }

    private func commit(_ note: Note) {
        guard let current = model.db.note(note.id), isDirty(current) else { return }
        let title = TextNormalizer.cleanTitle(titleDraft).nilIfEmpty ?? current.title
        let body = bodyDraft
        model.mutate("Изменить заметку «\(current.title)»") { db in
            db.updateNote(note.id, now: Date()) {
                $0.title = title
                $0.body = body
            }
            db.record(EntityRef(.note, note.id), .updated, "Изменена заметка «\(title)»", at: Date())
        }
    }

    private func shareText(_ note: Note) -> String {
        note.body.hasPrefix(note.title) ? note.body : note.title + "\n\n" + note.body
    }
}

// MARK: - Входящие

struct InboxView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let items = model.db.notes.filter { $0.isInbox && !$0.isArchived }.sorted { $0.createdAt > $1.createdAt }
        List {
            if items.isEmpty {
                EmptyHint(title: "Входящие пусты", example: "во входящие: посмотреть курсы по фотографии")
            }
            ForEach(items) { note in
                VStack(alignment: .leading, spacing: 8) {
                    NavigationLink(value: Route.note(note.id)) { NoteRow(note: note) }
                    let suggested = Classifier.areas(for: note.title + " " + note.body, in: model.db, limit: 1)
                    HStack {
                        if let areaID = suggested.first, let area = model.db.area(areaID) {
                            Button {
                                model.mutate("Разобрать «\(note.title)»") {
                                    $0.updateNote(note.id, now: Date()) { n in
                                        if !n.areaIDs.contains(areaID) { n.areaIDs.append(areaID) }
                                        n.isInbox = false
                                    }
                                }
                            } label: { Label(area.name, systemImage: area.symbol).font(.caption) }
                            .buttonStyle(.bordered)
                        }
                        Button {
                            model.mutate("Задача из «\(note.title)»") { db in
                                let task = LifeTask(title: note.title, details: note.body == note.title ? "" : note.body,
                                                    areaID: suggested.first, createdAt: Date())
                                db.tasks.append(task)
                                db.link(EntityRef(.task, task.id), EntityRef(.note, note.id), kind: .taskFromNote, now: Date())
                                db.updateNote(note.id, now: Date()) { $0.isInbox = false; $0.isArchived = true }
                                db.record(EntityRef(.task, task.id), .created, "Задача «\(task.title)» из входящих", at: Date())
                            }
                        } label: { Label("В задачи", systemImage: "checklist").font(.caption) }
                        .buttonStyle(.bordered)
                    }
                }
            }
        }
        .navigationTitle("Входящие")
        .onAppear { model.enter(.inbox, listing: items.map { EntityRef(.note, $0.id) }) }
    }
}
