"""The only job the final version gives to AI: put Malay business descriptions into English.

  python -m system.translate <model>

One request for all descriptions. The result goes into translations.json, short enough for a person to check.
"""

import json
import re
import sys

from system.facts import ROOT, load_companies
from system.generate import call

OUT = ROOT / "system" / "translations.json"
PROMPT = """Below is a JSON list of business descriptions from Malaysian company records. Some are in Malay.
Return only a JSON object with one entry for each description that is in Malay: the original text as the key and a plain English translation as the value. Keep place names. Do not add anything that is not in the original. Leave out descriptions that are already in English.

"""


def main() -> None:
    model = sys.argv[1]
    texts = sorted({c["profile"]["natureOfBusiness"] for c in load_companies().values()})
    prompt = PROMPT + json.dumps(texts, ensure_ascii=False, indent=1)
    reply = call("chat/completions", {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0})
    text = reply["choices"][0]["message"]["content"]
    (ROOT / "runs" / "translate.json").write_text(
        json.dumps({"model": model, "prompt": prompt, "reply": reply}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    found = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
    if unknown := set(found) - set(texts):
        raise SystemExit(f"The model changed some of the originals: {unknown}")
    found = {malay: english for malay, english in found.items() if malay != english}
    OUT.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(found)} of {len(texts)} descriptions translated")


if __name__ == "__main__":
    main()
