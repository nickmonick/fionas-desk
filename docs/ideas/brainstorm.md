# Brainstorm, Sat 5 Dec 2026, 11:30 (Nick + Artem, ~3h build)

The hard question here is the interface: where Fiona, Tom and the clients already work. All the facts below come from `intel/*.md` and were spot-checked against the pack. Sam's voice note answers 2 of 3 questions. Brixmoor's CIS PDFs come out cleanly with pdfplumber. `read_bank_a.py` already reads the Thameside CSV.

Expert moves: reconcile to the penny first, cite the rule next to each flag, run Fiona's own `firm/checklists` items as named checks, and make each hand-off one question to one person with the money at stake. Code reads, matches and does the maths; the LLM only classifies, drafts and judges.

---

## 1. "The Working Paper" (Hughes VAT 26A3 as Tom's own xlsx)
- **Pitch:** we run it on Sam's raw files, and Tom gets back the same working-paper workbook he already makes by hand (W0-W8 style, like the worked example). Every VAT box cell is a formula over listed source rows, and each row has a hyperlink to its file and line. A "Queries" sheet holds the flags. Fiona types Y or N in column F, we re-run, and the boxes update.
- **Route:** Close L2. **Client:** Hughes.
- **User and moment:** Tom in the first week of December, preparing VAT due 7 Jan. Fiona reviews before sign-off.
- **Demo:**
  - 0:15 Raw `clients/hughes/` plus `this-week/hughes/bank/Statement_...csv` (a new account), dropped in with no code change. It is deduped against the Open Banking feed.
  - 0:35 Box 6 £29,010. Click through to homeowners £11,170 + C&P £7,560 + Brixmoor £10,280. Sam's sheet says £24,924 because he booked income net of CIS.
  - 0:55 The flag: HB-0414/0424/0434 charge 20% VAT, but the order CP-2026-084 says reverse charge (VATA s55A, checklist item 8). That is £1,512 of output VAT. Box 5 is £465.60, not £1,977.60.
  - 1:10 Second flag: C&P deducted CIS on materials (£402), and Brixmoor switched to 30% (£568). £970 of CIS was over-deducted.
  - 1:20 Hand-off: *"Fiona, credit-note and reissue the three C&P invoices, or pay the £1,512 shown? And shall I ask Brixmoor to re-verify Sam? Their statement photo shows V...099, his number is V...001."* Fiona types N, and Box 1 changes to £2,234.
- **Issues shown:** Hughes A, B, C, D (Q2 MTD missed HB-0420), F (van HP interest only), H.
- **Side quests:** Never seen it before (Thameside CSV), and the bank-detail change (checklist item 24).
- **Build:**
  - Deterministic:
    - Open Banking JSON reader plus Format A reader, deduped on date+amount+counterparty.
    - Invoice PDF parse with pdfplumber, matched to the bank.
    - CIS rate implied per invoice from paid ÷ gross.
    - Box maths, written with openpyxl (formulas and hyperlinks).
  - LLM: only the wording of each flag, plus classifying the receipt lines.
  - Risky: parsing invoice PDFs, and reading the WhatsApp photo, which needs vision.
  - Cut first: the photo (cite the file instead), fuel vs mileage, and the van split.
- **Self-score:** Works 4, Trust 5, Pay 4, 2048 4.

## 2. "Pocket FD, out loud" (Helen, ElevenLabs)
- **Pitch:** Helen asks on a phone call, "how much should I put aside?". She hears "about £1,124 a month, not £800", along with the one rule that moved it (Section 24).
- **Route:** Advise L2-L3. **Client:** Carter.
- **User and moment:** Helen on 4 Dec, the moment of her WhatsApp question, with 31 Jan coming.
- **Demo:**
  - She asks out loud.
  - The agent explains: profit to date £33,085.30, from Hollybush statements p.2 reconciled to Hartwell bank. Her own spreadsheet says a £4,565 net position, which is wrong because mortgage capital and the deposit were treated incorrectly.
  - She corrects it: "my salary went up to £40k". The agent repeats the amount back, she confirms, and the figure recalculates live (40% band, +£400 per £1k).
  - Hand-off before answering anything: *"Fiona, the £2,480.77 on the Oct statement is Flat 2's deposit, sitting in Helen's savings. It looks unprotected (30-day rule, up to 3x penalty), and that's outside our engagement. Do you want to raise it with her first?"*
  - Close: "Fiona will check this before you rely on it", followed by a list of what the records can't tell (Child Benefit charge, pension, student loan).
- **Issues shown:** Carter 1 (Flat 3 Sep rent £0 in Q2), 2 (deposit and TDP), 3 (architect is capital), 4 (Section 24), 7.
- **Side quests:** none directly. Picks up the ElevenLabs prize (a real correction of an amount).
- **Build:**
  - Deterministic: a tax calculator over 3 statements plus the mortgage printouts, kept to about 150 lines with a unit test against £13,490.52.
  - ElevenLabs Agent with one tool, `estimate(salary, …)`.
  - Risky: voice latency and tool-call wiring. Hollybush PDFs could become a reconciliation rabbit hole, so hardcode nothing and parse p.2 only.
  - Cut first: the MTD Q3 figures.
- **Self-score:** Works 3, Trust 5, Pay 4, 2048 5.

## 3. "Agent-to-agent firewall" (Jordan)
- **Pitch:** when a client's AI assistant emails the firm, our agent checks every claim it makes against the evidence ledger. It replies to the assistant only on in-scope facts, and sends contradictions to Fiona.
- **Route:** Chase L3. **Client:** Jordan.
- **User and moment:** Fiona's inbox at 09:14 on 1 Dec.
- **Demo:** the assistant's email is split into claims, and each claim gets a verdict:
  - "£3,000 is a client rush job". Contradicted. The payer is J LEE, invoices JL-075 to 084 have no gap, no email mentions a rush job, Copperline paid on 13 Nov, and his own voice note of 3 Dec says it was savings.
  - "Gym is business": rejected.
  - "Parallax in hand": it is actually 41 days overdue.
  - "Form a company / review a contract": out of scope (engagement letter item 03).
  - Then the turn: while checking, the agent sees his rolling UK turnover crossed £90k in October. Parallax is outside the scope of UK VAT and is correctly excluded. He should have notified HMRC by 30 Nov.
  - Hand-off: *"Fiona, don't reply to the assistant. Jordan crossed the VAT threshold in October and notification was due 30 Nov. Talk to him yourself (you said hold everything)."*
- **Issues shown:** Jordan's £3,000, threshold, scope, and the duplicate receipt.
- **Side quests:** Lie detector, plus Phish-proof for free if we run the same claim checker over the HMRC email.
- **Build:**
  - Deterministic: the rolling-12 threshold from the invoices xlsx, the bank lookup, and the invoice-gap check.
  - LLM: claim extraction from the email and the transcript.
  - Risky: little, because the files are small.
  - Cut first: the reply drafted to the assistant.
- **Self-score:** Works 4, Trust 5, Pay 3, 2048 5.

## 4. "Reply 1Y 2N": Fiona's morning email
- **Pitch:** a nightly close across 3 VAT clients sends Fiona one plain email at 07:00 with five numbered decisions. She replies "1Y 2N 3 ask Maya", and the books, boxes and query list update. There is no app.
- **Route:** Close L3. **Clients:** Larkhall, Hughes, Marram & Moth.
- **Demo:**
  - The email arrives. Item 1 is Bluebell BCI-5512: the PDF says 20% VAT (£720), the XML e-invoice says 0%, and the bank paid £3,600. Beans are zero-rated (VFOOD7720), so £720 of input VAT should not be claimed.
  - Fiona replies. Larkhall Box 4 is recomputed in the reply-back email.
- **Issues shown:**
  - Larkhall 1 (Bluebell), 6 (grinder capitalised), 7 (hot drinks 1/6)
  - Hughes A
  - Marram & Moth 4 (C79 claimed once)
- **n8n:** IMAP trigger, Python close, then a human reply. Qualifies for the prize.
- **Build:** on top of #1. Real IMAP to our own inbox. Risky: three clients' readers in 3h.
- **Cut first:** Marram & Moth.
- **Self-score:** Works 3, Trust 4, Pay 5, 2048 5.

## 5. "One message, not twelve" (Sam, WhatsApp-style chase loop)
- **Pitch:** the agent turns Hughes' loose ends into one message. Sam's voice note comes back and is matched to each question: 2 answered, 1 ignored (the C&P CIS statement). The follow-up asks only for what is still missing.
- **Route:** Chase L2. **Client:** Hughes.
- **Demo:**
  - Q1 is answered, but the new CSV reveals the 30% rate Sam didn't notice. This becomes a new question for Brixmoor, not for Sam.
  - Q2's £212.40 is confirmed by IMG_4489.
  - Q3 is still open.
  - It sends a real test message to our own phone.
- **Issues shown:** Hughes C, E, G.
- **Side quests:** Never seen it before.
- **Build:** a deterministic open-items table, an LLM to match answers to questions, and Twilio or email to send. Risky: real WhatsApp sending, so use email or SMS.
- **Self-score:** Works 4, Trust 4, Pay 4, 2048 4.

## 6. "Inbox bouncer" (firm-wide trust gate)
- **Pitch:** every inbound email or PDF gets a verdict before any human or agent acts on it.
- **Route:** Close support. **Client:** firm inbox.
- **Demo:**
  - The Bluebell bank-change email comes from the lookalike `bluebell-coffee.test`. The details 12-39-99 don't match the e-invoice's 12-35-10, and it targets BCI-5549 (£4,324, due 9 Dec). Verdict: call 020 7946 0320.
  - The fake HMRC refund email.
  - Brewline BE-4289's hidden white text is shown and ignored, while the £318 amount is still booked.
- **Side quests:** Phish-proof and Injection-proof.
- **Weakness:** this isn't a route, so Pay and Works are thin on their own. It works best as a module inside #1 or #4.
- **Self-score:** Works 3, Trust 5, Pay 3, 2048 3.

## 7. "Margin notes" (annotated source PDFs as the deliverable)
- **Pitch:** the agent returns the client's own documents stamped with highlights and margin notes. One example: on Hollybush Oct p.1, "£2,480.77 = 5 weeks' rent → deposit, liability, TDP". Fiona's review becomes reading the documents she would read anyway.
- **Route:** Close L1. **Client:** Carter (MTD Q3).
- **Demo:** the PDF opens with yellow boxes on the four errors (Flat 3 rent, deposit, architect, mortgage capital). The cover page shows the Q3 cumulative figures.
- **Build:** pdfplumber word bounding boxes plus a PyMuPDF overlay. Risky: matching amounts to their positions in scanned pages.
- **Self-score:** Works 3, Trust 4, Pay 3, 2048 4.

## 8. "Reads any file" (self-writing reader, proven by balance continuity)
- **Pitch:** given an unseen layout, the LLM writes a column mapping. The mapping is only accepted if opening balance + Σ lines = closing balance to the penny and no duplicates appear against the existing feed.
- **Route:** Close L2 infrastructure.
- **Demo:** run it on the Thameside CSV and the Jordan pending-to-booked JSON. Pending lines are paired to booked lines (−£150 preauth becomes −£118.40).
- **Weakness:** this is plumbing. It is strongest inside #1.
- **Self-score:** Works 5, Trust 3, Pay 2, 2048 3.

## 9. "Deal or no deal" (Maya, Steamline)
- **Pitch:** a voice-note cash-flow what-if: about £27k a month, roughly £55k of receivables tied up on 60-day terms while green coffee is paid on 30, plus USD exposure. Advise L2, Larkhall.
- **Weakness:** mostly assumptions about the deal, so Trust is weaker. It also needs Larkhall's large file set.
- **Self-score:** Works 3, Trust 3, Pay 4, 2048 4.

---

## Top 3

1. **#1 The Working Paper (Hughes), with #8's balance proof and #6's bank-change flag folded in.** It is the most reliable Level 2: one client and about 5 file types. `read_bank_a.py` already covers the new CSV, so it gets the Works 5 condition almost for free. It has the subtlest correct-rule catches in the pack (CIS on labour only, s55A reverse charge, Brixmoor's 30% rate), each with a precise money figure and a named person. Xlsx is where Tom already works, so it's 2048-ish without slop. If time is left, add #4's email reply loop as the n8n prize.
2. **#2 Pocket FD out loud (Helen).** It has the best "obviously" moment: hearing "£1,124, not £800" and then correcting the salary. It also wins ElevenLabs on merit, and the deposit escalation is a textbook Trust 5. The risk is voice wiring, so build the calculator and its test first. That way the demo is still a valid L1 text answer if the voice part breaks.
3. **#3 Agent-to-agent firewall (Jordan).** It is novel, small and deterministic at its core. It turns a side quest into the product, and the threshold breach is the hidden Level 3 "take it to Fiona first". It scores lower on Pay because a single client is a thinner buyer story.

**Recommended split:** Nick builds #1. Artem builds #2's calculator plus the ElevenLabs agent. At 13:45, pick whichever is more solid as the 75-second core and use the other as a 15-second "and it talks" beat.

**Pay 5:** we need a quote from an accountant. Ask an Alfrd mentor before 14:00 how long the Hughes CIS/VAT check takes by hand.
