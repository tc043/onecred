"""Second blind read: 10 new pairs, the final version (D) against the second try of the AI version (C2)."""

import json
import random

from system.check import read, said_verdict
from system.facts import ROOT, load_companies

SEED = 11
PAIRS = 10
QUOTA = {"serious": 5, "small": 4, "nothing": 1}  # mostly summaries with something in them, or there is little to compare
# Companies whose summaries or problems the reader has already seen in discussion.
DISCUSSED = {f"SYN-{n}" for n in ("001389", "000217", "000165", "000511", "000397", "000545", "001560", "001212", "000640",
                                 "000476", "001355", "000451", "001455", "001829", "000333", "001253")}


def main() -> None:
    rng, d = random.Random(SEED), read("d-final")

    first = {r["registrationNumber"] for r in json.loads((ROOT / "labels" / "blind_key.json").read_text(encoding="utf-8"))}
    pool = sorted(set(load_companies()) - first - DISCUSSED)
    chosen = [n for v, count in QUOTA.items() for n in rng.sample([n for n in pool if said_verdict(d[n]) == v], count)]
    rng.shuffle(chosen)
    sides = ["d-final", "c2-facts"] * (PAIRS // 2)  # each version is on the left equally often
    rng.shuffle(sides)
    pairs = [{"registrationNumber": n, "left": left, "right": "c2-facts" if left == "d-final" else "d-final"}
             for n, left in zip(chosen, sides, strict=True)]
    (ROOT / "labels" / "blind2_key.json").write_text(json.dumps(pairs, indent=1) + "\n", encoding="utf-8")
    print("Verdicts:", sorted(said_verdict(d[n]) or "" for n in chosen))


if __name__ == "__main__":
    main()
