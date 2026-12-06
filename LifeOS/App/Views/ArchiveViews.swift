import SwiftUI
import LifeOSCore

struct ArchiveView: View {
    enum Tab: String, CaseIterable, Identifiable {
        case done = "Выполнено", goals = "Цели", notes = "Заметки", history = "История"
        var id: String { rawValue }
    }

    @Environment(AppModel.self) private var model
    @State private var tab: Tab = .done

    var body: some View {
        List {
            Picker("Раздел", selection: $tab) {
                ForEach(Tab.allCases) { Text($0.rawValue).tag($0) }
            }
            .pickerStyle(.segmented)
            .listRowBackground(Color.clear)
            .listRowInsets(EdgeInsets())

            switch tab {
            case .done:
                let tasks = model.db.tasks.filter { !$0.status.isOpen }
                    .sorted { ($0.completedAt ?? $0.updatedAt) > ($1.completedAt ?? $1.updatedAt) }
                if tasks.isEmpty { EmptyHint(title: "Пока ничего не завершено", example: "сделал отчёт") }
                ForEach(tasks.prefix(300)) { TaskRow(task: $0) }
            case .goals:
                let projects = model.db.projects.filter { $0.status != .active }.sorted { $0.updatedAt > $1.updatedAt }
                if projects.isEmpty { EmptyHint(title: "Завершённых целей нет", example: "заверши цель …") }
                ForEach(projects) { p in
                    NavigationLink(value: Route.project(p.id)) {
                        VStack(alignment: .leading) {
                            Text(p.title)
                            Text(p.status.title + (p.completedAt.map { " · " + $0.formatted(date: .abbreviated, time: .omitted) } ?? ""))
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                }
            case .notes:
                let notes = model.db.notes.filter(\.isArchived).sorted { $0.updatedAt > $1.updatedAt }
                if notes.isEmpty { EmptyHint(title: "Архив заметок пуст", example: "отправь заметку в архив свайпом") }
                ForEach(notes) { n in NavigationLink(value: Route.note(n.id)) { NoteRow(note: n) } }
            case .history:
                let entries = model.db.history.suffix(300).reversed()
                ForEach(Array(entries)) { entry in
                    Button {
                        if model.db.exists(entry.ref), let r = model.route(for: entry.ref) { model.path.append(r) }
                    } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(entry.summary).font(.footnote).foregroundStyle(.primary)
                            Text(entry.date.formatted(date: .abbreviated, time: .shortened)).font(.caption2).foregroundStyle(.secondary)
                        }
                    }
                    .buttonStyle(.plain)
                }
            }
        }
        .navigationTitle("Архив и история")
        .onAppear { model.enter(.archive) }
    }
}

struct SearchView: View {
    @Environment(AppModel.self) private var model
    @State private var query = ""

    var body: some View {
        let results = query.trimmingCharacters(in: .whitespaces).count < 2 ? [] : SearchIndex.search(query, in: model.db)
        List {
            if query.count >= 2 && results.isEmpty {
                ContentUnavailableView.search(text: query)
            }
            ForEach(results, id: \.self) { ref in
                Button {
                    if let r = model.route(for: ref) { model.path.append(r) }
                } label: { EntityLine(ref: ref) }
                .buttonStyle(.plain)
            }
        }
        .navigationTitle("Поиск")
        .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always), prompt: "Задачи, заметки, цели…")
        .onAppear { model.enter(.search) }
        .onChange(of: query) { _, _ in model.enter(.search, listing: results) }
    }
}
