import hashlib
import json
import re
import shutil
import subprocess
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
HUGHES = ROOT / "pack/clients/hughes"
OCR_CACHE = ROOT / "data/ocr"
TESSERACT = shutil.which("tesseract") or "/opt/homebrew/bin/tesseract"
AMT = r"£?\s?(-?[\d,]+\.\d{2})"
DATE = r"(\d{2}/\d{2}/\d{4})"
CATEGORIES = [
    (r"diesel|unleaded|petrol", "motor fuel"),
    (r"vehicle finance|hire purchase", "van finance interest"),
    (r"\bmot\b|garage", "motor repairs"),
    (r"insurance", "insurance"),
    (r"accountan", "accountancy"),
    (r"mobile|tariff", "telephone"),
    (r"skip", "waste disposal"),
    (r"tool hire|plant", "plant and tool hire"),
]
BANK_ONLY = [
    (r"DRAWINGS", "drawings", "outside", "money taken out by the owner is not a purchase"),
    (r"HMRC", "tax paid", "outside", "a tax payment is not a purchase"),
    (r"DART CHARGE", "road charge", "outside", "statutory road user charge, outside the scope of VAT"),
    (r"ACCOUNT FEE", "bank charges", "exempt", None),
    (r"PARKING|PAYBYPHONE", "parking", "no_receipt", None),
    (r"VAN WASH", "van cleaning", "no_receipt", None),
    (r"TRADE TIP", "waste disposal", "no_receipt", None),
]


def money(s):
    return Decimal(s.replace(",", ""))


def iso(s):
    return datetime.strptime(s, "%d/%m/%Y").date().isoformat()


def rel(path):
    return str(Path(path).resolve().relative_to(ROOT))


def category(text):
    return next((c for pat, c in CATEGORIES if re.search(pat, text, re.I)), "materials")


def pdf_lines(path):
    with pdfplumber.open(path) as pdf:
        return [(n, i, l) for n, p in enumerate(pdf.pages, 1) for i, l in enumerate((p.extract_text() or "").splitlines(), 1)]


def find_line(lines, pattern):
    for page, i, l in lines:
        m = re.search(pattern, l)
        if m:
            return page, i, m
    return None


def ocr(path):
    key = hashlib.sha1(f"{rel(path)}:{path.stat().st_mtime_ns}".encode()).hexdigest()
    cached = OCR_CACHE / f"{key}.txt"
    if cached.exists():
        return cached.read_text()
    text = subprocess.run([TESSERACT, str(path), "-", "--psm", "6"], capture_output=True, text=True, check=True).stdout
    OCR_CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_text(text)
    return text


def base(doc_ref, path, page, line, when, counterparty, text):
    return {
        "id": f"hug-pur-{doc_ref}",
        "client": "hughes",
        "kind": "purchase",
        "source": {"file": rel(path), "page": page, "line": line},
        "date": when,
        "counterparty": counterparty,
        "doc_ref": doc_ref,
        "category": category(text),
        "currency": "GBP",
    }


def priced(row, net, vat, gross):
    row |= {"net": str(net), "vat": str(vat), "amount": str(gross),
            "vat_treatment": "standard" if vat else "exempt"}
    return row


def supplier(first_line):
    return re.sub(r"(\s+[A-Z]{2,})+$", "", first_line).strip()


def read_statement(path):
    lines = pdf_lines(path)
    text = "\n".join(l for _, _, l in lines)
    name = supplier(lines[0][2])
    tickets = {}
    for page, i, l in lines:
        m = re.match(DATE + r" (\S+-\d+) .* " + AMT + " " + AMT + " " + AMT + "$", l)
        if m:
            t = tickets.setdefault(m.group(2), {"page": page, "line": i, "date": iso(m.group(1)), "lines": [], "net": Decimal(0), "vat": Decimal(0), "gross": Decimal(0)})
            t["lines"].append(i)
            for k, g in (("net", 3), ("vat", 4), ("gross", 5)):
                t[k] += money(m.group(g))
    head = re.search("^" + " ".join([AMT] * 5) + "$", text, re.M)
    stated = [money(head.group(g)) for g in (2, 3, 4)]
    summed = [sum(t[k] for t in tickets.values()) for k in ("net", "vat", "gross")]
    if stated != summed:
        raise ValueError(f"{rel(path)}: lines {summed} do not add up to the statement totals {stated}")
    settle = re.search(r"ref (\S+?)\.?$", text, re.M)
    out = []
    for ref, t in tickets.items():
        row = priced(base(ref, path, t["page"], t["line"], t["date"], name, name), t["net"], t["vat"], t["gross"])
        row["source"]["lines"] = t["lines"]
        row["settled_by"] = {"amount": str(stated[2]), "ref": settle.group(1) if settle else None}
        out.append(row)
    return out


def read_bill(path):
    lines = pdf_lines(path)
    text = "\n".join(l for _, _, l in lines)
    name = supplier(lines[0][2])
    ref = re.search(r"Number (\S+)", text)
    when = re.search("Date " + DATE, text)
    total = find_line(lines, r"Total (?:Paid|Collected) " + AMT + "$")
    vat = find_line(lines, r"VAT(?: \(20%\))? " + AMT + "$")
    net = find_line(lines, r"^Net(?: Fee)? " + AMT + "$")
    if not (ref and when and total and vat):
        return None
    ref, when = ref.group(1), iso(when.group(1))
    if net:
        n, v, g = (money(x[2].group(1)) for x in (net, vat, total))
        if n + v != g:
            raise ValueError(f"{rel(path)}: net + VAT does not equal the total")
        return [priced(base(ref, path, net[0], net[1], when, name, text), n, v, g)]
    out = []
    start = next(i for _, i, l in lines if l.endswith("Amount (£)"))
    for page, i, l in lines:
        m = re.match(r"(.+?) ([\d,]+\.\d{2})$", l)
        if i <= start or not m or l.startswith("Total"):
            continue
        row = base(f"{ref}-l{len(out) + 1}", path, page, i, when, name, text) | {"description": m.group(1), "paid": str(money(total[2].group(1)))}
        amount = money(m.group(2))
        statutory = re.search(r"\bMOT\b", m.group(1)) and re.search(r"Statutory MOT fees are outside VAT", text)
        if statutory:
            row |= {"kind": "outside_scope", "amount": str(amount), "vat_treatment": "outside",
                    "reason": "statutory MOT test fee, left out of Box 7 (VAT Notice 700/12)"}
        else:
            row = priced(row, amount, money(vat[2].group(1)), amount)
            row["vat_treatment"] = "outside" if "Not VAT Registered" in text else row["vat_treatment"]
        out.append(row)
    if sum(Decimal(r["amount"]) for r in out) != money(total[2].group(1)):
        raise ValueError(f"{rel(path)}: items do not add up to the total")
    return out


def read_insurance(path, debits):
    lines = pdf_lines(path)
    hit = find_line(lines, AMT + r" per month \(comprising " + AMT + r" net premium plus " + AMT + r" Insurance Premium Tax")
    policy = find_line(lines, r"\(([A-Z]+-[A-Z]+-\d{4}-\d+)\)")
    if not (hit and policy):
        return None
    gross, net, ipt = (money(hit[2].group(g)) for g in (1, 2, 3))
    name = supplier(lines[0][2])
    out = []
    for d in debits:
        if policy[2].group(1) in d["info"] and d["amount"] == gross and net + ipt == gross:
            row = base(d["ref"], path, hit[0], hit[1], d["date"], name, "insurance")
            row |= {"net": str(gross), "vat": "0.00", "amount": str(gross), "vat_treatment": "exempt",
                    "net_premium": str(net), "insurance_premium_tax": str(ipt), "bank_ref": d["id"],
                    "note": "exempt from VAT; Insurance Premium Tax is part of the premium and is never reclaimed in Box 4"}
            d["used"] = row
            out.append(row)
    return out


def read_finance(path):
    lines = pdf_lines(path)
    ref = find_line(lines, r"\b([A-Z]+-\d{4}-\d+)\b")
    if not ref or not find_line(lines, r"Finance Interest"):
        return None
    name = supplier(lines[0][2])
    out = []
    for page, i, l in lines:
        m = re.match(DATE + " " + AMT + " " + AMT + " " + AMT + " " + AMT + "$", l)
        if not m:
            continue
        paid, capital, interest = (money(m.group(g)) for g in (2, 3, 4))
        if capital + interest != paid:
            raise ValueError(f"{rel(path)}: capital + interest does not equal the payment on line {i}")
        when = iso(m.group(1))
        row = base(f"{ref[2].group(1)}-{when[:7]}-interest", path, page, i, when, name, "vehicle finance")
        row |= {"net": str(interest), "vat": "0.00", "amount": str(interest), "vat_treatment": "exempt", "paid": str(paid)}
        cap = base(f"{ref[2].group(1)}-{when[:7]}-capital", path, page, i, when, name, "vehicle finance")
        cap |= {"kind": "outside_scope", "amount": str(capital), "vat_treatment": "outside", "paid": str(paid),
                "category": "van finance capital", "reason": "hire purchase capital repaid is not a purchase"}
        out += [row, cap]
    return out


def read_photo(path):
    lines = [l.strip() for l in ocr(path).splitlines() if l.strip()]
    text = "\n".join(lines)
    amounts = [(i, re.search(r"[£E]\s?([\d,]+\.\d{2})$", l)) for i, l in enumerate(lines, 1)]
    amounts = [(i, money(m.group(1))) for i, m in amounts if m]
    vat_line = next((i for i, l in enumerate(lines, 1) if re.match(r"VAT @ ?20%", l, re.I)), None)
    if not lines or vat_line is None:
        return None
    net = [a for a in amounts if a[0] == vat_line - 1]
    vat = [a for a in amounts if a[0] == vat_line]
    total = [a for a in amounts if a[0] == vat_line + 1]
    when = re.search(DATE, text)
    ref = re.search(r"\b([A-Z]{2,}(?:-[A-Z]+)?-\d+)\s*$", next((l for l in lines if re.search(r"R\w{2,3}:? |Ticket", l)), ""))
    photo = {"path": path, "name": re.sub(r"[^A-Za-z& ]", "", lines[0]).strip().title(), "text": text,
             "date": iso(when.group(1)) if when else None, "ref": ref.group(1) if ref else None,
             "line": vat_line - 1, "account": bool(re.search(r"CHARGED TO ACCOUNT", text, re.I)), "ok": False}
    if net and vat and total:
        n, v, g = net[0][1], vat[0][1], total[0][1]
        twenty = (n * Decimal("0.2")).quantize(Decimal("0.01"), ROUND_HALF_UP)
        photo |= {"net": n, "vat": v, "gross": g, "ok": n + v == g and v == twenty}
    return photo


def bank_debits():
    out = []
    for path in sorted((HUGHES / "bank").glob("transactions-*.json")):
        for n, t in enumerate(json.loads(path.read_text())["Data"]["Transaction"], 1):
            if t["CreditDebitIndicator"] == "Debit":
                out.append({"id": t["TransactionId"], "ref": t["TransactionReference"], "info": t["TransactionInformation"],
                            "amount": money(t["Amount"]["Amount"]), "date": t["BookingDateTime"][:10], "used": None,
                            "file": rel(path), "row": n})
    return out


def days(a, b):
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)


def match_bank(rows, debits):
    for r in rows:
        if "bank_ref" in r:
            continue
        settled = r.get("settled_by")
        want = money(settled["amount"]) if settled else money(r.get("paid") or r["amount"])
        refs = [settled["ref"]] if settled else [r["doc_ref"]]

        def score(d):
            named = any(x and (x == d["ref"] or x in d["info"]) for x in refs)
            return (not named, days(d["date"], r["date"]))

        pool = [d for d in debits if d["amount"] == want and (settled or r.get("paid") or not d["used"])]
        pool = [d for d in pool if score(d)[0] is False or score(d)[1] <= 3]
        if pool:
            best = min(pool, key=score)
            best["used"] = r
            r["bank_ref"] = best["id"]


def photo_row(p, out, debits):
    path = p["path"]

    def review(reason):
        row = base(p["ref"] or path.stem, path, 1, p["line"], p["date"] or "", p["name"], p["text"])
        return row | {"net": "0.00", "needs_review": True, "reason": reason}

    if not p["ok"]:
        return review("net, VAT and total could not be read from the photo or do not agree")
    if p["account"]:
        line = next((r for r in out if "settled_by" in r and r["date"] == p["date"] and money(r["amount"]) == p["gross"]), None)
        if line is None:
            return review("account ticket is not on any monthly statement")
        line["ticket_photo"] = rel(path)
        return None
    word = p["name"].split()[0].upper()
    pool = [d for d in debits if d["amount"] == p["gross"] and (days(d["date"], p["date"]) <= 3 if p["date"] else word in d["info"])]
    free = [d for d in pool if not d["used"]]
    if not free and pool:
        pool[0]["used"].setdefault("also_in", []).append(rel(path))
        return None
    if not p["date"] and len(free) != 1:
        return review("no date on the photo and no single bank debit to date it by")
    debit = min(free, key=lambda d: days(d["date"], p["date"])) if p["date"] and free else (free[0] if free else None)
    doc_ref = p["ref"] or (debit["ref"] if debit else path.stem)
    row = priced(base(doc_ref, path, 1, p["line"], p["date"] or debit["date"], p["name"], p["text"]), p["net"], p["vat"], p["gross"])
    if not p["date"]:
        row |= {"date_source": "bank", "note": "the photo shows no date, so the date is the matching bank debit"}
    if debit:
        debit["used"] = row
        row["bank_ref"] = debit["id"]
    return row


def bank_only(debits):
    out = []
    for d in debits:
        if d["used"]:
            continue
        hit = next((b for b in BANK_ONLY if re.search(b[0], d["info"])), None)
        row = {
            "id": f"hug-pur-bank-{d['id']}",
            "client": "hughes",
            "kind": "purchase",
            "source": {"file": d["file"], "row": d["row"], "transaction_id": d["id"]},
            "date": d["date"],
            "counterparty": re.sub(r"^(?:CARD \d+|FPO) ", "", d["info"]).title(),
            "doc_ref": d["ref"],
            "bank_ref": d["id"],
            "amount": str(d["amount"]),
            "currency": "GBP",
            "no_receipt": True,
        }
        if hit is None:
            row |= {"kind": "unclassified", "category": "unclassified", "needs_review": True,
                    "reason": "bank debit with no document and no rule; a person decides whether it is a purchase"}
        elif hit[3] is None:
            row |= {"category": hit[1], "net": str(d["amount"]), "vat_treatment": hit[2],
                    "note": "no receipt on file, so the bank debit is the only evidence and no input VAT is claimed"}
        else:
            row |= {"kind": "outside_scope", "category": hit[1], "vat_treatment": hit[2], "reason": hit[3]}
        out.append(row)
    return out


def rows():
    debits = bank_debits()
    out = []
    for path in sorted((HUGHES / "merchant-statements").glob("*.pdf")):
        out += read_statement(path)
    for path in sorted([*(HUGHES / "receipts").glob("*.pdf"), *(HUGHES / "van").glob("*.pdf")]):
        got = read_bill(path) or read_insurance(path, debits) or read_finance(path)
        if got is None:
            raise ValueError(f"{rel(path)}: not a document this reader understands")
        out += got
    match_bank(out, debits)
    seen = {r["doc_ref"] for r in out}
    for path in sorted([*(HUGHES / "receipts").glob("*.jpg"), *(HUGHES / "whatsapp").rglob("*.jpg")]):
        photo = read_photo(path)
        row = photo and photo_row(photo, out, debits)
        if photo is None and path.parent == HUGHES / "receipts":
            row = base(path.stem, path, 1, 1, "", "", "") | {"net": "0.00", "needs_review": True, "reason": "no VAT line could be read from this receipt photo"}
        if row and row["doc_ref"] not in seen:
            seen.add(row["doc_ref"])
            out.append(row)
    return out + bank_only(debits)


if __name__ == "__main__":
    for row in rows():
        print(json.dumps(row))
