import SwiftUI
import LifeOSCore

struct AreasView: View {
    @Environment(AppModel.self) private var model
    @State private var showNew = false
    @State private var newName = ""

    var body: some View {
        let areas = model.db.areas.sorted { $0.order < $1.order }
        List {
            ForEach(areas) { area in
                NavigationLink(value: Route.area(area.id)) {
                    HStack {
                        Label(area.name, systemImage: area.symbol)
                        Spacer()
                        let count = counts(area.id)
                        if count > 0 { Text("\(count)").foregroundStyle(.secondary) }
                    }
                }
            }
            .onMove { from, to in
                var ordered = areas
                ordered.move(fromOffsets: from, toOffset: to)
                model.mutate("Порядок направлений") { db in
                    for (i, a) in ordered.enumerated() {
                        if let idx = db.areas.firstIndex(where: { $0.id == a.id }) { db.areas[idx].order = i }
                    }
                }
            }
        }
        .navigationTitle("Направления жизни")
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) { EditButton() }
            ToolbarItem(placement: .topBarTrailing) {
                Button { showNew = true } label: { Image(systemName: "plus") }.accessibilityLabel("Новое направление")
            }
        }
        .alert("Новое направление", isPresented: $showNew) {
            TextField("Название", text: $newName)
            Button("Добавить") { add() }
            Button("Отмена", role: .cancel) { newName = "" }
        }
        .onAppear { model.enter(.areas) }
    }

    private func counts(_ id: UUID) -> Int {
        model.db.openTasks.filter { $0.areaID == id }.count + model.db.notes.filter { !$0.isArchived && $0.areaIDs.contains(id) }.count
    }

    private func add() {
        let name = TextNormalizer.cleanTitle(newName)
        newName = ""
        guard !name.isEmpty, !model.db.areas.contains(where: { TextNormalizer.normalize($0.name) == TextNormalizer.normalize(name) }) else { return }
        model.mutate("Направление «\(name)»") { db in
            let area = Area(name: name, symbol: "circle.grid.2x2", keywords: Stemmer.significantStems(name),
                            order: (db.areas.map(\.order).max() ?? 0) + 1)
            db.areas.append(area)
            db.record(EntityRef(.area, area.id), .created, "Новое направление «\(name)»", at: Date())
        }
    }
}

struct AreaDetailView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let areaID: UUID
    @State private var renaming = false
    @State private var nameDraft = ""
    @State private var keywordsDraft = ""
    @State private var confirmDelete = false

    var body: some View {
        if let area = model.db.area(areaID) {
            let tasks = model.db.openTasks.filter { $0.areaID == areaID }.sorted(by: LifeDatabase.taskOrder)
            let projects = model.db.projects.filter { $0.areaID == areaID && $0.status == .active }
            let notes = model.db.notes.filter { !$0.isArchived && $0.areaIDs.contains(areaID) }.sorted { $0.updatedAt > $1.updatedAt }
            List {
                if tasks.isEmpty && projects.isEmpty && notes.isEmpty {
                    EmptyHint(title: "Здесь пока пусто", example: "идея: \(area.name.lowercased()) — …")
                }
                if !projects.isEmpty {
                    Section("Цели") {
                        ForEach(projects) { p in NavigationLink(value: Route.project(p.id)) { ProjectRow(project: p) } }
                    }
                }
                if !tasks.isEmpty {
                    Section("Задачи") { ForEach(tasks) { TaskRow(task: $0) } }
                }
                if !notes.isEmpty {
                    Section("Заметки") {
                        ForEach(notes) { n in NavigationLink(value: Route.note(n.id)) { NoteRow(note: n) } }
                    }
                }
                Section {
                    LabeledContent("Ключевые слова", value: area.keywords.prefix(8).joined(separator: ", ").nilIfEmpty ?? "—")
                        .font(.footnote)
                } footer: {
                    Text("По ключевым словам новые задачи и заметки сами попадают в это направление.")
                }
                if !area.isFallback {
                    Section { Button("Удалить направление", role: .destructive) { confirmDelete = true } }
                }
            }
            .navigationTitle(area.name)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Изменить") {
                        nameDraft = area.name
                        keywordsDraft = area.keywords.joined(separator: ", ")
                        renaming = true
                    }
                }
            }
            .alert("Направление", isPresented: $renaming) {
                TextField("Название", text: $nameDraft)
                TextField("Ключевые слова через запятую", text: $keywordsDraft)
                Button("Сохранить") { save(area) }
                Button("Отмена", role: .cancel) {}
            }
            .confirmationDialog("Удалить «\(area.name)»? Задачи и заметки останутся, они перейдут в «\(model.db.fallbackArea?.name ?? "Другое")».",
                                isPresented: $confirmDelete, titleVisibility: .visible) {
                Button("Удалить", role: .destructive) { delete(area) }
            }
            .onAppear { model.enter(.areas, focused: EntityRef(.area, areaID), listing: tasks.map { EntityRef(.task, $0.id) }) }
        } else {
            ContentUnavailableView("Направление удалено", systemImage: "trash")
        }
    }

    private func save(_ area: Area) {
        let name = TextNormalizer.cleanTitle(nameDraft)
        let keywords = keywordsDraft.split(separator: ",").map { Stemmer.stem(String($0).trimmingCharacters(in: .whitespaces)) }.filter { !$0.isEmpty }
        model.mutate("Изменить направление «\(area.name)»") { db in
            guard let i = db.areas.firstIndex(where: { $0.id == area.id }) else { return }
            if !name.isEmpty { db.areas[i].name = name }
            db.areas[i].keywords = keywords
            db.record(EntityRef(.area, area.id), .updated, "Направление «\(db.areas[i].name)» изменено", at: Date())
        }
    }

    private func delete(_ area: Area) {
        let fallback = model.db.fallbackArea?.id
        model.mutate("Удалить направление «\(area.name)»") { db in
            for i in db.tasks.indices where db.tasks[i].areaID == area.id { db.tasks[i].areaID = fallback }
            for i in db.projects.indices where db.projects[i].areaID == area.id { db.projects[i].areaID = fallback }
            for i in db.notes.indices where db.notes[i].areaIDs.contains(area.id) {
                db.notes[i].areaIDs.removeAll { $0 == area.id }
                if db.notes[i].areaIDs.isEmpty, let fallback { db.notes[i].areaIDs = [fallback] }
            }
            db.areas.removeAll { $0.id == area.id }
            db.record(EntityRef(.area, area.id), .deleted, "Удалено направление «\(area.name)»", at: Date())
        }
        dismiss()
    }
}
