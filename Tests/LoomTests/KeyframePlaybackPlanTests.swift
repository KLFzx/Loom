import LoomCoreAnimation
import XCTest

final class KeyframePlaybackPlanTests: XCTestCase {
    func testFirstMirroredTargetClaimsCompletionAndNilLayersAreSkipped() {
        var events: [String] = []
        var captured: (() -> Void)?
        let targets: [LoomKeyframePlaybackTarget<String>] = [
            .play("nilLayer", on: nil),
            .play("first", on: "layer1", flippedParent: false),
            .hold("second", on: "layer2")
        ]
        let played = LoomKeyframePlaybackPlan.play(
            targets: targets,
            completion: { events.append("done") },
            handleEvent: {
                events.append("handle")
                return true
            },
            mirror: { target, layer, completion in
                events.append("mirror:\(target.carrier):\(layer):\(target.flippedParent):\(target.holdsLastFrame):\(completion != nil)")
                if completion != nil { captured = completion }
                return true
            },
            forgetMirrors: { events.append("forget") }
        )
        XCTAssertTrue(played)
        XCTAssertEqual(events, [
            "handle",
            "mirror:first:layer1:false:false:true",
            "mirror:second:layer2:true:true:false",
            "forget"
        ])
        captured?()
        XCTAssertEqual(events.last, "done")
    }
}
