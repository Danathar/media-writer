import Foundation
import MediaWriterCore
import XCTest
@testable import Bootsahi

/// The mode chooser's gate and where bluefin-media-writer:// links go.
///
/// The writer behind these is real (MediaWriterCore's FlowController on the
/// fake helper); nothing here waits for it, because a link only selects a
/// target and never starts a job.
@MainActor
final class AppModeModelTests: XCTestCase {
    private let link = URL(string: "bluefin-media-writer://build?target=yellowfin%3Akde%3Alinux%2Famd64")!

    private func makeWriter() throws -> FlowController {
        FlowController(
            client: Fixture.client(),
            writeMode: .eventsFile,
            stagingDirectory: try Fixture.temporaryDirectory())
    }

    private let listed = SupportedModel(
        model: "MacBookAir10,1", name: "MacBook Air (M1, 2020)",
        product: "J313AP", soc: "T8103", caution: "Read this.")

    // MARK: The install choice keeps the hardware gate

    func testAnUnlistedMacCannotEnterTheInstall() {
        let app = AppModeModel(screen: .chooser)
        let refused = HardwareGate.Status.unsupported(model: "Mac15,3", reason: "not listed")
        XCTAssertFalse(app.chooseInstall(gate: refused, acknowledged: true))
        XCTAssertEqual(app.screen, .chooser)
        // …and can still write a USB installer.
        app.chooseWrite()
        XCTAssertEqual(app.screen, .write)
    }

    func testAListedMacNeedsTheCautionAcknowledged() {
        let app = AppModeModel(screen: .chooser)
        XCTAssertFalse(app.chooseInstall(gate: .supported(listed), acknowledged: false))
        XCTAssertEqual(app.screen, .chooser)
        XCTAssertTrue(app.chooseInstall(gate: .supported(listed), acknowledged: true))
        XCTAssertEqual(app.screen, .install)
    }

    func testWelcomeLeadsToTheChooserAndBack() {
        let app = AppModeModel()
        XCTAssertEqual(app.screen, .welcome)
        app.chooseWrite()
        XCTAssertEqual(app.screen, .welcome, "no mode is chosen from the welcome screen")
        app.continueFromWelcome()
        XCTAssertEqual(app.screen, .chooser)
        app.backToWelcome()
        XCTAssertEqual(app.screen, .welcome)
    }

    // MARK: Links

    func testALinkOpensTheWriterOnItsTargetWithoutStartingAJob() throws {
        let writer = try makeWriter()
        let app = AppModeModel()
        app.open(link: link, writer: writer, installStep: .welcome)
        XCTAssertEqual(app.screen, .write)
        XCTAssertNil(app.linkRefusal)
        // The catalog is not loaded yet: the link waits for it, on step 1.
        XCTAssertEqual(writer.state.pendingLink, LaunchLink.Link(target: "yellowfin:kde:linux/amd64"))
        XCTAssertEqual(writer.state.step, .choose)
        XCTAssertNil(writer.state.job)
    }

    func testAMalformedLinkChangesNothing() throws {
        let writer = try makeWriter()
        let app = AppModeModel(screen: .chooser)
        app.open(link: URL(string: "bluefin-media-writer://build?target=not-a-target")!,
                 writer: writer, installStep: .welcome)
        XCTAssertEqual(app.screen, .chooser)
        XCTAssertEqual(app.linkRefusal, Strings.linkInvalid)
        XCTAssertNil(writer.state.pendingLink)
    }

    /// A link must never pull the window away from an install that is
    /// repartitioning the disk or waiting for the recoveryOS step.
    func testALinkNeverInterruptsABusyInstall() throws {
        for step: InstallFlowViewModel.Step in [.diskSlider, .installing, .recoveryWalkthrough] {
            let writer = try makeWriter()
            let app = AppModeModel(screen: .install)
            app.open(link: link, writer: writer, installStep: step)
            XCTAssertEqual(app.screen, .install, "\(step)")
            XCTAssertEqual(app.linkRefusal, Strings.linkBusyInstall, "\(step)")
            XCTAssertNil(writer.state.pendingLink, "\(step)")
        }
    }

    func testALinkMayLeaveAnInstallThatHasNotStarted() throws {
        for step: InstallFlowViewModel.Step in [.catalog, .options, .done, .failed("x")] {
            let writer = try makeWriter()
            let app = AppModeModel(screen: .install)
            app.open(link: link, writer: writer, installStep: step)
            XCTAssertEqual(app.screen, .write, "\(step)")
            XCTAssertNil(app.linkRefusal, "\(step)")
        }
    }

    func testTargetArgumentIsCheckedLikeALink() throws {
        let writer = try makeWriter()
        let app = AppModeModel()
        app.open(targetArgument: "", writer: writer, installStep: .welcome)
        XCTAssertEqual(app.screen, .welcome)
        XCTAssertEqual(app.linkRefusal, Strings.linkInvalid)
        app.linkRefusal = nil
        app.open(targetArgument: "yellowfin:kde:linux/amd64", writer: writer, installStep: .welcome)
        XCTAssertEqual(app.screen, .write)
        XCTAssertEqual(writer.state.pendingLink, LaunchLink.Link(target: "yellowfin:kde:linux/amd64"))
    }

    func testLaunchOptionsParseTarget() {
        let options = LaunchOptions.parse(["Bootsahi", "-NSDocumentRevisionsDebugMode", "YES",
                                           "--target", "yellowfin:kde:linux/amd64"])
        XCTAssertEqual(options.target, "yellowfin:kde:linux/amd64")
        XCTAssertNil(options.fakeHelper)
        XCTAssertEqual(LaunchOptions.parse(["Bootsahi", "--target"]).target, "",
                       "a --target without a value is refused, not ignored")
    }
}
