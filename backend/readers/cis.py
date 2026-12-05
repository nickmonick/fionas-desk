import json
import re
import shutil
import subprocess
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import pdfplumber

from backend.readers import bank, sales

ROOT = Path(__file__).resolve().parents[2]
HUGHES = ROOT / "pack/clients/hughes"
PERIOD_START = "2026-09-01"
TESSERACT = shutil.which("tesseract") or "/opt/homebrew/bin/tesseract"
GBP = r"£([\d,]+\.\d{2})"
RULE_CIS = "Finance Act 2004 s61 (deduction is from the payment less materials) and SI 2005/2045 reg 6 (verification sets the rate)"


def money(s):
    return Decimal(s.replace(",", ""))


def rel(path):
    return str(Path(path).relative_to(ROOT))


@lru_cache
def pdf_lines(path, mtime):
    with pdfplumber.open(path) as pdf:
        return tuple((n, l) for n, p in enumerate(pdf.pages, 1) for l in (p.extract_text() or "").splitlines())


def lines_of(path):
    return pdf_lines(str(path), path.stat().st_mtime)


def where(path, lines, pattern):
    for i, (page, l) in enumerate(lines, 1):
        if re.search(pattern, l):
            return {"file": rel(path), "page": page, "line": i}
    return {"file": rel(path), "page": 1}


@lru_cache
def ocr(path, mtime):
    try:
        return subprocess.run([TESSERACT, path, "-"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def base(id_, doc, source, **fields):
    return {"id": id_, "client": "hughes", "kind": "cis", "doc": doc, "source": source,
            **{k: v for k, v in fields.items() if v is not None}}


def registration_rows():
    out = []
    for path in sorted((HUGHES / "hmrc").glob("*.pdf")):
        lines = lines_of(path)
        text = " ".join(l for _, l in lines)
        m = re.search(r"We confirm[^.]*?deduction at the standard rate of (\d+)%\.", text)
        date = re.search(r"Date (\d{2})/(\d{2})/(\d{4})", text)
        if m:
            out.append(base(f"hug-cis-registration-{path.stem}", "registration", where(path, lines, r"standard rate of \d+%"),
                            date="-".join(reversed(date.groups())) if date else "", counterparty="HM Revenue & Customs",
                            rate=str(Decimal(m.group(1)) / 100), quote=m.group(0).strip(),
                            basis=next((l for _, l in lines if "Basis of deduction" in l), None)))
    for path in sorted((HUGHES / "contracts").glob("*.pdf")):
        lines = lines_of(path)
        text = " ".join(l for _, l in lines)
        m = re.search(r"[^.]*verified with HMRC under standard (\d+)% CIS status \(Verification Ref:\s*(V\d+)\)\.", text)
        vrn = re.search(r"VAT Reg: (GB\d+)", text)
        date = re.search(r"Date (\d{2})/(\d{2})/(\d{4})", text)
        if m:
            out.append(base(f"hug-cis-agreement-{path.stem}", "agreement", where(path, lines, r"verified with HMRC|Verification Ref"),
                            date="-".join(reversed(date.groups())) if date else "", counterparty=lines[0][1].split(" CORRESPONDENCE")[0], counterparty_vrn=vrn.group(1) if vrn else None,
                            rate=str(Decimal(m.group(1)) / 100), verification_number=m.group(2), quote=m.group(0).strip()))
    return out


def statement_rows():
    out = []
    for path in sorted((HUGHES / "cis").glob("*.pdf")):
        lines = lines_of(path)
        text = "\n".join(l for _, l in lines)
        contractor = re.split(r" CIS ", lines[0][1])[0]
        ver = re.search(r"\b(V\d{6,})\b", text)
        ver = ver.group(1) if ver else None
        found = False
        for i, (page, l) in enumerate(lines, 1):
            m = re.match(rf"(\d\d)/(\d\d)/(\d{{4}}) (HB-\d+) {GBP} {GBP} {GBP} (\d+)% {GBP} {GBP}", l)
            if m:
                found = True
                d, mo, y, ref, gross, mat, liable, pct, ded, net = m.groups()
                out.append(base(f"hug-cis-stmt-{ref}", "statement", {"file": rel(path), "page": page, "line": i},
                                date=f"{y}-{mo}-{d}", counterparty=contractor, doc_ref=ref, verification_number=ver,
                                gross=str(money(gross)), materials=str(money(mat)), liable=str(money(liable)),
                                rate=str(Decimal(pct) / 100), cis_deducted=str(money(ded)), received=str(money(net))))
        if not found:
            ref = re.search(r"Invoice\n(HB-\d+)", text) or re.search(r"(HB-\d+)", text)
            gross = re.search(rf"Gross amount paid \(excluding VAT\) {GBP}", text)
            mat = re.search(rf"Less: Direct cost of materials {GBP}", text)
            liable = re.search(rf"Amount liable to CIS deduction {GBP}", text)
            pct = re.search(r"CIS deduction rate (\d+)%", text)
            ded = re.search(rf"Amount of CIS tax deducted {GBP}", text)
            paid = re.search(rf"Total BACS payment \((\d\d)/(\d\d)/(\d{{4}})\) {GBP}", text)
            if ref and gross and ded:
                out.append(base(f"hug-cis-stmt-{ref.group(1)}", "statement", where(path, lines, r"Amount of CIS tax deducted"),
                                date="-".join(reversed(paid.groups()[:3])) if paid else "", counterparty=contractor,
                                doc_ref=ref.group(1), verification_number=ver, gross=str(money(gross.group(1))),
                                materials=str(money(mat.group(1))) if mat else None,
                                liable=str(money(liable.group(1))) if liable else None,
                                rate=str(Decimal(pct.group(1)) / 100) if pct else None,
                                cis_deducted=str(money(ded.group(1))), received=str(money(paid.group(4))) if paid else None))
    return out


def photo_rows():
    out, seen = [], set()
    for path in [*sorted((HUGHES / "whatsapp").rglob("*PHOTO-*.jpg")), *sorted(bank.INBOX.rglob("*PHOTO-*.jpg"))]:
        stamp = re.search(r"PHOTO-(\d{4}-\d{2}-\d{2})", path.name)
        if not stamp or stamp.group(1) < PERIOD_START or path.name in seen:
            continue
        seen.add(path.name)
        text = ocr(str(path), path.stat().st_mtime)
        m = re.search(r"Verification Number:\s*V?(\d+)\s*\(([^)]*?(\d+)%)\)", text)
        if not m or "CIS" not in text:
            continue
        first = text.strip().splitlines()[0].strip()
        out.append(base(f"hug-cis-photo-{path.stem}", "statement_photo", {"file": rel(path), "page": 1, "read_by": "tesseract OCR"},
                        date=stamp.group(1), counterparty=first.title(), verification_number="V" + m.group(1),
                        rate=str(Decimal(m.group(3)) / 100), quote=m.group(0).strip(),
                        invoices=sorted(set(re.findall(r"HB-\d+", text)))))
    return out


def payment_rows(verified_rate):
    invoices = {r["doc_ref"]: r for r in sales.rows() if Decimal(r.get("labour") or 0) > 0}
    out = []
    for b in bank.rows():
        inv = invoices.get(b.get("doc_ref"))
        if not inv or Decimal(b["amount"]) <= 0:
            continue
        net, labour, due, received = Decimal(inv["net"]), Decimal(inv["labour"]), Decimal(inv["amount"]), Decimal(b["amount"])
        materials = net - labour
        deducted = due - received
        row = base(f"hug-cis-pay-{inv['doc_ref']}", "payment", b["source"], date=b["date"], counterparty=inv["counterparty"],
                   counterparty_vrn=inv.get("counterparty_vrn"), doc_ref=inv["doc_ref"], invoice_id=inv["id"],
                   invoice_source=inv["source"], account=b["account"], gross=str(net), labour=str(labour),
                   materials=str(materials), invoice_total=str(due), received=str(received), cis_deducted=str(deducted),
                   rate_on_labour=str((deducted / labour).quantize(Decimal("0.0001"))), currency="GBP")
        if verified_rate is not None:
            expected = (labour * verified_rate).quantize(Decimal("0.01"))
            row["verified_rate"] = str(verified_rate)
            row["expected_cis"] = str(expected)
            row["over_deducted"] = str(deducted - expected)
            if deducted > expected:
                on_gross = materials > 0 and deducted == (net * verified_rate).quantize(Decimal("0.01"))
                row["reason"] = "materials_included" if on_gross else "rate"
        out.append(row)
    return out


def rows():
    reg = registration_rows()
    letter = next((r for r in reg if r["doc"] == "registration"), None)
    return reg + statement_rows() + photo_rows() + payment_rows(Decimal(letter["rate"]) if letter else None)


def pct(rate):
    return f"{(Decimal(rate) * 100).normalize():f}%"


def slug(name):
    return re.sub(r"[^a-z]", "", name.split()[0].lower())


def pay_evidence(p):
    return [p["invoice_source"] | {"doc_ref": p["doc_ref"], "labour": p["labour"], "materials": p["materials"], "invoice_total": p["invoice_total"]},
            p["source"] | {"doc_ref": p["doc_ref"], "account": p["account"], "date": p["date"], "received": p["received"],
                           "cis_deducted": p["cis_deducted"], "rate_on_labour": p["rate_on_labour"]}]


def flags(rows):
    cis = [r for r in rows if r["kind"] == "cis"]
    letter = next((r for r in cis if r["doc"] == "registration"), None)
    if not letter:
        return []
    letter_ev = letter["source"] | {"quote": letter["quote"]}
    pays = sorted((r for r in cis if r["doc"] == "payment"), key=lambda r: r["date"])
    out = []
    for reason in ("rate", "materials_included"):
        by_customer = {}
        for p in pays:
            if p.get("reason") == reason:
                by_customer.setdefault(p["counterparty"], []).append(p)
        for customer, over in by_customer.items():
            total = sum(Decimal(p["over_deducted"]) for p in over)
            refs = ", ".join(p["doc_ref"] for p in over)
            flag = {
                "id": f"cis-{reason.split('_')[0]}-{over[0].get('counterparty_vrn') or customer}",
                "client": "hughes",
                "kind": "cis",
                "amount": str(total),
                "rule_ref": RULE_CIS,
                "invoices": [p["invoice_id"] for p in over],
                "payments": [{k: p[k] for k in ("doc_ref", "date", "account", "labour", "materials", "received", "cis_deducted",
                                                 "rate_on_labour", "expected_cis", "over_deducted")} for p in over],
                "decides": "Fiona",
            }
            if reason == "rate":
                history = [p for p in pays if p["counterparty"] == customer]
                agreement = next((r for r in cis if r["doc"] == "agreement" and r.get("counterparty_vrn") == over[0].get("counterparty_vrn")), None)
                photo = next((r for r in cis if r["doc"] == "statement_photo" and set(r["invoices"]) & {p["doc_ref"] for p in over}), None)
                accounts = list(dict.fromkeys(p["account"] for p in history))
                rates = ", ".join(sorted({pct(Decimal(p["rate_on_labour"]).quantize(Decimal("0.01"))) for p in over}))
                switched = len(accounts) > 1
                first_new = next((p for p in history if p["account"] == accounts[-1]), over[0])
                mismatch = bool(photo and agreement and photo["verification_number"] != agreement["verification_number"])
                flag |= {
                    "title_plain": f"{customer} is deducting CIS at {rates} instead of Sam's verified {pct(letter['rate'])}"
                                   + (f", after it started paying into a different account ({accounts[-1]}) on {first_new['date']}" if switched else ""),
                    "rule": f"HMRC registered Sam for deduction at {pct(letter['rate'])} of labour. {customer} took {rates} on {refs}"
                            + (f", and its statement quotes verification number {photo['verification_number']} where the agreement has {agreement['verification_number']}" if mismatch else "")
                            + (". The account it pays into also changed, so this is a bank-detail change as well as a wrong verification" if switched else "")
                            + ". CIS suffered is not part of the VAT return",
                    "verified_rate": letter["rate"],
                    "accounts": accounts,
                    "verification": {"on_statement": photo["verification_number"] if photo else None,
                                     "on_agreement": agreement["verification_number"] if agreement else None,
                                     "matches": (not mismatch) if photo and agreement else None},
                    "evidence": [e for p in history for e in pay_evidence(p)]
                                + ([photo["source"] | {"quote": photo["quote"], "verification_number": photo["verification_number"]}] if photo else [])
                                + ([agreement["source"] | {"quote": agreement["quote"], "verification_number": agreement["verification_number"]}] if agreement else [])
                                + [letter_ev],
                    "question": f"Ask {customer} to re-verify Sam with HMRC and confirm the account it now pays into, so the £{total:,.2f} over-deducted on {refs} is put right?",
                    "options": [
                        {"id": f"ask_{slug(customer)}_reverify", "label": f"Ask {customer.split()[0]} to re-verify Sam",
                         "effect": "Drafts the request for Fiona to send. No VAT box changes"},
                        {"id": "leave_as_is", "label": "Leave as is", "effect": "Sam reclaims the extra through Self Assessment. No VAT box changes"},
                    ],
                }
            else:
                stmts = [r for r in cis if r["doc"] == "statement" and r.get("doc_ref") in {p["doc_ref"] for p in over}]
                missing = [p["doc_ref"] for p in over if p["doc_ref"] not in {s["doc_ref"] for s in stmts}]
                flag |= {
                    "title_plain": f"{customer} deducted CIS on materials as well as labour",
                    "rule": f"CIS applies to labour only. {customer} took {pct(letter['rate'])} of the whole invoice on {refs}, materials included"
                            + (f". No deduction statement is held for {', '.join(missing)}" if missing else "")
                            + ". CIS suffered is not part of the VAT return",
                    "verified_rate": letter["rate"],
                    "evidence": [e for p in over for e in pay_evidence(p)]
                                + [s["source"] | {"doc_ref": s["doc_ref"], "materials_declared": s.get("materials"), "cis_deducted": s["cis_deducted"]} for s in stmts]
                                + [letter_ev | {"basis": letter.get("basis")}],
                    "question": f"Ask {customer} to correct its CIS returns for {refs} and refund the £{total:,.2f} taken on materials?",
                    "options": [
                        {"id": f"ask_{slug(customer)}_correct", "label": f"Ask {customer.split()[0]} to correct it", "effect": "Drafts the request for Fiona to send. No VAT box changes"},
                        {"id": "leave_as_is", "label": "Leave as is", "effect": "Sam reclaims the extra through Self Assessment. No VAT box changes"},
                    ],
                }
            out.append(flag)
    return out


if __name__ == "__main__":
    all_rows = rows()
    for r in all_rows:
        if r["doc"] != "payment":
            print(json.dumps(r))
    for r in all_rows:
        if r["doc"] == "payment":
            print(r["doc_ref"], r["date"], r["account"], "labour", r["labour"], "received", r["received"], "cis", r["cis_deducted"],
                  "rate", r["rate_on_labour"], "expected", r.get("expected_cis"), "over", r.get("over_deducted"), r.get("reason", ""))
    for f in flags(all_rows):
        print(f["id"], f["amount"], f["title_plain"])
