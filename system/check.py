"""Score summaries. Usage: python -m system.check <version> [tune|final]

1. Accuracy: does every amount, percentage, year and court outcome in the summary fit the record? (code only)
2. Missed warnings: is every must-mention item in the answer key there?
3. False alarms: does the summary sound more serious than the answer key says it should?
"""

import json
import re
import sys
from itertools import combinations
from pathlib import Path

from system.facts import ROOT, load_companies

VERDICTS = {"worth a closer look": "serious", "one or two points to note": "small", "nothing stands out": "nothing"}
RANK = {"nothing": 0, "small": 1, "serious": 2}
AMOUNT = re.compile(r"RM\s?(\d[\d,]*(?:\.\d+)?)\s?(million|mil|m\b|k\b|thousand)?", re.I)
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s?(?:%|per ?cent)", re.I)
YEAR = re.compile(r"\b(?:19|20)\d\d\b")
MONTHS = "January February March April May June July August September October November December".split()
MONTH_YEAR = re.compile(rf"\b({'|'.join(MONTHS)}) ((?:19|20)\d\d)\b")
# The record has filing dates only, so an outcome with a date attached is made up.
DATED_OUTCOME = re.compile(r"\b(settled|withdrawn|dismissed|decided|entered|granted) (in|on) (?:\w+ )?(?:19|20)\d\d\b", re.I)
OUTCOMES = {"Pending": r"pending|open|ongoing|unresolved|outstanding|active", "Settled": r"settled",
            "Withdrawn": r"withdrawn", "Dismissed": r"dismissed", "Judgment entered": r"judge?ment"}

# Topic -> words that show a sentence is about it. The same words are used on the answer key and on the summary.
TOPICS = {
    "winding up": r"(being|is|under|in|currently) (wound up|winding.up|liquidat\w+)|status.{0,20}winding.up|process of (being wound|winding)",
    "shutdown request": r"winding.up (petition|judge?ment|order|request|case)|petition to wind|shut.?down|shut it down|wind (it|the company) up",
    "no accounts": r"no (financial|accounts|audited)|(accounts|financials|financial \w+) (are|is) (missing|not|un)|(lacks?|without) (any )?(financial|accounts)",
    "judgment": r"judge?ment",
    "big claim": r"debt (claim|recovery|case)|claim",
    "owes more than it owns": r"owes?\b.{0,40}more than it owns|negative equity|insolven|liabilities (exceed|are (more|greater|larger))",
    "loss": r"\bloss|\blost\b|loss-making",
    "cash used up": r"day-to-day (business|operations?).{0,30}(used|burn|consum|drain|cost|lost)|(used|burn\w*|consum\w+|drain\w*) .{0,40}cash|negative operating cash|cash (burn|outflow)",
    "sales slump": r"(sales|revenue) (have |has )?(fell|fallen|down|dropped|shrank|shrunk|declined|collapsed)|(fall|drop|decline) in (sales|revenue)",
    "short-term squeeze": r"short.term|due within (a|one|the) year|current (assets|liabilities)|liquidity",
}
HEADLINE = {"revenue", "profitAfterTax", "cash", "totalEquity", "borrowings", "operatingCashFlow"}
# "profit was RM5" must be a profit in the record, not just any RM5 in it.
LABELLED = [
    (r"\b(?:sales|revenue|turnover)(?: \w+){0,3}? (?:was|were|of|to|at) (RM[\d.,]+(?: million)?)", ["revenue"]),
    (r"\b(?:profit|loss)(?:es)?(?: after tax)?(?: \w+){0,2}? (?:was|of|to|at) (RM[\d.,]+(?: million)?)",
     ["profitAfterTax", "profitBeforeTax", "operatingProfit", "grossProfit"]),
    (r"\bcash(?: \w+){0,2}? (?:was|of|at) (RM[\d.,]+(?: million)?)", ["cash", "operatingCashFlow"]),
    (r"(RM[\d.,]+(?: million)?) (?:in|of) cash", ["cash", "operatingCashFlow"]),
    (r"\bequity(?: \w+){0,2}? (?:was|of|at) (RM[\d.,]+(?: million)?)", ["totalEquity"]),
]
SUING = r"it (?:has |had )?(?:won|sued|brought|claimed|filed)|as (?:the )?plaintiff|(?:won|brought|filed) by (?:it|the company)"
SUED = r"against (?:it|the company)|as (?:the )?defendant|it (?:was|is being) sued"
MONEY = r"RM[\d.,]*\d(?: million)?"
BIGGER = r"more than|exceed\w*|bigger than|greater than|larger than|higher than|above"
SMALLER = r"smaller than|less than|lower than|below"
PLACES = {"Johor Bahru": "Johor", "Penang": "Pulau Pinang", "Kuching": "Sarawak", "Kota Kinabalu": "Sabah",
          "Kuantan": "Pahang", "Klang Valley": "Selangor"}
STATES = ("Kuala Lumpur|Selangor|Pulau Pinang|Penang|Sarawak|Sabah|Labuan|Kelantan|Perak|Kedah|Pahang|Terengganu|Perlis|Johor")
NEEDS_AMOUNT = {"shutdown request", "judgment", "big claim"}


def amounts(text: str) -> list[tuple[float, float]]:
    """Every RM amount in the text, with how far off it may be because of rounding."""
    found = []
    for number, unit in AMOUNT.findall(text):
        scale = 1e6 if unit.lower() in ("million", "mil", "m") else 1e3 if unit.lower() in ("k", "thousand") else 1
        decimals = len(number.split(".")[1]) if "." in number else 0
        value = float(number.replace(",", ""))
        slack = 0.5 * 10**-decimals * scale
        if scale == 1 and decimals == 0:  # allow "RM310,000" for 310,600, but not a different figure
            zeros = len(number.replace(",", "")) - len(number.replace(",", "").rstrip("0"))
            slack = max(1.0, 0.5 * 10 ** min(zeros, max(0, len(number.replace(",", "")) - 2)))
        found.append((value * scale, slack * 1.001))
    return found


def allowed(company: dict) -> tuple[list[float], list[float], set[str]]:
    """Amounts, percentages and years that the record supports, including simple sums and changes."""
    years, cases = company["financials"]["years"], company["litigation"]["cases"]
    money = [float(company["profile"]["shareCapital"])]
    percents = [s["percentage"] for s in company["relationships"]["shareholders"]]
    percents += [sum(pair) for n in range(2, len(percents) + 1) for pair in combinations(percents, n)]
    for y in years:
        s, ratios = y["statements"], [v for g in y["ratiosAndMetrics"].values() for v in g.values() if v is not None]
        money += [abs(v) for v in s.values()] + [abs(v) for v in ratios]
        money += [abs(s["currentAssets"] - s["currentLiabilities"]), s["currentAssets"] / s["currentLiabilities"]]
        percents += [abs(v) * 100 for v in y["ratiosAndMetrics"]["profitability"].values() if v is not None and abs(v) <= 30]
    for a, b in combinations(years, 2):
        for k in a["statements"]:
            old, new = a["statements"][k], b["statements"][k]
            money.append(abs(new - old))
            if old and k in HEADLINE:
                percents.append(abs(new / old - 1) * 100)
    money.append(abs(sum(y["statements"]["profitAfterTax"] for y in years)))
    groups: dict[tuple, float] = {}
    for c in cases:
        money.append(c["claimAmount"])
        for g in [(c["role"], c["status"]), (c["role"], c["status"], c["caseType"]),
                  (c["role"], c["status"], c["caseType"] == "Winding-up petition")]:
            groups[g] = groups.get(g, 0) + c["claimAmount"]
    money += groups.values()
    return money, percents, set(YEAR.findall(json.dumps(company))) | {"2025"}


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?;])\s+|\n+", text) if s.strip()]


def accuracy(summary: str, company: dict) -> list[str]:
    """Problems found by code. An empty list means every figure and court outcome fits the record."""
    money, percents, years = allowed(company)
    dates = {m for m in re.findall(r"\d{4}-\d{2}", json.dumps(company))}
    problems = []
    for value, slack in amounts(summary):
        if not any(abs(value - m) <= slack for m in money):
            problems.append(f"amount RM{value:,.0f} is not in the record")
    problems += comparisons(summary, company)
    for text in PERCENT.findall(re.sub(r"\d+% or more", "", summary)):  # "30% or more" is a threshold, not a figure
        slack = 0.5001 * 10 ** -(len(text.split(".")[1]) if "." in text else 0)
        if not any(abs(float(text) - p) <= slack for p in percents):
            problems.append(f"{text}% can't be worked out from the record")
    problems += [f"year {y} is not in the record" for y in YEAR.findall(summary) if y not in years]
    problems += [f"{m} {y} is not a date in the record" for m, y in MONTH_YEAR.findall(summary)
                 if f"{y}-{MONTHS.index(m) + 1:02}" not in dates]
    problems += [f"gives a date for a court outcome: '{m.group(0)}'" for m in DATED_OUTCOME.finditer(summary)
                 if m.group(1).lower() != "entered" or "judg" in summary.lower()]
    for s in sentences(summary):
        said = {status for status, words in OUTCOMES.items() if re.search(rf"\b({words})\b", s, re.I)}
        for value, slack in amounts(s):
            real = {c["status"] for c in company["litigation"]["cases"] if abs(c["claimAmount"] - value) <= slack}
            in_accounts = any(abs(abs(v) - value) <= slack for y in company["financials"]["years"] for v in y["statements"].values())
            if real and said and not in_accounts and not real & said:
                problems.append(f"RM{value:,.0f} case is '{'/'.join(sorted(real))}', not '{'/'.join(sorted(said))}'")
        for role, words in [("plaintiff", SUING), ("defendant", SUED)]:
            for value, slack in amounts(s) if re.search(words, s, re.I) else []:
                roles = {c["role"] for c in company["litigation"]["cases"] if abs(c["claimAmount"] - value) <= slack}
                other = SUED if role == "plaintiff" else SUING
                if roles and role not in roles and not re.search(other, s, re.I):
                    problems.append(f"the company was the {roles.pop()} in the RM{value:,.0f} case, not the {role}")
        for pattern, lines in LABELLED:
            for text in re.findall(pattern, s, re.I):
                value, slack = amounts(text)[0]
                real_values = [abs(y["statements"][k]) for y in company["financials"]["years"] for k in lines]
                if not any(abs(value - v) <= slack for v in real_values):
                    problems.append(f"{text} is not its {lines[0]}")
        for word, up in [(r"up|rose|grew|increased|growth", True), (r"down|fell|dropped|declined|shrank", False)]:
            m = re.search(rf"\b(?:sales|revenue)\b(?:[^.;]|\.(?=\d))*?\b(?:{word})\b(?: by)? (\d+(?:\.\d+)?)%(?! or more)", s, re.I)
            if m:
                rev = [y["statements"]["revenue"] for y in company["financials"]["years"]]
                changes = [(b / a - 1) * 100 for a, b in combinations(rev, 2)]
                if not any(abs(abs(c) - float(m.group(1))) <= 0.51 and (c > 0) == up for c in changes):
                    problems.append(f"sales did not go {'up' if up else 'down'} {m.group(1)}%")
    return problems


def comparisons(summary: str, company: dict) -> list[str]:
    """Claims that compare things, which can be false even when every number in them is right."""
    years, problems = company["financials"]["years"], []
    last = years[-1]["statements"] if years else {}
    for s in sentences(summary):
        for words, bigger in [(BIGGER, True), (SMALLER, False)]:
            for left, right in re.findall(rf"({MONEY})(?:(?!RM).)*?\b(?:{words})\b((?:(?!RM).)*(?:{MONEY})?)", s, re.I):
                a, other = amounts(left)[0][0], amounts(right)
                line = "totalEquity" if "equity" in right.lower() else "cash" if "cash" in right.lower() else None
                b = other[0][0] if other else last.get(line) if line else None
                if b is not None and (a > b) != bigger:
                    problems.append(f"says RM{a:,.0f} is {'more' if bigger else 'less'} than RM{b:,.0f}")
        if years and re.search(r"latest (audit|accounts)", s, re.I) and re.search(r"disclaimer|no opinion|going concern", s, re.I):
            if years[-1]["audit"]["opinion"] == "Unqualified" and not re.search(r"clean|unqualified", s, re.I):
                problems.append("says the latest audit had a problem, but it was clean")
        petitions = {c["status"] for c in company["litigation"]["cases"]
                     if c["caseType"] == "Winding-up petition" and c["role"] == "defendant"}
        if re.search(r"(pending|open|ongoing) winding.up petition|winding.up petition[^.;]*\b(is|remains) (still )?(pending|open)", s, re.I):
            if "Pending" not in petitions:
                problems.append("says a winding-up petition is open, but none is")
        if re.search(r"directors?\b.*(owns?|holds?)\b.*(most|majority)", s, re.I):
            shares = {h["name"]: h["percentage"] for h in company["relationships"]["shareholders"]}
            new = sum(shares.get(d["name"], 0) for d in company["relationships"]["directors"] if d["appointedOn"] > "2024-12-31")
            if "2025" in s and new <= 50:
                problems.append(f"says new directors own most of it, but they own {new:.0f}%")
        for place, state in PLACES.items():
            for said in re.findall(rf"{place}(?:,| in) ({STATES})\b", s):
                if said not in (state, place):
                    problems.append(f"puts {place} in {said}")
    return problems


def topics(text: str) -> list[str]:
    return [t for t, words in TOPICS.items() if re.search(words, text, re.I)]


def covered(item: str, summary: str, any_amount: bool = False) -> bool:
    """Is this answer-key item in the summary? Same topic, and for court cases one of the same amounts."""
    topic = topics(item)[0]
    if not re.search(TOPICS[topic], summary, re.I):
        return False
    wanted = [] if any_amount else amounts(item)
    if topic not in NEEDS_AMOUNT or not wanted:
        return True
    return any(abs(a - b) <= max(sa, sb) for a, sa in wanted[:1] for b, sb in amounts(summary))


def drops_sales_change(summary: str, company: dict) -> bool:
    """The blind read showed readers want this, and version C kept leaving it out."""
    years = company["financials"]["years"]
    if len(years) < 2:
        return False
    change = years[-1]["statements"]["revenue"] / years[-2]["statements"]["revenue"] - 1
    return f"{abs(change):.0%}" not in summary


def said_verdict(summary: str) -> str | None:
    head = summary[:80].lower()
    return next((v for words, v in VERDICTS.items() if words in head), None)


def score(summaries: dict[str, str], split: str) -> dict:
    companies = load_companies()
    key = [k for k in json.loads((ROOT / "labels" / "answer_key.json").read_text(encoding="utf-8")) if k["split"] == split]
    out = {"companies": 0, "wrong": [], "must": 0, "missed": [], "no_amount": [], "false_alarms": [], "too_mild": [], "no_change": [], "words": 0}
    for k in key:
        n = k["registrationNumber"]
        if n not in summaries:
            continue
        s = summaries[n]
        out["companies"] += 1
        out["words"] += len(s.split())
        out["wrong"] += [f"{n}: {p}" for p in accuracy(s, companies[n])]
        if drops_sales_change(s, companies[n]):
            out["no_change"].append(n)
        out["must"] += len(k["must"])
        for item in k["must"]:
            if not covered(item, s):
                out["no_amount" if covered(item, s, any_amount=True) else "missed"].append(f"{n}: {item}")
        said = said_verdict(s)
        if said is None or RANK[said] > RANK[k["verdict"]]:
            out["false_alarms"].append(f"{n}: said {said}, key says {k['verdict']}")
        elif RANK[said] < RANK[k["verdict"]]:
            out["too_mild"].append(f"{n}: said {said}, key says {k['verdict']}")
    return out


def read(version: str) -> dict[str, str]:
    lines = Path(ROOT / "summaries" / f"{version}.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["registrationNumber"]: r["summary"] for r in map(json.loads, lines)}


def main() -> None:
    version, split = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "tune"
    r = score(read(version), split)
    print(f"{version} on the {r['companies']} '{split}' companies, {r['words'] // max(1, r['companies'])} words on average")
    print(f"  Missed warnings: {len(r['missed'])} of {r['must']}")
    print(f"  Mentioned, but without the key amount: {len(r['no_amount'])} of {r['must']}")
    for label, name in [("Things that don't fit the record", "wrong"), ("False alarms", "false_alarms"), ("Too mild", "too_mild"),
                        ("Leaves out how much sales changed", "no_change")]:
        print(f"  {label}: {len(r[name])}")
    for name in ("wrong", "missed", "no_amount", "false_alarms", "too_mild"):
        for line in r[name]:
            print(f"    [{name}] {line}")


if __name__ == "__main__":
    main()
