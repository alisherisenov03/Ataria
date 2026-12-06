import Foundation
import LifeOSCore
#if canImport(FoundationModels)
import FoundationModels
#endif

/// Подключаемый AI-модуль. Используется только по явной команде («разбей цель на этапы») и только
/// встроенной моделью Apple на устройстве (Apple Intelligence, iOS 26+): без сервера и без отправки данных.
/// Всё остальное приложение работает на правилах и не зависит от модели.
@MainActor
final class AssistantService {
    enum Availability: Equatable {
        case available
        case unavailable(String)
    }

    var availability: Availability {
        #if canImport(FoundationModels)
        if #available(iOS 26.0, *) {
            switch SystemLanguageModel.default.availability {
            case .available:
                return .available
            case .unavailable(let reason):
                switch reason {
                case .deviceNotEligible: return .unavailable("устройство не поддерживает Apple Intelligence")
                case .appleIntelligenceNotEnabled: return .unavailable("Apple Intelligence выключен в настройках")
                case .modelNotReady: return .unavailable("модель ещё загружается")
                @unknown default: return .unavailable("модель недоступна")
                }
            }
        }
        #endif
        return .unavailable("нужна iOS 26 с Apple Intelligence")
    }

    enum AssistantError: LocalizedError {
        case unavailable(String)
        case empty
        var errorDescription: String? {
            switch self {
            case .unavailable(let r): return r
            case .empty: return "модель не предложила этапов"
            }
        }
    }

    /// Этапы для цели. Контекст — существующие этапы и связанные заметки, чтобы не повторяться.
    func breakdown(goal: String, existing: [String], notes: [String]) async throws -> [String] {
        #if canImport(FoundationModels)
        if #available(iOS 26.0, *) {
            guard case .available = availability else {
                if case .unavailable(let r) = availability { throw AssistantError.unavailable(r) }
                throw AssistantError.unavailable("модель недоступна")
            }
            let session = LanguageModelSession(instructions: """
                Ты помогаешь планировать личные цели. Отвечай по-русски. Предлагай 4–7 конкретных, проверяемых этапов, \
                каждый — короткая фраза с глаголом в инфинитиве. Не выдумывай сроки и даты.
                """)
            var prompt = "Цель: \(goal)."
            if !existing.isEmpty { prompt += "\nУже есть этапы (не повторяй): " + existing.joined(separator: "; ") }
            if !notes.isEmpty { prompt += "\nЗаметки по цели: " + String(notes.joined(separator: " | ").prefix(1500)) }
            let response = try await session.respond(to: prompt, generating: GoalSteps.self)
            let steps = response.content.steps
                .map { TextNormalizer.cleanTitle($0) }
                .filter { !$0.isEmpty }
            guard !steps.isEmpty else { throw AssistantError.empty }
            return Array(steps.prefix(8))
        }
        #endif
        throw AssistantError.unavailable("нужна iOS 26 с Apple Intelligence")
    }
}

#if canImport(FoundationModels)
@available(iOS 26.0, *)
@Generable
struct GoalSteps {
    @Guide(description: "Список этапов достижения цели, от первого к последнему")
    var steps: [String]
}
#endif
