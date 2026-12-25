# What a good summary does (draft)

**Reader:** someone vetting suppliers and partners. After about 20 seconds they should know whether to look closer, and why.

`[mine]` = decided from a real example. `[proposed]` = suggested by Claude; keep, change or delete.

## Main warning: goes first

1. An open or successful court request to shut the company down, whatever the amount. `[mine: open requests, SYN-001389]` `[proposed: successful ones]`
2. The company is being wound up. `[proposed]`
3. A court judgment against it for more than the cash it holds. `[proposed]`
4. It made a loss and its day-to-day business used up cash in the latest year. `[mine]`
5. It owes more than it owns (negative equity). `[proposed]`
6. The latest audit was not clean. `[proposed]`
7. There are no financials, so its financial health can't be judged. `[proposed]`
8. A recent court claim bigger than the company's equity, even if it was settled. `[proposed: both AIs flagged SYN-000397]`
9. Sales and profit have both collapsed, even if it isn't losing money yet. `[mine: SYN-000511, SYN-000476, SYN-001355]` In code: across the accounts, sales down 30% or more and profit down 80% or more. The first cut-off, profit under 1% of sales, missed SYN-000476 and SYN-001355.

## Brief mention: one short line

1. An older audit problem followed by clean accounts. `[mine: SYN-000217]`
2. Short-term debts now exceed short-term assets, but the company is profitable. Give the trend. `[mine: SYN-000165]`
3. Any other pending case or judgment against it. `[proposed]`
4. A missing financial year. Never call a two-year change "year on year". `[proposed]`
5. Directors who own most of the company were appointed in the past year. `[proposed: raised by Gemini]`
6. Back in profit after earlier losses. `[proposed]`
7. Only one year of accounts. `[proposed]`
8. Changed its name in the past year. `[proposed]`

## Leave out

- Settled, withdrawn and dismissed cases, except under main warning 8. `[proposed]`
- Cases the company brought against others. `[proposed]`
- Ratios with no plain-English meaning attached. `[proposed]`

## Always

- Every claim matches the record. `[proposed]`
- Say how much sales changed from the year before. `[mine: from the blind read]`
- Court dates are filing dates. Never say when a case was settled or decided. `[proposed]`
- If nothing stands out, say so. Don't invent concerns. `[proposed]`
- Say what to check, not "approve" or "reject". `[proposed]`
