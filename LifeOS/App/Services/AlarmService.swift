import Foundation
import SwiftUI
import LifeOSCore
#if canImport(AlarmKit)
import AlarmKit
#endif

/// Будильники. На iOS 26+ — настоящие системные будильники через AlarmKit (звонят в беззвучном режиме,
/// показываются на экране блокировки, кнопки «Стоп» и «Отложить»). На более старых iOS или без разрешения —
/// честный резерв: локальное уведомление со звуком, о чём пользователь видит пометку.
@MainActor
final class AlarmService {
    private let calendar: Calendar
    private let notifications: NotificationService

    init(calendar: Calendar, notifications: NotificationService) {
        self.calendar = calendar
        self.notifications = notifications
    }

    struct Outcome {
        var mechanism: AlarmMechanism
        var systemID: UUID?
        var error: String?
        /// Короткая пометка для пользователя (только если есть, что сообщить).
        var note: String?
    }

    enum Availability: Equatable {
        case alarmKit
        case alarmKitDenied
        case alarmKitNotDetermined
        case unavailable
    }

    var availability: Availability {
        #if canImport(AlarmKit)
        if #available(iOS 26.0, *) {
            switch AlarmManager.shared.authorizationState {
            case .authorized: return .alarmKit
            case .denied: return .alarmKitDenied
            case .notDetermined: return .alarmKitNotDetermined
            @unknown default: return .alarmKitDenied
            }
        }
        #endif
        return .unavailable
    }

    func schedule(_ alarm: LifeAlarm, in db: LifeDatabase, now: Date = Date()) async -> Outcome {
        await cancel(alarmID: alarm.id, systemID: alarm.systemID, mechanism: alarm.mechanism)
        guard alarm.enabled else { return Outcome(mechanism: .notScheduled) }
        if !alarm.isRepeating, alarm.nextFireDate(after: now, calendar: calendar) == nil {
            return Outcome(mechanism: .notScheduled, error: "Время уже прошло", note: "Будильник «\(alarm.label)» в прошлом — не поставлен.")
        }

        var alarmKitProblem: String?
        #if canImport(AlarmKit)
        if #available(iOS 26.0, *) {
            switch await scheduleWithAlarmKit(alarm, in: db, now: now) {
            case .success(let id):
                return Outcome(mechanism: .alarmKit, systemID: id)
            case .failure(let message):
                alarmKitProblem = message
            }
        }
        #endif

        // Резерв: локальное уведомление.
        let requests = NotificationPlan.requests(for: alarm, in: db, now: now, calendar: calendar)
        if let warning = await notifications.replace(prefix: NotificationPlan.alarmPrefix(alarm.id), with: requests) {
            return Outcome(mechanism: .notScheduled, error: warning, note: "Будильник не поставлен: \(warning)")
        }
        let reason = alarmKitProblem ?? "системные будильники (AlarmKit) доступны с iOS 26"
        return Outcome(mechanism: .notification, error: alarmKitProblem,
                       note: "Будильник поставлен как уведомление со звуком (\(reason)). В беззвучном режиме он может не зазвонить.")
    }

    func cancel(alarmID: UUID, systemID: UUID?, mechanism: AlarmMechanism) async {
        await notifications.remove(prefix: NotificationPlan.alarmPrefix(alarmID))
        #if canImport(AlarmKit)
        if #available(iOS 26.0, *), let systemID {
            try? AlarmManager.shared.cancel(id: systemID)
        }
        #endif
    }

    /// Запрос разрешения AlarmKit (вызывается при первом будильнике или из настроек).
    func requestAuthorization() async -> Availability {
        #if canImport(AlarmKit)
        if #available(iOS 26.0, *) {
            _ = try? await AlarmManager.shared.requestAuthorization()
        }
        #endif
        return availability
    }

    #if canImport(AlarmKit)
    private enum KitResult { case success(UUID), failure(String) }

    @available(iOS 26.0, *)
    private func scheduleWithAlarmKit(_ alarm: LifeAlarm, in db: LifeDatabase, now: Date) async -> KitResult {
        let manager = AlarmManager.shared
        var state = manager.authorizationState
        if state == .notDetermined {
            state = (try? await manager.requestAuthorization()) ?? .denied
        }
        guard state == .authorized else {
            return .failure("нет разрешения на будильники — включи в Настройки → Life OS")
        }

        let schedule: Alarm.Schedule
        if alarm.isRepeating {
            let days: [Locale.Weekday] = alarm.repeatWeekdays.compactMap(Self.weekday)
            let time = Alarm.Schedule.Relative.Time(hour: alarm.hour, minute: alarm.minute)
            schedule = .relative(Alarm.Schedule.Relative(time: time, repeats: .weekly(days)))
        } else {
            guard let fire = alarm.nextFireDate(after: now, calendar: calendar) else { return .failure("время уже прошло") }
            schedule = .fixed(fire)
        }

        let title = alarm.label.isEmpty ? "Будильник" : alarm.label
        let stop = AlarmButton(text: "Стоп", textColor: .white, systemImageName: "stop.circle")
        let snooze = AlarmButton(text: "Отложить", textColor: .white, systemImageName: "zzz")
        let alert = AlarmPresentation.Alert(title: LocalizedStringResource(stringLiteral: title),
                                            stopButton: stop,
                                            secondaryButton: snooze,
                                            secondaryButtonBehavior: .countdown)
        let countdown = AlarmPresentation.Countdown(title: LocalizedStringResource(stringLiteral: "Отложено: \(title)"),
                                                    pauseButton: nil)
        let paused = AlarmPresentation.Paused(title: LocalizedStringResource(stringLiteral: "Пауза"),
                                              resumeButton: AlarmButton(text: "Продолжить", textColor: .white, systemImageName: "play.fill"))
        let presentation = AlarmPresentation(alert: alert, countdown: countdown, paused: paused)
        let taskTitle = alarm.anchor.flatMap { db.task($0.taskID)?.title }
        let attributes = AlarmAttributes<LifeAlarmMetadata>(presentation: presentation,
                                                            metadata: LifeAlarmMetadata(label: title, taskTitle: taskTitle),
                                                            tintColor: .orange)
        let configuration = AlarmManager.AlarmConfiguration<LifeAlarmMetadata>(
            countdownDuration: Alarm.CountdownDuration(preAlert: nil, postAlert: TimeInterval(alarm.snoozeMinutes * 60)),
            schedule: schedule,
            attributes: attributes)
        let id = alarm.systemID ?? alarm.id
        do {
            _ = try await manager.schedule(id: id, configuration: configuration)
            return .success(id)
        } catch {
            return .failure("AlarmKit: \(error.localizedDescription)")
        }
    }

    /// 1 — вс … 7 — сб (как в Calendar) → Locale.Weekday.
    private static func weekday(_ value: Int) -> Locale.Weekday? {
        switch value {
        case 1: return .sunday
        case 2: return .monday
        case 3: return .tuesday
        case 4: return .wednesday
        case 5: return .thursday
        case 6: return .friday
        case 7: return .saturday
        default: return nil
        }
    }
    #endif
}
