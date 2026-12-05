import json
from decimal import Decimal

from backend import vat
from backend.readers import bank, cis


def test_bank_and_cis():
    rows = vat.load_rows()
    checks = bank.checks()
    assert all(c["balance_rolls"] for c in checks)
    feed = [c for c in checks if c["format"] == "Open Banking JSON"]
    assert all(a["closing_balance"] == b["opening_balance"] for a, b in zip(feed, feed[1:]))
    statements = [c for c in checks if c["format"] == "Bank Format A CSV"]
    assert statements and all(c["opening_balance"] == "1840.50" for c in statements)
    assert sum(1 for c in statements if c["rows_kept"]) == 1
    assert all(c["duplicate_of"] for c in statements if not c["rows_kept"])
    second = [r for r in rows if r["kind"] == "bank" and "/this-week/" in r["source"]["file"]]
    assert len(second) == max(c["rows_read"] for c in statements)
    assert len({r["source"]["file"] for r in second}) == 1
    assert not any(r["kind"] in {"purchase", "sale"} and "/this-week/" in r["source"]["file"] for r in rows)
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids))

    payments = [r for r in rows if r["kind"] == "cis" and r["doc"] == "payment"]
    flags = vat.find_flags(rows)
    assert flags[0]["kind"] == "vat"
    rate = [f for f in flags if f["kind"] == "cis" and f["id"].startswith("cis-rate-")]
    assert len(rate) == 1 and "Brixmoor" in rate[0]["title_plain"]
    high = [p for p in payments if p.get("reason") == "rate"]
    assert Decimal(rate[0]["amount"]) == sum(Decimal(p["cis_deducted"]) - Decimal(p["labour"]) * Decimal(p["verified_rate"]) for p in high) > 0
    assert len(rate[0]["accounts"]) == 2
    assert rate[0]["verification"]["matches"] is False
    assert {e["file"].rsplit(".", 1)[-1] for e in rate[0]["evidence"]} >= {"pdf", "json", "csv", "jpg"}
    materials = [f for f in flags if f["id"].startswith("cis-materials-")]
    assert len(materials) == 1
    on_gross = [p for p in payments if p.get("reason") == "materials_included"]
    assert Decimal(materials[0]["amount"]) == sum(Decimal(p["materials"]) * Decimal(p["verified_rate"]) for p in on_gross) > 0

    def boxes(decisions):
        return {k: v["value"] for k, v in vat.vat_return(rows, decisions)["boxes"].items()}

    before = boxes([])
    for f in flags:
        if f["kind"] != "vat":
            for o in f["options"]:
                assert boxes([{"flag_id": f["id"], "choice": o["id"]}]) == before
            assert boxes([{"flag_id": f["id"], "choice": "credit_note"}]) == before
    return checks, flags


def test_against_crosscheck():
    p = vat.ROOT / "crosscheck/result.json"
    if not p.exists():
        return "no crosscheck/result.json"
    theirs = json.dumps(json.loads(p.read_text()))
    ours = {f["id"]: f["amount"] for f in vat.find_flags(vat.load_rows()) if f["kind"] == "cis"}
    return {k: (v, str(Decimal(v).normalize()) in theirs or v in theirs) for k, v in ours.items()}


if __name__ == "__main__":
    checks, flags = test_bank_and_cis()
    for c in checks:
        print(c["file"], "rows", c["rows_read"], "dropped", c["duplicates_dropped"], "opening", c["opening_balance"], "closing", c["closing_balance"], "rolls", c["balance_rolls"])
    for f in flags:
        print(f["kind"], f["id"], f["amount"], f["decides"], [o["id"] for o in f["options"]])
    print("crosscheck:", test_against_crosscheck())
    print("ok")
