import json
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from backend import vat

COLS = ["id", "kind", "date", "counterparty", "doc_ref", "net", "vat", "in_box1", "vat_treatment", "file", "page_or_row", "line",
        "category", "bank_ref", "lines"]
CIS_COLS = ["invoice", "date", "contractor", "account", "labour", "materials", "received", "cis_deducted", "rate_on_labour",
            "expected_cis", "over_deducted", "file", "row"]
CIS_MONEY = {"labour", "materials", "received", "cis_deducted", "rate_on_labour", "expected_cis", "over_deducted"}
BOLD = Font(bold=True)


def where(src):
    return src.get("page", src.get("row"))


def header(ws, cols):
    ws.append(cols)
    for c in ws[1]:
        c.font = BOLD


def build(rows=None, decisions=None):
    all_rows = vat.load_rows() if rows is None else rows
    ret = vat.vat_return(all_rows, decisions)
    rows = [r for r in all_rows if vat.in_period(r) and r["kind"] in {"sale", "purchase"}]
    box1_ids = {s["id"] for s in ret["boxes"]["1"]["sources"]}
    wb = Workbook()
    ws = wb.active
    ws.title = "Return"
    data = wb.create_sheet("Rows")
    header(data, COLS)
    for r in rows:
        src = r["source"]
        data.append([r["id"], r["kind"], r["date"], r.get("counterparty"), r.get("doc_ref"), float(r["net"]), float(r.get("vat", 0)),
                     1 if r["id"] in box1_ids else 0, r.get("vat_treatment"), src["file"], where(src), src.get("line"),
                     r.get("category"), r.get("bank_ref"), ", ".join(map(str, src.get("lines", [])))])
    n = len(rows) + 1
    rng = lambda c: f"Rows!{c}2:{c}{n}"
    ws.append(["Hughes Build & Renovate, VAT return 1 Sep to 30 Nov 2026", "Formula", "Engine", "Check"])
    for c in ws[1]:
        c.font = BOLD
    formulas = [
        ("Box 1 VAT due on sales", f"=SUMIFS({rng('G')},{rng('B')},\"sale\",{rng('H')},1)"),
        ("Box 2 VAT due on acquisitions", "=0"),
        ("Box 3 Total VAT due", "=B3+B4"),
        ("Box 4 VAT reclaimed on purchases", f"=SUMIFS({rng('G')},{rng('B')},\"purchase\")"),
        ("Box 5 Net VAT to pay HMRC", "=ABS(B5-B6)"),
        ("Box 6 Sales ex VAT", f"=ROUNDDOWN(SUMIFS({rng('F')},{rng('B')},\"sale\"),0)"),
        ("Box 7 Purchases ex VAT", f"=ROUNDDOWN(SUMIFS({rng('F')},{rng('B')},\"purchase\"),0)"),
        ("Box 8 Goods to EU", "=0"),
        ("Box 9 Acquisitions from EU", "=0"),
    ]
    ws.append([])
    for i, (label, f) in enumerate(formulas, start=1):
        ws.append([label, f, float(ret["boxes"][str(i)]["value"]), f"=ROUND(B{i + 2}-C{i + 2},2)"])
    ws.append([])
    for note in ret["notes"]:
        ws.append([note["text"]])
    for m in ret["missing"]:
        ws.append([f"Not complete: {m}"])

    cis = wb.create_sheet("CIS")
    header(cis, CIS_COLS)
    pay = sorted((r for r in all_rows if r["kind"] == "cis" and r.get("doc") == "payment"), key=lambda r: (r["counterparty"], r["date"]))
    for r in pay:
        vals = {**r, "invoice": r.get("doc_ref"), "contractor": r["counterparty"], "file": r["source"]["file"], "row": where(r["source"])}
        cis.append([float(vals[c]) if c in CIS_MONEY and vals.get(c) is not None else vals.get(c) for c in CIS_COLS])
    last = len(pay) + 1
    cis.append([])
    for name in sorted({r["counterparty"] for r in pay}):
        total = lambda col: f'=SUMIF($C$2:$C${last},"{name}",{col}2:{col}{last})'
        cis.append(["Total", None, name, None, total("E"), total("F"), total("G"), total("H"), None, total("J"), total("K")])

    checks = vat.bank_checks()
    bank = wb.create_sheet("Bank checks")
    keys = list(dict.fromkeys(k for c in checks for k in c))
    header(bank, keys)
    for c in checks:
        bank.append([c.get(k) if isinstance(c.get(k), (str, int, bool, type(None))) else json.dumps(c.get(k)) for k in keys])

    left = wb.create_sheet("Left out")
    header(left, ["id", "date", "counterparty", "description", "amount", "reason", "file", "page_or_row", "bank_ref"])
    for r in all_rows:
        if r["kind"] == "outside_scope" and vat.in_period(r):
            left.append([r["id"], r["date"], r.get("counterparty"), r.get("description"), float(r["amount"]), r["reason"],
                         r["source"]["file"], where(r["source"]), r.get("bank_ref")])

    flags = wb.create_sheet("Flags")
    header(flags, ["id", "kind", "title", "question", "amount", "rule", "decides", "decision"])
    for f in ret["flags"]:
        flags.append([f["id"], f.get("kind"), f.get("title_plain"), f.get("question"), float(f["amount"]), f.get("rule_ref"),
                      f.get("decides"), f["decision"] or "open"])

    log = wb.create_sheet("Log")
    header(log, ["at", "event"])
    p = vat.DATA / "log.jsonl"
    for line in p.read_text().splitlines() if p.exists() else []:
        e = json.loads(line)
        log.append([e["at"], e["text"]])
    ws.column_dimensions["A"].width = 38
    data.column_dimensions["J"].width = 60
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


if __name__ == "__main__":
    (vat.DATA / "Hughes working paper.xlsx").write_bytes(build())
    print("written")
