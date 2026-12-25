"""Pick 8 companies nobody has labelled or discussed, and shuffle version A and C into left and right."""

import json
import random

from system.check import read, said_verdict
from system.facts import ROOT, load_companies

SEED = 7
QUOTA = {"serious": 4, "small": 2, "nothing": 2}


def main() -> None:
    rng, a, c = random.Random(SEED), read("a-template"), read("c-facts")
    used = {s["registrationNumber"] for s in json.loads((ROOT / "labels" / "sample.json").read_text(encoding="utf-8"))}
    pairs = []
    for verdict, count in QUOTA.items():
        pool = sorted(n for n in load_companies() if n not in used and said_verdict(a[n]) == verdict)
        for i, n in enumerate(rng.sample(pool, count)):
            left = "a-template" if (i + len(pairs) // 4) % 2 else "c-facts"  # each version is on each side equally often
            pairs.append({"registrationNumber": n, "left": left, "right": "c-facts" if left == "a-template" else "a-template"})
    rng.shuffle(pairs)
    (ROOT / "labels" / "blind_key.json").write_text(json.dumps(pairs, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
