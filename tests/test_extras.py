import json
import tempfile
from decimal import ROUND_DOWN, Decimal
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

from backend import vat, workpaper

vat.DATA = Path(tempfile.mkdtemp())


def d(x):
    return Decimal(str(x or 0))


def test_notes_and_declined():
    rows = vat.load_rows()
    flag = next(f for f in vat.find_flags(rows) if f["kind"] == "vat")
    hmrc = [r for r in rows if r["kind"] == "bank" and "HMRC" in r["description"] and "VAT" in r["description"]]
    assert len(hmrc) == 1
    paid = -Decimal(hmrc[0]["amount"])
    for choice in ("pay_as_invoiced", "credit_note"):
        ret = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": choice}])
        note = ret["notes"][0]
        box5 = Decimal(ret["boxes"]["5"]["value"])
        assert note["sources"][0]["file"] == hmrc[0]["source"]["file"] and note["sources"][0]["row"] == hmrc[0]["source"]["row"]
        for figure in (box5, paid, abs(box5 - paid)):
            assert f"£{figure:,.2f}" in note["text"]
        assert ("lower" if box5 < paid else "higher") in note["text"]
        assert (f"£{Decimal(flag['amount']):,.2f}" in note["text"]) == (choice == "credit_note")
        print(choice, "|", note["text"])
    out = [r for r in rows if r["kind"] == "outside_scope" and vat.in_period(r)]
    assert sum(g["count"] for g in ret["declined"]) == len(out)
    assert sum(Decimal(g["amount"]) for g in ret["declined"]) == sum(Decimal(r["amount"]) for r in out)
    assert all(len(g["sources"]) == g["count"] and g["reason"] in g["text"] for g in ret["declined"])
    for g in ret["declined"]:
        print(g["text"])


def test_needs_review_makes_return_incomplete():
    rows = vat.load_rows()
    assert vat.vat_return(rows, [])["complete"]
    photo = {"id": "x1", "kind": "purchase", "date": "2026-10-01", "net": "0.00", "needs_review": True, "reason": "unreadable",
             "source": {"file": "synthetic/receipt.jpg", "page": 1}}
    debit = {"id": "x2", "kind": "unclassified", "date": "2026-10-02", "amount": "12.00", "source": {"file": "synthetic/bank.json", "row": 3}}
    ret = vat.vat_return(rows + [photo, debit], [])
    assert not ret["complete"]
    assert any("synthetic/receipt.jpg" in m for m in ret["missing"]) and any("synthetic/bank.json" in m for m in ret["missing"])
    assert ret["boxes"] == vat.vat_return(rows, [])["boxes"] | {"7": ret["boxes"]["7"]}
    print(ret["missing"])


def test_log_and_decision():
    entries = lambda: [json.loads(l) for l in (vat.DATA / "log.jsonl").read_text().splitlines()]
    rows = vat.load_rows()
    vat._cache.clear()
    vat.load_rows()
    ingest = [e for e in entries() if e["ref"] == "ingest"]
    assert len(ingest) == 1
    for kind in ("sale", "purchase", "bank"):
        assert str(sum(1 for r in rows if r["kind"] == kind)) in ingest[0]["text"]
    print(ingest[0]["text"])
    flag = next(f for f in vat.find_flags(rows) if f["kind"] == "vat")
    before = vat.vat_return()["boxes"]
    vat.save_decision(flag["id"], "credit_note")
    after = vat.vat_return()["boxes"]
    last = entries()[-1]
    assert f"£{Decimal(before['5']['value']):,.2f}" in last["text"] and f"£{Decimal(after['5']['value']):,.2f}" in last["text"]
    assert set(vat.boxes_changed(before, after)) == {"1", "3", "5"}
    print(last["text"])
    other = next(f for f in vat.find_flags(rows) if f["kind"] != "vat")
    vat.save_decision(other["id"], other["options"][0]["id"])
    assert "Box 5" not in entries()[-1]["text"]
    assert not (vat.ROOT / "data").resolve() == vat.DATA.resolve()


def test_workpaper():
    rows = vat.load_rows()
    flag = next(f for f in vat.find_flags(rows) if f["kind"] == "vat")
    for choice in ("pay_as_invoiced", "credit_note"):
        decisions = [{"flag_id": flag["id"], "choice": choice}]
        ret = vat.vat_return(rows, decisions)
        wb = load_workbook(BytesIO(workpaper.build(rows, decisions)))
        assert wb.sheetnames == ["Return", "Rows", "CIS", "Bank checks", "Left out", "Flags", "Log"]
        head, *body = wb["Rows"].iter_rows(values_only=True)
        recs = [dict(zip(head, r)) for r in body]
        assert {r["kind"] for r in recs} == {"sale", "purchase"}
        assert {"category", "bank_ref", "lines"} <= set(head)
        sumifs = lambda col, **want: sum(d(r[col]) for r in recs if all(r[k] == v for k, v in want.items()))
        whole = lambda x: x.to_integral_value(rounding=ROUND_DOWN)
        calc = {"1": sumifs("vat", kind="sale", in_box1=1), "2": Decimal(0), "4": sumifs("vat", kind="purchase"),
                "6": whole(sumifs("net", kind="sale")), "7": whole(sumifs("net", kind="purchase")), "8": Decimal(0), "9": Decimal(0)}
        calc["3"] = calc["1"] + calc["2"]
        calc["5"] = abs(calc["3"] - calc["4"])
        sheet = wb["Return"]
        for i in range(1, 10):
            label, formula, engine, check = (c.value for c in sheet[i + 2])
            assert label.startswith(f"Box {i} ") and formula.startswith("=") and check == f"=ROUND(B{i + 2}-C{i + 2},2)"
            assert d(engine) == Decimal(ret["boxes"][str(i)]["value"]) == calc[str(i)], (i, engine, calc[str(i)])
        assert '"purchase"' in sheet["B9"].value and "Rows!F" in sheet["B9"].value and f"F{len(recs) + 1}" in sheet["B9"].value
        print(choice, {k: str(v) for k, v in sorted(calc.items())})
        cis = [r for r in wb["CIS"].iter_rows(min_row=2, values_only=True)]
        pay = [r for r in rows if r["kind"] == "cis" and r["doc"] == "payment"]
        assert sum(1 for r in cis if r[0] and r[0] != "Total") == len(pay)
        totals = [r for r in cis if r[0] == "Total"]
        assert {r[2] for r in totals} == {p["counterparty"] for p in pay} and all(str(r[10]).startswith("=SUMIF(") for r in totals)
        over = {name: sum(d(r[10]) for r in cis if r[0] != "Total" and r[2] == name) for name in {r[2] for r in totals}}
        assert sum(over.values()) == sum(Decimal(p["over_deducted"]) for p in pay)
        print("CIS over-deducted by contractor", {k: str(v) for k, v in over.items()})
        assert wb["Bank checks"].max_row == len(vat.bank_checks()) + 1
        left = list(wb["Left out"].iter_rows(min_row=2, values_only=True))
        assert sum(d(r[4]) for r in left) == sum(Decimal(g["amount"]) for g in ret["declined"]) and len(left) == sum(g["count"] for g in ret["declined"])
        fl = {r[0]: r[7] for r in wb["Flags"].iter_rows(min_row=2, values_only=True)}
        assert set(fl) == {f["id"] for f in ret["flags"]} and fl[flag["id"]] == choice
        assert sum(1 for v in fl.values() if v == "open") == len(fl) - 1


if __name__ == "__main__":
    test_notes_and_declined()
    test_needs_review_makes_return_incomplete()
    test_log_and_decision()
    test_workpaper()
    print("ok")
