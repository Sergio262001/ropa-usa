import Foundation

@MainActor
final class ApiClient: ObservableObject {
    @Published var baseURLString: String {
        didSet { UserDefaults.standard.set(baseURLString, forKey: "ropa.apiBaseURL") }
    }
    @Published var pendingQueueCount: Int = 0
    @Published var lastError: String?

    private let decoder = JSONDecoder()
    private let encoder = JSONEncoder()

    init() {
        self.baseURLString = UserDefaults.standard.string(forKey: "ropa.apiBaseURL") ?? "http://127.0.0.1:8000"
        self.pendingQueueCount = Self.loadQueue().count
    }

    private var baseURL: URL {
        URL(string: baseURLString.trimmingCharacters(in: .whitespacesAndNewlines))
            ?? URL(string: "http://127.0.0.1:8000")!
    }

    private static var queueFileURL: URL {
        let dir = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first!
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir.appendingPathComponent("offline_scans_queue.json")
    }

    private static func loadQueue() -> [ScanCreatePayload] {
        guard let data = try? Data(contentsOf: queueFileURL),
              let items = try? JSONDecoder().decode([ScanCreatePayload].self, from: data) else {
            return []
        }
        return items
    }

    private static func saveQueue(_ items: [ScanCreatePayload]) {
        if let data = try? JSONEncoder().encode(items) {
            try? data.write(to: queueFileURL, options: .atomic)
        }
    }

    func submitOrQueueScan(_ payload: ScanCreatePayload) async -> Bool {
        do {
            try await postJSON("/scans", body: payload)
            lastError = nil
            return true
        } catch {
            var q = Self.loadQueue()
            q.append(payload)
            Self.saveQueue(q)
            pendingQueueCount = q.count
            lastError = "Sin señal: guardado en cola local para subir luego."
            return false
        }
    }

    func flushOfflineQueue() async {
        let q = Self.loadQueue()
        guard !q.isEmpty else { return }
        var remaining: [ScanCreatePayload] = []
        for item in q {
            do {
                try await postJSON("/scans", body: item)
            } catch {
                remaining.append(item)
            }
        }
        Self.saveQueue(remaining)
        pendingQueueCount = remaining.count
    }

    func fetchScans(status: String? = nil) async throws -> [ScanDTO] {
        let path = status != nil ? "/scans?status=\(status!)" : "/scans"
        let res: ScansResponse = try await getJSON(path)
        return res.scans
    }

    func reviewScan(id: String, payload: ScanReviewPayload) async throws {
        try await postJSON("/scans/\(id)/review", body: payload)
    }

    func fetchCurrentPackage() async throws -> CurrentPackageResponse {
        try await getJSON("/packages/current")
    }

    func createOrder(_ payload: OrderCreatePayload) async throws {
        try await postJSON("/orders", body: payload)
    }

    func shipCurrentPackage() async throws {
        let url = baseURL.appendingPathComponent("packages/current/ship")
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        let (_, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
    }

    private func getJSON<T: Decodable>(_ path: String) async throws -> T {
        let url = URL(string: baseURL.absoluteString + path)!
        let (data, resp) = try await URLSession.shared.data(from: url)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
        return try decoder.decode(T.self, from: data)
    }

    private func postJSON<T: Encodable>(_ path: String, body: T) async throws {
        let url = URL(string: baseURL.absoluteString + path)!
        var req = URLRequest(url: url)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try encoder.encode(body)
        let (_, resp) = try await URLSession.shared.data(for: req)
        guard let http = resp as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
    }
}
