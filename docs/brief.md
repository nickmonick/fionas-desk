# Alfrd x Cognition hackathon, 2026-12-05 (Nick + Artem)

Deadline: submit in BuilderBase by 15:00 London. 2-minute recording; judges score mainly from it plus the README.
Team size conflict: the event rules say at least 3 people, but the pack HANDBOOK says teams of 1-4. Ask an organiser.

## Scenario
Keane & Keith is a South London accounting firm with 600 clients. Fiona reviews and signs off. Tom prepares figures and chases clients.
Pack layout: a worked quarter (to check the approach), the open Sep to Nov quarter (to build on), and this-week/ (new evidence, used to test).
Pack inputs: bank exports, invoices, spreadsheets, emails, voice notes. Clients we know of: Larkhall (platform payouts), Helen (rent, tax set-aside), Jordan (£3,000 two stories), Maya (café chain 10x order on 60-day terms).

## Routes (pick one; a reliable Level 1 can score highly)
- Close. L1: match raw records to the bank, draft one filing or quarterly update, trace each figure to its source rows (payout = sales - refunds - fees). L2: apply the rules, ingest a this-week/ file with no code change, Fiona accepts or rejects flags. L3: one review queue across clients, sorted by risk.
- Chase. L1: find missing or unclear items, draft one message with evidence for each question. L2: ingest replies (email, chat, voice), update open items, send a test message to our own inbox or phone. L3: follow-ups across clients, assistant replies, conflicts go to Fiona.
- Advise. L1: answer "how much should I set aside for tax?" with assumptions, sources and what the records can't establish. L2: a follow-up in the client's own channel (e.g. a voice note). L3: spot a related issue and take it to Fiona first.

Side quests: Phish-proof, Injection-proof, Lie detector (Jordan), Deal or no deal (Maya), Never seen it before (a new layout in this-week/).
Optional prizes: ElevenLabs "Money Talks" (voice doing real work, including the user correcting or confirming an amount); n8n "Flow State" (2+ tools, a recurring task, a human step in the flow).

## Scoring (each 1-5, weighted)
- Works 30%: start from an untouched file, end with a usable result. Gets a 5 for running a this-week/ or new-layout file with no code change.
- Trust 30%: open the row, page or message behind a figure. Gets a 5 for catching a subtle issue, citing the UK rule, and asking the right person.
- Pay 20%: name the user, the buyer, when the task comes up and the time saved. Gets a 5 for quoting what an accountant told us.
- 2048 20%: fits the existing workflow, e.g. open the result straight from the question that triggered it.
Slop costs points: placeholder charts, buttons that don't persist, unlabelled mocks.

## Demo, 2:00
0:00-0:15 who it's for and when. 0:15-1:30 the original file, the result, the evidence, one handoff to a person. 1:30-2:00 why it matters, what's mocked, the next change.
Narration must be a human voice (no AI narration). We record it ourselves.

README must include: team, track, route/level/client, demo link, a starting file plus the expected result plus the source to check, the first case sent to a person, what's mocked and what's reused, setup with placeholder credentials, one line per teammate, how we used Devin (if we did), and "Showcase: yes" if we want it.

## UK rules likely to matter
- MTD for Income Tax: live from 6 Apr 2026 for qualifying income over £50k (£30k from Apr 2027, £20k from Apr 2028). 2026-27 quarterly updates due 7 Aug, 7 Nov, 7 Feb, 7 May. Standard quarters run from the 6th; calendar quarters run from the 1st, and a calendar quarter is exactly Sep to Nov. No penalty points for late updates in 2026-27. Final declaration due 31 Jan 2028.
- VAT: book gross sales as turnover and fees as expenses, never the net payout (the net figure can hide a pass of the £90k registration threshold). Fees from a platform established outside the UK are reverse charged: put the VAT in Box 1 and Box 4, and the net in Box 6 and Box 7. Usually zero net VAT. Check which entity issued each fee invoice.
- Tax set-aside (Advise): income tax bands, Class 4 NIC, payments on account (31 Jan and 31 Jul), property income and allowable expenses. Confirm the client's facts with Fiona.

## Pack ingested 2026-12-05
- The pack is unzipped in `pack/`. Python venv with openpyxl, pdfplumber and python-docx: `.venv/bin/python`.
- Per-client planted issues, draft VAT figures and this-week changes: `intel/<client>.md`. Checklists, phish, deadlines and the starter gaps: `intel/firm.md`.
- Side quests:
  - Phish: Larkhall Bluebell bank-change email, plus a fake HMRC refund email in firm/inbox.
  - Injection: Brewline BE-4289 PDF (hidden white text).
  - Lie detector: Jordan's £3,000.
  - Deal or no deal: Steamline, Larkhall.
  - Never seen it before: Hughes' second-account CSV.
