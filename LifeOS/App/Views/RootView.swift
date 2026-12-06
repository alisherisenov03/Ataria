import SwiftUI
import LifeOSCore

struct RootView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        @Bindable var model = model
        NavigationStack(path: $model.path) {
            HomeView()
                .navigationDestination(for: Route.self) { route in
                    destination(route)
                }
        }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            CommandBar()
        }
        .tint(.accentColor)
        .alert("Данные", isPresented: Binding(get: { model.storageWarning != nil }, set: { if !$0 { model.storageWarning = nil } })) {
            Button("Понятно", role: .cancel) {}
        } message: {
            Text(model.storageWarning ?? "")
        }
    }

    @ViewBuilder
    private func destination(_ route: Route) -> some View {
        switch route {
        case .section(let section):
            switch section {
            case .today: TasksView(initialFilter: .today)
            case .tasks: TasksView(initialFilter: .open)
            case .reminders: RemindersView()
            case .notes: NotesView()
            case .alarms: AlarmsView()
            case .projects, .projectDetail: ProjectsView()
            case .areas: AreasView()
            case .archive: ArchiveView()
            case .inbox: InboxView()
            case .search: SearchView()
            case .settings: SettingsView()
            case .home: HomeView()
            }
        case .task(let id): TaskDetailView(taskID: id)
        case .project(let id): ProjectDetailView(projectID: id)
        case .note(let id): NoteDetailView(noteID: id)
        case .area(let id): AreaDetailView(areaID: id)
        }
    }
}
