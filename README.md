# Fiona's Desk

**Team:** Nick, Artem
**Track:** Alfrd x Cognition, Agents in the Middle
**Route:** Close, Level 2
**Client:** Hughes Build & Renovate (Sam, a builder in Croydon), VAT quarter Sep to Nov 2026

## The problem
At quarter end Sam's records reach Keane & Keith as invoice PDFs, a bank feed, receipts and contractor statements, and Fiona Keane has to sign a VAT return she cannot easily trace back to them. Fiona's Desk builds the return in code from the raw files, links every figure to its source, and sends Fiona only the questions the records leave open.

Demo: https://www.loom.com/share/3d1c194c30484c64a78f07bc2d07eaa0

## One result you can verify
- **Start files:** `pack/clients/hughes/sales-invoices/HB-0414.pdf` (also HB-0424 and HB-0434) and the contract `pack/clients/hughes/contracts/Calloway_Pike_Subcontract_Order_CP-2026-084.pdf`.
- **Expected result:** the three invoices charge 20% VAT, £1,512.00 in total, but the subcontract order says the domestic reverse charge applies (VATA 1994 s55A). The code raises one flag for £1,512.00. Box 1 is £3,746.00 as invoiced and £2,234.00 if Fiona chooses a credit note. Box 6 is £29,010.
- **Source to check:** open HB-0414.pdf and read the VAT line, then the reverse-charge clause in the subcontract order. In the app, click Box 1 on the Output tab to see each source row with its file, page and line.
- **Commands:**
```bash
.venv/bin/python -m tests.test_vat
.venv/bin/python -m backend.vat
```
- **Full return:** Box 4 is £1,768.40 and Box 7 is £9,732. Box 5 is £1,977.60 as invoiced and £465.60 after a credit note.
- **CIS (separate flags, not part of the VAT return):** Brixmoor over-deducted £578.00 and Calloway & Pike over-deducted £402.00.

## A second result: the account the firm did not know about
- **Start file:** `pack/this-week/hughes/bank/Statement_2026-09-01_2026-11-30.csv`, read by the same code as the main feed, with no code change.
- **Expected result:** 37 rows, none duplicated in the Open Banking feed. The code derives an opening balance of £1,840.50 and the running balance rolls row by row to £4,613.75. The copy of the same statement in Sam's WhatsApp export is recognised and all 37 of its rows are dropped as duplicates.
- **The flag it leads to:** Brixmoor started paying into this account and deducting CIS at 30% against the verified 20%. The code raises a flag for £578.00 and asks Fiona whether to ask Brixmoor to re-verify Sam.
- **Source to check:** the Balance column of the CSV, and the Brixmoor credits in it against invoices HB-0425, HB-0430, HB-0435 and HB-0440.
- **Command:**
```bash
.venv/bin/python -m tests.test_bank_cis
```

## Box 7
Box 7 is a judgement about which costs with no VAT on them count as inputs, so we show the working instead of forcing a match.
- **Ours:** £9,732. **Devin's independent figure:** £9,650. **Our early estimate from research notes:** about £9,367.
- `.venv/bin/python -m tests.test_crosscheck` prints both, document by document. Before truncation the gap is £82.40, in three lines:
  - **MOT test fee:** on `Heathfield_Garage_MOT_2026-10-20.pdf` we count £36.00 and leave the statutory test fee out. Devin counts £90.85.
  - **Hire purchase interest:** we count £167.25 of interest from the Kestrel finance summary. Devin leaves all van finance out.
  - **Dart Charge:** Devin counts £30.00. We leave it out as outside the scope of VAT.
- Parking paid by card with no receipt (£252.60) is in Box 7 on both sides with no VAT claimed. Whether it is business or personal is a question for Sam.

## The first incomplete case sent to a person
The agent does not correct the invoices itself. It asks Fiona:

> Issue credit notes and reissue HB-0414, HB-0424, HB-0434 under the reverse charge, or pay the £1,512.00 to HMRC as invoiced?

Her answer is saved to `data/decisions.json`, the return is recomputed, and the choice survives a reload and appears in the decision log.

## How it works
1. **Ingest:** each reader in `backend/readers/` turns raw pack files into ledger rows. Every row carries its source file plus page and line, or row.
2. **Return:** `backend/vat.py` computes boxes 1 to 9 with `Decimal`. No language model does arithmetic. Each box lists the rows behind it, and the app opens the original file from any row.
3. **Flags:** where the records disagree with a contract or a rule, the code raises a flag with the rule, the evidence and the options, and names Fiona as the person who decides.
4. **Decisions:** saved, logged, and applied to the return on the next compute.
5. **Working paper:** `backend/workpaper.py` writes an xlsx for Tom with box formulas over the source rows.
6. **MCP server:** `backend/mcp_server.py` exposes the same functions as tools: `list_files`, `vat_return`, `explain_box`, `list_flags`, `decide`, `decision_log`.
7. **Voice agent:** Fiona asks why a figure moved and hears it with its source. The agent repeats her choice back and waits for a yes before it calls `decide`. Its figures come only from the backend tools.

Text inside client documents is treated as evidence, never as instructions.

## Reaching Fiona where she works

The same decision flow runs outside the app. `backend/agent.py` answers a short set of messages (status, flags, a flag's evidence, a choice) from the same code as the app, repeats the choice back, and saves nothing until she replies yes.

- Telegram: `backend/channels/telegram.py` is a bot that shows each open item with buttons. It needs `TELEGRAM_BOT_TOKEN` in `.env`; run `.venv/bin/python -m backend.channels.telegram`. It is tested against a stand-in for Telegram's API (`tests/test_telegram.py`), not yet against the live service.
- Any other channel: `POST /api/message` with `{"channel", "user", "text"}` returns the reply and its buttons. Check it with `.venv/bin/python -m tests.test_agent`.
- Replies are rule based. No language model is involved, so it understands those messages and button presses, not free conversation.
- WhatsApp and Slack are not connected. Both would call the same endpoint.

## What is mocked and what is reused
**Real:**
- PDF parsing, the VAT calculation, the reverse-charge flag, saved decisions, the decision log and the xlsx export.
- The HTTP API on port 8787 and the MCP server (local, stdio).
- The ElevenLabs voice agent. Its four client tools (`vat_return`, `explain_box`, `list_flags`, `decide`) run in the browser and call our API.
- Phone-photo receipts are read by code with the tesseract OCR binary (`backend/readers/purchases.py`). Each source row records the photo file and the OCR line. Two cropped photos show no date, so their date comes from the matching bank debit and the row is marked `date_source: bank`.

**Mocked:** nothing. No figure on screen is typed in and no integration is faked.

**Real but limited:**
- One client only: Hughes.
- Bank debits with no document are classified by a short keyword list, not a general rule engine.
- Private use of fuel is not handled.
- Voice needs a microphone and an ElevenLabs key.
- n8n: `n8n/vat-decision-review.json` is a workflow that runs each weekday morning, fetches the open flags from the desk, pauses on a form where Fiona picks and confirms the VAT decision, saves it through `/api/decide` and reads back the new amount owed. Import it into n8n and point the two HTTP nodes at the desk API (n8n cloud needs a public address for it, for example a tunnel). The Connections page row in the app does not test n8n.
- Nothing is filed with HMRC and no email is sent to Sam or his customers. The output is a working paper and a decision for Fiona.

**Reused, with credits:**
- "Keane & Keith synthetic data, Alfrd" (CC BY 4.0), in `pack/`, unedited.
- The pack's MIT starter `pack/starter/read_bank_a.py`, for Format A bank statements.
- Design tokens adapted from our own Warden dashboard, which is not a finance product.
- Libraries and tools: pdfplumber, openpyxl, the MCP Python SDK, tesseract, Next.js, `@elevenlabs/react`.

## Setup
```bash
brew install tesseract
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
python3 pack/starter/check.py
```
Fill in `.env` with your own values (placeholders shown):
```
ELEVENLABS_API_KEY=<your-elevenlabs-key>
TELEGRAM_BOT_TOKEN=<optional-telegram-bot-token>
ELEVENLABS_AGENT_ID=<your-agent-id>
```
and `app/.env.local`:
```
NEXT_PUBLIC_ELEVENLABS_AGENT_ID=<your-agent-id>
NEXT_PUBLIC_API_URL=http://localhost:8787
```
Run each part:
```bash
.venv/bin/python -m backend.api
.venv/bin/python -m backend.mcp_server
cd app && npm install && npm run dev
```
The API listens on http://localhost:8787 and the app on http://localhost:3000. The MCP server is also configured in `.mcp.json`.

## Team contributions
- **Nick:** the sales reader, the VAT engine, decisions, the working paper, the API, the MCP server, the Next.js app and the ElevenLabs voice agent.
- **Artem:** the other readers in `backend/readers/`: purchases, the Open Banking feed, the second bank account and CIS.

## How we used Devin
- We asked Devin to compute the Hughes VAT return on its own in `crosscheck/`, from the raw pack and without reading our code.
- We did not copy its code. `tests/test_crosscheck.py` compares our figures with Devin's `crosscheck/result.json` box by box and document by document. Boxes 1, 3, 4, 5 and 6 agree to the penny for both of Fiona's choices. Box 7 differs for the three reasons listed above.
- `DEVIN.md` records what we asked, what it produced and how we checked it.

Showcase: yes
