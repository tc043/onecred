"""Pick 10 companies for a person to label, from those that nobody has labelled, compared or discussed."""

import json
import random

from system.facts import ROOT, load_companies


def main() -> None:
    def numbers(name: str) -> set[str]:
        return {r["registrationNumber"] for r in json.loads((ROOT / "labels" / name).read_text(encoding="utf-8"))}

    seen = numbers("sample.json") | numbers("blind_key.json") | {"SYN-001355"}  # discussed when the sales rule was fixed
    pool = sorted(set(load_companies()) - seen)
    chosen = random.Random(2026).sample(pool, 10)
    (ROOT / "labels" / "fresh.json").write_text(json.dumps(chosen, indent=1) + "\n", encoding="utf-8")
    print(f"Picked {len(chosen)} of {len(pool)}")


if __name__ == "__main__":
    main()
