import SwiftUI
import RopaCore

enum UserRole: String, CaseIterable, Identifiable {
    case buyer = "Compradora (Tienda)"
    case admin = "Admin (Aprobación + Anna TX)"
    var id: String { rawValue }
}

@main
struct RopaApp: App {
    @StateObject private var api = ApiClient()
    @AppStorage("ropa.userRole") private var roleRaw = UserRole.buyer.rawValue

    private var role: UserRole {
        get { UserRole(rawValue: roleRaw) ?? .buyer }
        set { roleRaw = newValue.rawValue }
    }

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                VStack(spacing: 0) {
                    Picker("Perfil", selection: $roleRaw) {
                        ForEach(UserRole.allCases) { r in
                            Text(r.rawValue).tag(r.rawValue)
                        }
                    }
                    .pickerStyle(.segmented)
                    .padding(.horizontal)
                    .padding(.vertical, 8)

                    if role == .buyer {
                        TabView {
                            ScannerCameraView(api: api)
                                .tabItem { Label("Escanear", systemImage: "camera.viewfinder") }
                            AnnaTXPackageView(api: api, isAdmin: false)
                                .tabItem { Label("Anna TX", systemImage: "shippingbox") }
                        }
                    } else {
                        TabView {
                            ApprovalTrayView(api: api)
                                .tabItem { Label("Aprobación", systemImage: "checkmark.seal") }
                            AnnaTXPackageView(api: api, isAdmin: true)
                                .tabItem { Label("Anna TX", systemImage: "shippingbox.fill") }
                        }
                    }
                }
                .task {
                    await api.flushOfflineQueue()
                }
            }
        }
    }
}
