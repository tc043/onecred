# Case study: company summaries

**In short:** I compared code with AI for writing these summaries. An AI reading the raw record made factual mistakes. Giving it facts already checked by code fixed that. Then, in blind reads, its best version was no better than one written by code alone. So the final system uses code to find and write the facts, and AI only to translate Malay business descriptions. The summaries are in [`summaries/d-final.jsonl`](summaries/d-final.jsonl).

## 1. What a good summary is for this team, and why

The reader is deciding whether a company is worth a closer look. So a good summary, in about 20 seconds:

1. **Starts with the answer:** "Worth a closer look", "One or two points to note" or "Nothing stands out".
2. **Never leaves out something serious.** A missed warning costs more than an extra minute of checking.
3. **Never says anything the record doesn't support.**
4. **Doesn't raise false alarms.** If every company has a warning, the warnings stop meaning anything.

It doesn't say "approve" or "reject". That is the team's decision.

I worked out what counts as serious from real, borderline companies:

| Company | What I saw | My decision |
|---|---|---|
| SYN-001389 | Growing, with RM7.4 million in cash, but a petition to wind it up over RM50,100 is still open | **Main warning.** Easy to check, costly to miss |
| SYN-000217 | The auditor gave no opinion on 2023, then 2024 was clean | **Brief mention** |
| SYN-000165 | Growing and profitable, but short-term debts now slightly exceed short-term assets | **Brief mention**, with the trend |
| SYN-000511 | Sales down 33% in two years and profit almost gone, but no loss yet | **Main warning** |

I also made it a main warning when a company makes a loss while its day-to-day business uses up cash. The full rules are in [`RUBRIC.md`](RUBRIC.md), which marks what I decided and what Claude proposed.

## 2. What you built

I built these versions, so I could see which part of the system was helping:

| Version | Who finds the facts | Who writes the summary |
|---|---|---|
| A | Code | Code, in a fixed layout |
| B | AI, from the raw record | AI |
| C | Code | AI |
| C2 | Code | AI, with better instructions after the first blind read |
| **D (final)** | **Code** | **Code, with AI translating the Malay** |

- [`system/facts.py`](system/facts.py) turns a record into short facts using the rules.
- [`system/check.py`](system/check.py) compares each summary with the record and the answer key.
- D uses AI for one request: 11 Malay descriptions, saved in [`system/translations.json`](system/translations.json), which is short enough for a person to check.

**Model:** B, C, C2 and the translations use `gemini-3.5-flash-lite` on Google's free tier. I started with `gemini-4-helium`, but its limit was 20 requests a day. Every reply is saved in `runs/`.

To rebuild and score the final version:

```bash
uv run python -m system.final
uv run python -m system.check d-final final
```

## 3. How you know whether it's good

**The answer key.** I used 24 of the 50 companies, chosen to cover court cases, losses, past audit problems, missing accounts and companies with nothing wrong. Claude and Gemini labelled them separately, and Gemini didn't see Claude's labels. They gave the same verdict on 20 of 24. The rubric settled three of the others, and I decided the last one. I used 12 companies to improve the system and held back 12, which were scored only after the prompts, rules and checker were frozen.

**Results on the 12 held-back companies:**

| | A: code | B: AI, raw record | C: AI, checked facts |
|---|---|---|---|
| Missed warnings (of 10) | 0 | 0 | 0 |
| Statements that don't fit the record | 0 | 4 | 0 |
| Wrong seriousness | 0 | 3 | 0 |

B's mistakes sounded believable. It said a director "owns most of the company" when that director owns none of it. On the tuning companies, it also said a RM404,400 claim "exceeds" equity of RM7.9 million. Clearer instructions didn't fix it.

**Testing the checker.** We planted errors in good summaries. The first checker missed 27 of 43 wrong percentages and every case where profit and cash were swapped. The improved one catches 292 of 293 planted errors. It still missed 2 of B's 4 real mistakes above, which were found by reading.

**Blind reads.** The scores couldn't separate the code version from the AI version, so I read pairs of summaries without knowing which was which.

| Round | Preferred code | Preferred AI | No real difference |
|---|---|---|---|
| 1: A against C, 8 pairs | 5 | 0 | 3 |
| 2: D against C2, 10 pairs | 2 | 2 | 6 |

In round 1, I noticed that C left out how much sales had changed. It did that for 40 of 42 companies, and the checker hadn't looked for it. That wasn't all the AI's fault, because its instructions never asked for the change. So I ran a fairer second round: C2 was asked for the sales change and used the same headings as D.

Round 2 was a tie. Both times I preferred the AI, I liked its bullet points for the figures, so I added those to D. With no real difference left, I kept the code version. It is simpler, it uses the same layout every time (the AI's layout varied from one company to the next), and its figures never pass through an AI.

**The first blind read also exposed a gap in the rules.** SYN-000476 said "Nothing stands out", although sales were down 36% and profit 88% in two years. A cut-off had been set too tightly, and SYN-001355 had the same problem. Both now get a main warning.

**What these results don't prove**

- **The perfect scores are partly circular.** Claude helped write both the rules and the answer key, and one rule came from a held-back company. The scores show that the code follows the rubric, not that the rubric is complete. SYN-000476 proves it wasn't.
- **Both labellers were AI, and I'm not a finance expert.** The two AIs could share a blind spot, and I only settled the disagreement that was left. Someone who vets companies might disagree with all of us.
- **The numbers are small:** 24 companies, 18 blind pairs, one reader and one run of each prompt.
- **D has no fresh test.** Its sales rule changed after the held-back companies had been scored, and its bullet points were added after round 2.

## 4. What you'd do next, and how you'd keep improving it

1. **Ask the team.** Have two or three people who vet companies label the 26 companies I didn't, without AI. That is the biggest gap in this work.
2. **Rank the warnings.** 25 of the 50 companies now say "Worth a closer look". The team needs to know which to open first.
3. **Test whether summaries help.** Time how long the team takes to decide with and without a summary, and see whether they reach the same decision.
4. **Review the cut-offs,** such as "sales down 30% and profit down 80%", with the team.
5. **Keep learning from use.** Record when someone opens a "Nothing stands out" company and finds a problem. Each one becomes a new labelled example, and every rule change is scored against all of them before it goes live.

## AI tools I used

- **Claude Code** wrote the code and the first drafts of the rubric and this case study, labelled the 24 companies, and suggested much of the evaluation plan.
- **Gemini** labelled the same 24 companies separately in the chat app, and wrote the summaries for B, C and C2 through the API.
- **I** decided the borderline cases in section 1 and the last disagreement, did both blind reads, and chose the final design.

**Time spent:** [fill in your hours]
