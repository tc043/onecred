"""Version A: the baseline. Puts the facts straight into a fixed layout, with no AI model."""

import json

from system.facts import ROOT, find_facts, key_figures, load_companies, verdict


def write(company: dict) -> str:
    facts, p = find_facts(company), company["profile"]
    parts = [f"**{verdict(facts)}.** {p['companyName']}, {p['state']}. {p['natureOfBusiness']}."]
    if facts["main"]:
        parts.append("**Main warnings**\n\n" + "\n".join(f"- {f}" for f in facts["main"]))
    if facts["brief"]:
        parts.append("**Also worth knowing**\n\n" + "\n".join(f"- {f}" for f in facts["brief"]))
    if figures := key_figures(company):
        parts.append(" ".join(figures))
    return "\n\n".join(parts)


def main() -> None:
    rows = [{"registrationNumber": n, "summary": write(c)} for n, c in load_companies().items()]
    path = ROOT / "summaries" / "a-template.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Wrote {len(rows)} summaries to {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
