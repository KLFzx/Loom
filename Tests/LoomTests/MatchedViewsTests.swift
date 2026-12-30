import Foundation
import XCTest
@testable import LoomCore

final class MatchedViewsTests: XCTestCase {
    private func element(_ id: String) -> Element {
        let e = Element(node: 0, kind: .rect)
        e.storedStyle.matchedGeometry = id
        return e
    }

    private let root = Element(node: 0, kind: .zstack)

    func testALeftViewPairsOnceWithItsID() {
        let old = element("m")
        old.parent = root
        var views = LoomMatchedViews<CGRect>()
        views.begin(root, leaving: false)
        views.note(old, CGRect(x: 1, y: 2, width: 3, height: 4))
        old.parent = nil
        views.begin(root, leaving: false)
        XCTAssertFalse(views.isEmpty)
        XCTAssertEqual(views.take("m"), CGRect(x: 1, y: 2, width: 3, height: 4))
        XCTAssertTrue(views.isTaken(old))
        XCTAssertNil(views.take("m"))
    }

    func testAnAttachedViewIsNotALeftSource() {
        let attached = element("m")
        attached.parent = root
        var views = LoomMatchedViews<CGRect>()
        views.begin(root, leaving: false)
        views.note(attached, CGRect(x: 1, y: 2, width: 3, height: 4))
        views.begin(root, leaving: false)
        XCTAssertNil(views.take("m"))
        XCTAssertFalse(views.isTaken(attached))
    }

    func testOnlyTheLastViewWithTheSameIDIsTaken() {
        let first = element("m"), second = element("m")
        first.parent = root
        second.parent = root
        var views = LoomMatchedViews<CGRect>()
        views.begin(root, leaving: false)
        views.note(first, CGRect(x: 1, y: 1, width: 1, height: 1))
        views.note(second, CGRect(x: 2, y: 2, width: 2, height: 2))
        first.parent = nil
        second.parent = nil
        views.begin(root, leaving: false)
        XCTAssertEqual(views.take("m"), CGRect(x: 2, y: 2, width: 2, height: 2))
        XCTAssertNil(views.take("m"))
        XCTAssertFalse(views.isTaken(first))
    }

    func testAnEmptyIDIsNeverTakenAndLeavingKeepsTakenViews() {
        let unnamed = element(""), old = element("m")
        unnamed.parent = root
        old.parent = root
        var views = LoomMatchedViews<CGRect>()
        views.begin(root, leaving: false)
        views.note(unnamed, .zero)
        views.note(old, CGRect(x: 1, y: 2, width: 3, height: 4))
        unnamed.parent = nil
        old.parent = nil
        views.begin(root, leaving: false)
        XCTAssertNil(views.take(""))
        XCTAssertEqual(views.take("m"), CGRect(x: 1, y: 2, width: 3, height: 4))
        XCTAssertTrue(views.isTaken(old))
        views.begin(root, leaving: true)
        XCTAssertTrue(views.isTaken(old))
        views.begin(root, leaving: false)
        XCTAssertFalse(views.isTaken(old))
    }

    func testCollectedLeftViewsSkipEmptyIDsAndClear() {
        let first = element("m"), second = element("m"), unnamed = element("")
        var views = LoomMatchedViews<CGRect>()
        views.addLeft(first, CGRect(x: 1, y: 1, width: 1, height: 1))
        views.addLeft(unnamed, CGRect(x: 3, y: 3, width: 3, height: 3))
        views.addLeft(second, CGRect(x: 2, y: 2, width: 2, height: 2))
        XCTAssertFalse(views.isEmpty)
        XCTAssertEqual(views.take("m"), CGRect(x: 2, y: 2, width: 2, height: 2))
        XCTAssertNil(views.take("m"))
        XCTAssertNil(views.take(""))
        views.clear()
        XCTAssertTrue(views.isEmpty)
    }
}
