import SwiftUI
import UIKit
import UniformTypeIdentifiers
import LifeOSCore

struct SettingsView: View {
    @Environment(AppModel.self) private var model
    @State private var exportURL: URL?
    @State private var exportError: String?
    @State private var importing = false
    @State private var confirmImport: URL?

    var body: some View {
        Form {
            Section {
                Toggle("Синхронизация с Apple «Напоминания»", isOn: Binding(
                    get: { model.db.settings.remindersSyncEnabled },
                    set: { on in Task { await model.setRemindersSync(on) } }))
                LabeledContent("Доступ", value: remindersAccessText)
                if model.db.settings.remindersSyncEnabled {
                    LabeledContent("Список", value: model.db.settings.reminderListName)
                    Button("Сверить сейчас") { Task { await model.reconcileNow() } }
                }
            } header: {
                Text("Напоминания")
            } footer: {
                Text("Задачи со сроком попадают в отдельный список «Life OS» и меняются в обе стороны: выполнение, перенос, переименование. Подзадачи и цели в «Напоминаниях» показываются в заметке записи — у EventKit нет вложенных задач.")
            }

            Section {
                LabeledContent("Механизм", value: alarmText)
                if model.alarmAvailability == .alarmKitNotDetermined {
                    Button("Разрешить системные будильники") { Task { await model.requestAlarmAuthorization() } }
                }
                LabeledContent("Уведомления", value: notificationText)
                if model.notificationStatus == .notDetermined {
                    Button("Разрешить уведомления") { Task { await model.requestNotificationAuthorization() } }
                }
                if model.notificationStatus == .denied || model.alarmAvailability == .alarmKitDenied {
                    Button("Открыть настройки iOS") {
                        if let url = URL(string: UIApplication.openSettingsURLString) { UIApplication.shared.open(url) }
                    }
                }
            } header: {
                Text("Будильники и уведомления")
            }

            Section {
                Toggle("AI-помощник для этапов целей", isOn: Binding(
                    get: { model.db.settings.assistantEnabled },
                    set: { model.setAssistantEnabled($0) }))
                LabeledContent("Модель", value: assistantText)
            } header: {
                Text("AI")
            } footer: {
                Text("Используется только по команде «разбей цель на этапы» и только встроенной моделью Apple на устройстве. Данные никуда не отправляются. Всё остальное работает без AI.")
            }

            Section {
                Button("Создать резервную копию") { export() }
                if let exportURL {
                    ShareLink(item: exportURL) { Label("Отправить «\(exportURL.lastPathComponent)»", systemImage: "square.and.arrow.up") }
                }
                if let exportError { Text(exportError).font(.footnote).foregroundStyle(.red) }
                Button("Восстановить из файла…") { importing = true }
                LabeledContent("Хранилище", value: AppGroup.isShared ? "Общая папка приложения и виджета" : "Папка приложения (виджет без данных)")
                LabeledContent("Записей", value: "\(model.db.tasks.count) задач · \(model.db.notes.count) заметок · \(model.db.projects.count) целей")
            } header: {
                Text("Данные")
            } footer: {
                Text("Все данные хранятся только на этом iPhone. Автоматические копии делаются раз в день (последние 14). Резервную копию можно сохранить в «Файлы» или iCloud Drive.")
            }

            Section("Как пользоваться") {
                VStack(alignment: .leading, spacing: 6) {
                    ForEach(examples, id: \.self) { Text("«\($0)»").font(.footnote) }
                }
            }
        }
        .navigationTitle("Настройки")
        .onAppear {
            model.enter(.settings)
            model.refreshStatuses()
            Task { await model.refreshNotificationStatus() }
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: [.json]) { result in
            if case .success(let url) = result { confirmImport = url }
        }
        .confirmationDialog("Заменить текущие данные содержимым копии? Это можно будет отменить командой «отмени».",
                            isPresented: Binding(get: { confirmImport != nil }, set: { if !$0 { confirmImport = nil } }),
                            titleVisibility: .visible) {
            Button("Восстановить", role: .destructive) {
                if let url = confirmImport { Task { await model.importBackup(from: url) } }
                confirmImport = nil
            }
        }
    }

    private var examples: [String] {
        [
            "Завтра в 18:00 купить продукты",
            "Напомни в пятницу в 10 позвонить в банк, будильник за 15 минут",
            "Цель: выучить английский. Этапы: выбрать курс, заниматься 3 раза в неделю",
            "Добавь туда подзадачу пройти тест на уровень",
            "Заметка: идеи для подарка маме — книга, плед",
            "Будильник на 7:30 по будням",
            "Перенеси созвон на понедельник",
            "Что у меня на сегодня?",
            "Отмени последнее",
        ]
    }

    private var remindersAccessText: String {
        switch model.remindersAccess {
        case .notDetermined: return "Не запрошен"
        case .denied: return "Запрещён"
        case .writeOnly: return "Только запись (нужен полный)"
        case .fullAccess: return "Полный"
        }
    }

    private var alarmText: String {
        switch model.alarmAvailability {
        case .alarmKit: return "Системные будильники"
        case .alarmKitNotDetermined: return "Нужно разрешение"
        case .alarmKitDenied: return "Запрещено — уведомления"
        case .unavailable: return "Уведомления (iOS < 26)"
        }
    }

    private var notificationText: String {
        switch model.notificationStatus {
        case .notDetermined: return "Не запрошены"
        case .denied: return "Выключены"
        case .authorized: return "Включены"
        }
    }

    private var assistantText: String {
        switch model.assistantAvailability {
        case .available: return "Apple Intelligence"
        case .unavailable(let reason): return reason.isEmpty ? "Недоступна" : "Недоступна: \(reason)"
        }
    }

    private func export() {
        do {
            exportURL = try model.exportBackup()
            exportError = nil
        } catch {
            exportError = "Не удалось создать копию: \(error.localizedDescription)"
        }
    }
}
