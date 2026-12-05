from collections import Counter
from decimal import Decimal

from backend import vat
from backend.readers import purchases


def test_hughes_purchases_fill_box_4_and_box_5():
    rows = vat.load_rows()
    bought = [r for r in rows if r["kind"] == "purchase"]
    assert bought
    mine = purchases.rows()
    for r in mine:
        assert (vat.ROOT / r["source"]["file"]).is_file(), r["id"]
    assert not [r["id"] for r in mine if r.get("needs_review")]
    spent = sum(d["amount"] for d in purchases.bank_debits())
    settled = {r["bank_ref"]: Decimal(r["settled_by"]["amount"]) for r in mine if "settled_by" in r}
    paid = sum(Decimal(r["amount"]) for r in mine if "bank_ref" in r and "settled_by" not in r)
    assert paid + sum(settled.values()) == spent, (paid, settled, spent)
    repeated = [ref for ref, n in Counter(r["doc_ref"] for r in bought).items() if n > 1]
    assert not repeated, repeated
    flag = next(f for f in vat.find_flags(rows) if f["id"].startswith("rc-"))
    as_invoiced = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": "pay_as_invoiced"}])
    corrected = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": "credit_note"}])
    assert as_invoiced["boxes"]["4"]["value"] == "1768.40"
    assert corrected["boxes"]["4"]["value"] == "1768.40"
    assert as_invoiced["boxes"]["5"]["value"] == "1977.60"
    assert corrected["boxes"]["5"]["value"] == "465.60"


if __name__ == "__main__":
    test_hughes_purchases_fill_box_4_and_box_5()
    print("ok")
