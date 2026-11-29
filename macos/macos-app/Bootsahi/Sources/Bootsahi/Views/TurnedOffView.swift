import AppKit
import SwiftUI

/// The only screen when the organization's policy turns off both modes
/// (DisableMigrate and DisableWriteMedia). It offers nothing but Quit.
struct TurnedOffView: View {
    var body: some View {
        WizardPage(
            symbol: "lock",
            title: ManagedPolicy.appTurnedOffTitle,
            subtitle: ManagedPolicy.appTurnedOffDetail
        ) {
            ManagedNote()
                .frame(maxWidth: 560, alignment: .leading)
        } actions: {
            Button("Quit") { NSApplication.shared.terminate(nil) }
                .primaryAction()
        }
    }
}

/// A quiet line that tells the user an organization manages this app.
struct ManagedNote: View {
    var body: some View {
        Label(ManagedPolicy.managedNote, systemImage: "building.2")
            .font(.caption)
            .foregroundStyle(.secondary)
            .accessibilityElement(children: .combine)
    }
}
