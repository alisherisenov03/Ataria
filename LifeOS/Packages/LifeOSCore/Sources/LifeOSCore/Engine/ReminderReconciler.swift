import Foundation

/// Состояние записи в Apple «Напоминания», прочитанное через EventKit.
public struct RemoteReminder: Hashable, Sendable {
    public var identifier: String
    public var externalIdentifier: String?
    public var title: String
    public var isCompleted: Bool
    public var due: DueDate?

    public init(identifier: String, externalIdentifier: String?, title: String, isCompleted: Bool, due: DueDate?) {
        self.identifier = identifier
        self.externalIdentifier = externalIdentifier
        self.title = title
        self.isCompleted = isCompleted
        self.due = due
    }

    public var fingerprint: String { SyncFingerprint.remote(title: title, isCompleted: isCompleted, due: due) }
}

public struct ReconcileReport: Hashable, Sendable {
    public var updated: [UUID] = []
    public var completed: [UUID] = []
    public var reopened: [UUID] = []
    public var imported: [UUID] = []
    public var detached: [UUID] = []
    public var relinked: [UUID] = []

    public init() {}

    public var isEmpty: Bool {
        updated.isEmpty && completed.isEmpty && reopened.isEmpty && imported.isEmpty && detached.isEmpty && relinked.isEmpty
    }
}

/// Сверка с Apple «Напоминания». Чистая функция над базой — проверяется тестами.
/// Защита от циклов: изменение применяется, только если состояние в EventKit отличается от последнего
/// известного (`remoteFingerprint`); после применения отпечатки обновляются, поэтому обратной записи не будет.
public enum ReminderReconciler {
    public static func reconcile(_ db: inout LifeDatabase, remote: [RemoteReminder], now: Date, calendar: Calendar,
                                 importUnknown: Bool = true) -> ReconcileReport {
        var report = ReconcileReport()
        var byID: [String: RemoteReminder] = [:]
        var byExternal: [String: RemoteReminder] = [:]
        for r in remote {
            byID[r.identifier] = r
            if let ext = r.externalIdentifier { byExternal[ext] = r }
        }
        var claimed = Set<String>()

        for task in db.tasks {
            guard let link = task.sync else { continue }
            guard let r = byID[link.calendarItemIdentifier] ?? link.externalIdentifier.flatMap({ byExternal[$0] }) else {
                // Запись удалена в «Напоминаниях»: задачу не удаляем, но и не создаём запись заново.
                db.updateTask(task.id, now: now) {
                    $0.sync = nil
                    $0.syncDetached = true
                }
                db.record(EntityRef(.task, task.id), .unlinked, "Запись «\(task.title)» удалена в Apple «Напоминания»", at: now)
                report.detached.append(task.id)
                continue
            }
            claimed.insert(r.identifier)
            if r.identifier != link.calendarItemIdentifier {
                db.updateTask(task.id, now: now) { $0.sync?.calendarItemIdentifier = r.identifier }
                report.relinked.append(task.id)
            }
            guard r.fingerprint != link.remoteFingerprint else { continue }

            // Внешнее изменение.
            let wasOpen = task.status.isOpen
            if r.title.trimmingCharacters(in: .whitespaces) != task.title, !r.title.isEmpty {
                db.updateTask(task.id, now: now) { $0.title = r.title }
                db.record(EntityRef(.task, task.id), .updated, "Название изменено в «Напоминаниях»: «\(r.title)»", at: now)
            }
            if r.due != task.due {
                db.setDue(task.id, to: r.due, now: now, calendar: calendar)
            }
            if r.isCompleted && wasOpen {
                _ = db.completeTask(task.id, now: now, calendar: calendar)
                report.completed.append(task.id)
            } else if !r.isCompleted && task.status == .done {
                db.setStatus(task.id, .notStarted, now: now, calendar: calendar)
                report.reopened.append(task.id)
            } else {
                report.updated.append(task.id)
            }
            if let current = db.task(task.id) {
                let remoteFP = current.recurrence != nil && r.isCompleted ? SyncFingerprint.remote(of: current) : r.fingerprint
                let pushFP = SyncFingerprint.push(current, in: db)
                db.updateTask(task.id, now: now) {
                    $0.sync?.remoteFingerprint = remoteFP
                    $0.sync?.pushFingerprint = current.recurrence != nil && r.isCompleted ? "" : pushFP
                }
            }
        }

        // Новые записи в списке Life OS, созданные в «Напоминаниях» (или после сбоя — уже существующие задачи без связи).
        guard importUnknown else { return report }
        for r in remote where !claimed.contains(r.identifier) {
            if db.tasks.contains(where: { $0.sync?.calendarItemIdentifier == r.identifier }) { continue }
            let key = TextNormalizer.normalize(r.title)
            if let orphan = db.tasks.first(where: { $0.sync == nil && !$0.syncDetached && TextNormalizer.normalize($0.title) == key && $0.due == r.due }) {
                let pushFP = SyncFingerprint.push(orphan, in: db)
                db.updateTask(orphan.id, now: now) {
                    $0.sync = ReminderSyncLink(calendarItemIdentifier: r.identifier, externalIdentifier: r.externalIdentifier,
                                               remoteFingerprint: r.fingerprint, pushFingerprint: "")
                    _ = pushFP
                }
                report.relinked.append(orphan.id)
                continue
            }
            guard !r.isCompleted, !r.title.trimmingCharacters(in: .whitespaces).isEmpty else { continue }
            var task = LifeTask(title: r.title, kind: .task, areaID: Classifier.primaryArea(for: r.title, in: db), due: r.due, createdAt: now)
            db.tasks.append(task)
            if r.due?.hasTime == true {
                db.reminders.append(ReminderAlert(taskID: task.id, offsetMinutes: 0, createdAt: now))
            }
            task = db.task(task.id)!
            let pushFP = SyncFingerprint.push(task, in: db)
            db.updateTask(task.id, now: now) {
                $0.sync = ReminderSyncLink(calendarItemIdentifier: r.identifier, externalIdentifier: r.externalIdentifier,
                                           remoteFingerprint: r.fingerprint, pushFingerprint: pushFP)
            }
            db.record(EntityRef(.task, task.id), .imported, "Импортировано из Apple «Напоминания»: «\(r.title)»", at: now)
            report.imported.append(task.id)
        }
        return report
    }
}
