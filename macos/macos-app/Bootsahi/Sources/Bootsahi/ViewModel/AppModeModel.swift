import Foundation
import MediaWriterCore

/// Which half of TunaOS Media Writer is on screen: the welcome page, the mode
/// chooser, the Mac install (InstallFlowViewModel, unchanged) or the USB
/// installer writer (MediaWriterCore's FlowController).
///
/// The two flows keep their own state; this only decides which one the
/// window shows, and routes tunaos-media-writer:// links into the writer.
@MainActor
final class AppModeModel: ObservableObject {
    enum Screen: Equatable {
        case welcome
        case chooser
        case install
        case write
    }

    @Published private(set) var screen: Screen
    /// A link the app refused before it reached the writer. Shown as an
    /// alert on any screen; the writer shows its own refusals.
    @Published var linkRefusal: String?

    init(screen: Screen = .welcome) {
        self.screen = screen
    }

    func continueFromWelcome() {
        guard screen == .welcome else { return }
        screen = .chooser
    }

    func backToWelcome() {
        guard screen == .chooser else { return }
        screen = .welcome
    }

    /// Enters the Mac install, only through the same gate the welcome screen
    /// used to apply: a listed Apple Silicon model whose caution the user
    /// acknowledged. Returns whether the install flow is now showing.
    @discardableResult
    func chooseInstall(gate: HardwareGate.Status, acknowledged: Bool) -> Bool {
        guard screen == .chooser, HardwareGate.canContinue(gate, acknowledged: acknowledged) else {
            return false
        }
        screen = .install
        return true
    }

    /// The writer needs no gate: it runs on any Mac this app runs on.
    func chooseWrite() {
        guard screen == .chooser else { return }
        screen = .write
    }

    /// Back from the writer's first step. Never while a job runs or a drive
    /// is being chosen: those steps have their own Back.
    func leaveWrite(writer: FlowController) {
        guard screen == .write, writer.state.step == .choose else { return }
        screen = .chooser
    }

    /// Steps of the Mac install a link must not interrupt: the backend is
    /// repartitioning, or the user still has to finish in recoveryOS.
    nonisolated static func installIsBusy(_ step: InstallFlowViewModel.Step) -> Bool {
        switch step {
        case .diskSlider, .installing, .recoveryWalkthrough:
            return true
        case .welcome, .catalog, .options, .done, .failed:
            return false
        }
    }

    /// A tunaos-media-writer:// link (helper/PROTOCOL.md "Opening the app on
    /// a target"). A well-formed link switches to the writer, which selects
    /// the target and waits on the USB-stick step; it never starts a write.
    /// A malformed link changes nothing, and neither does any link while the
    /// Mac install is busy.
    func open(link url: URL, writer: FlowController, installStep: InstallFlowViewModel.Step) {
        guard let link = try? LaunchLink.parse(url) else {
            linkRefusal = Strings.linkInvalid
            return
        }
        route(link, writer: writer, installStep: installStep)
    }

    /// The `--target ID` launch argument, handled exactly like a link.
    func open(targetArgument value: String, writer: FlowController, installStep: InstallFlowViewModel.Step) {
        guard let id = try? LaunchLink.targetID(value) else {
            linkRefusal = Strings.linkInvalid
            return
        }
        route(LaunchLink.Link(target: id), writer: writer, installStep: installStep)
    }

    private func route(_ link: LaunchLink.Link, writer: FlowController, installStep: InstallFlowViewModel.Step) {
        if screen == .install, Self.installIsBusy(installStep) {
            linkRefusal = Strings.linkBusyInstall
            return
        }
        screen = .write
        // The writer refuses on its own (with its alert) a target its catalog
        // does not offer, and any link while its build or write runs.
        writer.open(link)
    }
}
