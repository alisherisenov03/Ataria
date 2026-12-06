import SwiftUI
import LifeOSCore

/// Единое поле ввода: всегда внизу экрана, на любом разделе.
/// Над ним — карточка результата: что сделано, уточняющий вопрос с вариантами, кнопка «Отменить».
struct CommandBar: View {
    @Environment(AppModel.self) private var model
    @State private var text = ""
    @FocusState private var isFocused: Bool

    var body: some View {
        VStack(spacing: 8) {
            if let banner = model.banner {
                BannerView(text: banner) { model.banner = nil }
            }
            if let result = model.result {
                ResultCard(result: result)
                    .transition(.move(edge: .bottom).combined(with: .opacity))
            }
            HStack(alignment: .bottom, spacing: 8) {
                TextField(placeholder, text: $text, axis: .vertical)
                    .lineLimit(1...6)
                    .focused($isFocused)
                    .textInputAutocapitalization(.sentences)
                    .padding(.vertical, 10)
                    .padding(.leading, 14)
                    .accessibilityLabel("Команда")
                Button(action: send) {
                    if model.isWorking {
                        ProgressView().frame(width: 32, height: 32)
                    } else {
                        Image(systemName: "arrow.up.circle.fill")
                            .font(.system(size: 32))
                            .symbolRenderingMode(.hierarchical)
                    }
                }
                .disabled(text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || model.isWorking)
                .padding(.trailing, 6)
                .padding(.bottom, 4)
                .accessibilityLabel("Выполнить")
            }
            .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 24, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 24, style: .continuous).strokeBorder(.quaternary))
        }
        .padding(.horizontal, 12)
        .padding(.top, 6)
        .padding(.bottom, 6)
        .animation(.snappy, value: model.result?.message)
        .onChange(of: model.focusRequest) { _, _ in isFocused = true }
    }

    private var placeholder: String {
        if model.result?.kind == .clarification { return "Ответ…" }
        return "Задача, заметка, напоминание, будильник…"
    }

    private func send() {
        let value = text
        text = ""
        Task { await model.submit(value) }
    }
}

struct ResultCard: View {
    @Environment(AppModel.self) private var model
    let result: CommandResult

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top, spacing: 10) {
                Image(systemName: icon)
                    .foregroundStyle(color)
                    .font(.title3)
                Text(result.message)
                    .font(.callout)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .textSelection(.enabled)
                Button { model.dismissResult() } label: {
                    Image(systemName: "xmark.circle.fill").foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
                .accessibilityLabel("Скрыть")
            }
            if !result.items.isEmpty {
                ScrollView {
                    VStack(spacing: 0) {
                        ForEach(result.items.prefix(30), id: \.self) { ref in
                            if model.db.exists(ref) {
                                Button {
                                    if let r = model.route(for: ref) { model.path.append(r) }
                                } label: {
                                    EntityLine(ref: ref)
                                        .padding(.vertical, 6)
                                }
                                .buttonStyle(.plain)
                                Divider()
                            }
                        }
                    }
                }
                .frame(maxHeight: 220)
            }
            if !result.options.isEmpty {
                FlowButtons(options: result.options)
            }
            if result.kind == .success, model.canUndo {
                Button {
                    Task { await model.undo() }
                } label: {
                    Label("Отменить", systemImage: "arrow.uturn.backward")
                        .font(.footnote)
                }
                .buttonStyle(.borderless)
            }
        }
        .padding(14)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 20, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous).strokeBorder(color.opacity(0.25)))
    }

    private var icon: String {
        switch result.kind {
        case .success: return "checkmark.circle.fill"
        case .info: return "info.circle.fill"
        case .clarification: return "questionmark.circle.fill"
        case .error: return "exclamationmark.triangle.fill"
        }
    }

    private var color: Color {
        switch result.kind {
        case .success: return .green
        case .info: return .blue
        case .clarification: return .orange
        case .error: return .red
        }
    }
}

/// Варианты ответа на уточнение.
struct FlowButtons: View {
    @Environment(AppModel.self) private var model
    let options: [ClarificationOption]

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            ForEach(Array(options.enumerated()), id: \.element.id) { index, option in
                Button {
                    Task { await model.choose(option) }
                } label: {
                    HStack {
                        Text("\(index + 1)").font(.caption.bold()).foregroundStyle(.secondary)
                        Text(option.label).frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .padding(.vertical, 8)
                    .padding(.horizontal, 12)
                    .background(option.command == nil ? Color.secondary.opacity(0.12) : Color.accentColor.opacity(0.14),
                                in: RoundedRectangle(cornerRadius: 12, style: .continuous))
                }
                .buttonStyle(.plain)
            }
        }
    }
}

struct BannerView: View {
    let text: String
    let onClose: () -> Void

    var body: some View {
        HStack(alignment: .top) {
            Image(systemName: "arrow.triangle.2.circlepath").foregroundStyle(.secondary)
            Text(text).font(.footnote).frame(maxWidth: .infinity, alignment: .leading)
            Button(action: onClose) { Image(systemName: "xmark").font(.caption) }.buttonStyle(.plain)
        }
        .padding(10)
        .background(.thinMaterial, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
        .task(id: text) {
            try? await Task.sleep(nanoseconds: 6_000_000_000)
            onClose()
        }
    }
}
