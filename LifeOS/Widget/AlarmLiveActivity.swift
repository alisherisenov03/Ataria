#if canImport(AlarmKit)
import WidgetKit
import SwiftUI
import AlarmKit
import ActivityKit

/// Отображение будильника AlarmKit на экране блокировки и в Dynamic Island (обязательно для будильников
/// с обратным отсчётом — «Отложить» на 9 минут).
@available(iOS 26.0, *)
struct AlarmLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: AlarmAttributes<LifeAlarmMetadata>.self) { context in
            HStack(spacing: 12) {
                Image(systemName: "alarm.fill")
                    .font(.title2)
                    .foregroundStyle(context.attributes.tintColor)
                VStack(alignment: .leading, spacing: 2) {
                    Text(context.attributes.metadata?.label ?? "Будильник").font(.headline)
                    if let task = context.attributes.metadata?.taskTitle {
                        Text(task).font(.subheadline).foregroundStyle(.secondary)
                    }
                }
                Spacer()
            }
            .padding()
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Image(systemName: "alarm.fill").foregroundStyle(context.attributes.tintColor)
                }
                DynamicIslandExpandedRegion(.center) {
                    Text(context.attributes.metadata?.label ?? "Будильник").lineLimit(1)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    if let task = context.attributes.metadata?.taskTitle {
                        Text(task).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                    }
                }
            } compactLeading: {
                Image(systemName: "alarm.fill").foregroundStyle(context.attributes.tintColor)
            } compactTrailing: {
                Image(systemName: "zzz")
            } minimal: {
                Image(systemName: "alarm.fill").foregroundStyle(context.attributes.tintColor)
            }
        }
    }
}
#endif
