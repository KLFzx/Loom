import LoomCoreAnimation
import XCTest

final class RetirementTests: XCTestCase {
    func testStepsTurnItOnlyWhenNoClockDoes() {
        var retirement = LoomRetirement<Int>()
        _ = retirement.turn(to: 1, now: 1)
        retirement.retire(10)
        XCTAssertEqual(retirement.turnIfStalled(now: 1.05), [])
        XCTAssertEqual(retirement.turnIfStalled(now: 1.2), [])
        XCTAssertEqual(retirement.turnIfStalled(now: 1.25), [])
        XCTAssertEqual(retirement.turnIfStalled(now: 1.4), [10])
        XCTAssertEqual(retirement.turnIfStalled(now: 2), [])
    }
}
