import SwiftUI
import LifeOSCore

extension AppModel {
    func dueText(_ due: DueDate) -> String { Fmt.shortDate(due, now: Date(), calendar: calendar) }

    func isOverdue(_ task: LifeTask) -> Bool {
        guard task.status.isOpen, let due = task.due else { return false }
        return due.hasTime ? due.date(in: calendar) < Date() : due.startOfDay(in: calendar) < calendar.startOfDay(for: Date())
    }

    func subtitle(for task: LifeTask) -> String {
        var parts: [String] = []
        if let due = task.due { parts.append(dueText(due)) }
        if let r = task.recurrence { parts.append(Fmt.recurrence(r)) }
        if let parent = db.task(task.parentID) { parts.append("↳ \(parent.title)") }
        else if let project = db.project(task.projectID) { parts.append(project.title) }
        let subs = db.subtasks(of: task.id)
        if !subs.isEmpty { parts.append("\(subs.filter { $0.status == .done }.count)/\(subs.count)") }
        if task.status == .inProgress { parts.append("в процессе") }
        if task.status == .postponed { parts.append("отложена") }
        return parts.joined(separator: " · ")
    }
}

/// Строка задачи с кнопкой выполнения.
struct TaskRow: View {
    @Environment(AppModel.self) private var model
    let task: LifeTask

    var body: some View {
        HStack(spacing: 12) {
            Button { model.toggleDone(task.id) } label: {
                Image(systemName: task.status == .done ? "checkmark.circle.fill" : (task.status == .cancelled ? "xmark.circle" : "circle"))
                    .font(.title3)
                    .foregroundStyle(task.status == .done ? Color.green : Color.secondary)
            }
            .buttonStyle(.plain)
            .disabled(task.status == .cancelled)
            .accessibilityLabel(task.status == .done ? "Вернуть в работу" : "Выполнить")

            NavigationLink(value: Route.task(task.id)) {
                VStack(alignment: .leading, spacing: 2) {
                    HStack(spacing: 4) {
                        if task.kind == .reminder { Image(systemName: "bell").font(.caption).foregroundStyle(.orange) }
                        Text(task.title)
                            .strikethrough(task.status == .done || task.status == .cancelled)
                            .foregroundStyle(task.status.isOpen ? .primary : .secondary)
                    }
                    let sub = model.subtitle(for: task)
                    if !sub.isEmpty {
                        Text(sub)
                            .font(.caption)
                            .foregroundStyle(model.isOverdue(task) ? Color.red : Color.secondary)
                            .lineLimit(1)
                    }
                }
            }
        }
    }
}

/// Компактное описание любой сущности (в результатах команд и поиске).
struct EntityLine: View {
    @Environment(AppModel.self) private var model
    let ref: EntityRef

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: symbol).foregroundStyle(.secondary).frame(width: 22)
            VStack(alignment: .leading, spacing: 1) {
                Text(model.db.title(of: ref)).lineLimit(1)
                if let detail { Text(detail).font(.caption).foregroundStyle(.secondary).lineLimit(1) }
            }
            Spacer(minLength: 0)
            Image(systemName: "chevron.right").font(.caption).foregroundStyle(.tertiary)
        }
        .contentShape(Rectangle())
    }

    private var symbol: String {
        switch ref.kind {
        case .task:
            let t = model.db.task(ref.id)
            if t?.status == .done { return "checkmark.circle.fill" }
            return t?.kind == .reminder ? "bell" : "circle"
        case .project: return "target"
        case .note: return "note.text"
        case .alarm: return "alarm"
        case .area: return model.db.area(ref.id)?.symbol ?? "square.grid.2x2"
        case .reminder: return "bell"
        case .tag: return "number"
        }
    }

    private var detail: String? {
        switch ref.kind {
        case .task: return model.db.task(ref.id).map { model.subtitle(for: $0) }.flatMap { $0.isEmpty ? nil : $0 }
        case .project:
            let p = model.db.progress(of: ref.id)
            return p.total > 0 ? "\(p.done) из \(p.total) · \(p.percent)%" : "этапов пока нет"
        case .note: return model.db.note(ref.id).map { String($0.body.prefix(80)) }
        case .alarm: return model.db.alarm(ref.id).map { Fmt.alarm($0, now: Date(), calendar: model.calendar) }
        default: return nil
        }
    }
}

struct ProgressRing: View {
    let fraction: Double
    var lineWidth: CGFloat = 6

    var body: some View {
        ZStack {
            Circle().stroke(Color.secondary.opacity(0.2), lineWidth: lineWidth)
            Circle()
                .trim(from: 0, to: max(0.001, min(1, fraction)))
                .stroke(Color.accentColor, style: StrokeStyle(lineWidth: lineWidth, lineCap: .round))
                .rotationEffect(.degrees(-90))
        }
        .animation(.easeOut, value: fraction)
        .accessibilityLabel("Прогресс \(Int(fraction * 100)) процентов")
    }
}

struct EmptyHint: View {
    let title: String
    let example: String

    var body: some View {
        VStack(spacing: 6) {
            Text(title).foregroundStyle(.secondary)
            Text("Например: «\(example)»").font(.footnote).foregroundStyle(.tertiary)
        }
        .frame(maxWidth: .infinity)
        .multilineTextAlignment(.center)
        .padding(.vertical, 24)
        .listRowBackground(Color.clear)
    }
}

/// Выбор дней недели (1 — вс … 7 — сб), порядок с понедельника.
struct WeekdayPicker: View {
    @Binding var selection: Set<Int>

    var body: some View {
        HStack(spacing: 6) {
            ForEach(Fmt.weekdaysShortMondayFirst, id: \.0) { day, label in
                let on = selection.contains(day)
                Button {
                    if on { selection.remove(day) } else { selection.insert(day) }
                } label: {
                    Text(label)
                        .font(.footnote.weight(.medium))
                        .frame(width: 36, height: 36)
                        .background(on ? Color.accentColor : Color.secondary.opacity(0.12), in: Circle())
                        .foregroundStyle(on ? Color.white : Color.primary)
                }
                .buttonStyle(.plain)
            }
        }
    }
}
