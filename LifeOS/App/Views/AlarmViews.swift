import SwiftUI
import LifeOSCore

struct AlarmsView: View {
    @Environment(AppModel.self) private var model
    @State private var showEditor = false

    var body: some View {
        let alarms = model.db.alarms.sorted { ($0.hour, $0.minute) < ($1.hour, $1.minute) }
        List {
            Section {
                mechanismInfo
            }
            if alarms.isEmpty {
                EmptyHint(title: "Будильников нет", example: "будильник на 7:30 по будням")
            }
            ForEach(alarms) { alarm in
                AlarmRow(alarm: alarm)
                    .swipeActions {
                        Button(role: .destructive) {
                            model.mutate("Удалить будильник \(Fmt.time(alarm.hour, alarm.minute))") { $0.deleteAlarm(alarm.id, now: Date()) }
                        } label: { Label("Удалить", systemImage: "trash") }
                    }
            }
        }
        .navigationTitle("Будильники")
        .toolbar {
            ToolbarItem(placement: .topBarTrailing) {
                Button { showEditor = true } label: { Image(systemName: "plus") }
                    .accessibilityLabel("Новый будильник")
            }
        }
        .sheet(isPresented: $showEditor) { AlarmEditor() }
        .onAppear {
            model.enter(.alarms, listing: alarms.map { EntityRef(.alarm, $0.id) })
            model.refreshStatuses()
        }
    }

    @ViewBuilder
    private var mechanismInfo: some View {
        switch model.alarmAvailability {
        case .alarmKit:
            Label("Системные будильники (AlarmKit): звонят в беззвучном режиме и на экране блокировки.", systemImage: "checkmark.seal")
                .font(.footnote).foregroundStyle(.secondary)
        case .alarmKitNotDetermined:
            VStack(alignment: .leading, spacing: 6) {
                Text("Разреши Life OS ставить системные будильники — тогда они будут звонить как обычный будильник iPhone.")
                    .font(.footnote)
                Button("Разрешить будильники") { Task { await model.requestAlarmAuthorization() } }
                    .font(.footnote.weight(.semibold))
            }
        case .alarmKitDenied:
            Label("Нет разрешения на будильники: они ставятся уведомлениями со звуком и могут не зазвонить в беззвучном режиме. Включи: Настройки → Life OS → Будильники.", systemImage: "exclamationmark.triangle")
                .font(.footnote).foregroundStyle(.orange)
        case .unavailable:
            Label("Системные будильники для приложений появились в iOS 26. На этой версии будильник — это уведомление со звуком; в беззвучном режиме он может не зазвонить.", systemImage: "info.circle")
                .font(.footnote).foregroundStyle(.secondary)
        }
    }
}

struct AlarmRow: View {
    @Environment(AppModel.self) private var model
    let alarm: LifeAlarm

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(Fmt.time(alarm.hour, alarm.minute))
                    .font(.system(size: 34, weight: .light, design: .rounded))
                    .foregroundStyle(alarm.enabled ? .primary : .secondary)
                Text(description).font(.footnote).foregroundStyle(.secondary).lineLimit(2)
                if alarm.enabled {
                    Text(mechanismText).font(.caption2).foregroundStyle(alarm.mechanism == .alarmKit ? Color.secondary : Color.orange)
                }
            }
            Spacer()
            Toggle("", isOn: Binding(get: { alarm.enabled }, set: { on in
                model.mutate(on ? "Включить будильник" : "Выключить будильник") { db in
                    db.updateAlarm(alarm.id, now: Date()) { $0.enabled = on }
                    db.record(EntityRef(.alarm, alarm.id), .updated, "Будильник \(Fmt.time(alarm.hour, alarm.minute)) \(on ? "включён" : "выключен")", at: Date())
                }
            }))
            .labelsHidden()
            .disabled(!alarm.isRepeating && alarm.nextFireDate(after: Date(), calendar: model.calendar) == nil && !alarm.enabled)
        }
    }

    private var description: String {
        var parts: [String] = []
        if !alarm.label.isEmpty { parts.append(alarm.label) }
        if alarm.isRepeating { parts.append(Fmt.weekdays(alarm.repeatWeekdays) ?? "") }
        else if let date = alarm.date { parts.append(Fmt.day(date, now: Date(), calendar: model.calendar)) }
        if let anchor = alarm.anchor { parts.append("за \(Fmt.offset(anchor.offsetMinutes)) до задачи") }
        return parts.joined(separator: " · ")
    }

    private var mechanismText: String {
        switch alarm.mechanism {
        case .alarmKit: return "Системный будильник"
        case .notification: return "Уведомление со звуком (резерв)"
        case .notScheduled: return "Не поставлен" + (alarm.lastError.map { ": \($0)" } ?? "")
        }
    }
}

struct AlarmEditor: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    @State private var time = Date()
    @State private var label = ""
    @State private var weekdays: Set<Int> = []

    var body: some View {
        NavigationStack {
            Form {
                DatePicker("Время", selection: $time, displayedComponents: .hourAndMinute)
                    .datePickerStyle(.wheel)
                    .labelsHidden()
                    .environment(\.locale, Locale(identifier: "ru_RU"))
                TextField("Название", text: $label)
                Section("Повтор") {
                    WeekdayPicker(selection: $weekdays)
                    Text(Fmt.weekdays(Array(weekdays)) ?? "Однократно (ближайшее наступление этого времени)")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }
            .navigationTitle("Новый будильник")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Отмена") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) { Button("Сохранить") { save() } }
            }
        }
    }

    private func save() {
        let c = model.calendar.dateComponents([.hour, .minute], from: time)
        let hour = c.hour ?? 7, minute = c.minute ?? 0
        let now = Date()
        var date: DueDate?
        if weekdays.isEmpty {
            var day = now
            if let candidate = model.calendar.date(bySettingHour: hour, minute: minute, second: 0, of: now), candidate <= now {
                day = model.calendar.date(byAdding: .day, value: 1, to: now) ?? now
            }
            date = DueDate(date: day, hasTime: false, calendar: model.calendar)
        }
        let title = TextNormalizer.cleanTitle(label)
        model.mutate("Будильник \(Fmt.time(hour, minute))") { db in
            let alarm = LifeAlarm(label: title, hour: hour, minute: minute, date: date, repeatWeekdays: weekdays.sorted(), createdAt: now)
            db.alarms.append(alarm)
            db.record(EntityRef(.alarm, alarm.id), .created, "Будильник \(Fmt.time(hour, minute))", at: now)
        }
        dismiss()
    }
}
