@testable import LoomCore
import XCTest

final class FieldStepTests: XCTestCase {
    func testALineBreakIsAddedOnlyToATallFieldThatIsNotSecure() {
        let field = Element(node: 0, kind: .textField)
        func step() -> LoomFieldStep { LoomFieldStep(.submit, in: field, breaksLine: true, empty: false) }
        XCTAssertFalse(LoomFieldStep.takesLines(field))
        XCTAssertEqual(step(), .handled)
        field.storedStyle.lineLimit = 1
        XCTAssertFalse(LoomFieldStep.takesLines(field))
        field.storedStyle.lineLimit = 2
        XCTAssertTrue(LoomFieldStep.takesLines(field))
        XCTAssertEqual(step(), .newline)
        XCTAssertEqual(LoomFieldStep(.submit, in: field, empty: false), .handled)
        field.storedStyle.secure = true
        XCTAssertFalse(LoomFieldStep.takesLines(field))
        XCTAssertEqual(step(), .handled)
        let search = Element(node: 0, kind: .searchField)
        search.storedStyle.lineLimit = 2
        XCTAssertFalse(LoomFieldStep.takesLines(search))
    }
}
