from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from backend import vat

COLS = ["id", "kind", "date", "counterparty", "doc_ref", "net", "vat", "in_box1", "vat_treatment", "file", "page_or_row", "line"]


def build():
    rows = [r for r in vat.load_rows() if vat.in_period(r) and r["kind"] in {"sale", "purchase"}]
    ret = vat.vat_return()
    box1_ids = {s["id"] for s in ret["boxes"]["1"]["sources"]}
    wb = Workbook()
    ws = wb.active
    ws.title = "Return"
    data = wb.create_sheet("Rows")
    data.append(COLS)
    for r in rows:
        src = r["source"]
        data.append([r["id"], r["kind"], r["date"], r.get("counterparty"), r.get("doc_ref"), float(r["net"]), float(r.get("vat", 0)),
                     1 if r["id"] in box1_ids else 0, r.get("vat_treatment"), src["file"], src.get("page", src.get("row")), src.get("line")])
    n = len(rows) + 1
    rng = lambda c: f"Rows!{c}2:{c}{n}"
    ws.append(["Hughes Build & Renovate, VAT return 1 Sep to 30 Nov 2026", None, "Engine"])
    ws["A1"].font = Font(bold=True)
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
        ws.append([label, f, float(ret["boxes"][str(i)]["value"])])
    flags = wb.create_sheet("Flags")
    flags.append(["id", "question", "amount", "rule", "decision"])
    for f in ret["flags"]:
        flags.append([f["id"], f["question"], float(f["amount"]), f["rule_ref"], f["decision"] or "open"])
    log = wb.create_sheet("Log")
    log.append(["at", "event"])
    for e in vat.load_decisions():
        log.append([e["at"], f"{e['by']} chose {e['choice']} on {e['flag_id']}"])
    ws.column_dimensions["A"].width = 38
    data.column_dimensions["J"].width = 60
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


if __name__ == "__main__":
    (vat.DATA / "Hughes working paper.xlsx").write_bytes(build())
    print("written")
