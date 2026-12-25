# Case study: company summaries

**The short version:** I tested whether AI should write these summaries. When it read the raw records, it got facts wrong. When code found the facts first, the AI did fine, but I couldn't see a real difference from summaries written by code alone. So I kept the simpler option: code finds the facts and writes the summary, and AI only translates the Malay descriptions.

The final summaries are in [`summaries/d-final.jsonl`](summaries/d-final.jsonl).

## 1. What a good summary is for this team, and why

The team wants to know one thing: is this company worth a closer look? So a good summary should:

1. **Give the answer first.** Every summary opens with "Worth a closer look", "One or two points to note" or "Nothing stands out".
2. **Never miss something serious.** Checking a false alarm takes minutes. Missing a real problem could cost a lot more.
3. **Only say what the record says.**
4. **Not cry wolf.** If every company gets a warning, people stop reading them.

It never says "approve" or "reject". That's the team's call.

To decide what counts as serious, I looked at real companies that could go either way:

| Company | The situation | What I decided |
|---|---|---|
| SYN-001389 | Has RM7.4 million in cash, but there's an open court request to shut it down over RM50,100 | **Warn.** It's quick to check and risky to miss |
| SYN-000217 | The auditor gave no opinion on 2023, but 2024 was clean | **Mention briefly** |
| SYN-000165 | Growing and profitable, but short-term debts are now slightly more than short-term assets | **Mention briefly** |
| SYN-000511 | Sales fell 33% in two years and profit is almost gone | **Warn,** even though it isn't losing money yet |

I also decided to warn when a company loses money and its day-to-day business uses up cash. All the rules are in [`RUBRIC.md`](RUBRIC.md), which marks the ones I decided and the ones Claude suggested.

## 2. What you built

I tried different ways of splitting the work between code and AI:

| Version | Finds the facts | Writes the summary |
|---|---|---|
| A | Code | Code |
| B | AI, from the raw record | AI |
| C | Code | AI |
| C2 | Code | AI, with better instructions |
| **D (final)** | **Code** | **Code, and AI translates the Malay** |

[`system/facts.py`](system/facts.py) works like a checklist. It goes through the rules one by one and writes a short sentence for each one that matches. [`system/check.py`](system/check.py) then checks the summaries against the records and an answer key.

AI makes one request in the final version, to translate 11 descriptions. They're all in [`system/translations.json`](system/translations.json), so a person can check them in a minute.

**Model:** `gemini-3.5-flash-lite`, on Google's free tier. I tried `gemini-4-helium` first, but it only allows 20 requests a day. Every AI reply is saved in `runs/`.

To run it:

```bash
uv run python -m system.final
uv run python -m system.check d-final final
```

## 3. How you know whether it's good

**I made an answer key.** I used 24 companies, picked to cover court cases, losses, audit problems, missing accounts and companies with nothing wrong. Claude and Gemini each labelled them without Gemini seeing Claude's answers, and they agreed on 20 of 24. My rules settled three of the rest, and I decided the last one.

**I kept 12 companies for the final score.** I improved the system using the other 12, froze everything, then scored these:

| | A: code only | B: AI, raw record | C: AI, checked facts |
|---|---|---|---|
| Missed warnings (of 10) | 0 | 0 | 0 |
| Wrong facts | 0 | 4 | 0 |
| Too serious or too mild | 0 | 3 | 0 |

B's mistakes sounded believable. It said a director "owns most of the company" when they own none of it. Better instructions didn't fix B.

**I tested the checker too.** We put mistakes into good summaries on purpose. At first it missed 27 of 43 wrong percentages. After fixes, it caught 292 of 293 planted mistakes. It's still not perfect: it missed 2 of B's 4 wrong facts, and those were found by reading.

**I read summaries blind.** The scores couldn't separate code from AI, so I compared pairs without knowing which was which:

| Round | Preferred code | Preferred AI | No real difference |
|---|---|---|---|
| 1: A against C | 5 | 0 | 3 |
| 2: D against C2 | 2 | 2 | 6 |

- **Round 1:** I noticed the AI left out how much sales had changed. The checker had never looked for that. But the instructions hadn't asked for it either, so I ran a fairer second round.
- **Round 2:** it was a tie. I liked the AI's bullet points, so I added them to the final version. I kept code because it's simpler, always uses the same layout, and never passes the figures through an AI.

**Reading also found a hole in my rules.** SYN-000476 said "Nothing stands out", even though its sales fell 36% and its profit fell 88% in two years. One cut-off was too strict. I fixed it, and SYN-001355 now gets a warning too. The scores had been perfect and never showed this.

**What I can't claim**

- **The perfect scores don't mean the system is perfect.** Claude helped write both the rules and the answer key, and one rule came from a company in the final 12.
- **I'm not a finance expert, and both labellers were AI.** Someone who does this job might disagree with us.
- **It's a small test:** 24 companies, 18 blind pairs, one reader and one run of each prompt.
- **The final version has no fresh test.** I changed a rule and the layout after the scoring.

## 4. What you'd do next, and how you'd keep improving it

1. **Ask the people who do this job.** I'd have two or three of them label the other 26 companies without AI. This is the biggest gap in my work.
2. **Rank the warnings.** Half the companies (25 of 50) say "Worth a closer look", so the team needs to know which to open first.
3. **Check that summaries really help.** Do people decide faster with one, and do they reach the same decision?
4. **Review the cut-offs with the team,** such as "sales down 30% and profit down 80%".
5. **Learn from misses.** Each time someone finds a problem the summary didn't mention, add it to the answer key, and test every rule change against the whole key before using it.

## AI tools I used

- **Claude Code** wrote the code, drafted the rules and this case study, labelled the 24 companies, and suggested much of the testing.
- **Gemini** labelled the same 24 companies separately, and wrote the summaries for B, C and C2.
- **I** made the decisions in section 1, settled the last disagreement, did both blind reads and chose the final design.

**Time spent:** [fill in your hours]
