from decimal import Decimal

from backend import vat


def test_hughes_sales_and_reverse_charge_decision():
    rows = vat.load_rows()
    sales = [r for r in rows if r["kind"] == "sale"]
    assert len(sales) == 30
    flag = vat.find_flags(rows)[0]
    assert flag["amount"] == "1512.00"
    assert len(flag["invoices"]) == 3
    as_invoiced = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": "pay_as_invoiced"}])
    corrected = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": "credit_note"}])
    assert as_invoiced["boxes"]["1"]["value"] == "3746.00"
    assert corrected["boxes"]["1"]["value"] == "2234.00"
    assert as_invoiced["boxes"]["6"]["value"] == "29010"
    box4 = Decimal(as_invoiced["boxes"]["4"]["value"])
    if box4:
        assert Decimal(as_invoiced["boxes"]["5"]["value"]) - Decimal(corrected["boxes"]["5"]["value"]) == Decimal("1512.00")


if __name__ == "__main__":
    test_hughes_sales_and_reverse_charge_decision()
    print("ok")
