# Marram & Moth (Ellie) intel

## Worked quarter (Jun–Aug): Tom's method
Source: `worked-examples/marram-moth/tom-working-papers/Marram & Moth Working Papers Q2 Aug 2026.xlsx`, sheets W0–W8.

- **W1 Bank:** closing balance £40,596.25, which is September's opening balance.
- **W2 Sales:**
  - Shopify gross = charges by transaction month.
  - Output VAT = the `Taxes` column in the orders export, less 1/6 of refunds.
  - Shopify fees = processing fees + the £25 plan.
  - Etsy fees = the total on Etsy's monthly VAT invoice.
  - Fees from both platforms are reverse-charged at 20%.
- **W3 Purchases:** imports by MRN. Freight is zero-rated; brokerage carries 20% VAT.
- **W5:** query log. Twelve loose ends became three WhatsApp questions.
- **W6:** journals.
- **Return 26A2:** Box 1 = sales VAT £7,650.03 + reverse charge £578.28 + postponed import VAT (PVA) £1,995.59 = £10,223.90.
  - Box 4 £4,198.70, Box 5 £6,025.20.
  - Box 6 £41,139 includes the reverse-charged fees.
  - Box 7 £21,035.
- **Etsy rule:** each Monday deposit is the net of the previous Monday to Sunday. Every deposit from June to November reconciles to the penny.
  - Example: £965.22 on 8 Jun (bank line 8) = sales £1,132.45 less fees and ads.
  - Bank holiday edge case: the Tuesday 1 Sep deposit includes Monday 31 Aug.
- **Shopify rule:** paid out 3 working days later, fee 2% + 25p.
  - Example: SHPO-2026-5001 on 4 Jun = £200.43, bank line 3.

## Open-quarter issues (Sep–Nov)
1. **Negative Shopify payout of −£23.50 on 21 Oct**
   - Payout SHPO-2026-5099 shows as "withdrawn".
   - Breakdown: £59.95 charge − £1.45 fee − £14 refund on #MM-1883 − £58 chargeback on #MM-1342 − £10 dispute fee.
   - The data doesn't line up:
     - #MM-1342 is dated 28 Sep, but its internal ID is out of sequence.
     - It was paid by Amex, but the chargeback says Visa.
     - The item is a £58 Kantha throw, while her WhatsApp says "print".
     - WhatsApp says the parcel was delivered; the voice note says "never came".
   - Ellie decides whether to contest the chargeback.
   - Fiona decides on VAT: a chargeback is not a credit note, so the £9.67 VAT stays due and is recovered later through bad debt relief.
2. **The £12.40 duplicate Etsy fee credit (14 Sep)** clears the receivable in account 1105. It does not reduce the reverse-charge base.
3. **Etsy reverse-charge invoices**
   - Sep £645.70, Oct £844.45, Nov £1,107.57 (includes £54 of ads).
   - Together with Shopify fees and the plan (£1,050.39), these are reverse-charged.
4. **C79 shipment** (MRN 26GB09184890005005, Olaria)
   - Import VAT of £716.05 was paid on Seabright's deferment account and recharged on SB-2026-7089.
   - Claim it in Box 4 only, from the C79. Don't put it in Box 1, and don't claim it twice from the forwarder's invoice.
5. **October PVA statement** has arrived in `this-week/marram-moth/pva/PVA_Statement_2026-10.pdf`: £1,789.69.
6. **November PVA statement** isn't out yet. The customs entries add up to £1,570.74, so use that as an estimate.
7. **Jaipur duty of £531.97** (12%, no origin declaration) goes into stock cost. It is not VAT. A trade preference might reduce it, but that's unconfirmed.
8. **Accruals.** Two invoices were accrued in Q2 and paid in September: don't claim them again. Unpaid at 30 Nov:
   - IWP-2026-138
   - PW-2611-994
   - SB-2026-7391
   - Lino €3,960 and Olaria €4,640 (at 1.1930)
9. **No missing invoices, and nothing personal.**
   - The £1,200 "E MARSH DLA REPAY" lines are repayments of her director's loan.
   - Two receipts as photos have no VAT number (£22 of input VAT). Fiona decides.
10. **Stocktake** (`stock/Stocktake 30 Nov 2026.xlsx`)
    - Stock is valued at retail price. It should be at the lower of landed cost and NRV.
    - E169 is `=SUM(E2:E160)`, so it misses rows 161–168 (£3,294). The real total is £59,370, not £56,076.
    - Invoice OA-2026-128 has a line at €409.80 for 1 unit, which looks like an outlier.
11. **Deadlines tracker row 13** is wrong.
12. **"Is Etsy worth it?"**
    - Etsy fees: about £13.95 per £100 of sales (£2,597.72 on £18,627.35).
    - Shopify: about £2.63 per £100.

## This week
- **Voice note** (`transcripts/PTT-20261203-WA0001.txt`):
  - Q1 (October PVA): the WhatsApp the next day ("got in!!") answers it.
  - Q2: "the chargeback", which is only part of the answer.
  - Q3: the Lisbon mugs were the October shipment (MRN 26GB10145210006006, cleared 14 Oct).
- **WhatsApp re-export:** adds only lines 44–46. Dedupe the history.
- **Still open:** the November PVA statement, whether to contest the chargeback, stock at cost, and the duty preference.

## Rough draft VAT return 26A3
| Box | Amount | Built from |
|---|---|---|
| 1 | £14,377.52 | Sales £9,638.63 + reverse charge £729.62 + PVA £4,009.27 (Nov estimated) |
| 4 | £8,090.74 | UK purchases £2,635.80 + reverse charge £729.62 + PVA £4,009.27 + C79 £716.05 |
| 5 | £6,286.78 | Box 1 − Box 4 |
| 6 | £51,837 | |
| 7 | about £40,600 | |
