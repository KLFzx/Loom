@testable import LoomCore
@testable import LoomUI
import XCTest

final class FieldLimitTests: XCTestCase {
    private func field(_ limit: Int, own: String = "", secret: String = "") -> Element {
        let e = Element(node: 0, kind: .textField)
        e.storedStyle.limit = limit
        e.storedStyle.rawText = own
        e.storedStyle.secretField = secret
        return e
    }

    private func typed(_ head: String, _ tail: String = "", in field: Element) -> LoomFieldLimit {
        LoomFieldLimit(head + tail, in: field, composing: false, caret: head.utf16.count)
    }

    func testALongerTextOfTheDocumentStaysButDoesNotGrow() {
        let long = field(3, own: "abcdef")
        XCTAssertEqual(typed("abcdef", in: long), .keep)
        XCTAssertEqual(typed("abcde", in: long), .keep)
        XCTAssertEqual(typed("abcdefg", in: long), .cut("abcdef", caret: 6))
        XCTAssertEqual(typed("abcd", in: field(3, own: "ab")), .cut("abc", caret: 3))
        XCTAssertEqual(typed("abcdef", in: field(3, own: "abcdef", secret: "pin")), .cut("abc", caret: 3))
    }

    func testNothingIsCutWhileAnInputMethodComposes() {
        var asked: [String] = []
        func composing(_ value: Bool) -> Bool { asked.append("composing"); return value }
        func caret() -> Int { asked.append("caret"); return 5 }
        XCTAssertEqual(LoomFieldLimit("12345", in: field(4), composing: composing(true), caret: caret()), .wait)
        XCTAssertEqual(LoomFieldLimit("12345", in: field(4, own: "abcde"), composing: composing(false), caret: caret()), .keep)
        XCTAssertEqual(asked, ["composing", "composing"])
        XCTAssertEqual(LoomFieldLimit("12345", in: field(4), composing: composing(false), caret: caret()), .cut("1234", caret: 4))
        XCTAssertEqual(asked, ["composing", "composing", "composing", "caret"])
    }
}
