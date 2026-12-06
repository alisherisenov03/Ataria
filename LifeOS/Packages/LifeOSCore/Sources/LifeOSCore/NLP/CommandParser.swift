import Foundation

/// Разбор русской фразы в структурированную `Command`. Только правила — работает офлайн, мгновенно и предсказуемо.
public struct CommandParser {
    public var calendar: Calendar

    public init(calendar: Calendar) {
        self.calendar = calendar
    }

    // MARK: - Словари шаблонов

    static let createVerb = "(?:создай|создать|создадим|добавь|добавить|добавим|заведи|завести|сделай|поставь|поставить|запиши|запланируй|внеси|новая|новую|новый|новое)"
    static let filler = "(?:(?:мне|еще|ещё|одну|один|одно|новую|новый|новое|подходящий|подходящую|отдельную|отдельный)\\s+)*"
    static let contextWords = "(?:туда|сюда|в\\s+него|в\\s+нее|к\\s+нему|к\\s+ней|в\\s+этот\\s+проект|в\\s+эту\\s+цель|к\\s+этому\\s+проекту|к\\s+этой\\s+цели|в\\s+нее\\s+же|к\\s+ней\\s+же)"
    static let typedNoun = "(задачу|задача|задачи|дело|таск|подзадачу|подзадача|подзадачи|этап|этапы|шаг|шаги|заметку|заметка|цель|проект|напоминание|будильник|идею|идея|мысль)"
    static let offsetUnit = "(минуту|минуты|минут|мин|час|часа|часов)"

    // MARK: - Разбор

    public func parse(_ raw: String, section: AppSection, now: Date) -> Command {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        var mt = MaskedText(trimmed)
        stripLeadingFillers(&mt)
        let norm = mt.current.trimmingCharacters(in: .whitespaces)

        // 0. Отмена последнего действия.
        if Rx.test("^(?:отмени|верни|откати)\\s+(?:последнее(?:\\s+действие)?|это\\s+действие|последнюю\\s+команду|назад|как\\s+было)\\s*[.!]?$|^(?:undo|отменить\\s+последнее)$", norm) {
            return Command(intent: .undo, raw: trimmed)
        }

        // 0.1 Задачи из заметки: «создай задачи по этому плану».
        if let m = Rx.first("^(?:выдели|выделить|вытащи|достань|извлеки|создай|сделай|составь|сформируй)\\s+(?:мне\\s+)?задачи\\s+(?:из|по)\\b|^(?:преврати|сделай)\\s+(?:эту\\s+)?заметку\\s+в\\s+задачи\\b", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .extractTasks, raw: trimmed)
            cmd.targetKind = .note
            let rest = mt.current
            if Rx.test("\\b(?:эт(?:ой|ого|у|от)|нее|него|последней)\\b", rest) || cleanTarget(mt.remainingOriginal).isEmpty || Rx.test("^\\s*(?:этому\\s+)?плану\\s*$", rest) {
                cmd.refersToContext = true
            } else {
                var t = mt.remainingOriginal
                if let p = Rx.first("^\\s*(?:заметки|заметке|плана|плану)\\s+", in: TextNormalizer.normalize(t)) {
                    t = (t as NSString).substring(from: p.range.length)
                }
                cmd.targetText = cleanTarget(t)
            }
            return cmd
        }
        // 1. Явный тип: «создай задачу …», «добавь туда подзадачу …», «будильник …», «цель: …».
        if let m = Rx.first("^(?:\(Self.createVerb)\\s+)?\(Self.filler)(\(Self.contextWords)\\s+)?\(Self.filler)\(Self.typedNoun)\\b", in: norm) {
            let noun = m.group(2)!
            let ctx = m.group(1) != nil
            return parseTyped(noun: noun, trigger: m.range, contextual: ctx, mt: mt, raw: trimmed, section: section, now: now)
        }

        // 2. Завершение цели: «заверши цель X».
        if let m = Rx.first("^(?:заверши|завершить|закрой|закрыть)\\s+(?:эту\\s+)?(?:цель|проект)\\b", in: norm) {
            var cmd = Command(intent: .completeProject, raw: trimmed)
            mt.remove(m.range)
            fillProjectTarget(&cmd, mt: mt)
            return cmd
        }

        // 3. Запросы и поиск.
        if Rx.test("^(?:покажи|показать|выведи|открой|список|какие|какое|какой|что\\s+(?:у\\s+меня|на|по|запланировано|осталось|сегодня|завтра|есть)|сколько|есть\\s+ли|мои\\s+задачи|прогресс)\\b", norm) {
            return parseQuery(mt: mt, raw: trimmed, now: now)
        }
        if let m = Rx.first("^(?:найди|найти|поищи|поиск|ищи|где)\\b\\s*", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .search, raw: trimmed)
            cmd.targetText = cleanTarget(mt.remainingOriginal)
            return cmd
        }

        // 4. Статусы.
        if let m = Rx.first("^(?:я\\s+)?(?:уже\\s+)?(?:начал|начала|начинаю|приступил|приступила|приступаю|взял\\s+в\\s+работу|взяла\\s+в\\s+работу|возьми\\s+в\\s+работу|работаю\\s+над)\\b", in: norm) {
            mt.remove(m.range)
            return parseTarget(.start, mt: mt, raw: trimmed, now: now)
        }
        if let m = Rx.first("^(?:отметь|отметить|пометь|пометить|отмечай|закрой|закрыть)\\b", in: norm) {
            mt.remove(m.range)
            if Rx.test("\\b(?:в\\s+процессе|начат|в\\s+работе)", norm) {
                if let s = Rx.first("\\b(?:как\\s+)?(?:в\\s+процессе|начат\\S*|в\\s+работе)", in: mt.current) { mt.remove(s.range) }
                return parseTarget(.start, mt: mt, raw: trimmed, now: now)
            }
            return parseTarget(.complete, mt: mt, raw: trimmed, now: now)
        }
        if let m = Rx.first("^(?:я\\s+)?(?:уже\\s+|только\\s+что\\s+)?(?:выполнил|выполнила|сделал|сделала|закончил|закончила|завершил|завершила|доделал|доделала|сделано|готово|выполнено|заверши|завершить|выполни)\\b", in: norm) {
            mt.remove(m.range)
            return parseTarget(.complete, mt: mt, raw: trimmed, now: now)
        }

        // 5. Перемещение в проект.
        if Rx.test("^(?:перемести|переместить|перенеси|перенести|переведи|прикрепи)\\b.*\\b(?:в|во|к)\\s+(?:проект|цел)", norm) {
            return parseMove(mt: mt, raw: trimmed, now: now)
        }
        // 6. Перенос, откладывание, переименование.
        if let m = Rx.first("^(?:перенеси|перенести|сдвинь|сдвинуть|передвинь|перекинь|перекинуть|измени\\s+(?:время|дату|срок)|поменяй\\s+(?:время|дату|срок)|смени\\s+(?:время|дату))\\b", in: norm) {
            mt.remove(m.range)
            return parseTarget(.reschedule, mt: mt, raw: trimmed, now: now)
        }
        if let m = Rx.first("^(?:отложи|отложить|отложим)\\b", in: norm) {
            mt.remove(m.range)
            return parseTarget(.postpone, mt: mt, raw: trimmed, now: now)
        }
        if let m = Rx.first("^(?:переименуй|переименовать|измени\\s+(?:текст|название)|поменяй\\s+(?:текст|название)|исправь\\s+(?:текст|название))\\b", in: norm) {
            mt.remove(m.range)
            return parseRename(mt: mt, raw: trimmed, now: now)
        }

        // 7. Будильники: включить/выключить.
        if let m = Rx.first("^(?:отключи|выключи|отключить|выключить|останови|деактивируй)\\b", in: norm) {
            mt.remove(m.range)
            if Rx.test("напоминани", norm) { return parseTarget(.cancel, mt: mt, raw: trimmed, now: now) }
            var cmd = parseTarget(.disableAlarm, mt: mt, raw: trimmed, now: now)
            cmd.targetKind = .alarm
            return cmd
        }
        if let m = Rx.first("^(?:включи|включить|активируй)\\b", in: norm) {
            mt.remove(m.range)
            var cmd = parseTarget(.enableAlarm, mt: mt, raw: trimmed, now: now)
            cmd.targetKind = .alarm
            return cmd
        }

        // 8. Отмена и удаление.
        if let m = Rx.first("^(?:отмени|отменить|отменяю|отменяем)\\b", in: norm) {
            mt.remove(m.range)
            var cmd = parseTarget(.cancel, mt: mt, raw: trimmed, now: now)
            if cmd.targetKind == .alarm { cmd.intent = .disableAlarm }
            return cmd
        }
        if let m = Rx.first("^(?:удали|удалить|убери|убрать|сотри|стереть)\\b", in: norm) {
            mt.remove(m.range)
            return parseTarget(.delete, mt: mt, raw: trimmed, now: now)
        }

        // 9. Связи, извлечение задач, декомпозиция.
        if let m = Rx.first("^(?:привяжи|привязать|свяжи|связать|прикрепи|прикрепить)\\b", in: norm) {
            mt.remove(m.range)
            return parseLink(mt: mt, raw: trimmed)
        }
        if let m = Rx.first("^(?:разбей|разбить|распиши|расписать|раздели|разделить|разложи|декомпозируй|спланируй\\s+этапы)\\b", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .breakdown, raw: trimmed)
            if let s = Rx.first("\\s+на\\s+(?:этапы|шаги|подзадачи|задачи|части)\\b.*$", in: mt.current) { mt.remove(s.range) }
            fillProjectTarget(&cmd, mt: mt)
            return cmd
        }

        // 10. Напоминания.
        if let m = Rx.first("^(?:напомни|напомнить|напоминай|напомните)\\b(?:\\s+мне)?", in: norm) {
            mt.remove(m.range)
            return parseReminder(mt: mt, raw: trimmed, now: now)
        }

        // 11. Будильник в начале фразы.
        if let m = Rx.first("^(?:(?:поставь|добавь|создай|заведи|установи|сделай|включи)\\s+)?\(Self.filler)(?:будильник|будильники)\\b|^(?:разбуди|разбудить)(?:\\s+меня)?\\b", in: norm) {
            mt.remove(m.range)
            return parseAlarm(mt: mt, raw: trimmed, now: now)
        }

        // 12. Заметки и идеи.
        if let m = Rx.first("^(?:запиши|записать|запомни|запомнить|сохрани|сохранить|зафиксируй|note)\\b", in: norm) {
            mt.remove(m.range)
            return parseNote(mt: mt, raw: trimmed, isIdea: false)
        }

        // 13. Цели.
        if Rx.test("\\bэто\\s+(?:моя\\s+)?(?:главная\\s+|новая\\s+|большая\\s+)?цель\\b|^(?:моя\\s+)?(?:новая\\s+|главная\\s+)?цель\\s*[:—–-]|^моя\\s+(?:новая\\s+|главная\\s+)?цель\\b|^хочу\\s+(?:поставить\\s+)?цель\\b", norm) {
            return parseProject(mt: mt, raw: trimmed, now: now)
        }

        // 14. Входящие.
        if let m = Rx.first("^(?:во\\s+входящие|входящие|в\\s+инбокс|инбокс)\\b[:,]?", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .createInbox, raw: trimmed)
            let text = TextNormalizer.cleanBody(mt.remainingOriginalLines)
            cmd.body = text
            cmd.title = Self.shortTitle(from: text)
            return cmd
        }

        // 15. Добавление в проект без слова «задача»: «добавь к проекту съёмку первого ролика …».
        if let m = Rx.first("^(?:добавь|добавить|создай|запланируй|внеси)\\s+(?=(?:в|во|к|для)\\s+(?:проект|цел)|\(Self.contextWords)\\b)", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .createSubtask, raw: trimmed)
            cmd.explicitSubtask = true
            buildCreation(&cmd, mt: mt, now: now, guessNominative: true)
            return cmd
        }

        // 16. «Надо …», «нужно …» — задача (кроме раздела заметок).
        if section != .notes && section != .inbox,
           let m = Rx.first("^(?:мне\\s+)?(?:надо|нужно|необходимо|не\\s+забыть|не\\s+забудь|важно)\\b", in: norm) {
            mt.remove(m.range)
            var cmd = Command(intent: .createTask, raw: trimmed)
            buildCreation(&cmd, mt: mt, now: now, guessNominative: false)
            return cmd
        }

        // 17. Будильник где-то внутри фразы.
        if Rx.test("\\bбудильник", norm) {
            if let m = Rx.first("(?:\\b(?:поставь|добавь|создай|заведи|установи)\\s+)?\(Self.filler)будильник\\S*", in: norm) { mt.remove(m.range) }
            return parseAlarm(mt: mt, raw: trimmed, now: now)
        }

        // 18. «Добавь X», «создай X» — тип по разделу.
        if let m = Rx.first("^(?:добавь|добавить|создай|создать|запланируй|внеси)\\b", in: norm) {
            mt.remove(m.range)
            return parseDefault(mt: mt, raw: trimmed, section: section, now: now, guessNominative: true)
        }

        // 19. Без глагола — по разделу и эвристике.
        return parseDefault(mt: mt, raw: trimmed, section: section, now: now, guessNominative: false)
    }

    // MARK: - Типизированное создание

    private func parseTyped(noun: String, trigger: NSRange, contextual: Bool, mt inMT: MaskedText, raw: String, section: AppSection, now: Date) -> Command {
        var mt = inMT
        mt.remove(trigger)
        let n = TextNormalizer.normalize(noun)
        switch n {
        case "заметку", "заметка":
            return parseNote(mt: mt, raw: raw, isIdea: false)
        case "идею", "идея", "мысль":
            return parseNote(mt: mt, raw: raw, isIdea: n != "мысль")
        case "цель", "проект":
            var cmd = parseProject(mt: mt, raw: raw, now: now)
            if n == "проект" { cmd.targetKind = .project }
            return cmd
        case "напоминание":
            return parseReminder(mt: mt, raw: raw, now: now, nounForm: true)
        case "будильник":
            return parseAlarm(mt: mt, raw: raw, now: now)
        default:
            break
        }
        let isSub = n.hasPrefix("подзадач") || n.hasPrefix("этап") || n.hasPrefix("шаг")
        // Список: «добавь этапы: A, B, C».
        let rest = mt.current
        if (n.hasSuffix("и") || n == "этапы" || n == "шаги" || n == "задачи"), Rx.test(":", rest) || Rx.test(",", rest) {
            var cmd = Command(intent: .addSubtasks, raw: raw)
            cmd.explicitSubtask = isSub || contextual
            cmd.projectFromContext = contextual
            extractProjectMention(&cmd, mt: &mt)
            let text = mt.remainingOriginal
            let listPart: String
            if let idx = text.firstIndex(of: ":") {
                let before = String(text[..<idx])
                if cmd.projectText == nil, !before.trimmingCharacters(in: .whitespaces).isEmpty {
                    var tmp = MaskedText(before)
                    var probe = Command(intent: .addSubtasks, raw: raw)
                    extractProjectMention(&probe, mt: &tmp)
                    if probe.projectText != nil || probe.projectFromContext {
                        cmd.projectText = probe.projectText
                        cmd.projectFromContext = cmd.projectFromContext || probe.projectFromContext
                    }
                }
                listPart = String(text[text.index(after: idx)...])
            } else {
                listPart = text
            }
            cmd.items = listPart.components(separatedBy: CharacterSet(charactersIn: ",;\n"))
                .map { TextNormalizer.cleanTitle($0) }
                .filter { !$0.isEmpty }
            return cmd
        }
        var cmd = Command(intent: (isSub || contextual) ? .createSubtask : .createTask, raw: raw)
        cmd.explicitSubtask = isSub
        cmd.projectFromContext = contextual
        // «Задача: Снимать видео про YouTube. Снять первый ролик сегодня в 21:00.»
        let remaining = mt.remainingOriginal
        if Rx.test("^\\s*[:—–-]", remaining), let dot = Rx.first("^\\s*[:—–-]\\s*([^.!?\\n]+)[.!?\\n]\\s*(\\S.*)$", in: remaining) {
            let parent = TextNormalizer.cleanTitle(dot.group(1) ?? "")
            let child = dot.group(2) ?? ""
            if !parent.isEmpty, !TextNormalizer.trimPunctuation(child).isEmpty {
                var sub = Command(intent: .createSubtask, raw: raw)
                sub.explicitSubtask = true
                sub.projectText = parent
                sub.createMissingProject = true
                buildCreation(&sub, mt: MaskedText(child), now: now, guessNominative: false)
                return sub
            }
        }
        buildCreation(&cmd, mt: mt, now: now, guessNominative: false)
        if cmd.projectText != nil || cmd.projectFromContext { cmd.intent = .createSubtask }
        return cmd
    }

    /// Заполняет название, дату, модификаторы (будильник/напоминание за N минут), проект.
    private func buildCreation(_ cmd: inout Command, mt inMT: MaskedText, now: Date, guessNominative: Bool) {
        var mt = inMT
        extractModifiers(&cmd, mt: &mt, allowAlarm: true, allowReminder: true)
        cmd.schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
        extractProjectMention(&cmd, mt: &mt)
        var title = Self.stripLeadingNoise(mt.remainingOriginal)
        if guessNominative { title = Self.nominativeGuess(title) }
        cmd.title = TextNormalizer.cleanTitle(title)
        if cmd.title?.isEmpty == true { cmd.title = nil }
    }

    /// «и поставь будильник за 5 минут», «с напоминанием за час», «оставь будильник».
    private func extractModifiers(_ cmd: inout Command, mt: inout MaskedText, allowAlarm: Bool, allowReminder: Bool) {
        let num = DateTimeExtractor.num
        if allowAlarm, let m = Rx.first("(?:\\s*,?\\s*(?:и|а\\s+также|плюс)\\s+)?(?:(?:поставь|добавь|сделай|заведи|создай|установи)\\s+)?(?:мне\\s+)?(?:(?:подходящий|еще|ещё|и)\\s+)?(?:с\\s+)?будильник(?:ом)?\\s+за\\s+(?:\(num)\\s+)?\(Self.offsetUnit)\\b(?:\\s+до\\s+(?:этого|него|нее|начала|события|старта))?", in: mt.current) {
            cmd.alarmOffset = Self.offsetMinutes(number: m.group(1), unit: m.group(2))
            mt.remove(m.range)
        }
        if allowReminder, let m = Rx.first("(?:\\s*,?\\s*(?:и|а\\s+также|плюс)\\s+)?(?:(?:напомни|напомнить|поставь\\s+напоминание|добавь\\s+напоминание)|(?:с\\s+)?напоминанием)\\s+(?:мне\\s+)?за\\s+(?:\(num)\\s+)?\(Self.offsetUnit)\\b(?:\\s+до\\s+(?:этого|него|нее|начала|события|старта))?", in: mt.current) {
            cmd.reminderOffset = Self.offsetMinutes(number: m.group(1), unit: m.group(2))
            mt.remove(m.range)
        }
        if let m = Rx.first("(?:\\s*,?\\s*(?:но|и)\\s+)?(?:оставь|сохрани|не\\s+трогай|не\\s+удаляй|не\\s+отключай)\\s+будильник\\S*|будильник\\S*\\s+(?:оставь|не\\s+трогай|не\\s+удаляй|не\\s+отключай)", in: mt.current) {
            cmd.keepAlarms = true
            mt.remove(m.range)
        }
    }

    static func offsetMinutes(number: String?, unit: String?) -> Int {
        let n = DateTimeExtractor.number(number) ?? 1
        let u = TextNormalizer.normalize(unit ?? "мин")
        return u.hasPrefix("час") ? n * 60 : n
    }

    /// Упоминание проекта: «в проект YouTube», «к цели «Спорт»», «к проекту» (без названия — из контекста).
    private func extractProjectMention(_ cmd: inout Command, mt: inout MaskedText) {
        let projWord = "(?:проект(?:у|а|е)?|цел(?:ь|и|ью|ям))"
        // В кавычках — где угодно.
        if let m = Rx.first("\\b(?:в|во|к|для|из)\\s+\(projWord)\\s+[«\"“]([^»\"”]+)[»\"”]", in: mt.current) {
            cmd.projectText = TextNormalizer.cleanTitle(mt.original(in: m.groups[1]))
            mt.remove(m.range)
            return
        }
        // «в проект YouTube задачу X»
        if let m = Rx.first("^\\s*(?:в|во|к|для)\\s+\(projWord)\\s+(.+?)\\s+(?:задачу|подзадачу|этап|шаг|дело)\\s+", in: mt.current) {
            cmd.projectText = TextNormalizer.cleanTitle(mt.original(in: m.groups[1]))
            mt.remove(m.range)
            return
        }
        // В начале без названия: «к проекту съёмку первого ролика».
        if let m = Rx.first("^\\s*(?:в|во|к|для)\\s+(?:этот\\s+|эту\\s+|мой\\s+|мою\\s+|моему\\s+|моей\\s+|текущий\\s+|текущему\\s+|текущей\\s+)?\(projWord)\\b", in: mt.current) {
            cmd.projectFromContext = true
            mt.remove(m.range)
            return
        }
        // В конце: «… в проект YouTube», «… к цели».
        if let m = Rx.first("\\s(?:в|во|к|для)\\s+(?:этот\\s+|эту\\s+|мой\\s+|мою\\s+|моему\\s+|моей\\s+)?\(projWord)(?:\\s+(.+?))?\\s*[.!]?\\s*$", in: mt.current) {
            if m.groups.count > 1, m.groups[1].location != NSNotFound {
                let name = TextNormalizer.cleanTitle(mt.original(in: m.groups[1]))
                if !name.isEmpty { cmd.projectText = name } else { cmd.projectFromContext = true }
            } else {
                cmd.projectFromContext = true
            }
            mt.remove(m.range)
            return
        }
        // Указатели контекста: «туда», «к ней».
        if let m = Rx.first("^\\s*\(Self.contextWords)\\b|\\s\(Self.contextWords)\\s*$", in: mt.current) {
            cmd.projectFromContext = true
            mt.remove(m.range)
        }
    }

    // MARK: - Отдельные типы

    private func parseProject(mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var mt = inMT
        var cmd = Command(intent: .createProject, raw: raw)
        for pattern in [
            "[.,;!—–-]?\\s*это\\s+(?:моя\\s+)?(?:главная\\s+|новая\\s+|большая\\s+)?цель\\s*[.!]?",
            "^\\s*(?:моя\\s+)?(?:новая\\s+|главная\\s+)?цель\\s*[:—–-]?",
            "^\\s*(?:хочу\\s+)?(?:поставить\\s+)?цель\\s*[:—–-]?",
            "^\\s*[:—–-]"
        ] {
            if let m = Rx.first(pattern, in: mt.current) { mt.remove(m.range) }
        }
        if let m = Rx.first("^\\s*(?:я\\s+)?(?:хочу|хотел\\s+бы|хотела\\s+бы|планирую|собираюсь|мечтаю)\\s+", in: mt.current) {
            mt.remove(m.range)
        }
        // Срок цели: «к концу месяца», «до 1 марта».
        let schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
        cmd.schedule = schedule
        let title = TextNormalizer.cleanTitle(mt.remainingOriginal)
        cmd.title = title.isEmpty ? nil : title
        return cmd
    }

    private func parseNote(mt inMT: MaskedText, raw: String, isIdea: Bool) -> Command {
        var mt = inMT
        var cmd = Command(intent: .createNote, raw: raw)
        cmd.isIdea = isIdea
        if let m = Rx.first("^\\s*(?:мне\\s+)?(?:идею|идея|мысль|заметку|заметка|в\\s+заметки)\\b", in: mt.current) {
            cmd.isIdea = cmd.isIdea || Rx.test("иде", m.text)
            mt.remove(m.range)
        }
        if let m = Rx.first("^\\s*[,:—–-]?\\s*(?:что|о\\s+том,?\\s+что)?\\s*[,:]?", in: mt.current), m.range.length > 0 {
            mt.remove(m.range)
        }
        let body = TextNormalizer.cleanBody(mt.remainingOriginalLines)
        cmd.body = body
        cmd.title = Self.shortTitle(from: body)
        return cmd
    }

    private func parseReminder(mt inMT: MaskedText, raw: String, now: Date, nounForm: Bool = false) -> Command {
        var mt = inMT
        var cmd = Command(intent: .createReminder, raw: raw)
        extractModifiers(&cmd, mt: &mt, allowAlarm: true, allowReminder: false)
        let num = DateTimeExtractor.num
        // «напомни за 30 минут до съёмки» / «напомни об этом за час».
        if let m = Rx.first("\\bза\\s+(?:\(num)\\s+)?\(Self.offsetUnit)\\b(?:\\s+до\\s+(.+))?$", in: mt.current) {
            cmd.reminderOffset = Self.offsetMinutes(number: m.group(1), unit: m.group(2))
            if m.groups.count > 3, m.groups[3].location != NSNotFound {
                cmd.targetText = cleanTarget(mt.original(in: m.groups[3]))
            }
            mt.remove(m.range)
        }
        cmd.schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
        if let m = Rx.first("^\\s*(?:об\\s+этом|о\\s+ней|о\\s+нем|про\\s+это|про\\s+нее|про\\s+него|об\\s+этой\\s+задаче|про\\s+эту\\s+задачу|это)\\s*$", in: mt.current) {
            mt.remove(m.range)
            cmd.refersToContext = true
        }
        var title = Self.stripLeadingNoise(mt.remainingOriginal)
        if let m = Rx.first("^(?:мне\\s+)?(?:что(?:бы)?\\s+)?(?:надо\\s+|нужно\\s+)?", in: TextNormalizer.normalize(title)), m.range.length > 0 {
            title = (title as NSString).substring(from: m.range.length)
        }
        title = TextNormalizer.cleanTitle(title)
        if cmd.reminderOffset != nil, cmd.targetText == nil, !title.isEmpty {
            // «напомни про съёмку за 30 минут» — сигнал к существующей задаче.
            var t = title
            if let p = Rx.first("^(?:про|о|об)\\s+", in: TextNormalizer.normalize(t)) { t = (t as NSString).substring(from: p.range.length) }
            cmd.targetText = cleanTarget(t)
            title = ""
        }
        if cmd.reminderOffset != nil || cmd.refersToContext || (nounForm && title.isEmpty && !cmd.schedule.isEmpty) {
            if cmd.targetText == nil { cmd.refersToContext = true }
            cmd.intent = .addReminderToTask
        }
        cmd.title = title.isEmpty ? nil : title
        return cmd
    }

    private func parseAlarm(mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var mt = inMT
        var cmd = Command(intent: .createAlarm, raw: raw)
        let num = DateTimeExtractor.num
        if let m = Rx.first("\\bза\\s+(?:\(num)\\s+)?\(Self.offsetUnit)\\b(?:\\s+до\\s+(.+))?", in: mt.current) {
            cmd.alarmOffset = Self.offsetMinutes(number: m.group(1), unit: m.group(2))
            if m.groups.count > 3, m.groups[3].location != NSNotFound {
                let target = mt.original(in: m.groups[3])
                if Rx.test("^\\s*(?:этого|него|нее|неё|этой\\s+задачи|начала|события|старта)\\s*[.!]?\\s*$", TextNormalizer.normalize(target)) {
                    cmd.refersToContext = true
                } else {
                    cmd.targetText = cleanTarget(target)
                }
            } else {
                cmd.refersToContext = true
            }
            mt.remove(m.range)
            return cmd
        }
        cmd.schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
        var label = Self.stripLeadingNoise(mt.remainingOriginal)
        if let m = Rx.first("^(?:меня\\s+)?(?:на|с\\s+подписью|подпись|с\\s+названием)?\\s*[:—–-]?\\s*", in: TextNormalizer.normalize(label)), m.range.length > 0,
           !Rx.test("^на\\s", TextNormalizer.normalize(label)) {
            label = (label as NSString).substring(from: m.range.length)
        }
        label = TextNormalizer.cleanTitle(label)
        cmd.title = label.isEmpty ? nil : label
        return cmd
    }

    private func parseQuery(mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var mt = inMT
        var cmd = Command(intent: .query, raw: raw)
        let norm = mt.current
        let schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
        cmd.schedule = schedule
        let today = DueDate(date: now, hasTime: false, calendar: calendar)
        if let d = schedule.date, d.isSameDay(as: today) {
            cmd.query = .today
        } else if schedule.date != nil {
            cmd.query = .tomorrow
            cmd.resolvedDue = schedule.date
        } else if Rx.test("просроч", norm) {
            cmd.query = .overdue
        } else if Rx.test("(?:выполненн|сделанн|завершенн|законченн|готовые|архив)", norm) && !Rx.test("невыполн|незаверш", norm) {
            cmd.query = .completed
        } else if Rx.test("будильник", norm) {
            cmd.query = .alarms
        } else if Rx.test("напоминани", norm) {
            cmd.query = .reminders
        } else if Rx.test("входящ", norm) {
            cmd.query = .inbox
        } else if Rx.test("заметк|иде[ия]", norm) {
            cmd.query = .notes
            if let m = Rx.first("\\b(?:про|о|об|по)\\s+(.+)$", in: mt.current) {
                cmd.targetText = cleanTarget(mt.original(in: m.groups[1]))
            }
        } else if let m = Rx.first("задач\\S*\\s+(?:по|в|из|для)?\\s*(?:проект\\S*|цел\\S*)\\s+(.+)$", in: mt.current) {
            cmd.query = .projectTasks
            cmd.projectText = cleanTarget(mt.original(in: m.groups[1]))
        } else if Rx.test("цел|проект|прогресс", norm) {
            cmd.query = .projects
            if let m = Rx.first("(?:прогресс|цел\\S*|проект\\S*)\\s+(?:по\\s+)?(?:цели\\s+|проекту\\s+)?(.+)$", in: mt.current) {
                let name = cleanTarget(mt.original(in: m.groups[1]))
                if !name.isEmpty { cmd.projectText = name; cmd.query = .projectTasks }
            }
        } else {
            cmd.query = .openTasks
        }
        return cmd
    }

    /// Поиск существующей сущности: «первую задачу», «эту задачу», «съёмку первого ролика».
    private func parseTarget(_ intent: Intent, mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var mt = inMT
        var cmd = Command(intent: intent, raw: raw)
        extractModifiers(&cmd, mt: &mt, allowAlarm: intent == .reschedule, allowReminder: false)
        // Статусные слова.
        if let m = Rx.first("\\b(?:как\\s+)?(?:выполненн(?:ой|ым|ую|ое|ая)|сделанн(?:ой|ым|ую|ое)|готов(?:ой|ым|ую)|завершенн(?:ой|ым|ую))\\b", in: mt.current) {
            mt.remove(m.range)
        }
        if let m = Rx.first("\\b(отмененн|отменен|завершенн|выполненн|архивн)\\S*", in: mt.current) {
            cmd.targetStatusHint = TextNormalizer.normalize(m.group(1)!)
            mt.remove(m.range)
        }
        if intent == .reschedule || intent == .postpone {
            cmd.schedule = DateTimeExtractor.extract(from: &mt, now: now, calendar: calendar)
            if let m = Rx.first("\\s+на\\s*$", in: mt.current) { mt.remove(m.range) }
        }
        // Тип сущности.
        let kinds: [(String, EntityRef.Kind)] = [
            ("будильник\\S*", .alarm), ("напоминани\\S*", .reminder), ("заметк\\S*|иде[юяи]\\b", .note),
            ("проект\\S*|цел(?:ь|и)\\b", .project), ("подзадач\\S*|задач\\S*|этап\\S*|дело\\b", .task)
        ]
        // Порядковый номер: «первую задачу», «задачу 2», «последнее напоминание».
        let ordinals: [(String, Int)] = [("перв", 1), ("втор", 2), ("трет", 3), ("четверт", 4), ("пят", 5), ("шест", 6), ("седьм", 7), ("последн", -1)]
        if let m = Rx.first("\\b(перв|втор|трет|четверт|пят|шест|седьм|последн)(?:ую|ый|ое|ой|юю|ий|ее|ая|ья|ье|ьей)\\s+(задач\\S*|подзадач\\S*|этап\\S*|напоминани\\S*|будильник\\S*|заметк\\S*|пункт\\S*|дело)", in: mt.current) {
            let stem = TextNormalizer.normalize(m.group(1)!)
            cmd.ordinal = ordinals.first { $0.0 == stem }?.1
            mt.remove(m.range)
        } else if let m = Rx.first("\\b(?:задач\\S*|пункт\\S*|номер|№)\\s*(\\d{1,3})\\b", in: mt.current) {
            cmd.ordinal = Int(m.group(1)!)
            mt.remove(m.range)
        }
        if cmd.ordinal != nil, Rx.test("напоминани", raw.lowercased()) { cmd.targetKind = .reminder }
        if cmd.ordinal != nil, Rx.test("будильник", raw.lowercased()) { cmd.targetKind = .alarm }
        if cmd.ordinal != nil, Rx.test("заметк", raw.lowercased()) { cmd.targetKind = .note }
        // Указатели: «эту задачу», «это», «её».
        if let m = Rx.first("^\\s*(?:эт(?:у|от|о|ого|ой)|ее|её|его|нее|него|последн(?:юю|ий|ее))(?:\\s+(?:задачу|подзадачу|напоминание|будильник|заметку|цель|проект|дело))?\\s*$", in: mt.current) {
            cmd.refersToContext = true
            for (pattern, kind) in kinds where Rx.test(pattern, m.text) { cmd.targetKind = kind; break }
            mt.remove(m.range)
        }
        if cmd.targetKind == nil {
            for (pattern, kind) in kinds {
                if let m = Rx.first("^\\s*(?:\(pattern))(?:\\s+(?:про|о|об|с|на|для))?", in: mt.current) {
                    cmd.targetKind = kind
                    mt.remove(m.range)
                    break
                }
                if let m = Rx.first("\\s(?:\(pattern))\\s*$", in: mt.current) {
                    cmd.targetKind = kind
                    mt.remove(m.range)
                    break
                }
            }
        }
        let target = cleanTarget(mt.remainingOriginal)
        if !target.isEmpty, !cmd.refersToContext {
            cmd.targetText = target
        } else if target.isEmpty, cmd.ordinal == nil, cmd.targetStatusHint == nil {
            cmd.refersToContext = true
        }
        return cmd
    }

    private func parseMove(mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var mt = inMT
        var cmd = Command(intent: .move, raw: raw)
        if let m = Rx.first("^\\s*(?:перемести|переместить|перенеси|перенести|переведи|прикрепи)\\s+", in: mt.current) { mt.remove(m.range) }
        extractProjectMention(&cmd, mt: &mt)
        if let m = Rx.first("^\\s*(?:задачу|подзадачу|заметку|этап)\\s+", in: mt.current) {
            cmd.targetKind = Rx.test("заметк", m.text) ? .note : .task
            mt.remove(m.range)
        }
        let target = cleanTarget(mt.remainingOriginal)
        if target.isEmpty || Rx.test("^(?:эт(?:у|от|о)|ее|её|его)$", TextNormalizer.normalize(target)) {
            cmd.refersToContext = true
        } else {
            cmd.targetText = target
        }
        return cmd
    }

    private func parseRename(mt inMT: MaskedText, raw: String, now: Date) -> Command {
        var cmd = parseTarget(.rename, mt: inMT, raw: raw, now: now)
        let source = cmd.targetText ?? ""
        // «X в Y» / «X на Y»: новое название — после последнего « на » или « в ».
        let ns = source as NSString
        let norm = TextNormalizer.normalize(source) as NSString
        var split = norm.range(of: " на ", options: .backwards)
        if split.location == NSNotFound { split = norm.range(of: " в ", options: .backwards) }
        if split.location != NSNotFound {
            cmd.targetText = cleanTarget(ns.substring(to: split.location))
            cmd.newTitle = TextNormalizer.cleanTitle(ns.substring(from: split.location + split.length))
            if cmd.targetText?.isEmpty == true || Rx.test("^(?:эт(?:у|от|о)|ее|её|его)$", TextNormalizer.normalize(cmd.targetText ?? "")) {
                cmd.targetText = nil
                cmd.refersToContext = true
            } else {
                cmd.refersToContext = false
            }
        } else if let first = source.split(separator: ":").last, source.contains(":") {
            cmd.newTitle = TextNormalizer.cleanTitle(String(first))
            cmd.targetText = nil
            cmd.refersToContext = true
        }
        return cmd
    }

    private func parseLink(mt inMT: MaskedText, raw: String) -> Command {
        var mt = inMT
        var cmd = Command(intent: .link, raw: raw)
        extractProjectMention(&cmd, mt: &mt)
        if let m = Rx.first("^\\s*(?:эту|этот|это)?\\s*(заметку|задачу|идею)\\b", in: mt.current) {
            cmd.targetKind = Rx.test("задач", m.text) ? .task : .note
            if Rx.test("эт", m.text) { cmd.refersToContext = true }
            mt.remove(m.range)
        }
        let target = cleanTarget(mt.remainingOriginal)
        if target.isEmpty { cmd.refersToContext = true } else { cmd.targetText = target }
        return cmd
    }

    private func fillProjectTarget(_ cmd: inout Command, mt: MaskedText) {
        var name = mt.remainingOriginal
        if let m = Rx.first("^\\s*(?:цель|проект|цели|проекта)\\s+", in: TextNormalizer.normalize(name)) {
            name = (name as NSString).substring(from: m.range.length)
        }
        let cleaned = cleanTarget(name)
        if cleaned.isEmpty || Rx.test("^(?:эт(?:у|от|о)|ее|её|его|мою|мой)(?:\\s+(?:цель|проект))?$", TextNormalizer.normalize(cleaned)) {
            cmd.projectFromContext = true
        } else {
            cmd.projectText = cleaned
        }
    }

    private func parseDefault(mt inMT: MaskedText, raw: String, section: AppSection, now: Date, guessNominative: Bool) -> Command {
        var cmd = parseDefaultInner(mt: inMT, raw: raw, section: section, now: now, guessNominative: guessNominative)
        cmd.fallback = !guessNominative
        return cmd
    }

    private func parseDefaultInner(mt inMT: MaskedText, raw: String, section: AppSection, now: Date, guessNominative: Bool) -> Command {
        switch section {
        case .notes:
            return parseNote(mt: inMT, raw: raw, isIdea: false)
        case .inbox:
            var cmd = Command(intent: .createInbox, raw: raw)
            let text = TextNormalizer.cleanBody(inMT.remainingOriginalLines)
            cmd.body = text
            cmd.title = Self.shortTitle(from: text)
            return cmd
        case .reminders:
            return parseReminder(mt: inMT, raw: raw, now: now)
        case .alarms:
            return parseAlarm(mt: inMT, raw: raw, now: now)
        case .projects:
            return parseProject(mt: inMT, raw: raw, now: now)
        case .projectDetail:
            var cmd = Command(intent: .createSubtask, raw: raw)
            cmd.projectFromContext = true
            buildCreation(&cmd, mt: inMT, now: now, guessNominative: guessNominative)
            return cmd
        case .tasks:
            var cmd = Command(intent: .createTask, raw: raw)
            buildCreation(&cmd, mt: inMT, now: now, guessNominative: guessNominative)
            if cmd.projectText != nil { cmd.intent = .createSubtask }
            return cmd
        default:
            var cmd = Command(intent: .createTask, raw: raw)
            buildCreation(&cmd, mt: inMT, now: now, guessNominative: guessNominative)
            if cmd.projectText != nil { cmd.intent = .createSubtask }
            // Без даты, без глагола-действия и длинный текст — во «Входящие».
            if cmd.schedule.isEmpty, cmd.projectText == nil, !cmd.projectFromContext, !guessNominative,
               !Self.looksActionable(cmd.title ?? "") {
                var inbox = Command(intent: .createInbox, raw: raw)
                let text = TextNormalizer.cleanBody(inMT.remainingOriginalLines)
                inbox.body = text
                inbox.title = Self.shortTitle(from: text)
                return inbox
            }
            return cmd
        }
    }

    // MARK: - Помощники текста

    private func stripLeadingFillers(_ mt: inout MaskedText) {
        while let m = Rx.first("^\\s*(?:пожалуйста|слушай|так|окей|ок|хорошо|давай|эй|life\\s*os)[,!.\\s]+", in: mt.current) {
            mt.remove(m.range)
        }
        if let m = Rx.first("[,\\s]+пожалуйста\\s*[.!]?\\s*$", in: mt.current) { mt.remove(m.range) }
    }

    /// Чистит фразу-указатель на существующую сущность.
    func cleanTarget(_ text: String) -> String {
        var t = TextNormalizer.trimPunctuation(TextNormalizer.collapseSpaces(text))
        while let m = Rx.first("^(?:про|о|об|на|с|со|в|во|к|у|мою|мой|мое|моё|задачу|подзадачу|что|как|уже|тот|ту|то|все|всё)\\s+", in: TextNormalizer.normalize(t)) {
            t = (t as NSString).substring(from: m.range.length)
        }
        if let m = Rx.first("\\s+(?:как|на|в|во|к|и|уже)$", in: TextNormalizer.normalize(t)) {
            t = (t as NSString).substring(to: m.range.location)
        }
        return TextNormalizer.trimPunctuation(t)
    }

    static func stripLeadingNoise(_ text: String) -> String {
        var t = TextNormalizer.trimPunctuation(text)
        while let m = Rx.first("^(?:[:—–-]\\s*|что\\s+|чтобы\\s+|мне\\s+нужно\\s+|мне\\s+надо\\s+|нужно\\s+|надо\\s+|о\\s+том,?\\s+что\\s+)", in: TextNormalizer.normalize(t)) {
            t = (t as NSString).substring(from: m.range.length)
        }
        return TextNormalizer.trimPunctuation(t)
    }

    /// Короткое название заметки: первая фраза, без служебных слов, до 7 слов.
    public static func shortTitle(from text: String) -> String {
        var first = text.components(separatedBy: CharacterSet(charactersIn: ".!?\n")).first ?? text
        first = stripLeadingNoise(first)
        if let m = Rx.first("^(?:мне\\s+)?(?:нужно|надо|необходимо|стоит|хочу|хотелось\\s+бы)\\s+", in: TextNormalizer.normalize(first)) {
            first = (first as NSString).substring(from: m.range.length)
        }
        let words = first.split(separator: " ")
        var title = words.prefix(7).joined(separator: " ")
        title = TextNormalizer.trimPunctuation(title)
        if words.count > 7 { title += "…" }
        return TextNormalizer.capitalizeFirst(title)
    }

    /// Фраза похожа на действие: начинается с глагола в инфинитиве или повелительном наклонении.
    static func looksActionable(_ text: String) -> Bool {
        guard let first = TextNormalizer.words(text).first else { return false }
        if first.hasSuffix("ть") || first.hasSuffix("ться") || first.hasSuffix("ти") || first.hasSuffix("чь") { return true }
        let words = TextNormalizer.words(text)
        return words.count <= 4 && !text.contains(".")
    }

    /// Простое приведение первого слова из винительного падежа: «съёмку первого ролика» → «Съёмка первого ролика».
    public static func nominativeGuess(_ text: String) -> String {
        var words = text.split(separator: " ", omittingEmptySubsequences: true).map(String.init)
        guard !words.isEmpty else { return text }
        let vowels = Set("аеёиоуыэюя")
        func convert(_ word: String) -> String? {
            let lower = TextNormalizer.normalize(word)
            if lower.hasSuffix("ть") || lower.hasSuffix("ться") || lower.hasSuffix("ти") || lower.hasSuffix("чь") { return nil }
            guard lower.count >= 4 else { return nil }
            if lower.hasSuffix("ую") { return String(word.dropLast(2)) + "ая" }
            if lower.hasSuffix("юю") { return String(word.dropLast(2)) + "яя" }
            if lower.hasSuffix("ью") { return String(word.dropLast(1)) + "я" }
            if lower.hasSuffix("у"), let prev = lower.dropLast().last, !vowels.contains(prev) {
                return String(word.dropLast(1)) + "а"
            }
            if lower.hasSuffix("ю"), let prev = lower.dropLast().last, !vowels.contains(prev), prev != "ь" {
                return String(word.dropLast(1)) + "я"
            }
            return nil
        }
        if let first = convert(words[0]) {
            let wasAdjective = TextNormalizer.normalize(words[0]).hasSuffix("ую")
            words[0] = first
            if wasAdjective, words.count > 1, let second = convert(words[1]) { words[1] = second }
        }
        return words.joined(separator: " ")
    }
}
