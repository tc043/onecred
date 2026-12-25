"""Pick the 24 companies to label by hand, and split them into a tuning half and a final-score half.

Don't read sample.json's "why" before labelling: it would tell you what to look for.
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20251231

# Already discussed while writing the rubric, so they can only be used for tuning.
DISCUSSED = ["SYN-001389", "SYN-000217", "SYN-000165", "SYN-000545", "SYN-001212", "SYN-000640"]

# group -> (how many for tuning, how many for the final score)
QUOTA = {"court case": (0, 3), "past audit problem": (0, 1), "loss": (2, 3), "no financials": (1, 1),
         "missing year": (0, 1), "quiet": (3, 3)}


def group(company: dict) -> str:
    """The most serious thing in the record, in a rough order. Only used to get a varied sample."""
    years = company["financials"]["years"]
    live = [c for c in company["litigation"]["cases"]
            if c["role"] == "defendant" and c["status"] in ("Pending", "Judgment entered")]
    if live or company["profile"]["status"] != "Active":
        return "court case"
    if not years:
        return "no financials"
    if any(y["audit"]["opinion"] != "Unqualified" for y in years):
        return "past audit problem"
    if years[-1]["statements"]["profitAfterTax"] < 0:
        return "loss"
    if years[-1]["financialYear"] - years[0]["financialYear"] + 1 != len(years):
        return "missing year"
    return "quiet"


def main() -> None:
    lines = (ROOT / "data" / "companies.jsonl").read_text(encoding="utf-8").splitlines()
    companies = [json.loads(line) for line in lines if line.strip()]
    rng = random.Random(SEED)
    picked = [{"registrationNumber": r, "split": "tune", "why": "discussed"} for r in DISCUSSED]
    for name, (tune, final) in QUOTA.items():
        pool = sorted(c["registrationNumber"] for c in companies
                      if group(c) == name and c["registrationNumber"] not in DISCUSSED)
        chosen = rng.sample(pool, tune + final)
        picked += [{"registrationNumber": r, "split": "tune" if i < tune else "final", "why": name}
                   for i, r in enumerate(chosen)]
    rng.shuffle(picked)
    (ROOT / "labels" / "sample.json").write_text(json.dumps(picked, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
