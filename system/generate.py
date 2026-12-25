"""Versions B and C: ask Gemini to write the summaries.

  python -m system.generate models                     list the models the key can use
  python -m system.generate b-raw <model> [tune|final|all]     B: the model reads the raw record
  python -m system.generate c-facts <model> [tune|final|all]   C: the model reads the facts found by facts.py
  python -m system.generate c2-facts <model> [tune|final|all]  C2: C again, asked for the sales change

Every reply is saved in runs/, and a company that already has one is never asked for again.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from system.facts import ROOT, find_facts, key_figures, load_companies, verdict

URL = os.environ.get("GEMINI_URL", "https://generativelanguage.googleapis.com/v1beta/openai")
KEY = os.environ.get("GEMINI_API_KEY", "added-by-the-proxy")
TIMEOUT = float(os.environ.get("TIMEOUT", "30"))  # seconds before a stalled request is tried again
WORKERS = int(os.environ.get("WORKERS", "1"))  # requests at a time; lower it if a free tier complains

DAILY_LIMIT = Event()

STYLE = """You write short summaries for a team that vets companies before choosing them as suppliers or project partners. After about 20 seconds the reader should know whether to look closer, and why.

Write in Markdown, in this order:
1. One bold opening phrase, exactly one of: **Worth a closer look.** / **One or two points to note.** / **Nothing stands out.** After it, on the same line, say in one sentence what the company does and where. Translate Malay into English.
2. If there are main warnings: a bullet for each, most serious first.
3. If there are smaller points: one short sentence for each.
4. One sentence with the latest year's sales, profit or loss, and cash, if there are accounts.

Rules:
- Use only what you are given. Never guess a cause, a motive or an outcome.
- Copy amounts exactly or round them like RM1.23 million. Always write RM before an amount.
- Court dates are filing dates. Never say when a case was settled, withdrawn or decided.
- Plain English, no jargon or ratios without their meaning. At most 120 words.
- Say what to check, never "approve", "reject", "safe" or "avoid".
- If nothing stands out, say so. Do not invent concerns.
- The state is where the company is registered. The business may run somewhere else, so write "registered in Selangor".
- Give each warning or point in terms of this company: what happened, how much and when. Do not just repeat a rule.
- Before you say one amount is more or less than another, check it.
"""

RULES = """
How to choose the opening phrase:
Main warnings (use "Worth a closer look"): it is being wound up; a winding-up petition against it is pending or had judgment entered, whatever the amount; a judgment against it for more than its cash; a claim against it filed in 2025 for more than its equity that is pending or settled; a loss together with negative operating cash flow in the latest year; negative equity; the latest audit is not unqualified; there are no accounts; sales down 30% or more across the accounts with profit under 1% of sales.
Smaller points (use "One or two points to note" if there are no main warnings): an older audit problem followed by a clean one; current assets below current liabilities; other pending cases or judgments against it; a missing year of accounts; only one year of accounts; a profit after earlier losses; directors appointed in 2025 who own most of the company; a name change in 2025.
Leave out: other settled, withdrawn or dismissed cases, and cases the company brought against others.
"""


def prompt_b(company: dict) -> str:
    return f"{STYLE}{RULES}\nThe record, as of 31 December 2025, amounts in RM:\n{json.dumps(company, ensure_ascii=False)}"


# C2: the second try, after the blind read. It asks for the sales change and uses the same headings as the code version.
STYLE_C2 = STYLE.replace(
    "2. If there are main warnings: a bullet for each, most serious first.\n3. If there are smaller points: one short sentence for each.\n"
    "4. One sentence with the latest year's sales, profit or loss, and cash, if there are accounts.",
    "2. If there are main warnings: the heading **Main warnings** on its own line, then a bullet for each, most serious first.\n"
    "3. If there are smaller points: the heading **Also worth knowing** on its own line, then a bullet for each.\n"
    "4. If there are accounts: the latest year's sales, how much sales changed from the year before, profit or loss, and cash.")


def prompt_c(company: dict, style: str = STYLE) -> str:
    facts, p = find_facts(company), company["profile"]
    given = {"opening phrase": verdict(facts), "company": p["companyName"], "business": p["natureOfBusiness"],
             "industry": p["industry"], "state": p["state"], "main warnings": facts["main"],
             "smaller points": facts["brief"], "latest figures": key_figures(company)}
    return (f"{style}\nThe facts below have been checked against the company's record. Include every main warning and "
            f"every smaller point, and add nothing else:\n{json.dumps(given, ensure_ascii=False, indent=1)}")


PROMPTS = {"b-raw": prompt_b, "c-facts": prompt_c, "c2-facts": lambda company: prompt_c(company, STYLE_C2)}


def call(path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {KEY}"}
    for attempt in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{URL}/{path}", data, headers), timeout=TIMEOUT) as reply:
                return json.load(reply)
        except TimeoutError:
            print("  Gemini took too long, trying again")
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors="replace")
            if e.code == 429 and "PerDay" in text:
                DAILY_LIMIT.set()  # retrying would only waste requests
                raise RuntimeError("the daily limit is used up") from None
            if e.code not in (429, 500, 503) or attempt == 6:
                raise RuntimeError(f"Gemini said {e.code}: {text[:500]}") from None
            wait = 5 * 2**attempt
            print(f"  Gemini said {e.code}, waiting {wait}s")
            time.sleep(wait)
    raise RuntimeError("Gave up")


def main() -> None:
    if sys.argv[1] == "models":
        for m in call("models")["data"]:
            print(m["id"].removeprefix("models/"))
        return
    version, model, which = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "tune"
    companies = load_companies()
    sample = json.loads((ROOT / "labels" / "sample.json").read_text(encoding="utf-8"))
    wanted = list(companies) if which == "all" else [s["registrationNumber"] for s in sample if s["split"] == which]
    folder = ROOT / "runs" / version
    folder.mkdir(parents=True, exist_ok=True)

    def write_one(n: str) -> None:
        if DAILY_LIMIT.is_set():
            raise RuntimeError("not sent, the daily limit is used up")
        path = folder / f"{n}.json"
        started = time.time()
        prompt = PROMPTS[version](companies[n])
        reply = call("chat/completions",
                     {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0})
        text = (reply["choices"][0]["message"].get("content") or "").strip()
        if not text:
            raise RuntimeError(f"Empty reply for {n}: {json.dumps(reply)[:500]}")
        path.write_text(json.dumps({"model": model, "prompt": prompt, "reply": reply, "summary": text},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {n} done in {time.time() - started:.0f}s")

    todo = [n for n in wanted if not (folder / f"{n}.json").exists()]
    with ThreadPoolExecutor(WORKERS) as pool:
        for n, job in [(n, pool.submit(write_one, n)) for n in todo]:
            if job.exception():
                print(f"  {n} FAILED: {job.exception()}")
    rows = [{"registrationNumber": p.stem, "summary": json.loads(p.read_text(encoding="utf-8"))["summary"]}
            for p in sorted(folder.glob("*.json"))]
    out = ROOT / "summaries" / f"{version}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{out.relative_to(ROOT)} now has {len(rows)} summaries")


if __name__ == "__main__":
    main()
