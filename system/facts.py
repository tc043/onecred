"""Turn one raw company record into short, checked facts. No AI here: every rule comes from RUBRIC.md."""

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONE_YEAR_AGO = "2024-12-31"  # the records are as of 31 December 2025
WINDING_UP = "Winding-up petition"


def load_companies() -> dict[str, dict]:
    lines = (ROOT / "data" / "companies.jsonl").read_text(encoding="utf-8").splitlines()
    companies = [json.loads(line) for line in lines if line.strip()]
    return {c["registrationNumber"]: c for c in companies}


def money(amount: float) -> str:
    size = abs(amount)
    return f"RM{size / 1e6:.2f} million" if size >= 1e6 else f"RM{size:,.0f}"


def month(day: str) -> str:
    return date.fromisoformat(day).strftime("%B %Y")


def find_facts(company: dict) -> dict[str, list[str]]:
    """Return {"main": [...], "brief": [...]}, one plain sentence per fact."""
    main: list[str] = []
    brief: list[str] = []
    profile = company["profile"]
    years = company["financials"]["years"]
    against = [c for c in company["litigation"]["cases"] if c["role"] == "defendant"]
    last = years[-1]["statements"] if years else None
    fy = years[-1]["financialYear"] if years else None

    if profile["status"] == "Winding up":
        main.append("It is being wound up (closed down).")

    for c in against:
        if c["caseType"] == WINDING_UP and c["status"] == "Pending":
            main.append(f"A winding-up petition (a court request to shut it down) over {money(c['claimAmount'])}, "
                        f"filed in {month(c['filedOn'])}, is still open.")
        if c["caseType"] == WINDING_UP and c["status"] == "Judgment entered":
            main.append(f"Judgment was entered on a winding-up petition over {money(c['claimAmount'])}, "
                        f"filed in {month(c['filedOn'])}.")

    if last is None:
        main.append("There are no accounts on record, so its financial health can't be judged.")

    small_judgments = []
    for c in against:
        if c["caseType"] == WINDING_UP or c["status"] != "Judgment entered":
            continue
        if last and c["claimAmount"] > last["cash"]:
            main.append(f"Judgment was entered against it for {money(c['claimAmount'])} ({c['caseType'].lower()}), "
                        f"more than the {money(last['cash'])} cash it held in FY{fy}.")
        else:
            small_judgments.append(c)

    if last:
        for c in against:
            recent = c["filedOn"] > ONE_YEAR_AGO
            if recent and c["status"] in ("Pending", "Settled") and c["claimAmount"] > last["totalEquity"] > 0:
                outcome = "has since been settled on terms not in the record" if c["status"] == "Settled" else "is still open"
                main.append(f"A {money(c['claimAmount'])} {c['caseType'].lower()} claim filed against it in "
                            f"{month(c['filedOn'])} {outcome}. It is bigger than the company's equity "
                            f"({money(last['totalEquity'])}).")

        first = years[0]["statements"]
        sales_change = last["revenue"] / first["revenue"] - 1
        losing = last["profitAfterTax"] < 0
        if losing and last["operatingCashFlow"] < 0:
            losses = sum(y["statements"]["profitAfterTax"] < 0 for y in years)
            streak = f", its {'second' if losses == 2 else 'third'} loss in a row" if losses == len(years) > 1 else ""
            main.append(f"It lost {money(last['profitAfterTax'])} in FY{fy}{streak}, and its day-to-day business used up "
                        f"{money(last['operatingCashFlow'])} of cash. It had {money(last['cash'])} of cash left.")
        elif sales_change <= -0.30 and first["profitAfterTax"] > 0 and last["profitAfterTax"] <= 0.20 * first["profitAfterTax"]:
            profit = (f"a profit of {money(first['profitAfterTax'])} turned into a loss of {money(last['profitAfterTax'])}" if losing
                      else f"profit fell {1 - last['profitAfterTax'] / first['profitAfterTax']:.0%}, from "
                           f"{money(first['profitAfterTax'])} to {money(last['profitAfterTax'])}")
            main.append(f"Sales fell {-sales_change:.0%} between FY{years[0]['financialYear']} and FY{fy}, and {profit}.")
        if last["totalEquity"] < 0:
            main.append(f"It owes {money(last['totalEquity'])} more than it owns.")
        if years[-1]["audit"]["opinion"] != "Unqualified":
            main.append(f"The auditor did not give its latest accounts (FY{fy}) a clean opinion: "
                        f"{years[-1]['audit']['opinion'].lower()}.")

        for y in years[:-1]:
            if y["audit"]["opinion"].startswith("Disclaimer"):
                brief.append(f"The auditor gave no opinion on the FY{y['financialYear']} accounts. The latest audit was clean.")
            elif y["audit"]["opinion"] != "Unqualified":
                brief.append(f"The FY{y['financialYear']} audit raised doubt about whether it could keep going. "
                             "The latest audit was clean.")
        if last["currentAssets"] < last["currentLiabilities"]:
            now = last["currentAssets"] / last["currentLiabilities"]
            before = first["currentAssets"] / first["currentLiabilities"]
            trend = f", down from RM{before:.2f} in FY{years[0]['financialYear']}" if len(years) > 1 and before > now else ""
            brief.append(f"It has RM{now:.2f} of short-term assets for every RM1 due within a year{trend}.")

    if small_judgments:
        total = sum(c["claimAmount"] for c in small_judgments)
        brief.append(f"Judgment was entered against it in {len(small_judgments)} other court "
                     f"case{'s' if len(small_judgments) > 1 else ''}, for {money(total)}{' in total' if len(small_judgments) > 1 else ''}.")
    open_cases = [c for c in against if c["status"] == "Pending" and c["caseType"] != WINDING_UP
                  and not (last and c["filedOn"] > ONE_YEAR_AGO and c["claimAmount"] > last["totalEquity"] > 0)]
    if open_cases:
        total = sum(c["claimAmount"] for c in open_cases)
        many = len(open_cases) > 1
        brief.append(f"{len(open_cases)} other court case{'s' if many else ''} against it {'are' if many else 'is'} still open, "
                     f"for {money(total)}{' in total' if many else ''}.")

    if years:
        have = {y["financialYear"] for y in years}
        for missing in sorted(set(range(min(have), max(have))) - have):
            brief.append(f"The FY{missing} accounts are missing.")
        if len(years) == 1:
            brief.append(f"There is only one year of accounts (FY{fy}). It was incorporated in {month(profile['incorporationDate'])}.")
        elif last["profitAfterTax"] > 0:
            lossy = [f"FY{y['financialYear']}" for y in years[:-1] if y["statements"]["profitAfterTax"] < 0]
            if lossy:
                brief.append(f"It made a profit of {money(last['profitAfterTax'])} in FY{fy} after losses in {' and '.join(lossy)}.")

    shares = {s["name"]: s["percentage"] for s in company["relationships"]["shareholders"]}
    new = [d for d in company["relationships"]["directors"] if d["appointedOn"] > ONE_YEAR_AGO and shares.get(d["name"])]
    held = sum(shares[d["name"]] for d in new)
    if held > 50:
        brief.append(f"{len(new)} director{'s' if len(new) > 1 else ''} appointed in 2025 now own{'' if len(new) > 1 else 's'} "
                     f"{held:.0f}% of the company.")
    for f in profile["formerNames"]:
        if f["changedOn"] > ONE_YEAR_AGO:
            brief.append(f"It changed its name from {f['name']} in {month(f['changedOn'])}.")

    return {"main": main, "brief": brief}


def key_figures(company: dict) -> list[str]:
    """A short financial snapshot of the latest year."""
    years = company["financials"]["years"]
    if not years:
        return []
    s, fy = years[-1]["statements"], years[-1]["financialYear"]
    sales = f"Sales were {money(s['revenue'])} in FY{fy}"
    if len(years) > 1:
        before = years[-2]
        change = s["revenue"] / before["statements"]["revenue"] - 1
        sales += f", {'up' if change >= 0 else 'down'} {abs(change):.0%} from FY{before['financialYear']}"
    word = "Profit" if s["profitAfterTax"] >= 0 else "Loss"
    return [sales + ".", f"{word} after tax was {money(s['profitAfterTax'])}.", f"Cash was {money(s['cash'])}."]


def verdict(facts: dict[str, list[str]]) -> str:
    return "Worth a closer look" if facts["main"] else "One or two points to note" if facts["brief"] else "Nothing stands out"
