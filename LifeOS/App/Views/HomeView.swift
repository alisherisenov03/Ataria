import SwiftUI
import LifeOSCore

struct HomeView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let now = Date()
        let today = model.db.todayTasks(now: now, calendar: model.calendar)
        let openToday = today.filter { $0.status.isOpen }
        let doneToday = today.filter { $0.status == .done }.count
        let upcoming = model.db.scheduledTasks.filter { task in
            guard let due = task.due, due.hasTime else { return false }
            return due.date(in: model.calendar) >= now
        }.prefix(3)
        let goals = model.db.activeProjects.sorted { $0.updatedAt > $1.updatedAt }.prefix(4)

        List {
            Section {
                HStack(spacing: 16) {
                    ProgressRing(fraction: today.isEmpty ? 0 : Double(doneToday) / Double(today.count), lineWidth: 7)
                        .frame(width: 56, height: 56)
                    VStack(alignment: .leading, spacing: 4) {
                        Text(now.formatted(.dateTime.weekday(.wide).day().month(.wide).locale(Locale(identifier: "ru_RU"))).capitalized)
                            .font(.headline)
                        Text(openToday.isEmpty ? "На сегодня всё сделано" : "Осталось на сегодня: \(Fmt.count(openToday.count, "задача", "задачи", "задач"))")
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                    }
                }
                .padding(.vertical, 6)
            }

            Section {
                if openToday.isEmpty {
                    EmptyHint(title: "Задач на сегодня нет", example: "сегодня позвонить маме в 19:00")
                } else {
                    ForEach(openToday.prefix(6)) { TaskRow(task: $0) }
                    if openToday.count > 6 {
                        NavigationLink("Все задачи на сегодня (\(openToday.count))", value: Route.section(.today))
                    }
                }
            } header: {
                SectionHeader(title: "Сегодня", route: .section(.today))
            }

            if !upcoming.isEmpty {
                Section {
                    ForEach(Array(upcoming)) { TaskRow(task: $0) }
                } header: {
                    SectionHeader(title: "Ближайшие напоминания", route: .section(.reminders))
                }
            }

            if !goals.isEmpty {
                Section {
                    ForEach(Array(goals)) { project in
                        NavigationLink(value: Route.project(project.id)) { ProjectRow(project: project) }
                    }
                } header: {
                    SectionHeader(title: "Цели и проекты", route: .section(.projects))
                }
            }

            Section("Разделы") {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                    SectionTile(title: "Задачи", symbol: "checklist", count: model.db.openTasks.filter { $0.kind == .task }.count, route: .section(.tasks))
                    SectionTile(title: "Напоминания", symbol: "bell", count: model.db.scheduledTasks.count, route: .section(.reminders))
                    SectionTile(title: "Заметки", symbol: "note.text", count: model.db.notes.filter { !$0.isArchived }.count, route: .section(.notes))
                    SectionTile(title: "Будильники", symbol: "alarm", count: model.db.alarms.filter(\.enabled).count, route: .section(.alarms))
                    SectionTile(title: "Цели", symbol: "target", count: model.db.activeProjects.count, route: .section(.projects))
                    SectionTile(title: "Направления", symbol: "square.grid.2x2", count: model.db.areas.count, route: .section(.areas))
                    SectionTile(title: "Входящие", symbol: "tray", count: model.db.notes.filter { $0.isInbox && !$0.isArchived }.count, route: .section(.inbox))
                    SectionTile(title: "Архив", symbol: "archivebox", count: nil, route: .section(.archive))
                }
                .padding(.vertical, 4)
                .listRowInsets(EdgeInsets(top: 8, leading: 12, bottom: 8, trailing: 12))
            }
        }
        .navigationTitle("Life OS")
        .toolbar {
            ToolbarItemGroup(placement: .topBarTrailing) {
                NavigationLink(value: Route.section(.search)) { Image(systemName: "magnifyingglass") }
                    .accessibilityLabel("Поиск")
                NavigationLink(value: Route.section(.settings)) { Image(systemName: "gearshape") }
                    .accessibilityLabel("Настройки")
            }
        }
        .onAppear { model.enter(.home, listing: openToday.map { EntityRef(.task, $0.id) }) }
    }
}

struct SectionHeader: View {
    let title: String
    let route: Route

    var body: some View {
        HStack {
            Text(title)
            Spacer()
            NavigationLink(value: route) { Text("Все").font(.footnote) }
        }
    }
}

struct SectionTile: View {
    let title: String
    let symbol: String
    let count: Int?
    let route: Route

    var body: some View {
        NavigationLink(value: route) {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    Image(systemName: symbol).font(.title3).foregroundStyle(Color.accentColor)
                    Spacer()
                    if let count { Text("\(count)").font(.headline).foregroundStyle(.secondary) }
                }
                Text(title).font(.subheadline.weight(.medium)).foregroundStyle(.primary)
            }
            .padding(12)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Color(.secondarySystemGroupedBackground).opacity(0.6), in: RoundedRectangle(cornerRadius: 14, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).strokeBorder(.quaternary))
        }
        .buttonStyle(.plain)
    }
}

struct ProjectRow: View {
    @Environment(AppModel.self) private var model
    let project: Project

    var body: some View {
        let p = model.db.progress(of: project.id)
        HStack(spacing: 12) {
            ProgressRing(fraction: p.fraction, lineWidth: 4).frame(width: 30, height: 30)
            VStack(alignment: .leading, spacing: 2) {
                Text(project.title)
                Text(p.total > 0 ? "\(p.done) из \(Fmt.count(p.total, "этапа", "этапов", "этапов")) · \(p.percent)%" : "Этапов пока нет")
                    .font(.caption).foregroundStyle(.secondary)
            }
        }
    }
}
