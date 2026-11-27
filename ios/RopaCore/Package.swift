// swift-tools-version:5.9
import PackageDescription
let package = Package(
    name: "RopaCore",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "RopaCore", targets: ["RopaCore"])],
    targets: [
        .target(name: "RopaCore"),
        // Verificación ejecutable sin Xcode: `swift run RopaCoreCheck ../../fixtures/casos.json`
        .executableTarget(name: "RopaCoreCheck", dependencies: ["RopaCore"]),
    ]
)
