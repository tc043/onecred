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
- **Version C on all 50 companies:** the checker found nothing wrong, and no amount from the facts was dropped. Reading for made-up reasons turned up two small ones the checker can't see: C says SYN-001298 and SYN-001560 have one year of accounts *because* they are new. That is likely, but the record doesn't say it.

## Still to do

- A blind read of A against C by a person. The automatic scores can't separate them.
