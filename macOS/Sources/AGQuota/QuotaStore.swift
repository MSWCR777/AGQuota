import Foundation
import Combine

// MARK: - `agy usage --json` schema

struct UsageResponse: Decodable {
    let status: String?
    let response: String?
    let command: Command?

    struct Command: Decodable {
        let name: String?
        let data: DataObj?
    }
    struct DataObj: Decodable {
        let groups: [Group]?
    }
    struct Group: Decodable {
        let name: String?
        let description: String?
        let buckets: [Bucket]?
    }
    struct Bucket: Decodable {
        let id: String?
        let name: String?
        let description: String?
        let window: String?
        let remaining_fraction: Double?
        let reset_time: String?
    }
}

// MARK: - App model

struct QuotaBucket {
    var remaining: Double          // 0...1
    var resetAt: Date?             // nil / epoch => 未开始计时
    var note: String = ""
}

struct QuotaGroup: Identifiable {
    var id: String { name }
    var name: String
    var models: String = ""
    var fiveHour: QuotaBucket?
    var weekly: QuotaBucket?

    var shortName: String {
        let lower = name.lowercased()
        if lower.contains("gemini") { return "Gemini" }
        if lower.contains("claude") || lower.contains("gpt") { return "Claude & GPT" }
        return name
    }
}

enum ConnState: Equatable {
    case loading
    case live
    case demo(String)
    case error(String)
}

// MARK: - CLI client

enum AgyClient {
    private static var cachedPath: String?

    static func locate() -> String? {
        if let p = cachedPath, FileManager.default.isExecutableFile(atPath: p) { return p }
        let home = NSHomeDirectory()
        var candidates: [String] = []
        if let env = ProcessInfo.processInfo.environment["AGY_PATH"] { candidates.append(env) }
        candidates += ["\(home)/.local/bin/agy", "/opt/homebrew/bin/agy", "/usr/local/bin/agy"]
        for c in candidates where FileManager.default.isExecutableFile(atPath: c) {
            cachedPath = c; return c
        }
        // Ask the user's login shell
        if let r = run("/bin/zsh", ["-lc", "command -v agy"], timeout: 8),
           r.code == 0,
           let s = String(data: r.out, encoding: .utf8)?.trimmingCharacters(in: .whitespacesAndNewlines),
           !s.isEmpty, FileManager.default.isExecutableFile(atPath: s) {
            cachedPath = s; return s
        }
        return nil
    }

    static func run(_ exe: String, _ args: [String], timeout: TimeInterval) -> (code: Int32, out: Data, err: Data)? {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: exe)
        p.arguments = args
        var env = ProcessInfo.processInfo.environment
        let home = NSHomeDirectory()
        env["PATH"] = "\(home)/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:" + (env["PATH"] ?? "")
        env["NO_COLOR"] = "1"
        p.environment = env
        let outPipe = Pipe(), errPipe = Pipe()
        p.standardOutput = outPipe
        p.standardError = errPipe
        p.standardInput = FileHandle.nullDevice

        var out = Data(), err = Data()
        let g = DispatchGroup()
        do { try p.run() } catch { return nil }
        g.enter(); DispatchQueue.global().async { out = outPipe.fileHandleForReading.readDataToEndOfFile(); g.leave() }
        g.enter(); DispatchQueue.global().async { err = errPipe.fileHandleForReading.readDataToEndOfFile(); g.leave() }
        if g.wait(timeout: .now() + timeout) == .timedOut {
            p.terminate()
            return (-1, out, "timeout".data(using: .utf8)!)
        }
        p.waitUntilExit()
        return (p.terminationStatus, out, err)
    }

    enum FetchError: Error { case notFound, failed(String) }

    static func fetch() -> Result<[QuotaGroup], FetchError> {
        guard let agy = locate() else { return .failure(.notFound) }
        guard let r = run(agy, ["usage", "--json"], timeout: 45) else {
            return .failure(.failed("无法启动 agy"))
        }
        let raw = r.out
        guard let start = raw.firstIndex(of: UInt8(ascii: "{")) else {
            let msg = String(data: r.err.isEmpty ? r.out : r.err, encoding: .utf8)?
                .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
            return .failure(.failed(msg.isEmpty ? "agy 无输出 (code \(r.code))" : String(msg.prefix(80))))
        }
        do {
            let resp = try JSONDecoder().decode(UsageResponse.self, from: raw[start...])
            let groups = (resp.command?.data?.groups ?? []).map(convert)
            if groups.isEmpty {
                return .failure(.failed(String((resp.response ?? resp.status ?? "无额度数据").prefix(80))))
            }
            return .success(groups)
        } catch {
            return .failure(.failed("解析失败: \(error.localizedDescription)"))
        }
    }

    private static func parseDate(_ s: String?) -> Date? {
        guard let s else { return nil }
        let f1 = ISO8601DateFormatter()
        f1.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        let f2 = ISO8601DateFormatter()
        guard let d = f1.date(from: s) ?? f2.date(from: s) else { return nil }
        return d.timeIntervalSince1970 < 86_400 ? nil : d
    }

    private static func convert(_ g: UsageResponse.Group) -> QuotaGroup {
        var q = QuotaGroup(name: g.name ?? "Models")
        if let d = g.description, let r = d.range(of: ":") {
            q.models = d[r.upperBound...].trimmingCharacters(in: .whitespaces)
        } else {
            q.models = g.description ?? ""
        }
        for b in g.buckets ?? [] {
            let key = "\(b.window ?? "") \(b.id ?? "") \(b.name ?? "")".lowercased()
            let bucket = QuotaBucket(remaining: max(0, min(1, b.remaining_fraction ?? 0)),
                                     resetAt: parseDate(b.reset_time),
                                     note: b.description ?? "")
            if key.contains("5h") || key.contains("five") || key.contains("hour") {
                q.fiveHour = bucket
            } else if key.contains("week") || key.contains("7d") {
                q.weekly = bucket
            }
        }
        return q
    }

    static func demo() -> [QuotaGroup] {
        let now = Date()
        return [
            QuotaGroup(name: "Gemini Models",
                       fiveHour: QuotaBucket(remaining: 1.0, resetAt: now.addingTimeInterval(4 * 3600 + 58 * 60)),
                       weekly: QuotaBucket(remaining: 0.54, resetAt: now.addingTimeInterval(5 * 86400 + 16 * 3600))),
            QuotaGroup(name: "Claude and GPT models",
                       fiveHour: QuotaBucket(remaining: 0.72, resetAt: now.addingTimeInterval(2 * 3600 + 13 * 60)),
                       weekly: QuotaBucket(remaining: 0.85, resetAt: now.addingTimeInterval(3 * 86400 + 2 * 3600)))
        ]
    }
}

// MARK: - Store

final class QuotaStore: ObservableObject {
    static let refreshInterval: TimeInterval = 45

    @Published var groups: [QuotaGroup] = []
    @Published var selected: Int = UserDefaults.standard.integer(forKey: "selectedGroup") {
        didSet { UserDefaults.standard.set(selected, forKey: "selectedGroup") }
    }
    @Published var state: ConnState = .loading
    @Published var lastUpdated: Date?
    @Published var refreshing = false
    /// True while the island is visible; background polling pauses otherwise.
    var active = true

    func refreshIfStale() {
        if let t = lastUpdated, Date().timeIntervalSince(t) < Self.refreshInterval { return }
        refresh()
    }

    private var timer: Timer?

    var current: QuotaGroup? {
        guard !groups.isEmpty else { return nil }
        return groups[min(max(selected, 0), groups.count - 1)]
    }

    func start() {
        refresh()
        timer = Timer.scheduledTimer(withTimeInterval: Self.refreshInterval, repeats: true) { [weak self] _ in
            guard let self, self.active else { return }
            self.refresh()
        }
    }

    func refresh() {
        guard !refreshing else { return }
        refreshing = true
        DispatchQueue.global(qos: .utility).async {
            let result = AgyClient.fetch()
            DispatchQueue.main.async {
                self.refreshing = false
                switch result {
                case .success(let g):
                    self.groups = g
                    self.state = .live
                    self.lastUpdated = Date()
                case .failure(.notFound):
                    self.groups = AgyClient.demo()
                    self.state = .demo("未找到 agy CLI · 演示数据")
                    self.lastUpdated = Date()
                case .failure(.failed(let msg)):
                    if self.groups.isEmpty { self.groups = AgyClient.demo() }
                    self.state = .error(msg)
                }
            }
        }
    }
}
