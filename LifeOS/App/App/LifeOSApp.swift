import SwiftUI
import LifeOSCore

@main
struct LifeOSApp: App {
    @State private var model = AppModel.shared
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(model)
                .onOpenURL { model.open($0) }
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .active {
                Task { await model.becameActive() }
            }
        }
    }
}

extension AppModel {
    /// Ссылки из виджета и ярлыков: lifeos://input, lifeos://today, lifeos://task/<id>, lifeos://alarms …
    func open(_ url: URL) {
        guard url.scheme == "lifeos" else { return }
        let host = url.host ?? ""
        let id = UUID(uuidString: url.lastPathComponent)
        switch host {
        case "input": path = []; focusRequest += 1
        case "today": path = [.section(.today)]
        case "reminders": path = [.section(.reminders)]
        case "alarms": path = [.section(.alarms)]
        case "task": if let id { path = [.task(id)] }
        case "project": if let id { path = [.project(id)] }
        default: path = []
        }
    }

    func route(for ref: EntityRef) -> Route? {
        switch ref.kind {
        case .task: return .task(ref.id)
        case .project: return .project(ref.id)
        case .note: return .note(ref.id)
        case .area: return .area(ref.id)
        case .alarm: return .section(.alarms)
        case .tag: return .section(.search)
        case .reminder:
            return db.reminders.first { $0.id == ref.id }.map { .task($0.taskID) }
        }
    }
}
