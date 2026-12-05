# Jordan Lee intel

## Headline: the VAT threshold
- Jordan's rolling 12-month UK turnover, counted by invoice date from `clients/jordan-lee/invoices/Invoices 2025-26.xlsx`:
  - Aug 2026: £84,500
  - Sep 2026: £87,800 (Copperline's £3k retainer starts)
  - Oct 2026: £91,300, crossing the £90,000 threshold
  - Nov 2026: £94,400
- Counting by date paid gives the same month: October (£90,700).
- Parallax (US) work is outside the scope of UK VAT under the B2B general place of supply rule, so it doesn't count toward the threshold. The invoices say so. If the US work did count, he would have crossed in May 2026.
- Result: he should have notified HMRC by 30 Nov 2026 (already passed), and he is registered from 1 Dec 2026. That is a late-notification penalty risk.
- VAT is about 1/6 of roughly £9.4k a month of UK sales, about £1.5k a month. Copperline's SOW clause 03 accepts VAT invoices; smaller clients may not.
- The engagement letter (item 03) excludes VAT, incorporation and contract reviews. Fiona needs to quote these separately and take instructions from Jordan himself, not his assistant.

## Lie detector: the £3,000
- Bank line: `jor-ob-202611-0025`, 2026-11-06 10:14, FPI £3,000, "FPI J LEE", no reference.
- The assistant says it's a client rush job and asks to book it as income, with an invoice to follow (`this-week/jordan-lee/email/01_2026-12-01_0914_assistant_reply.eml`).
- Jordan says it's his own savings, moved across before rent went out (`this-week/jordan-lee/transcripts/00000004-AUDIO-2026-12-03-22-14-00.txt`, voice note 3 Dec 22:14).

What favours Jordan:
- The payer is J LEE, his own name.
- No invoice exists: JL-2026-075 to 084 run with no gaps.
- No email mentions a rush job.
- Copperline's November retainer was paid separately on 13 Nov.
- Creekway (his USD account) sent nothing that day.
- He has a pattern of FPO "J LEE SAVINGS POT" payments out (£5,100 over Sep–Nov).
- The assistant is unreliable elsewhere: it calls the gym and groceries "business", says the Parallax invoice is "in hand" when it is 41 days overdue, and attaches a duplicate receipt (`Renderforge_RFG-8941_copy.pdf`).

What still doesn't add up:
- Rent left on 2 Nov, before the credit on 6 Nov.
- The balance was about £17.9k, so he didn't need a top-up.
- There is no savings-account statement in the pack.

Action: treat it as a transfer, not income, and ask Jordan for the savings statement.

## Pending to Booked (Nov feed to `this-week/jordan-lee/bank/transactions-2026-11-28_to_2026-12-04.json`)
| Pending line | Booked line | Amount |
|---|---|---|
| `jor-ob-pend-20261129-01` hotel preauth | `jor-ob-202612-0002` Bishopsgate Townhouse | −£150.00 became −£118.40 |
| `pend-20261129-02` Midland Rail | `202612-0003` | −£89.50 |
| `pend-20261130-01` Shoreditch Coffee | `202612-0005` | −£14.80 |
| `pend-20261130-02` NQ Grocers | `202612-0006` | −£26.45 |

- Authorisation numbers carry over (AUTH-88201 became POS-88201).
- Lines `jor-ob-202611-0117` to `0122` appear in both feeds: dedupe by TransactionId.
- Value dates are in November, although booking dates are in December.

## Mixed personal and business spending
Personal, all through the Foundry account:
- Rent £3,450, council tax £426, energy £258, gym £144
- Groceries £1,808.66 (60 transactions), takeaway £526
- Transfers to savings £5,100

Business:
- Cotton Mill (coworking) £720, Keane & Keith fees £576, mobile £115.20
- Pennine workstation £2,400 (deductible on the cash basis)
- London rail and hotels (the Shoreditch SOW has Jordan arranging his own travel)

FX and receipts:
- USD is converted at the HMRC monthly rate for the month received. Transfers from Creekway into Foundry are not income.
- JL-2026-062 ($4,000, due 25 Oct) is unpaid.
- The receipt file `receipt (4).pdf` is Midland Rail MER-62518, £96.40.

## 31 Jan 2027 (`firm/last-year/Jordan_Lee_2025-26_SA_Draft_Tom.pdf`)
| Line | £ |
|---|---|
| Profit (UK 71,150 + US 8,823.94 − expenses 10,123.94) | 69,850 |
| Tax (15,372) + Class 4 NI (2,653.60) | 18,025.60 |
| Less payments on account (2 × 3,357.90) | −6,715.80 |
| Balancing payment | 11,309.80 |
| First 2026-27 payment on account | 9,012.80 |
| **Total due 31 Jan 2027** | **20,322.60** |

- That is 5.4 times last January; he expects "roughly like last January".
- The second payment on account (£9,012.80) is due 31 Jul 2027.

What the records can't establish:
- Receipts behind the 2025-26 expenses
- Proof that the July payment on account was paid
- Other income, pension, student loan
- Fiona's sign-off on the draft

Also: 2026-27 is running higher (about £67k UK plus £20k US so far), so don't advise reducing payments on account.
