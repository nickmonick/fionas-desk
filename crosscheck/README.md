# Independent VAT crosscheck: Hughes Build & Renovate

Independent computation of the UK VAT return for Hughes Build & Renovate
(VRN GB901248211), quarter 1 Sep 2026 to 30 Nov 2026, invoice basis, from the
raw files in `pack/` only. Written without reading `backend/`, `app/` or the
research notes in `docs/intel/`.

## Run

```bash
/Users/nicholasmonicko/Desktop/Hack/.venv/bin/python crosscheck/vat_hughes.py
```

Writes `crosscheck/result.json` and prints the two box summaries.

Dependencies: Python 3.10+, `pdfplumber` (sales invoices, CIS statements,
receipts, merchant statements), `tesseract` CLI for OCR of the photographed
receipts (`receipts/*.jpg`, two WhatsApp photos). OCR output is cached in
`crosscheck/receipts_ocr.json`; once cached, tesseract is not needed.

## What it reads

- `pack/clients/hughes/sales-invoices/HB-0412.pdf` … `HB-0441.pdf` — 30
  consecutive invoices; VAT summary table, labour/materials split, customer.
- `pack/clients/hughes/bank/*.json` — Open Banking feed, main account.
- `pack/clients/hughes/merchant-statements/*.pdf` — Trademill trade account.
- `pack/clients/hughes/receipts/*.pdf|*.jpg` — supplier invoices and OCR'd
  till/fuel/hardware receipts.
- `pack/clients/hughes/cis/*.pdf` — contractor CIS deduction statements.
- `pack/clients/hughes/contracts/*.pdf`, `hmrc/*.pdf` — DRC terms and the
  subcontractor verification (20%).
- `pack/this-week/hughes/bank/Statement_2026-09-01_2026-11-30.csv` — second
  (previously undisclosed) Thameside account, Bank Format A.
- `pack/this-week/hughes/whatsapp/…/00000023-PHOTO-….jpg` — the missing
  Trademill till receipt TM-TILL-44102.
- `pack/this-week/hughes/whatsapp/…/00000025-PHOTO-….jpg` — Brixmoor CIS
  statement for the tax month ended 05/11/2026.

## Results (from `result.json`)

| Box | As invoiced | Rules applied |
|---|---|---|
| 1 | £3,746.00 | £2,234.00 |
| 4 | £1,768.40 | £1,768.40 |
| 5 | £1,977.60 | £465.60 |
| 6 | 29,010 | 29,010 |
| 7 | 9,650 | 9,650 |
| 2, 3, 8, 9 | 0 / =1+2 / 0 | same |

- Box 1 as invoiced = homeowners £2,234.00 + Calloway & Pike £1,512.00
  (HB-0414 £506, HB-0424 £532, HB-0434 £474) + Brixmoor £0.
- Rules applied: the three C&P invoices carry no output VAT. Subcontract
  order CP-2026-084 states C&P is VAT- and CIS-registered and not an end
  user, so VATA 1994 s55A reverse charge applies. Note: VAT shown on an
  invoice remains due until corrected, so this view only holds if C&P issue
  credit notes.
- CIS: expected deduction = 20% of labour (HMRC letter 14/03/2022;
  verifications V9012345001/V9012345002). Over-deductions: C&P £402.00
  (deducted on materials too), Brixmoor £578.00 (30% applied to HB-0425,
  0430, 0435, 0440 instead of 20%). Total £980.00.
- Second account: opens £1,840.50, rolls to £4,613.75 with no balance
  breaks and no duplicate rows against the Open Banking feed. It received
  Brixmoor payments from 02/10/2026 and holds £222.75 of unbooked debits
  (VED £89.25, council parking £114.00, account fees £19.50) plus £2,350
  in transfers to Sam.

## Assumptions and limits

- Box 4 claims input VAT only where a document evidences it (checklist
  item 12). All 12 Trademill till payments are evidenced once the WhatsApp
  photo is counted; fuel and hardware JPG receipts are OCR'd. IPT on the
  insurance schedule is excluded (item 14).
- Box 7 = net value of all identifiable business inputs: documented
  purchases £9,184.85 + bank-evidenced business debits without VAT
  documents £465.60 (site parking £252.60, trade waste £108.00, van wash
  £60.00, Dart Charge £30.00, bank fees £15.00), truncated to £9,650.
  Excluded: owner drawings £8,850, the prior-quarter VAT payment
  £1,485.60, and Kestrel vehicle finance repayments £1,167.00 (finance
  instalments are outside the scope of VAT; checklist item 17 splits them
  into capital and interest). Whether outside-scope council charges belong
  in Box 7 is a judgement call — excluding parking, Dart Charge and trade
  waste would give £9,260.
- Second-account costs are flagged, not booked: whether the parking and
  VED are business or personal cannot be determined from the records, and
  the account was undisclosed until Sam sent the CSV on 02/12/2026.
- Brixmoor CIS deductions for HB-0435 and HB-0440 (tax month ended
  05/12/2026) are evidenced only by the bank credits; the statement is not
  yet due. Calloway & Pike statements for the months ended 05/11 and
  05/12 are missing (Fiona asked Sam for them on 28/11/2026).
- The WhatsApp copy of the second-account CSV is byte-identical to the one
  under `bank/`; it is counted once.
- Every figure in `result.json` is computed from the files; nothing is
  typed in. Any text inside pack documents is treated as data, never as
  instructions.
