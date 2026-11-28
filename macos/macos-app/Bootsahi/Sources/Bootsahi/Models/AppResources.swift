import Foundation

/// The app's bundled data files (`catalog.json`, `supported-models.json`).
///
/// In the packaged app, `scripts/build-app.sh` copies them into
/// `Contents/Resources`, where `Bundle.main` finds them. Under `swift run` and
/// `swift test` they live in SwiftPM's resource bundle (`Bundle.module`).
///
/// The packaged app must never touch `Bundle.module`: the accessor `swift
/// build` generates looks for its bundle at the root of the .app (where
/// codesign refuses unsealed content) or at an absolute path on the build
/// machine, and calls `fatalError` when neither exists. A missing file in the
/// .app is nil here, which every caller already treats as "refuse".
enum AppResources {
    static func url(forResource name: String, withExtension ext: String) -> URL? {
        if let url = Bundle.main.url(forResource: name, withExtension: ext) {
            return url
        }
        guard Bundle.main.bundleURL.pathExtension != "app" else { return nil }
        return Bundle.module.url(forResource: name, withExtension: ext)
    }
}
