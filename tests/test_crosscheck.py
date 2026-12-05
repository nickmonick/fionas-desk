import json
from collections import defaultdict
from decimal import Decimal

from backend import vat

RESULT = vat.ROOT / "crosscheck/result.json"
if not RESULT.exists():
    RESULT = vat.ROOT.parent / "Hack-devin/crosscheck/result.json"
SCENARIOS = {"pay_as_invoiced": "as_invoiced", "credit_note": "rules_applied"}
ASSERTED = ("1", "3", "4", "5", "6")


def by_file(items, file_of, net_of, vat_of):
    out = defaultdict(lambda: [Decimal(0), Decimal(0)])
    for i in items:
        out[file_of(i)][0] += Decimal(net_of(i))
        out[file_of(i)][1] += Decimal(vat_of(i))
    return out


def test_crosscheck():
    theirs = json.loads(RESULT.read_text())
    rows = vat.load_rows()
    flag = next(f for f in vat.find_flags(rows) if f["id"].startswith("rc-"))
    failures = []

    for choice, key in SCENARIOS.items():
        ours = vat.vat_return(rows, [{"flag_id": flag["id"], "choice": choice}])["boxes"]
        print(f"\n{choice} (ours) vs {key} (crosscheck)")
        for box in map(str, range(1, 10)):
            a, b = Decimal(ours[box]["value"]), Decimal(theirs["boxes"][key][box])
            print(f"  box {box}: {a:>10} {b:>10} {'ok' if a == b else f'diff {a - b}'}")
            if box in ASSERTED and a != b:
                failures.append(f"{choice} box {box}: ours {a}, crosscheck {b}")

    purchases = [r for r in rows if r["kind"] == "purchase" and vat.in_period(r)]
    mine = by_file(purchases, lambda r: r["source"]["file"], lambda r: r["net"], lambda r: r.get("vat", "0"))
    docs = by_file(theirs["purchases"], lambda p: p["source"], lambda p: p["net"], lambda p: p["vat"])
    bank = by_file(theirs["purchase_summary"]["undocumented_bank_costs"], lambda p: p["source"], lambda p: p["amount"], lambda p: "0")

    both = sorted(set(mine) & set(docs))
    print(f"\npurchases: {len(mine)} files ours, {len(docs)} documents crosscheck, {len(both)} on both sides")
    for f in both:
        if mine[f] != docs[f]:
            print(f"  DIFF {f}: ours net {mine[f][0]} vat {mine[f][1]}, crosscheck net {docs[f][0]} vat {docs[f][1]}")
            if mine[f][1] != docs[f][1] or mine[f][1]:
                failures.append(f"purchase {f}: ours {mine[f]}, crosscheck {docs[f]}")
    for label, only, src in (("only ours", set(mine) - set(docs), mine), ("only crosscheck", set(docs) - set(mine), docs)):
        print(f"  {label}: {len(only)} files, net {sum((src[f][0] for f in only), Decimal(0))}, vat {sum((src[f][1] for f in only), Decimal(0))}")
        for f in sorted(only):
            print(f"    {f}: net {src[f][0]} vat {src[f][1]}")

    my7 = sum((v[0] for v in mine.values()), Decimal(0))
    comp = theirs["box7_composition"]
    their7 = Decimal(comp["total_before_truncation"])
    print(f"\nbox 7 before truncation: ours {my7}, crosscheck {their7}, difference {my7 - their7}")
    print(f"  crosscheck documented net {comp['documented_inputs_net']}, ours on those documents {sum((mine[f][0] for f in both), Decimal(0))}")
    print("  crosscheck bank-only costs with no VAT document, by category:")
    for cat, amount in comp["undocumented_business_bank_costs"].items():
        print(f"    {cat}: {amount}")
    print("  crosscheck bank-only costs by bank file, against ours from the same file:")
    for f in sorted(bank):
        print(f"    {f}: crosscheck {bank[f][0]}, ours {mine[f][0] if f in mine else 'none'}")

    assert not failures, "\n".join(failures)


if __name__ == "__main__":
    test_crosscheck()
    print("ok")
