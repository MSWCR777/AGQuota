// swift-tools-version:5.7
import PackageDescription

let package = Package(
    name: "AGQuota",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(name: "AGQuota", path: "Sources/AGQuota")
    ]
)
