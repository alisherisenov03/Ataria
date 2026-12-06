import WidgetKit
import SwiftUI
import LifeOSCore

/// Виджет «Сегодня»: задачи на сегодня и ближайшие напоминания. Читает ту же базу (App Group), только чтение.
struct TodayEntry: TimelineEntry {
    struct Item: Hashable, Identifiable {
        var id: UUID
        var title: String
        var time: String?
        var overdue: Bool
    }

    var date: Date
    var tasks: [Item]
    var upcoming: [Item]
    var openCount: Int
    var doneCount: Int
    var hasData: Bool

    static let placeholder = TodayEntry(date: Date(),
                                        tasks: [Item(id: UUID(), title: "Купить продукты", time: "18:00", overdue: false),
                                                Item(id: UUID(), title: "Позвонить маме", time: nil, overdue: false)],
                                        upcoming: [Item(id: UUID(), title: "Оплатить интернет", time: "завтра, 09:00", overdue: false)],
                                        openCount: 2, doneCount: 1, hasData: true)
}

struct TodayProvider: TimelineProvider {
    func placeholder(in context: Context) -> TodayEntry { .placeholder }

    func getSnapshot(in context: Context, completion: @escaping (TodayEntry) -> Void) {
        completion(context.isPreview ? .placeholder : load(at: Date()))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<TodayEntry>) -> Void) {
        let now = Date()
        let calendar = AppGroup.calendar
        // Обновление: через 30 минут или в полночь (что раньше). Приложение также обновляет виджет при каждом изменении.
        let midnight = calendar.startOfDay(for: calendar.date(byAdding: .day, value: 1, to: now) ?? now)
        let next = min(now.addingTimeInterval(30 * 60), midnight.addingTimeInterval(5))
        completion(Timeline(entries: [load(at: now)], policy: .after(next)))
    }

    private func load(at now: Date) -> TodayEntry {
        let calendar = AppGroup.calendar
        let store = JSONStore(directory: AppGroup.dataDirectory)
        guard let data = try? Data(contentsOf: store.databaseURL), let db = try? store.decode(data) else {
            return TodayEntry(date: now, tasks: [], upcoming: [], openCount: 0, doneCount: 0, hasData: false)
        }
        let today = db.todayTasks(now: now, calendar: calendar)
        let open = today.filter { $0.status.isOpen }
        let overdueIDs = Set(db.overdueTasks(now: now, calendar: calendar).map(\.id))
        let items = open.prefix(6).map { task in
            TodayEntry.Item(id: task.id, title: task.title,
                            time: task.due?.hour.map { Fmt.time($0, task.due?.minute ?? 0) },
                            overdue: overdueIDs.contains(task.id))
        }
        let todayKey = DueDate(date: now, hasTime: false, calendar: calendar)
        let upcoming = db.scheduledTasks.filter { task in
            guard let due = task.due, due.hasTime else { return false }
            return due.date(in: calendar) > now && !due.isSameDay(as: todayKey)
        }.prefix(3).map { task in
            TodayEntry.Item(id: task.id, title: task.title,
                            time: task.due.map { Fmt.shortDate($0, now: now, calendar: calendar) }, overdue: false)
        }
        return TodayEntry(date: now, tasks: Array(items), upcoming: Array(upcoming), openCount: open.count,
                          doneCount: today.filter { $0.status == .done }.count, hasData: true)
    }
}

struct TodayWidgetView: View {
    @Environment(\.widgetFamily) private var family
    let entry: TodayEntry

    var body: some View {
        switch family {
        case .accessoryRectangular:
            VStack(alignment: .leading, spacing: 2) {
                Text("Сегодня: \(entry.openCount)").font(.headline)
                ForEach(entry.tasks.prefix(2)) { Text(line($0)).font(.caption).lineLimit(1) }
            }
        case .accessoryInline:
            Text(entry.tasks.first.map { "☑︎ " + line($0) } ?? "Задач на сегодня нет")
        case .accessoryCircular:
            ZStack {
                AccessoryWidgetBackground()
                VStack(spacing: 0) {
                    Text("\(entry.openCount)").font(.title2.bold())
                    Text("задач").font(.system(size: 9))
                }
            }
        case .systemMedium:
            HStack(alignment: .top, spacing: 14) {
                taskColumn(limit: 4)
                Divider()
                VStack(alignment: .leading, spacing: 6) {
                    Label("Дальше", systemImage: "bell").font(.caption.weight(.semibold)).foregroundStyle(.secondary)
                    if entry.upcoming.isEmpty {
                        Text("Нет напоминаний").font(.caption).foregroundStyle(.secondary)
                    }
                    ForEach(entry.upcoming) { item in
                        VStack(alignment: .leading, spacing: 0) {
                            Text(item.title).font(.caption).lineLimit(1)
                            if let t = item.time { Text(t).font(.caption2).foregroundStyle(.secondary) }
                        }
                    }
                    Spacer(minLength: 0)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        default:
            taskColumn(limit: 4)
        }
    }

    private func taskColumn(limit: Int) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            HStack {
                Text("Сегодня").font(.headline)
                Spacer()
                Link(destination: URL(string: "lifeos://input")!) {
                    Image(systemName: "plus.circle.fill").font(.title3)
                }
            }
            if !entry.hasData {
                Text("Открой Life OS, чтобы начать").font(.caption).foregroundStyle(.secondary)
            } else if entry.tasks.isEmpty {
                Text(entry.doneCount > 0 ? "Всё сделано 🎉" : "Задач нет").font(.caption).foregroundStyle(.secondary)
            }
            ForEach(entry.tasks.prefix(limit)) { item in
                Link(destination: URL(string: "lifeos://task/\(item.id.uuidString)")!) {
                    HStack(spacing: 6) {
                        Image(systemName: "circle").font(.caption2).foregroundStyle(.secondary)
                        Text(item.title).font(.caption).lineLimit(1)
                        Spacer(minLength: 0)
                        if let t = item.time {
                            Text(t).font(.caption2).foregroundStyle(item.overdue ? .red : .secondary)
                        }
                    }
                }
            }
            if entry.openCount > limit {
                Text("ещё \(entry.openCount - limit)").font(.caption2).foregroundStyle(.secondary)
            }
            Spacer(minLength: 0)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func line(_ item: TodayEntry.Item) -> String {
        (item.time.map { $0 + " " } ?? "") + item.title
    }
}

struct TodayWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "LifeOSToday", provider: TodayProvider()) { entry in
            TodayWidgetView(entry: entry)
                .containerBackground(.fill.tertiary, for: .widget)
                .widgetURL(URL(string: "lifeos://today"))
        }
        .configurationDisplayName("Сегодня")
        .description("Задачи на сегодня и ближайшие напоминания.")
        .supportedFamilies([.systemSmall, .systemMedium, .accessoryRectangular, .accessoryInline, .accessoryCircular])
    }
}

@main
struct LifeOSWidgetBundle: WidgetBundle {
    var body: some Widget {
        TodayWidget()
        #if canImport(AlarmKit)
        if #available(iOS 26.0, *) {
            AlarmLiveActivity()
        }
        #endif
    }
}
