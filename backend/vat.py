import hashlib
import importlib
import json
import pkgutil
import re
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CLIENT = "hughes"
PERIOD = ("2026-09-01", "2026-11-30")
CONTRACTS = ROOT / "pack/clients/hughes/contracts"
RULE_55A = "VATA 1994 s55A, domestic reverse charge for construction services"


_cache = {}


def signature():
    paths = [*(ROOT / "pack/clients/hughes").rglob("*"), *(ROOT / "pack/this-week/hughes").rglob("*"), *(ROOT / "backend/readers").glob("*.py")]
    return tuple(sorted((str(p), p.stat().st_mtime) for p in paths if p.is_file()))


def load_rows():
    sig = signature()
    if _cache.get("sig") != sig:
        _cache.update(sig=sig, rows=_read_all())
        log_ingest(_cache["rows"], hashlib.sha1(repr(sig).encode()).hexdigest())
    return _cache["rows"]


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def log_ingest(rows, sig_hash):
    p = DATA / "log.jsonl"
    if p.exists() and any(json.loads(l).get("sig") == sig_hash for l in p.read_text().splitlines()[-200:]):
        return
    n = lambda kind: sum(1 for r in rows if r["kind"] == kind)
    files = len({r["source"]["file"] for r in rows})
    parts = [plural(n("sale"), "sale"), plural(n("purchase"), "purchase"), plural(n("bank"), "bank line"), plural(n("cis"), "CIS row"),
             f"{plural(n('outside_scope'), 'line')} left out of the return"]
    log(f"Read {plural(files, 'file')}: {', '.join(parts)}; {plural(len(find_flags(rows)), 'flag')} raised", "ingest", sig=sig_hash)


def _read_all():
    rows = []
    import backend.readers as readers
    for mod in pkgutil.iter_modules(readers.__path__):
        m = importlib.import_module(f"backend.readers.{mod.name}")
        if hasattr(m, "rows"):
            rows.extend(m.rows())
    seen, out = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


def contract_terms():
    terms = {}
    for path in sorted(CONTRACTS.glob("*.pdf")):
        with pdfplumber.open(path) as pdf:
            text = " ".join((p.extract_text() or "") for p in pdf.pages)
        text = re.sub(r"\s+", " ", text)
        vrn = re.search(r"VAT Reg: (GB\d+)", text)
        ref = re.search(r"Order (?:No\.?|Ref(?:erence)?)?:?\s*(CP-\d{4}-\d+)", text) or re.search(r"(CP-\d{4}-\d+)", path.name)
        rc = re.search(r"[^.]*Reverse Charge[^.]*(?:applies|fall under)[^.]*\.", text, re.I)
        if vrn and rc:
            terms[vrn.group(1)] = {
                "file": str(path.relative_to(ROOT)),
                "contract_ref": ref.group(1) if ref else None,
                "quote": rc.group(0).strip(),
            }
    return terms


def in_period(r):
    return PERIOD[0] <= r["date"] <= PERIOD[1]


def find_flags(rows):
    terms = contract_terms()
    flags = []
    wrong = [r for r in rows if r["kind"] == "sale" and in_period(r) and r["vat_treatment"] == "standard"
             and r.get("counterparty_vrn") in terms and Decimal(r["vat"]) > 0]
    by_customer = {}
    for r in wrong:
        by_customer.setdefault(r["counterparty"], []).append(r)
    for customer, inv in by_customer.items():
        t = terms[inv[0]["counterparty_vrn"]]
        total = sum(Decimal(r["vat"]) for r in inv)
        flags.append({
            "id": f"rc-{inv[0]['counterparty_vrn']}",
            "client": CLIENT,
            "kind": "vat",
            "title_plain": f"VAT charged to {customer} that the reverse charge says Sam should not have charged",
            "amount": str(total),
            "rule": "The contract says the domestic reverse charge applies, so the customer accounts for the VAT and Sam's invoices should show 0%",
            "rule_ref": RULE_55A,
            "evidence": [r["source"] | {"doc_ref": r["doc_ref"], "vat": r["vat"]} for r in inv]
                        + [{"file": t["file"], "quote": t["quote"]}],
            "invoices": [r["id"] for r in inv],
            "decides": "Fiona",
            "question": f"Issue credit notes and reissue {', '.join(r['doc_ref'] for r in inv)} under the reverse charge, or pay the £{total:,.2f} to HMRC as invoiced?",
            "options": [
                {"id": "credit_note", "label": "Credit note and reissue", "effect": "VAT on these invoices comes out of Box 1"},
                {"id": "pay_as_invoiced", "label": "Pay as invoiced", "effect": "Box 1 keeps the VAT shown on the invoices, which stays due until corrected"},
            ],
        })
    from backend.readers import bank, cis
    return flags + cis.flags(rows) + bank.flags(rows)


def bank_checks():
    from backend.readers import bank
    return bank.checks()


def load_decisions():
    p = DATA / "decisions.json"
    return json.loads(p.read_text()) if p.exists() else []


def save_decision(flag_id, choice, by="Fiona", note=""):
    flags = {f["id"]: f for f in find_flags(load_rows())}
    if flag_id not in flags:
        raise KeyError(flag_id)
    if choice not in {o["id"] for o in flags[flag_id]["options"]}:
        raise ValueError(choice)
    before = vat_return()["boxes"]
    decisions = [d for d in load_decisions() if d["flag_id"] != flag_id]
    decisions.append({"flag_id": flag_id, "choice": choice, "by": by, "note": note,
                      "at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    DATA.mkdir(exist_ok=True)
    (DATA / "decisions.json").write_text(json.dumps(decisions, indent=2))
    text = f"{by} chose '{choice}' on {flag_id}"
    if flags[flag_id]["kind"] == "vat":
        after = vat_return()["boxes"]
        b, a = Decimal(before["5"]["value"]), Decimal(after["5"]["value"])
        text += f": Box 5 was £{b:,.2f} and is now £{a:,.2f}" if a != b else f": Box 5 stays at £{a:,.2f}"
    log(text, flag_id)
    return decisions[-1]


def boxes_changed(before, after):
    return {k: {"before": before[k]["value"], "after": after[k]["value"]} for k in after if before[k]["value"] != after[k]["value"]}


def log(text, ref=None, **extra):
    DATA.mkdir(exist_ok=True)
    with open(DATA / "log.jsonl", "a") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "text": text, "ref": ref, **extra}) + "\n")


def reasonableness_note(rows, box5, flags, chosen):
    paid = [r for r in rows if r["kind"] == "bank" and in_period(r) and "/this-week/" not in r["source"]["file"]
            and Decimal(r["amount"]) < 0 and re.search(r"HMRC.*VAT", r["description"], re.I)]
    if not paid:
        return []
    last = max(paid, key=lambda r: r["date"])
    prev = -Decimal(last["amount"])
    when = datetime.strptime(last["date"], "%Y-%m-%d").strftime("%-d %B %Y")
    diff = box5 - prev
    text = f"Box 5 this quarter is £{box5:,.2f}. Last quarter's VAT payment to HMRC was £{prev:,.2f}, taken from the bank on {when}. "
    text += "The two are the same." if not diff else f"This quarter is £{abs(diff):,.2f} {'lower' if diff < 0 else 'higher'}."
    for f in flags:
        if f["kind"] == "vat" and chosen.get(f["id"]) == "credit_note" and diff < 0:
            text += f" The main reason it is lower is {f['decides']}'s decision to credit and reissue {len(f['invoices'])} invoices under the reverse charge, which takes £{Decimal(f['amount']):,.2f} out of Box 1."
        elif f["kind"] == "vat" and not chosen.get(f["id"]):
            text += f" It still includes £{Decimal(f['amount']):,.2f} of VAT that is waiting for {f['decides']}'s decision."
    return [{"id": "box5-vs-last-quarter", "text": text, "sources": [{"id": last["id"], "amount": str(prev), **last["source"]}]}]


def declined(rows):
    groups = {}
    for r in rows:
        if r["kind"] == "outside_scope" and in_period(r):
            g = groups.setdefault(r["reason"], {"amount": Decimal(0), "count": 0, "sources": []})
            g["amount"] += Decimal(r["amount"])
            g["count"] += 1
            g["sources"].append({"id": r["id"], "amount": r["amount"], **r["source"]})
    return [{"text": f"Left out {plural(g['count'], 'line')} totalling £{g['amount']:,.2f}: {reason}", "amount": str(g["amount"]),
             "reason": reason, "count": g["count"], "sources": g["sources"]} for reason, g in groups.items()]


def vat_return(rows=None, decisions=None):
    rows = load_rows() if rows is None else rows
    decisions = load_decisions() if decisions is None else decisions
    flags = find_flags(rows)
    chosen = {d["flag_id"]: d["choice"] for d in decisions}
    corrected = {i for f in flags if f["kind"] == "vat" and chosen.get(f["id"]) == "credit_note" for i in f["invoices"]}
    boxes = {str(n): {"value": Decimal(0), "sources": []} for n in range(1, 10)}

    def add(box, amount, r):
        boxes[box]["value"] += amount
        boxes[box]["sources"].append({"id": r["id"], "amount": str(amount), **r["source"]})

    for r in rows:
        if r["kind"] not in {"sale", "purchase"} or not in_period(r):
            continue
        net, vat = Decimal(r["net"]), Decimal(r.get("vat", "0"))
        if r["kind"] == "sale":
            add("6", net, r)
            if vat and r["id"] not in corrected:
                add("1", vat, r)
        else:
            add("7", net, r)
            if vat:
                add("4", vat, r)
    boxes["3"]["value"] = boxes["1"]["value"] + boxes["2"]["value"]
    boxes["5"]["value"] = abs(boxes["3"]["value"] - boxes["4"]["value"])
    for b in ("6", "7", "8", "9"):
        boxes[b]["value"] = boxes[b]["value"].to_integral_value(rounding=ROUND_DOWN)
    has_purchases = any(r["kind"] == "purchase" for r in rows)
    missing = [] if has_purchases else ["purchases: Box 4 and Box 7 have no purchase rows yet"]
    unsure = {r["source"]["file"]: r.get("reason", "could not be classified") for r in rows if r.get("needs_review") or r["kind"] == "unclassified"}
    missing += [f"needs a person before the return is complete: {f} ({why})" for f, why in sorted(unsure.items())]
    return {
        "client": CLIENT,
        "period": PERIOD,
        "boxes": {k: {"value": str(v["value"]), "sources": v["sources"]} for k, v in boxes.items()},
        "complete": not missing,
        "missing": missing,
        "notes": reasonableness_note(rows, boxes["5"]["value"], flags, chosen),
        "declined": declined(rows),
        "flags": [f | {"decision": chosen.get(f["id"])} for f in flags],
    }


if __name__ == "__main__":
    r = vat_return()
    print({k: v["value"] for k, v in r["boxes"].items()}, r["missing"])
    for f in r["flags"]:
        print(f["id"], f["amount"], f["decision"], f["question"])
