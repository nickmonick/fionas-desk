import csv
import json
import re
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "pack"
HUGHES = PACK / "clients" / "hughes"
THIS_WEEK = PACK / "this-week" / "hughes"
OUT = Path(__file__).resolve().parent
OCR_CACHE = OUT / "receipts_ocr.json"
RESULT = OUT / "result.json"

Q_START = "2026-09-01"
Q_END = "2026-11-30"
D = Decimal


def money(s):
    return D(str(s).replace(",", "").replace("£", "").strip())


def dec(d):
    return str(d.quantize(D("0.01")))


def pdf_text(path):
    with pdfplumber.open(path) as pdf:
        return "\n".join(p.extract_text() or "" for p in pdf.pages)


def ocr(path):
    cache = json.loads(OCR_CACHE.read_text()) if OCR_CACHE.exists() else {}
    key = str(Path(path).resolve().relative_to(ROOT))
    if key in cache:
        return cache[key]
    exe = shutil.which("tesseract")
    if not exe:
        raise SystemExit(f"tesseract not found and no OCR cache entry for {key}")
    text = subprocess.run(
        [exe, str(path), "-", "--psm", "6"], capture_output=True, text=True
    ).stdout
    cache[key] = text
    OCR_CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return text


def parse_sales_invoice(path):
    t = pdf_text(path)
    doc = re.search(r"Number (HB-\d+)", t).group(1)
    date = re.search(r"Date (\d{2}/\d{2}/\d{4})", t).group(1)
    cust = re.search(r"BILL TO PAYMENT DETAILS\n(.+?) Bank:", t, re.S).group(1).strip()
    rows = re.findall(
        r"^(Standard 20%|Reverse Charge 0%) ([\d,]+\.\d{2}) ([\d,]+\.\d{2}) ([\d,]+\.\d{2})",
        t,
        re.M,
    )
    net = sum(money(r[1]) for r in rows)
    vat = sum(money(r[2]) for r in rows)
    gross = sum(money(r[3]) for r in rows)
    treatment = "reverse_charge" if any(r[0] == "Reverse Charge 0%" for r in rows) else "standard"
    labour = D(0)
    m = re.search(r"Labour Subtotal £([\d,]+\.\d{2})", t)
    if m:
        labour = money(m.group(1))
    else:
        m = re.search(r"CIS applies to labour\s*£([\d,]+\.\d{2}) only", t)
        if m:
            labour = money(m.group(1))
    mat = D(0)
    m = re.search(r"Direct Materials £([\d,]+\.\d{2})", t)
    if m:
        mat = money(m.group(1))
    elif labour and labour < net:
        mat = net - labour
    return {
        "doc": doc,
        "date": date,
        "customer": cust,
        "net": net,
        "vat": vat,
        "gross": gross,
        "treatment": treatment,
        "labour": labour,
        "materials": mat,
        "source": str(path.relative_to(ROOT)),
    }


def parse_ob_feed():
    txns = []
    for f in sorted((HUGHES / "bank").glob("transactions-*.json")):
        data = json.loads(f.read_text())
        for t in data["Data"]["Transaction"]:
            txns.append(
                {
                    "date": t["BookingDateTime"][:10],
                    "direction": t["CreditDebitIndicator"],
                    "amount": money(t["Amount"]["Amount"]),
                    "desc": t.get("TransactionInformation", ""),
                    "ref": t.get("TransactionReference", ""),
                    "status": t["Status"],
                    "source": str(f.relative_to(ROOT)),
                }
            )
    return txns


def parse_format_a(path):
    rows = []
    with open(path, newline="", encoding="cp1252") as fh:
        for r in csv.DictReader(fh):
            debit = money(r["Debit Amount"]) if r["Debit Amount"].strip() else D(0)
            credit = money(r["Credit Amount"]) if r["Credit Amount"].strip() else D(0)
            dd, mm, yy = r["Transaction Date"].split("/")
            rows.append(
                {
                    "date": f"{yy}-{mm}-{dd}",
                    "direction": "Credit" if credit else "Debit",
                    "amount": credit or debit,
                    "desc": r["Transaction Description"].strip(),
                    "type": r["Transaction Type"],
                    "stated_balance": money(r["Balance"]),
                    "source": str(path.relative_to(ROOT)),
                }
            )
    opening = rows[0]["stated_balance"] + (
        rows[0]["amount"] if rows[0]["direction"] == "Debit" else -rows[0]["amount"]
    )
    balance = opening
    breaks = []
    for r in rows:
        balance += r["amount"] if r["direction"] == "Credit" else -r["amount"]
        r["computed_balance"] = balance
        if balance != r["stated_balance"]:
            breaks.append(
                {"row": r["date"], "expected": dec(balance), "stated": dec(r["stated_balance"])}
            )
    return rows, opening, balance, breaks


def parse_trademill_statement(path):
    t = pdf_text(path)
    m = re.search(
        r"£([\d,]+\.\d{2}) £([\d,]+\.\d{2}) £([\d,]+\.\d{2}) £([\d,]+\.\d{2}) £([\d,]+\.\d{2})",
        t,
    )
    period = re.search(r"Period (\w+ \d{4})", t).group(1)
    return {
        "doc": path.name,
        "supplier": "Trademill Builders Merchants",
        "category": "trademill_account",
        "period": period,
        "net": money(m.group(2)),
        "vat": money(m.group(3)),
        "gross": money(m.group(4)),
        "source": str(path.relative_to(ROOT)),
    }


def parse_receipt_pdf(path):
    t = pdf_text(path)
    m = re.search(r"Net £([\d,]+\.\d{2})", t)
    v = re.search(r"VAT \(20%\) £([\d,]+\.\d{2})", t)
    g = re.search(r"Total (?:Paid|Collected) £([\d,]+\.\d{2})", t)
    gross = money(g.group(1))
    vat = money(v.group(1)) if v else D(0)
    net = money(m.group(1)) if m else gross - vat
    num = re.search(r"Number (\S+)", t)
    date = re.search(r"Date (\d{2}/\d{2}/\d{4})", t)
    return {
        "doc": num.group(1) if num else path.stem,
        "supplier": t.strip().splitlines()[0].strip(),
        "date": date.group(1) if date else "",
        "net": net,
        "vat": vat,
        "gross": gross,
        "source": str(path.relative_to(ROOT)),
    }


def parse_ocr_receipt(path):
    t = ocr(path)
    date = re.search(r"[DP]ate: (\d{2}/\d{2}/\d{4})", t)
    net = re.search(r"NET (?:\(EX VAT\)|SUBTOTAL,?)?\s*£([\d,]+\.\d{2})", t)
    vat = re.search(r"VAT @ 20%\s*£([\d,]+\.\d{2})", t)
    g = D(0)
    for line in t.splitlines():
        if re.search(r"TOTAL|CHARGED|CARD 2345", line, re.I):
            mm = re.findall(r"£([\d,]+\.\d{2})", line)
            if mm:
                g = money(mm[-1])
    if not g:
        allm = re.findall(r"£([\d,]+\.\d{2})", t)
        if allm:
            g = money(allm[-1])
    name = t.strip().splitlines()[0].strip()
    ticket = re.search(r"(TM-TILL-\d+|TM-ORD-\d+|HW-\d+)", t)
    v = money(vat.group(1)) if vat else D(0)
    n = money(net.group(1)) if net else g - v
    return {
        "doc": ticket.group(1) if ticket else Path(path).stem,
        "supplier": name.title(),
        "date": date.group(1) if date else "",
        "net": n,
        "vat": v,
        "gross": g,
        "balanced": n + v == g,
        "source": str(Path(path).resolve().relative_to(ROOT)),
    }


def parse_cis_pdf(path):
    t = pdf_text(path)
    if "BRIXMOOR" in t.upper():
        rows = re.findall(
            r"(\d{2}/\d{2}/\d{4}) (HB-\d+) £([\d,]+\.\d{2}) £([\d,]+\.\d{2}) £([\d,]+\.\d{2}) (\d+)% £([\d,]+\.\d{2}) £([\d,]+\.\d{2})",
            t,
        )
        month = re.search(r"Tax Month Ended (\d{2}/\d{2}/\d{4})", t).group(1)
        return {
            "contractor": "Brixmoor Developments Ltd",
            "tax_month_ended": month,
            "source": str(path.relative_to(ROOT)),
            "payments": [
                {
                    "invoice": r[1],
                    "pay_date": r[0],
                    "gross_ex_vat": money(r[2]),
                    "materials": money(r[3]),
                    "liable": money(r[4]),
                    "rate": D(r[5]),
                    "cis_deducted": money(r[6]),
                    "net_paid": money(r[7]),
                }
                for r in rows
            ],
        }
    inv = re.search(r"(HB-\d+)", t)
    gross = re.search(r"Gross amount paid \(excluding VAT\) £([\d,]+\.\d{2})", t)
    mats = re.search(r"Less: Direct cost of materials £([\d,]+\.\d{2})", t)
    liable = re.search(r"Amount liable to CIS deduction £([\d,]+\.\d{2})", t)
    rate = re.search(r"CIS deduction rate (\d+)%", t)
    deducted = re.search(r"Amount of CIS tax deducted £([\d,]+\.\d{2})", t)
    net = re.search(r"Net amount payable \(excluding VAT\) £([\d,]+\.\d{2})", t)
    vat_back = re.search(r"Plus: VAT invoiced on (HB-\d+) £([\d,]+\.\d{2})", t)
    paid = re.search(r"Total BACS payment \((\d{2}/\d{2}/\d{4})\) £([\d,]+\.\d{2})", t)
    month = re.search(r"TAX MONTH ENDED (\d{2}/\d{2}/\d{4})", t)
    return {
        "contractor": "Calloway & Pike Construction Ltd",
        "tax_month_ended": month.group(1) if month else "",
        "source": str(path.relative_to(ROOT)),
        "payments": [
            {
                "invoice": inv.group(1),
                "pay_date": paid.group(1),
                "gross_ex_vat": money(gross.group(1)),
                "materials": money(mats.group(1)),
                "liable": money(liable.group(1)),
                "rate": D(rate.group(1)),
                "cis_deducted": money(deducted.group(1)),
                "net_paid": money(net.group(1)),
                "vat_added_back": money(vat_back.group(2)),
                "total_paid": money(paid.group(2)),
            }
        ],
    }


def parse_brixmoor_photo_statement(path):
    t = ocr(path)
    month = re.search(r"Tax Month Ended: (\d{2}/\d{2}/\d{4})", t).group(1)
    ver = re.search(r"Verification Number: (\S+) \((.*?)\)", t)
    rate = re.search(r"Deduction rate applied.*?: (\d+)%", t)
    rows = re.findall(
        r"(\d{2}/\d{2}/\d{4}) (HB-\d+) Gross £([\d,]+\.\d{2}) \(Mat £([\d,]+\.\d{2})\) CIS -£([\d,]+\.\d{2})",
        t,
    )
    return {
        "contractor": "Brixmoor Developments Ltd",
        "tax_month_ended": month,
        "verification_number": ver.group(1),
        "verification_label": ver.group(2),
        "rate": D(rate.group(1)),
        "source": str(Path(path).resolve().relative_to(ROOT)),
        "payments": [
            {
                "invoice": r[1],
                "pay_date": r[0],
                "gross_ex_vat": money(r[2]),
                "materials": money(r[3]),
                "cis_deducted": money(r[4]),
                "rate": D(rate.group(1)),
            }
            for r in rows
        ],
    }


def classify_debit(desc):
    u = desc.upper()
    if "DRAWINGS" in u or "PERSONAL TFR" in u:
        return "drawings"
    if "HMRC VAT" in u:
        return "hmrc_vat_payment"
    if "KESTREL VEHICLE FINANCE" in u:
        return "vehicle_finance"
    if "FOUNDRY BANK" in u or "MONTHLY ACCOUNT FEE" in u:
        return "bank_fee"
    if "PARKING" in u or "PAYBYPHONE" in u:
        return "parking"
    if "DART CHARGE" in u:
        return "dart_charge"
    if "TRADE TIP" in u:
        return "trade_waste"
    if "VAN WASH" in u:
        return "van_wash"
    if "DVLA" in u:
        return "vehicle_tax"
    if "HARDHAT INSURANCE" in u:
        return "insurance"
    if "HEATHFIELD GARAGE" in u:
        return "mot"
    if "KEANE & KEITH" in u:
        return "accountancy"
    if "BRITLINE" in u:
        return "phone"
    if "WANDLE TIMBER" in u:
        return "timber"
    if "SURREY SKIP" in u:
        return "skip"
    if "TOOLBOX HIRE" in u:
        return "tool_hire"
    if "TRADEMILL MERCHANTS" in u:
        return "trademill_account"
    if "TRADEMILL" in u:
        return "trademill_till"
    if any(k in u for k in ("PURLEY WAY SERVICE", "BEDDINGTON FUEL", "SOUTH CROYDON FORECOURT")):
        return "fuel"
    if any(k in u for k in ("SOUTH LONDON FIXINGS", "PURLEY TRADE HARDWARE", "CROYDON PLUMBING")):
        return "hardware"
    return "other"


def main():
    invoices = [parse_sales_invoice(f) for f in sorted((HUGHES / "sales-invoices").glob("*.pdf"))]

    ob_txns = parse_ob_feed()
    csv_rows, csv_opening, csv_closing, csv_breaks = parse_format_a(
        THIS_WEEK / "bank" / "Statement_2026-09-01_2026-11-30.csv"
    )

    ob_keys = {(t["date"], t["amount"], t["direction"]) for t in ob_txns}
    csv_dupes = [r for r in csv_rows if (r["date"], r["amount"], r["direction"]) in ob_keys]

    purchases = []
    for f in sorted((HUGHES / "merchant-statements").glob("*.pdf")):
        purchases.append(parse_trademill_statement(f))

    for f in sorted((HUGHES / "receipts").glob("*.pdf")):
        if "Hardhat" in f.name:
            continue
        cat = "other"
        for key, c in [
            ("Britline", "phone"),
            ("Keane_Keith", "accountancy"),
            ("Surrey_Skip", "skip"),
            ("Toolbox_Hire", "tool_hire"),
            ("Wandle_Timber", "timber"),
            ("Heathfield", "mot"),
        ]:
            if key in f.name:
                cat = c
        r = parse_receipt_pdf(f)
        r["category"] = cat
        purchases.append(r)

    till_refs = {t["ref"] for t in ob_txns if "TM-TILL" in t.get("ref", "")}
    seen_till = set()
    jpg_files = sorted((HUGHES / "receipts").glob("*.jpg")) + [
        THIS_WEEK
        / "whatsapp"
        / "WhatsApp Chat - Sam Hughes"
        / "00000023-PHOTO-2026-09-02-22-41-50.jpg"
    ]
    ocr_warnings = []
    for f in jpg_files:
        r = parse_ocr_receipt(f)
        if not r["balanced"]:
            ocr_warnings.append(r["source"])
        if "TM-ORD" in r["doc"] or "TM-ORD" in f.name:
            continue
        if "TM-TILL" in r["doc"]:
            seen_till.add(r["doc"])
            r["category"] = "trademill_till"
        elif "hardware" in f.name:
            r["category"] = "hardware"
        elif "fuel" in f.name:
            r["category"] = "fuel"
        else:
            r["category"] = "trademill_till"
        purchases.append(r)

    missing_till = till_refs - seen_till

    for m in ["09", "10", "11"]:
        purchases.append(
            {
                "doc": f"HHI-TRD-2026-8812-2026-{m}",
                "supplier": "Hardhat Insurance",
                "date": "",
                "net": D("84.00"),
                "vat": D("0.00"),
                "gross": D("84.00"),
                "source": "pack/clients/hughes/receipts/Hardhat_Insurance_Schedule_2026.pdf",
                "category": "insurance",
                "note": "exempt insurance incl 12% IPT, no input VAT",
            }
        )

    purchases.sort(key=lambda p: (p["category"], p["doc"]))
    box4 = sum(p["vat"] for p in purchases)
    documented_net = sum(p["net"] for p in purchases)

    documented_cats = {
        "insurance",
        "mot",
        "accountancy",
        "phone",
        "timber",
        "skip",
        "tool_hire",
        "trademill_account",
        "trademill_till",
        "fuel",
        "hardware",
    }
    excluded_debits = {"drawings", "hmrc_vat_payment", "vehicle_finance"}
    undocumented = []
    for t in ob_txns:
        if t["direction"] != "Debit" or t["status"] != "Booked":
            continue
        cat = classify_debit(t["desc"])
        if cat in excluded_debits or cat in documented_cats:
            continue
        undocumented.append(
            {
                "date": t["date"],
                "desc": t["desc"],
                "amount": t["amount"],
                "category": cat,
                "source": t["source"],
            }
        )

    cat_totals = {}
    for u in undocumented:
        cat_totals[u["category"]] = cat_totals.get(u["category"], D(0)) + u["amount"]
    undocumented_business = sum(
        cat_totals.get(c, D(0)) for c in ("parking", "dart_charge", "trade_waste", "van_wash", "bank_fee", "other")
    )
    box7_exact = documented_net + undocumented_business
    box7 = int(box7_exact)

    contractor_names = {"Calloway & Pike Construction Ltd", "Brixmoor Developments Ltd"}

    def build_boxes(view):
        out_vat = D(0)
        for inv in invoices:
            if view == "as_invoiced":
                out_vat += inv["vat"]
            elif inv["customer"] not in contractor_names:
                out_vat += inv["vat"]
        box1 = out_vat
        box2 = D(0)
        box3 = box1 + box2
        box5 = abs(box3 - box4)
        box6 = int(sum(i["net"] for i in invoices))
        return {
            "1": dec(box1),
            "2": dec(box2),
            "3": dec(box3),
            "4": dec(box4),
            "5": dec(box5),
            "6": str(box6),
            "7": str(box7),
            "8": "0",
            "9": "0",
        }

    box_sources = {
        "1": [i["source"] for i in invoices],
        "4": [p["source"] for p in purchases],
        "6": [i["source"] for i in invoices],
        "7": [p["source"] for p in purchases] + [u["source"] for u in undocumented],
    }

    adjustments = []
    for inv in invoices:
        if inv["customer"] in contractor_names and inv["vat"] > 0:
            adjustments.append(
                {
                    "invoice": inv["doc"],
                    "customer": inv["customer"],
                    "vat_charged": dec(inv["vat"]),
                    "correct_vat": "0.00",
                    "rule": "Domestic reverse charge for building and construction services: customer accounts for VAT",
                    "rule_ref": "VATA 1994 s55A; subcontract order CP-2026-084; Keane & Keith VAT checklist item 8",
                    "evidence": [
                        inv["source"],
                        "pack/clients/hughes/contracts/Calloway_Pike_Subcontract_Order_CP-2026-084.pdf",
                    ],
                }
            )

    bank_credits = [t for t in ob_txns if t["direction"] == "Credit"] + [
        r for r in csv_rows if r["direction"] == "Credit"
    ]
    paid_by_invoice = {}
    for t in bank_credits:
        m = re.search(r"(HB-\d+)", t["desc"]) or re.search(r"(HB-\d+)", t.get("ref", ""))
        if m:
            paid_by_invoice.setdefault(m.group(1), []).append(t)
    ref_matched = set(paid_by_invoice)
    unmatched_credits = [
        t
        for t in bank_credits
        if not re.search(r"HB-\d+", t["desc"] + t.get("ref", ""))
        and "DRAWINGS" not in t["desc"].upper()
    ]
    for inv in invoices:
        if inv["doc"] in ref_matched:
            continue
        for t in unmatched_credits:
            if t["amount"] == inv["gross"] and not t.get("_used"):
                t["_used"] = True
                paid_by_invoice.setdefault(inv["doc"], []).append(t)
                break

    cis_statements = [parse_cis_pdf(f) for f in sorted((HUGHES / "cis").glob("*.pdf"))]
    cis_statements.append(
        parse_brixmoor_photo_statement(
            THIS_WEEK
            / "whatsapp"
            / "WhatsApp Chat - Sam Hughes"
            / "00000025-PHOTO-2026-11-14-20-18-33.jpg"
        )
    )
    stmt_by_invoice = {}
    for st in cis_statements:
        for p in st["payments"]:
            stmt_by_invoice[p["invoice"]] = (st, p)

    expected_rate = D("20")
    cis_rows = []
    discrepancies = []
    for inv in invoices:
        if inv["customer"] not in contractor_names:
            continue
        pays = paid_by_invoice.get(inv["doc"], [])
        paid = sum(p["amount"] for p in pays) if pays else None
        expected = (inv["labour"] * expected_rate / 100).quantize(D("0.01"))
        actual = inv["net"] + inv["vat"] - paid if paid is not None else None
        st, sp = stmt_by_invoice.get(inv["doc"], (None, None))
        row = {
            "invoice": inv["doc"],
            "contractor": inv["customer"],
            "labour": dec(inv["labour"]),
            "materials": dec(inv["materials"]),
            "net_ex_vat": dec(inv["net"]),
            "vat_charged": dec(inv["vat"]),
            "bank_paid": dec(paid) if paid is not None else None,
            "pay_dates": [p["date"] for p in pays],
            "paid_to": "second_account"
            if pays and pays[0]["source"].endswith(".csv")
            else "main_account",
            "expected_cis_at_20pct_on_labour": dec(expected),
            "cis_deducted_per_bank": dec(actual) if actual is not None else None,
            "cis_statement": None,
        }
        if sp:
            row["cis_statement"] = {
                "source": st["source"],
                "tax_month_ended": st["tax_month_ended"],
                "gross_ex_vat": dec(sp["gross_ex_vat"]),
                "materials_declared": dec(sp["materials"]),
                "rate_applied": dec(sp.get("rate") or D(0)),
                "cis_deducted": dec(sp["cis_deducted"]),
            }
            if st.get("verification_number"):
                row["cis_statement"]["verification_number"] = st["verification_number"]
        cis_rows.append(row)
        if actual is not None and actual != expected:
            discrepancies.append(
                {
                    "invoice": inv["doc"],
                    "contractor": inv["customer"],
                    "expected": dec(expected),
                    "deducted": dec(actual),
                    "over_deducted": dec(actual - expected),
                }
            )

    csv_brixmoor = [r for r in csv_rows if "BRIXMOOR" in r["desc"].upper()]
    csv_cost_rows = [
        r for r in csv_rows if r["direction"] == "Debit" and classify_debit(r["desc"]) != "drawings"
    ]
    csv_transfers = [
        r for r in csv_rows if r["direction"] == "Debit" and classify_debit(r["desc"]) == "drawings"
    ]

    homeowner = [i for i in invoices if i["customer"] not in contractor_names]
    cp = [i for i in invoices if i["customer"] == "Calloway & Pike Construction Ltd"]
    bx = [i for i in invoices if i["customer"] == "Brixmoor Developments Ltd"]
    homeowner_vat = sum(i["vat"] for i in homeowner)

    flags = [
        {
            "id": "flag-cp-vat-charged",
            "title": "Calloway & Pike invoices charge 20% VAT where the domestic reverse charge applies",
            "amount": dec(sum(i["vat"] for i in cp)),
            "rule": "VATA 1994 s55A: subcontract order CP-2026-084 confirms C&P is VAT- and CIS-registered and not an end user, so no VAT should be charged",
            "evidence": [i["source"] for i in cp]
            + ["pack/clients/hughes/contracts/Calloway_Pike_Subcontract_Order_CP-2026-084.pdf"],
            "decides": "Fiona",
            "options": [
                "Request credit note and reissue without VAT: Box 5 becomes "
                + dec(abs(homeowner_vat - box4)),
                "Pay VAT as invoiced: Box 5 stays "
                + dec(abs(sum(i["vat"] for i in invoices) - box4)),
            ],
        },
        {
            "id": "flag-cp-cis-materials",
            "title": "Calloway & Pike deducted CIS on materials as well as labour",
            "amount": dec(
                sum(D(d["over_deducted"]) for d in discrepancies if "Calloway" in d["contractor"])
            ),
            "rule": "CIS deduction applies to labour only, excluding VAT and the direct cost of materials (CIS 340)",
            "evidence": [i["source"] for i in cp]
            + ["pack/clients/hughes/cis/Calloway_Pike_CIS_2026-10-05.pdf"],
            "decides": "Fiona",
        },
        {
            "id": "flag-bx-cis-rate",
            "title": "Brixmoor deducted CIS at 30% not the verified 20%, and pays into a second bank account",
            "amount": dec(
                sum(D(d["over_deducted"]) for d in discrepancies if "Brixmoor" in d["contractor"])
            ),
            "rule": "Subcontractor verified at standard 20% (HMRC letter 14/03/2022, V9012345001); Nov statement shows V9012345099 'Higher Rate 30%' applied by 'new system'",
            "evidence": [
                "pack/this-week/hughes/bank/Statement_2026-09-01_2026-11-30.csv",
                "pack/this-week/hughes/whatsapp/WhatsApp Chat - Sam Hughes/00000025-PHOTO-2026-11-14-20-18-33.jpg",
                "pack/clients/hughes/hmrc/HMRC_CIS_Registration_2022-03-14.pdf",
            ],
            "decides": "Fiona",
        },
        {
            "id": "flag-second-account",
            "title": "Previously undisclosed bank account (Thameside 12-34-59 / 45678123) holds business income and unbooked costs",
            "amount": dec(sum(r["amount"] for r in csv_cost_rows)),
            "rule": "MTD records must be complete; business-or-personal status of VED, parking and transfers needs review before including in the books",
            "evidence": ["pack/this-week/hughes/bank/Statement_2026-09-01_2026-11-30.csv"],
            "decides": "Fiona",
        },
        {
            "id": "flag-missing-cis-statements",
            "title": "CIS statements not yet received: Brixmoor month ended 05/12/2026; Calloway & Pike months ended 05/11 and 05/12",
            "amount": None,
            "rule": "Contractors must issue payment and deduction statements within 14 days of each CIS tax month end (CIS 340)",
            "evidence": ["WhatsApp query from Fiona to Sam 28/11/2026"],
            "decides": "Fiona",
        },
    ]

    result = {
        "client": "Hughes Build & Renovate (Sam Hughes)",
        "vrn": "GB901248211",
        "quarter": {"start": Q_START, "end": Q_END, "basis": "invoice (accruals)"},
        "boxes": {
            "as_invoiced": build_boxes("as_invoiced"),
            "rules_applied": build_boxes("rules_applied"),
        },
        "box_sources": box_sources,
        "box7_composition": {
            "documented_inputs_net": dec(documented_net),
            "undocumented_business_bank_costs": {c: dec(v) for c, v in sorted(cat_totals.items())},
            "total_before_truncation": dec(box7_exact),
            "excluded_from_box7": {
                "vehicle_finance_repayments": dec(
                    sum(t["amount"] for t in ob_txns if "KESTREL" in t["desc"].upper())
                ),
                "drawings_main": dec(
                    sum(t["amount"] for t in ob_txns if "DRAWINGS" in t["desc"].upper())
                ),
                "hmrc_vat_dd": dec(
                    sum(t["amount"] for t in ob_txns if "HMRC VAT" in t["desc"].upper())
                ),
                "second_account_items": "flagged pending business/personal review",
            },
        },
        "adjustments": adjustments,
        "sales_invoices": [
            {
                "doc": i["doc"],
                "date": i["date"],
                "customer": i["customer"],
                "net": dec(i["net"]),
                "vat": dec(i["vat"]),
                "gross": dec(i["gross"]),
                "treatment": i["treatment"],
                "labour": dec(i["labour"]),
                "materials": dec(i["materials"]),
                "source": i["source"],
            }
            for i in invoices
        ],
        "sales_summary": {
            "homeowners_net": dec(sum(i["net"] for i in homeowner)),
            "homeowners_vat": dec(homeowner_vat),
            "calloway_pike_net": dec(sum(i["net"] for i in cp)),
            "calloway_pike_vat_charged": dec(sum(i["vat"] for i in cp)),
            "brixmoor_net": dec(sum(i["net"] for i in bx)),
            "brixmoor_vat_charged": dec(sum(i["vat"] for i in bx)),
        },
        "purchases": [
            {
                "doc": p["doc"],
                "supplier": p["supplier"],
                "category": p["category"],
                "net": dec(p["net"]),
                "vat": dec(p["vat"]),
                "gross": dec(p["gross"]),
                "source": p["source"],
            }
            for p in purchases
        ],
        "purchase_summary": {
            "documented_input_vat_box4": dec(box4),
            "documented_net": dec(documented_net),
            "undocumented_bank_costs": [
                {**u, "amount": dec(u["amount"])} for u in undocumented
            ],
            "till_payments_missing_receipts": sorted(missing_till),
            "ocr_parse_warnings": ocr_warnings,
        },
        "cis": {
            "verified_rate": "20%",
            "verification_evidence": [
                "pack/clients/hughes/hmrc/HMRC_CIS_Registration_2022-03-14.pdf",
                "pack/clients/hughes/contracts/Brixmoor_Subcontract_Agreement_2024.pdf (V9012345001)",
                "pack/clients/hughes/contracts/Calloway_Pike_Subcontract_Order_CP-2026-084.pdf (V9012345002)",
            ],
            "per_invoice": cis_rows,
            "discrepancies": discrepancies,
            "total_over_deducted": dec(sum(D(d["over_deducted"]) for d in discrepancies)),
        },
        "second_account": {
            "file": "pack/this-week/hughes/bank/Statement_2026-09-01_2026-11-30.csv",
            "identical_copy_in_whatsapp": "pack/this-week/hughes/whatsapp/WhatsApp Chat - Sam Hughes/Statement_2026-09-01_2026-11-30.csv",
            "account": "Thameside Bank sort 12-34-59 account 45678123",
            "opening_balance": dec(csv_opening),
            "closing_balance": dec(csv_closing),
            "running_balance_breaks": csv_breaks,
            "duplicate_rows_vs_open_banking_feed": len(csv_dupes),
            "brixmoor_credits": [
                {"date": r["date"], "desc": r["desc"], "amount": dec(r["amount"])}
                for r in csv_brixmoor
            ],
            "cost_rows": [
                {
                    "date": r["date"],
                    "desc": r["desc"],
                    "amount": dec(r["amount"]),
                    "category": classify_debit(r["desc"]),
                }
                for r in csv_cost_rows
            ],
            "transfers_to_sam_total": dec(sum(r["amount"] for r in csv_transfers)),
        },
        "flags": flags,
        "checks": {
            "invoice_sequence_complete": [i["doc"] for i in invoices]
            == [f"HB-{n:04d}" for n in range(412, 442)],
            "all_invoices_matched_to_bank_payment": all(
                i["doc"] in paid_by_invoice for i in invoices
            ),
            "box5_prior_quarter": "1485.60",
            "prior_quarter_evidence": "HMRC VAT DD £1,485.60 on 12/10/2026, main account ref HMRC-VAT-26A2",
            "sam_spreadsheet": {
                "file": "pack/clients/hughes/spreadsheet/Sam accounts 2026-27.xlsx",
                "box6": "24924",
                "box6_reason": "income tab records amounts banked net of CIS rather than gross invoice value",
                "box7": "10817",
                "box7_reason": "includes vehicle finance repayments, which are outside the scope of VAT and not period inputs",
            },
        },
    }

    RESULT.write_text(json.dumps(result, indent=1))
    print(json.dumps(result["boxes"], indent=1))
    print("documented input VAT (box4):", dec(box4))
    print("documented net purchases:", dec(documented_net))
    print("undocumented business bank costs:", dec(undocumented_business), cat_totals)
    print("adjustment VAT total:", sum(D(a["vat_charged"]) for a in adjustments))
    print("cis over-deducted total:", result["cis"]["total_over_deducted"])
    print("second account: open", dec(csv_opening), "close", dec(csv_closing), "breaks", csv_breaks, "dupes", len(csv_dupes))


if __name__ == "__main__":
    main()
