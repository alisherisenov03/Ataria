import Foundation
import UserNotifications
import LifeOSCore

/// Локальные уведомления — резервный механизм напоминаний (когда синхронизация с «Напоминаниями» выключена)
/// и будильников (когда AlarmKit недоступен). Разрешение запрашивается только при первой необходимости.
@MainActor
final class NotificationService {
    private let center = UNUserNotificationCenter.current()

    enum Status: Equatable {
        case notDetermined, denied, authorized
    }

    func status() async -> Status {
        let settings = await center.notificationSettings()
        switch settings.authorizationStatus {
        case .notDetermined: return .notDetermined
        case .denied: return .denied
        default: return .authorized
        }
    }

    /// Запрашивает разрешение, если оно ещё не запрошено. Возвращает итоговое состояние.
    func ensureAuthorized() async -> Status {
        let current = await status()
        guard current == .notDetermined else { return current }
        let granted = (try? await center.requestAuthorization(options: [.alert, .sound, .badge])) ?? false
        return granted ? .authorized : .denied
    }

    /// Заменяет все уведомления с префиксом новым набором.
    /// Возвращает предупреждение для пользователя, если уведомления не будут показаны.
    func replace(prefix: String, with requests: [LocalNotificationRequest]) async -> String? {
        await remove(prefix: prefix)
        guard !requests.isEmpty else { return nil }
        guard await ensureAuthorized() == .authorized else {
            return "Уведомления для Life OS выключены в настройках iOS — запись сохранена, но сигнала не будет."
        }
        var failures = 0
        for r in requests {
            let content = UNMutableNotificationContent()
            content.title = r.title
            content.body = r.body
            content.sound = .default
            content.interruptionLevel = .timeSensitive
            content.threadIdentifier = r.isAlarm ? "alarms" : "tasks"
            let trigger: UNCalendarNotificationTrigger
            switch r.trigger {
            case .once(let comps):
                trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
            case .daily(let h, let m):
                trigger = UNCalendarNotificationTrigger(dateMatching: DateComponents(hour: h, minute: m), repeats: true)
            case .weekly(let wd, let h, let m):
                trigger = UNCalendarNotificationTrigger(dateMatching: DateComponents(hour: h, minute: m, weekday: wd), repeats: true)
            }
            do {
                try await center.add(UNNotificationRequest(identifier: r.identifier, content: content, trigger: trigger))
            } catch {
                failures += 1
            }
        }
        return failures > 0 ? "Не удалось запланировать \(failures) уведомл. — попробуй ещё раз." : nil
    }

    func remove(prefix: String) async {
        let pending = await center.pendingNotificationRequests()
        let ids = pending.map(\.identifier).filter { $0.hasPrefix(prefix) }
        if !ids.isEmpty { center.removePendingNotificationRequests(withIdentifiers: ids) }
    }

    func pendingCount() async -> Int {
        await center.pendingNotificationRequests().count
    }
}
