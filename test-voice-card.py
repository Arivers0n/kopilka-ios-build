#!/usr/bin/env python3
"""Exercise the exact embedded policy with the production amount normalizer, not SwiftUI."""
import pathlib
import re
import subprocess
import tempfile

root = pathlib.Path("Koshelek")
overlay = (root / "Views/VoiceOverlay.swift").read_text(encoding="utf-8")
inputs = (root / "Views/InputViews.swift").read_text(encoding="utf-8")
logic = (root / "Logic.swift").read_text(encoding="utf-8")
core = (root / "Core.swift").read_text(encoding="utf-8")


def extract(text, opening, indent=""):
    pattern = rf"(?ms)^{re.escape(opening)}.*?^{re.escape(indent)}}}"
    return re.search(pattern, text)[0]


parsed_item = extract(logic, "struct ParsedItem: Identifiable {")
amount = extract(core, "func parseAmount(")
normalizer = extract(inputs, "    static func normalized(", "    ")
eligibility = extract(overlay, "    @MainActor static func eligibleItem(", "    ")
body = """
@main
enum TestVoiceCard {
    @MainActor static func main() {
        let single = ParsedItem(cat: "food", amount: 250.75, amountText: "250,75", note: "Продукты")
        func reject(_ item: ParsedItem) { precondition(VoiceExpenseDraft.eligibleItem([item]) == nil) }
        precondition(VoiceExpenseDraft.eligibleItem([single])?.amount == 250.75)
        precondition(VoiceExpenseDraft.eligibleItem([single])?.id == single.id)
        precondition(VoiceExpenseDraft.eligibleItem([]) == nil)
        precondition(VoiceExpenseDraft.eligibleItem([
            ParsedItem(amount: 250, amountText: "250", note: "Кофе"),
            ParsedItem(amount: 400, amountText: "400", note: "Такси")
        ]) == nil)
        var item = single; item.on = false; reject(item)
        item = single; item.kind = .debt; reject(item)
        item = single; item.kind = .goal; reject(item)
        item = single; item.kind = .rec; reject(item)
        item = single; item.type = .inc; reject(item)
        item = single; item.type = .tr; reject(item)
        item = single; item.amount = 0; reject(item)
        item = single; item.amount = -.infinity; reject(item)
        item = single; item.amount = .nan; reject(item)
        item = single; item.amountText = "250,76"; reject(item)
        item = single; item.amountText = ""; reject(item)
        item = single; item.amountText = "-250,75"; reject(item)
        item = single; item.date = Calendar.current.date(byAdding: .day, value: -1, to: Date())!; reject(item)
        item = single; item.recID = UUID(); reject(item)
        item = single; item.debtID = UUID(); reject(item)
        item = single; item.goalID = UUID(); reject(item)
        item = single; item.amountText = "250.75"
        precondition(VoiceExpenseDraft.eligibleItem([item])?.amount == 250.75)
        print("Voice confirmation policy: 21 cases passed. No SwiftUI or iPhone coverage.")
    }
}
"""
swift = "\n".join([
    "import Foundation",
    "enum TxKind { case exp, inc, tr }",
    "extension Date { var noon: Date { Calendar.current.date(bySettingHour: 12, minute: 0, second: 0, of: self)! } }",
    parsed_item,
    amount,
    "@MainActor enum ReviewSave {\n" + normalizer + "\n}",
    "enum VoiceExpenseDraft {\n" + eligibility + "\n}",
    body,
])
with tempfile.TemporaryDirectory(prefix="voice-card-policy-") as work:
    src = pathlib.Path(work) / "policy.swift"
    executable = pathlib.Path(work) / "policy"
    src.write_text(swift, encoding="utf-8")
    subprocess.run(["swiftc", "-parse-as-library", str(src), "-o", str(executable)], check=True)
    subprocess.run([str(executable)], check=True)
