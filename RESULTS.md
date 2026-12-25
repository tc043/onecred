# Results

Model for B and C: `gemini-3.5-flash-lite`, temperature 0. Every reply is saved in `runs/`. Scores come from `python -m system.check <version> <tune|final>`.

## 12 held-back companies (10 must-mention warnings), scored once after freezing everything in commit `fe99530`

| | A: no AI | B: AI reads the raw record | C: AI reads checked facts |
|---|---|---|---|
| Missed warnings | 0 | 0 | 0 |
| Statements that don't fit the record | 0 | 2 (4 when read by eye) | 0 |
| Sounded too serious | 0 | 1 | 0 |
| Sounded too mild | 0 | 2 | 0 |

## 12 tuning companies (12 must-mention warnings)

| | A | B round 1 | B round 2 | C round 1 | C round 2 |
|---|---|---|---|---|---|
| Missed warnings | 0 | 1 | 3 | 0 | 0 |
| Mentioned without the key amount | 0 | 3 | 0 | 0 | 0 |
| Statements that don't fit the record | 0 | 8 | 4 | 0 | 0 |
| Sounded too serious | 0 | 2 | 2 | 0 | 0 |
| Sounded too mild | 0 | 1 | 3 | 0 | 0 |

Round 2 used clearer instructions for both B and C.

## Read these numbers with care

- **The answer key and the rules in `facts.py` are not independent.** Claude wrote the code and one of the two label sets, and had seen the held-back labels. The rule about large settled claims came from a held-back company (SYN-000397). So 0 misses for A and C shows that the code follows the rubric, not that the rubric is complete.
- **B got the rubric in its prompt**, so it is a fair test of whether the model can apply the rules by itself.
- **The checker is not perfect.** It missed two of B's mistakes on the held-back companies: both give the filing date of a case against SYN-000397 as the date of the judgment. It was frozen by then, so the table shows its original count and the count by eye.
- **24 companies is a small sample,** and it has more troubled companies than the full 50.
- **One run per version.** Another run could differ.
- **Version C on all 50 companies:** the checker found nothing wrong, and no warning or smaller point lost its amount. But C left out the yearly change in sales for 40 of 42 companies, although it was given it. The checker didn't look for that. C's instructions asked for sales, profit and cash but did not ask for the change, so part of this is the prompt's fault. Reading for made-up reasons turned up two small ones the checker can't see: C says SYN-001298 and SYN-001560 have one year of accounts *because* they are new. That is likely, but the record doesn't say it.

## Blind read, A against C

One reader (me), 8 companies outside the labelled set, sides shuffled, versions hidden.

| Preferred A (no AI) | Preferred C (AI) | No real difference |
|---|---|---|
| 5 | 0 | 3 |

- In all 5 pairs where A won, C had left out the change in sales. In the one pair where C kept it, the result was "no real difference". I wrote no reasons down at the time, but afterwards, when Claude pointed out the missing sales change, I confirmed that was what I had noticed. A also has headings, which may have helped.
- 8 pairs and one reader show a preference, not proof.

## Version D, the final one

Version A's code, plus English translations of the 11 different Malay business descriptions (12 companies). The translations came from `gemini-3.5-flash-lite` in one request and are all in `system/translations.json`. The opening line now also says "Registered in ...", because many companies work in a different state from the one they are registered in.

| | 12 tuning companies | 12 held-back companies |
|---|---|---|
| Missed warnings | 0 of 12 | 0 of 10 |
| Statements that don't fit the record | 0 | 0 |
| Wrong seriousness | 0 | 0 |

The checker found nothing wrong in all 50. These scores carry the same warning as version A's: the code and the answer key share the same thinking. D itself was not in the blind read; A was.

### A rule fixed after the blind read

SYN-000476 and SYN-001355 said "Nothing stands out", although sales had fallen 36% and 35% in two years and profit 88% and 86%. The rule needed profit under 1% of sales, and they were at 1.1% and 2.0%. It now needs profit to be down 80% or more, so both get a main warning.

- The scores could not show this: neither company is in the 24 labelled ones. It came up because the reader noticed the sales change in SYN-000476.
- Only version D has the new rule. A, B and C are kept as they were when they were compared. The rule was changed after the held-back companies were scored, so D's scores on them are a check that nothing broke, not a fresh test.

## Second blind read, D against C2

C2 is version C again, this time asked for the change in sales and given the same headings as D. It passed every check on all 50 companies. Ten new pairs, mostly summaries with something in them, sides shuffled.

| Preferred D (code) | Preferred C2 (AI) | No real difference |
|---|---|---|
| 2 | 2 | 6 |

- Reasons for choosing C2: "bullet points, easier to read" and "bullet points are nice". Reasons for choosing D: C2's last line was "kinda weird" and "just better".
- C2's layout for the figures varied from one company to the next. D's is always the same.
- All four preferences went to the summary on the right (two for each version), so where a summary sits on the page may matter.
- D's figures became bullet points after this, so the current D was not itself in a blind read. All checks were run again and passed.
