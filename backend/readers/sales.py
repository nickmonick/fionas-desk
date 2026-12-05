import json
import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[2]
MONEY = r"(-?[\d,]+\.\d{2})"


def money(s):
    return Decimal(s.replace(",", ""))


def find(pattern, text):
    m = re.search(pattern, text)
    return m.group(1).strip() if m else None


def read_invoice(path):
    with pdfplumber.open(path) as pdf:
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
    lines = text.splitlines()
    rel = str(Path(path).resolve().relative_to(ROOT))
    summary = re.search(r"^(Standard 20%|Reverse Charge 0%) " + MONEY + " " + MONEY + " " + MONEY, text, re.M)
    if not summary:
        raise ValueError(f"{rel}: no VAT summary row")
    line_no = next(i for i, l in enumerate(lines, 1) if l.startswith(summary.group(1)))
    bill_to = next(i for i, l in enumerate(lines) if l.startswith("BILL TO"))
    customer = re.split(r"\s{2,}| Bank:", lines[bill_to + 1])[0].strip()
    labour = find(r"Labour Subtotal £" + MONEY, text) or find(r"CIS applies to labour\s*£" + MONEY, text)
    materials = find(r"Direct Materials £" + MONEY, text)
    row = {
        "id": f"hug-inv-{find(r'Number (HB-\d+)', text)}",
        "client": "hughes",
        "kind": "sale",
        "source": {"file": rel, "page": 1, "line": line_no},
        "date": datetime.strptime(find(r"Date (\d{2}/\d{2}/\d{4})", text), "%d/%m/%Y").date().isoformat(),
        "counterparty": customer,
        "counterparty_vrn": find(r"VAT: (GB\d+)", text),
        "doc_ref": find(r"Number (HB-\d+)", text),
        "contract_ref": find(r"Subcontract Ref (\S+)", text),
        "net": str(money(summary.group(2))),
        "vat": str(money(summary.group(3))),
        "amount": str(money(summary.group(4))),
        "vat_treatment": "standard" if summary.group(1).startswith("Standard") else "reverse_charge",
        "currency": "GBP",
    }
    if labour:
        row["labour"] = str(money(labour))
    if materials:
        row["materials"] = str(money(materials))
    return {k: v for k, v in row.items() if v is not None}


def rows():
    return read_folder(ROOT / "pack/clients/hughes/sales-invoices")


def read_folder(folder):
    return [read_invoice(p) for p in sorted(Path(folder).glob("*.pdf"))]


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else ROOT / "pack/clients/hughes/sales-invoices"
    for row in read_folder(folder):
        print(json.dumps(row))
