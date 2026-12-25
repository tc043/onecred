"""Merge the two blind label sets into the answer key, writing down every change and who decided it."""

import json
from pathlib import Path

LABELS = Path(__file__).resolve().parent

# registration number -> (changed fields, why)
CHANGES = {
    "SYN-001969": ({}, "Verdict stays 'nothing'. Gemini's only point is a small settled case, which the rubric leaves out."),
    "SYN-000217": ({}, "Verdict stays 'small'. My rule: an older audit problem followed by clean accounts is a brief mention."),
    "SYN-001569": ({}, "Verdict stays 'small'. Same rule as SYN-000217."),
    "SYN-000511": ({"verdict": "serious", "brief": [],
                    "must": ["Sales down 33% in two years and profit almost gone, RM4k from RM45k"]},
                   "Claude said small, Gemini said serious. My call: main warning."),
    "SYN-000397": ({"must": [
        "Tenancy judgment of RM721,100, more than its RM633,147 cash",
        "RM7.43m debt claim filed in November 2025 and since settled, about three times its equity; "
        "the terms are not in the record"]}, "Both flagged it. Reworded: the record gives filing dates only."),
    "SYN-000640": ({"brief": [
        "Won a judgment on a RM2.51m claim filed in 2021, over twice its yearly sales; the record does not say if it was paid"]},
        "Reworded: the record gives filing dates only."),
    "SYN-000545": ({"add": "Two directors holding 85% between them were appointed only in April and May 2025"},
                   "Gemini noticed the new directors; Claude missed them."),
    "SYN-001560": ({"add": "Two directors holding 70% between them were appointed only in May and June 2025"},
                   "Gemini noticed the new directors; Claude missed them."),
}


def load(name: str) -> list[dict]:
    return json.loads((LABELS / name).read_text(encoding="utf-8"))


def main() -> None:
    claude, gemini = load("claude.json"), {g["registrationNumber"]: g for g in load("gemini.json")}
    split = {s["registrationNumber"]: s["split"] for s in load("sample.json")}
    key = []
    for c in claude:
        number = c["registrationNumber"]
        row = c | {"split": split[number], "claudeVerdict": c["verdict"], "geminiVerdict": gemini[number]["verdict"]}
        change, why = CHANGES.get(number, ({}, ""))
        row |= {k: v for k, v in change.items() if k != "add"}
        if "add" in change:
            row["brief"] = [*row["brief"], change["add"]]
        key.append(row | {"note": why})
    (LABELS / "answer_key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    same = sum(r["claudeVerdict"] == r["geminiVerdict"] for r in key)
    print(f"Same verdict on {same} of {len(key)}. Undecided: {[r['registrationNumber'] for r in key if not r['verdict']]}")


if __name__ == "__main__":
    main()
