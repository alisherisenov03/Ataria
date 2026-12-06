import Foundation

#if canImport(AlarmKit)
import AlarmKit

/// Данные, которые AlarmKit передаёт в Live Activity будильника (виджет-расширение).
@available(iOS 26.0, *)
struct LifeAlarmMetadata: AlarmMetadata {
    var label: String
    var taskTitle: String?

    init(label: String, taskTitle: String? = nil) {
        self.label = label
        self.taskTitle = taskTitle
    }
}
#endif
