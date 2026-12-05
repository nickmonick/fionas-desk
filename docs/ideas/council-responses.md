# Council: anonymised advisor responses

## Question
Which product should a 2-person team build for the Alfrd x Cognition hackathon? It is 11:45; building stops at 14:00 and the video is due at 15:00. Judges score Works 30%, Trust 30%, Pay 20% and 2048 20%.

Options:
- **(A) Hughes VAT close as an xlsx working paper.** It flags £1,512 of VAT charged where the reverse charge applies. Fiona's decision persists and Box 5 changes from £1,977.60 to £465.60. A second-account CSV from this-week/ is ingested with no code change and shows Brixmoor deducting CIS at 30%.
- **(B) Helen voice FD on ElevenLabs.** It answers her tax set-aside question and escalates the deposit protection issue to Fiona.
- **(C) Jordan agent firewall.** It checks the £3,000 his assistant and he describe differently, and catches the missed VAT registration.
- **(D) Larkhall close.** It shows the Stripe drilldown and handles the phish and the prompt injection.
- **(E) A combination.**

## Response A
Do E: Hughes core, plus Jordan only if done by 13:30. pdfplumber reads HB-0412 cleanly: the lines, "RC 0%", the s55A note and the labour-only CIS line all extract. The second-account CSV already parses with read_bank_a.py.

Plan:
- **11:45-12:00:** Nick writes the ledger.json schema (rows with a source pointer for every figure). Artem parses all 30 invoices. Decimal throughout, no LLM arithmetic.
- **12:00-12:45:** Artem builds the VAT boxes and the £1,512 flag, and checks Box 5 = £1,977.60. Nick writes the openpyxl working paper: a Boxes tab of formulas pointing to the source rows, plus a Flags tab.
- **12:45-13:15:** Artem ingests the this-week CSV with no code change, dedupes it, checks the balance roll from £1,840.50, and computes the Brixmoor 30% (£578). Nick builds decide.py: it saves to decisions.json, rebuilds the xlsx so Box 5 shows £465.60, and the decision survives a reload.
- **13:15-13:45:** Artem does Jordan's threshold (12 monthly rows, US work excluded, crosses in October, goes to Fiona, never replies to Jordan). Nick writes the README and asks a mentor for a quote.
- **13:45-14:00:** freeze and do a clean run.
- **14:15:** record. Upload by 14:50.

Cut order: Jordan, then Brixmoor, then the xlsx formulas. Never cut the persisted decision or the Box 5 move. The most likely failure is the Box 5 baseline not matching. Check it at 12:45.

## Response B
Back A with four cuts, not E.
- **B is dead:** it needs a tax engine, mixes up the 31 Jan payment with a monthly figure, and the salary is an assumption. Voice adds latency.
- **C demos an agent that does nothing:** Fiona said "hold everything on Jordan". The mixed date formats can silently give £75k, so no crossing.
- **D is the handbook's own example:** every team shows it.
- **E is really one builder:** someone has to cut video from 14:00, so it becomes two half-demos.

A's weak points:
1. **"No code change" is partly false.** The CSV is exactly Format A, which read_bank_a.py already reads. If you claim a never-seen format, an engineer judge will catch it.
2. **The Box 5 move can be wrong.** VAT shown on an invoice stays due to HMRC until a credit note corrects it. Only the credit-note option may move the box. If "pay the VAT shown" moves it, an accountant judge will catch that.
3. **Brixmoor CIS is not a VAT box.** Show it as a separate flag, and only show a figure the code produced (the notes say both £578 and £568).
4. **An xlsx films badly.** Film each flag opened at its source row.

Rule: if £1,512 and £1,977.60 aren't coming out of code from raw PDF/JSON by 13:15, cut scope rather than type numbers in.

## Response C
Pick E narrowly: A as the story, with C as one short beat. Otherwise A alone.

The memorable version of A is: "caught £1,512 wrongly charged, accountant approved, the bill went from about £2,000 to about £465." Before and after, with a human sign-off. "Dropped in a new file, no code change, still caught something" is the best proof.

What loses a cold viewer:
- Jargon: reverse charge, Box 5, CIS at 30%, working paper. Say instead "VAT the supplier shouldn't have charged", "the amount owed to HMRC", "30% of a builder's pay held back for tax".
- Too many names. Use one client and say what kind of business it is.
- Don't show an "xlsx". Show one highlighted cell changing.

On the others:
- **B** sounds like a chatbot, so Trust is low.
- **C:** "lie detector" and "you missed a legal deadline" are the most gripping ideas, but "firewall" means nothing. It's good as a 15-second closer.
- **D** is a security story and scattered.

State "the step towards 2048" in plain words on screen.

## Response D
E: A as the core and C as the second queue item, plus about 20 minutes each on cheap side-prize hooks.

A is adoptable because it outputs the file accountants already sign. It finds client money (£1,512, and the Brixmoor over-deduction, using only the figure the code produces), which is the pitch to CFOs. The no-code-change CSV moment is a genuine Works 5.

C is the upside others miss. The track is literally "Agents in the Middle", and Jordan's assistant is an agent talking to our agent. Ours refuses the £3,000 claim with evidence, finds the October VAT crossing with US work correctly excluded (wrongly included, it would be May), and replies to nobody: it goes to Fiona because she said hold. That is the 2048 story and a named side quest. One person can build it in parallel.

Side prizes:
- **n8n:** a folder watch on this-week, then run the close, then post the flag to Fiona. That makes the no-code-change moment a real automation.
- **ElevenLabs:** a TTS briefing to Fiona of the escalations, voicing only what the code computed.

Video: working paper, Box 5 moves, CSV drop and Brixmoor at 30%, Jordan's agent refused, voice briefing.

## Response E
The question is framed wrong. The deliverable is 120 seconds in which every figure is computed live from raw files, traceable to a row, and the agent refuses at least once. Build A and only A.
- **B** needs a tax engine and has the deadline confusion.
- **D** has the most surface and everyone shows Stripe.
- **C** has no filing artefact; its value is the "Fiona, not me" beat.
- **E** adds risk: with 2 people, one stops at 13:30 for video and README, leaving about 1.5 engineers, enough for one honest loop.

Two conditions on A:
1. Box 5 must be recomputed from Fiona's persisted decision, not swapped to a hardcoded value. The xlsx cells must be formulas over source rows.
2. Brixmoor's figure must come from code. The notes give both £578 and £568; if the code gives a third number, show the code's number.

Be honest about "no code change": read_bank_a.py already reads that layout. What A actually demonstrates is completeness: dedupe against the Open Banking feed, roll the balance forward from £1,840.50, then the return changes. Say exactly that.

Cut line: Jordan becomes a second queue item only if A is recorded cleanly by 13:00 (threshold rows, US rows struck through, the October crossing, hand-off to Fiona).

## Mapping
A = Executor, B = Contrarian, C = Outsider, D = Expansionist, E = First Principles.

## Peer review votes
- Strongest: B (x3), E (x1), D (x1, agent lens).
- Biggest blind spot: D (x3: scope sprawl), B (x1: script not agent), A (x1: Box 5 moves on wrong path).

## Verdict
Build A (Hughes), framed as an agent rather than a script. See the chat for the full chairman verdict.
