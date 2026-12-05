# Design spec: Fiona's Desk

The look comes from our own Warden dashboard (`~/Desktop/Warden/apps/dashboard`, on Nick's machine). Its tokens are copied into `docs/warden-tailwind.config.ts` and `docs/warden-globals.css`. We reuse the tokens and layout ideas, not its code. The README credits this.

## Direction (unslop)
- **Product:** an agent that closes a client's VAT quarter from the raw files and hands Fiona only the decisions that need a person.
- **Character:** exact, unhurried, a little warm.
- **World:** a partner's desk at the end of a working day. Ledger paper, green and red pencil ticks, a stack of statements with one flagged page.
- **Moments:** two places get rich colour. Nothing else does.
  1. The VAT return card. Nine boxes set in large tabular mono figures, with Box 5 as the hero number. When Fiona decides, Box 5 tweens from £1,977.60 to £465.60.
  2. The source viewer. The original PDF page or CSV row, with the exact line highlighted.
- **Signature:** a reviewer's tick mark. A small hand-drawn check that appears next to anything traced to its source and decided by a person. Any figure without a source has no tick, so its absence means something. Use it nowhere else.

## Tokens (from Warden)
| Token | Value |
|---|---|
| bg | #050505 |
| surface | #0A0A0A |
| raised | #181818 |
| line | #1C1C1C |
| line-strong | #2C2C2C |
| ink | #ECEBE7 |
| ink-muted | #B9B8B2 |
| ink-dim | #7A7A75 |
| accent | glacier blue #1BA6CD, used rarely: the selection, the one number that matters, the focus ring |
| ok | #22C55E |
| warn | #F59E0B |
| bad | #BA1616 |

- Semantic colours carry meaning only, and always come with a text label, never colour alone.
- Fonts: Fira Sans for the interface. Geist Mono for every money figure, row reference and file path, with `tabular-nums`.
- Dense type scale: base 14px, xs 12px. Weights 400 and 500, and 600 only rarely.
- Corners are 3 to 4px. Cards are flat with a hairline border. No shadows on dark, except the floating nav pill.

## Layout
- **Top bar:**
  - logo and wordmark on the left
  - a centred "Ask" field, which opens the voice agent in text mode
  - Connections (gear) on the right
- **Main content:** max-w-7xl.
- **Floating bottom pill nav**, copied from Warden's nav-client pattern:
  - left: `Ingest`
  - centre: a large white circle, the voice agent (main button)
  - right: `Output`
  - Icon above label. The active item gets a raised surface step.
  - Connections stays behind the gear, not in the pill.

### Ingest tab
- A drop zone and a watched folder (`pack/this-week/<client>`).
- Below it, a list of files as they arrived. One row each:
  - file name in mono
  - detected type (bank CSV Format A, Open Banking JSON, invoice PDF, CIS statement, voice note, email)
  - rows read
  - balance check (pass or fail)
  - duplicates removed
  - a status dot
- Clicking a row opens the raw file in the source viewer.
- An unseen layout shows "recognised as Format A, read with the existing reader, 47 rows, 0 duplicates, balance rolls from £1,840.50". This is plain fact, not marketing.

### Output tab
- Left: the VAT return card, Boxes 1 to 9. Each box is clickable and lists the ledger rows that make it up, with the file and row for each.
- Right: the **review queue** of flags. Each flag shows:
  - a plain-English title ("VAT charged that the builder shouldn't have")
  - the amount
  - the UK rule, one line with the citation (VATA 1994 s55A)
  - the evidence link
  - who decides
  - the decision buttons
- Decisions are saved to `data/decisions.json`. The return recomputes, and the tick appears.
- Below that, the **decision log**: what the agent did, what it declined to do and why.
- A "Download working paper" button exports the xlsx.

### Connections (behind the gear)
- Lists the backend MCP tools and each connection, each with a real status: ElevenLabs agent, n8n webhook, email.
- Show only what actually works. Anything not wired is labelled "not connected", never shown as live.

### Voice agent (main button)
- Pressing it opens an ElevenLabs conversation, with the transcript shown live.
- It answers with the figure and its source ("Box 5 is £1,977.60, from 30 invoices; the three to Calloway & Pike carry £1,512 of VAT…").
- Fiona can correct or confirm a decision by voice ("go with the credit note"). The agent repeats it back and asks her to confirm before writing it to the decisions file. That is the ElevenLabs challenge requirement.
- The voice agent never states a figure itself. It reads it from a backend tool.

## Rules (ui-ux-pro-max and unslop)
- No emoji, gradients, glows, pulse animations or "AI-powered" badges.
- Lucide icons, 16 to 18px, stroke 1.5, in the colour of the text role they sit in.
- 4px spacing grid. Equal things get equal sizes. Numbers right-aligned in one column.
- Every clickable element has a visible focus ring (accent), a pointer cursor and a 44px minimum target.
- Copy:
  - plain words, sentence case
  - no exclamation marks, no trailing periods on labels
  - say "the amount owed to HMRC", not "Box 5 net VAT due"; the box number goes in small mono beside it
- Motion: only colour and opacity transitions, 150 to 200ms. One thing tweens: Box 5 when a decision lands. Respect `prefers-reduced-motion`.
- Empty and error states say what to do next. A failed parse shows the file, the line and the reason.
- Before demo: test at 1440px wide, check contrast at 4.5:1, and record at 1440x900.
