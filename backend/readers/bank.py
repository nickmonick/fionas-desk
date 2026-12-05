import csv
import importlib.util
import json
import re
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEED = ROOT / "pack/clients/hughes/bank"
INBOX = ROOT / "pack/this-week/hughes"
FORMAT_A = {"Transaction Date", "Transaction Type", "Sort Code", "Account Number", "Transaction Description",
            "Debit Amount", "Credit Amount", "Balance"}
INVOICE = re.compile(r"HB-\d+")


@lru_cache
def starter():
    spec = importlib.util.spec_from_file_location("read_bank_a", ROOT / "pack/starter/read_bank_a.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rel(path):
    return str(Path(path).relative_to(ROOT))


def signed(amount, indicator):
    return Decimal(amount) if indicator == "Credit" else -Decimal(amount)


def with_ref(row):
    m = INVOICE.search(row["description"])
    if m:
        row["doc_ref"] = m.group(0)
    return row


def feed_names():
    p = FEED / "accounts.json"
    if not p.exists():
        return {}
    return {a["AccountId"]: a.get("Nickname", a["AccountId"]) for a in json.loads(p.read_text())["Data"]["Account"]}


def read_feed(path, names):
    out = []
    for n, t in enumerate(json.loads(path.read_text())["Data"]["Transaction"], 1):
        out.append(with_ref({
            "id": t["TransactionId"],
            "client": "hughes",
            "kind": "bank",
            "source": {"file": rel(path), "row": n},
            "date": t["BookingDateTime"][:10],
            "account": names.get(t["AccountId"], t["AccountId"]),
            "code": t.get("ProprietaryBankTransactionCode", {}).get("Code", ""),
            "description": t["TransactionInformation"],
            "amount": str(signed(t["Amount"]["Amount"], t["CreditDebitIndicator"])),
            "balance": str(signed(t["Balance"]["Amount"]["Amount"], t["Balance"]["CreditDebitIndicator"])),
            "currency": t["Amount"]["Currency"],
        }))
    return out


def is_format_a(path):
    try:
        with path.open(encoding="cp1252", newline="") as f:
            return FORMAT_A <= set(next(csv.reader(f), []))
    except (OSError, UnicodeDecodeError):
        return False


def read_format_a(path):
    with path.open(encoding="cp1252", newline="") as f:
        raw = {n: r for n, r in enumerate(csv.DictReader(f), 2)}
    out = []
    for rec in starter().read_bank_a(path, "hughes", ROOT):
        r = raw[rec["source"]["row"]]
        credit, debit = (r["Credit Amount"] or "").strip(), (r["Debit Amount"] or "").strip()
        out.append(with_ref({
            "id": rec["id"],
            "client": "hughes",
            "kind": "bank",
            "source": rec["source"],
            "date": rec["date"],
            "account": f"{r['Sort Code'].strip()} {r['Account Number'].strip()}",
            "code": r["Transaction Type"].strip(),
            "description": rec["description"],
            "counterparty": rec["counterparty"],
            "amount": str(Decimal(credit) if credit else -Decimal(debit)),
            "balance": str(Decimal(r["Balance"].strip())),
            "currency": "GBP",
        }))
    return out


def rolls(rows):
    if not rows:
        return None, None, True
    opening = Decimal(rows[0]["balance"]) - Decimal(rows[0]["amount"])
    bal, ok = opening, True
    for r in rows:
        bal += Decimal(r["amount"])
        ok = ok and bal == Decimal(r["balance"])
    return str(opening), rows[-1]["balance"], ok


def line_key(r):
    return (r["account"], r["date"], r["description"], r["amount"], r["balance"])


def feed_key(r):
    return (r["date"], r["amount"], r["description"].upper())


def ingest():
    names = feed_names()
    kept, checks, seen, feed_seen = [], [], {}, set()
    for path in sorted(FEED.glob("transactions*.json")):
        rows = read_feed(path, names)
        opening, closing, ok = rolls(rows)
        fresh = [r for r in rows if r["id"] not in seen]
        for r in fresh:
            seen[r["id"]] = r["source"]["file"]
            feed_seen.add(feed_key(r))
        kept += fresh
        checks.append({"file": rel(path), "format": "Open Banking JSON", "account": rows[0]["account"] if rows else None,
                       "rows_read": len(rows), "duplicates_dropped": len(rows) - len(fresh), "rows_kept": len(fresh),
                       "opening_balance": opening, "closing_balance": closing, "balance_rolls": ok})
    lines = {}
    for path in sorted(p for p in INBOX.rglob("*.csv") if is_format_a(p)):
        rows = read_format_a(path)
        opening, closing, ok = rolls(rows)
        fresh, same_as, in_feed = [], set(), 0
        for r in rows:
            k = line_key(r)
            if k in lines:
                same_as.add(lines[k])
            elif feed_key(r) in feed_seen:
                in_feed += 1
            else:
                lines[k] = r["source"]["file"]
                fresh.append(r)
        kept += fresh
        check = {"file": rel(path), "format": "Bank Format A CSV", "account": rows[0]["account"] if rows else None,
                 "rows_read": len(rows), "duplicates_dropped": len(rows) - len(fresh), "rows_kept": len(fresh),
                 "duplicates_of_main_feed": in_feed,
                 "opening_balance": opening, "closing_balance": closing, "balance_rolls": ok}
        if same_as:
            check["duplicate_of"] = sorted(same_as)
        checks.append(check)
    return kept, checks


def rows():
    return ingest()[0]


def checks():
    return ingest()[1]


def common_words(descriptions):
    first = descriptions[0].split()
    return " ".join(w for w in first if all(w in d.split() for d in descriptions))


def new_account_outgoings(rows):
    groups = {}
    for r in rows:
        if r["kind"] == "bank" and "/this-week/" in r["source"]["file"] and Decimal(r["amount"]) < 0:
            groups.setdefault((r["account"], r["code"]), []).append(r)
    return [{"account": account, "code": code, "label": common_words([r["description"] for r in g]),
             "count": len(g), "total": str(-sum(Decimal(r["amount"]) for r in g)),
             "evidence": [r["source"] | {"date": r["date"], "amount": r["amount"], "description": r["description"]} for r in g]}
            for (account, code), g in groups.items()]


def flags(rows):
    out = []
    by_account = {}
    for g in new_account_outgoings(rows):
        by_account.setdefault(g["account"], []).append(g)
    for account, groups in by_account.items():
        total = sum(Decimal(g["total"]) for g in groups)
        listing = "; ".join(f"{g['label']} £{Decimal(g['total']):,.2f} ({g['count']} lines)" for g in groups)
        out.append({
            "id": f"bank-new-{re.sub(r'[^0-9]', '', account)}",
            "client": "hughes",
            "kind": "query",
            "title_plain": f"Payments out of account {account}, which the firm had not seen before this week",
            "amount": str(total),
            "rule": "These lines come from an account that is not in the main bank feed. None of them has been matched to a receipt or a purchase row, so none is in the VAT return.",
            "rule_ref": "Bank reconciliation: every account the business uses must be in the records",
            "evidence": [e for g in groups for e in g["evidence"]],
            "items": [{k: g[k] for k in ("code", "label", "count", "total")} for g in groups],
            "invoices": [],
            "decides": "Tom",
            "question": f"Ask Sam what this account is for and which of these are business costs? {listing}.",
            "options": [
                {"id": "ask_sam", "label": "Ask Sam", "effect": "Adds the question to the next message to Sam. No VAT box changes"},
                {"id": "noted", "label": "Noted, no action", "effect": "Logged. No VAT box changes"},
            ],
        })
    return out


if __name__ == "__main__":
    kept, cks = ingest()
    for c in cks:
        print(json.dumps(c))
    print(len(kept), "bank rows kept")
    for g in new_account_outgoings(kept):
        print(g["account"], g["code"], g["label"], g["count"], g["total"])
