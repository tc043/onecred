"""Version D, the final one: version A's code, plus checked English translations of the Malay descriptions."""

import json

from system.facts import ROOT, load_companies
from system.template import write


def main() -> None:
    english = json.loads((ROOT / "system" / "translations.json").read_text(encoding="utf-8"))
    rows = []
    for number, company in load_companies().items():
        p = company["profile"]
        before = f"{p['companyName']}, {p['state']}. {p['natureOfBusiness']}."
        # Many companies are registered in one state and work in another, so say which one this is.
        after = f"{p['companyName']} {english.get(p['natureOfBusiness'], p['natureOfBusiness'])}. Registered in {p['state']}."
        summary = write(company)
        if before not in summary:
            raise SystemExit(f"{number}: the opening line has changed, so update final.py")
        rows.append({"registrationNumber": number, "summary": summary.replace(before, after)})
    path = ROOT / "summaries" / "d-final.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Wrote {len(rows)} summaries to {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
