import Foundation

/// Локальное хранилище (Local First): одна база в JSON, атомарная запись, ежедневные резервные копии,
/// восстановление из последней исправной копии при повреждении файла.
public final class JSONStore {
    public let directory: URL
    public var databaseURL: URL { directory.appendingPathComponent("database.json") }
    public var backupsDirectory: URL { directory.appendingPathComponent("Backups", isDirectory: true) }
    public static let backupsToKeep = 14

    private let fileManager = FileManager.default

    public init(directory: URL) {
        self.directory = directory
    }

    public static func encoder() -> JSONEncoder {
        let e = JSONEncoder()
        e.dateEncodingStrategy = .iso8601
        e.outputFormatting = [.sortedKeys]
        return e
    }

    public static func decoder() -> JSONDecoder {
        let d = JSONDecoder()
        d.dateDecodingStrategy = .iso8601
        return d
    }

    public enum LoadOutcome: Equatable {
        case fresh
        case loaded
        /// Основной файл повреждён — загружена резервная копия.
        case restoredFromBackup(String)
    }

    public func load() throws -> (LifeDatabase, LoadOutcome) {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        guard fileManager.fileExists(atPath: databaseURL.path) else { return (LifeDatabase(), .fresh) }
        do {
            let db = try decode(Data(contentsOf: databaseURL))
            return (db, .loaded)
        } catch {
            for backup in try backups() {
                if let data = try? Data(contentsOf: backup), let db = try? decode(data) {
                    let damaged = directory.appendingPathComponent("database-damaged-\(Int(Date().timeIntervalSince1970)).json")
                    try? fileManager.moveItem(at: databaseURL, to: damaged)
                    return (db, .restoredFromBackup(backup.lastPathComponent))
                }
            }
            throw error
        }
    }

    public func decode(_ data: Data) throws -> LifeDatabase {
        let db = try Self.decoder().decode(LifeDatabase.self, from: data)
        guard db.schemaVersion <= LifeDatabase.currentSchemaVersion else {
            throw StoreError.newerSchema(db.schemaVersion)
        }
        return db
    }

    public func encode(_ db: LifeDatabase) throws -> Data {
        try Self.encoder().encode(db)
    }

    /// Атомарная запись: файл никогда не остаётся наполовину записанным.
    public func save(_ db: LifeDatabase, now: Date = Date()) throws {
        try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
        let data = try encode(db)
        try data.write(to: databaseURL, options: [.atomic])
        try makeDailyBackupIfNeeded(data: data, now: now)
    }

    func makeDailyBackupIfNeeded(data: Data, now: Date) throws {
        try fileManager.createDirectory(at: backupsDirectory, withIntermediateDirectories: true)
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd"
        let url = backupsDirectory.appendingPathComponent("lifeos-\(f.string(from: now)).json")
        if !fileManager.fileExists(atPath: url.path) {
            try data.write(to: url, options: [.atomic])
        }
        let all = try backups()
        for old in all.dropFirst(Self.backupsToKeep) { try? fileManager.removeItem(at: old) }
    }

    /// Резервные копии, новые первыми.
    public func backups() throws -> [URL] {
        guard fileManager.fileExists(atPath: backupsDirectory.path) else { return [] }
        return try fileManager.contentsOfDirectory(at: backupsDirectory, includingPropertiesForKeys: nil)
            .filter { $0.pathExtension == "json" }
            .sorted { $0.lastPathComponent > $1.lastPathComponent }
    }

    /// Файл для экспорта (через «Поделиться»).
    public func exportBackup(_ db: LifeDatabase, now: Date = Date()) throws -> URL {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.dateFormat = "yyyy-MM-dd-HHmm"
        let url = fileManager.temporaryDirectory.appendingPathComponent("LifeOS-backup-\(f.string(from: now)).json")
        let e = Self.encoder()
        e.outputFormatting = [.sortedKeys, .prettyPrinted]
        try e.encode(db).write(to: url, options: [.atomic])
        return url
    }

    public func importBackup(from url: URL) throws -> LifeDatabase {
        try decode(Data(contentsOf: url))
    }

    public enum StoreError: LocalizedError {
        case newerSchema(Int)

        public var errorDescription: String? {
            switch self {
            case .newerSchema(let v): return "Файл создан более новой версией приложения (схема \(v))."
            }
        }
    }
}
