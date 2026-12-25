"""Test the checker itself: plant one error at a time in good summaries and count how many it catches."""

import json
import re

from system.check import AMOUNT, ROOT, accuracy, covered, read
from system.facts import load_companies


def change_amount(s: str) -> str:
    """Make the first amount 40% bigger."""
    def bigger(m: re.Match) -> str:
        n = m.group(1)
        new = float(n.replace(",", "")) * 1.4
        return m.group(0).replace(n, f"{new:,.2f}" if "." in n else f"{new:,.0f}")
    return AMOUNT.sub(bigger, s, count=1)


def swap(a: str, b: str):
    return lambda s: s.replace(a, b, 1)


def swap_profit_and_cash(s: str) -> str:
    m = re.search(r"(Profit after tax was )(RM[\d.,]+(?: million)?)(\. Cash was )(RM[\d.,]+(?: million)?)(\.$)", s)
    return s[: m.start()] + m[1] + m[4] + m[3] + m[2] + m[5] if m else s


ERRORS = {
    "wrong amount": change_amount,
    "wrong percentage": lambda s: re.sub(r"(\d+)%", lambda m: f"{int(m[1]) + 7}%", s, count=1),
    "wrong year": lambda s: re.sub(r"filed in (\w+) 20(\d\d)", lambda m: f"filed in {m[1]} 20{int(m[2]) - 3:02}", s, count=1),
    "open case called settled": swap("is still open", "was settled"),
    "sales up instead of down": lambda s: re.sub(r"(Sales were .*?), down ", r"\1, up ", s, count=1),
    "sales down instead of up": lambda s: re.sub(r"(Sales were .*?), up ", r"\1, down ", s, count=1),
    "made-up date for an outcome": lambda s: re.sub(r"Judgment was entered", "Judgment was entered in 2024", s, count=1),
    "profit and cash swapped": swap_profit_and_cash,
    "false comparison": swap("more than the RM", "less than the RM"),
    "latest audit called bad": swap("The latest audit was clean.", "The latest audit had a disclaimer."),
    "small owner said to own most": lambda s: s + " A director appointed in 2025 owns most of the company."
        if "appointed in 2025" not in s else s,
    "made-up open petition": lambda s: s + " There is a pending winding-up petition."
        if "petition" not in s else s,
    "company sued, told as the one suing": swap("Judgment was entered against it", "It won a judgment"),
}


def main() -> None:
    companies, good = load_companies(), read("a-template")
    noisy = {n: p for n, s in good.items() if (p := accuracy(s, companies[n]))}
    print(f"Good summaries wrongly flagged: {len(noisy)} of {len(good)}")
    for n, p in noisy.items():
        print("   ", n, p)
    print("Planted errors caught:")
    for name, plant in ERRORS.items():
        bad = {n: b for n, s in good.items() if (b := plant(s)) != s}
        print(f"  {name}: {sum(bool(accuracy(b, companies[n])) for n, b in bad.items())} of {len(bad)}")

    key = json.loads((ROOT / "labels" / "answer_key.json").read_text(encoding="utf-8"))
    caught = total = 0
    for k in (k for k in key if k["split"] == "tune"):
        s = good[k["registrationNumber"]]
        for item in k["must"]:
            if not covered(item, s):
                continue
            # Delete every line that covers this item on its own. The checker should then report it missing.
            cut = "\n".join(line for line in re.split(r"\n|(?<=\.) ", s) if not covered(item, line))
            total += 1
            caught += not covered(item, cut)
    print(f"  warning deleted (tuning companies): {caught} of {total}")


if __name__ == "__main__":
    main()
