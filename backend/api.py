import json
import mimetypes
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from backend import vat

ROOT = vat.ROOT
PACK = ROOT / "pack"
WATCH = [PACK / "clients/hughes", PACK / "this-week/hughes"]
KINDS = {
    ".pdf": "PDF document",
    ".json": "Open Banking JSON",
    ".csv": "Bank CSV",
    ".jpg": "Photo",
    ".jpeg": "Photo",
    ".eml": "Email",
    ".txt": "Text or transcript",
    ".opus": "Voice note",
    ".xlsx": "Spreadsheet",
    ".md": "Notes",
}


def files():
    rows = vat.load_rows()
    used = Counter(r["source"]["file"] for r in rows)
    checks = {c["file"]: c for c in vat.bank_checks()}
    out = []
    for base in WATCH:
        for p in sorted(base.rglob("*")):
            if p.is_file() and not p.name.startswith("."):
                rel = str(p.relative_to(ROOT))
                out.append({
                    "file": rel,
                    "folder": "this-week" if "this-week" in rel else "quarter",
                    "kind": KINDS.get(p.suffix.lower(), p.suffix.lstrip(".") or "file"),
                    "rows_read": used.get(rel, 0),
                    "bytes": p.stat().st_size,
                    **({"checks": checks[rel]} if rel in checks else {}),
                })
    return out


def read_log():
    p = vat.DATA / "log.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def explain_box(box):
    r = vat.vat_return()
    b = r["boxes"][str(box)]
    return {"box": str(box), "value": b["value"], "sources": b["sources"], "complete": r["complete"], "missing": r["missing"]}


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send(204, b"")

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/api/return":
                return self.send(200, vat.vat_return())
            if url.path == "/api/box":
                return self.send(200, explain_box(q["box"]))
            if url.path == "/api/flags":
                return self.send(200, vat.vat_return()["flags"])
            if url.path == "/api/files":
                return self.send(200, files())
            if url.path == "/api/checks":
                return self.send(200, vat.bank_checks())
            if url.path == "/api/log":
                return self.send(200, read_log())
            if url.path == "/api/source":
                p = (ROOT / q["file"]).resolve()
                if PACK.resolve() not in p.parents or not p.is_file():
                    return self.send(404, {"error": "not a pack file"})
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            if url.path == "/api/workpaper.xlsx":
                from backend import workpaper
                return self.send(200, workpaper.build(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            self.send(404, {"error": "unknown"})
        except KeyError as e:
            self.send(400, {"error": f"missing {e}"})

    def do_POST(self):
        url = urlparse(self.path)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        try:
            if url.path == "/api/decide":
                d = vat.save_decision(body["flag_id"], body["choice"], body.get("by", "Fiona"), body.get("note", ""))
                return self.send(200, {"decision": d, "return": vat.vat_return()})
            if url.path == "/api/message":
                from backend import agent
                return self.send(200, agent.handle(str(body["channel"]), str(body["user"]), str(body["text"])))
            self.send(404, {"error": "unknown"})
        except (KeyError, ValueError) as e:
            self.send(400, {"error": str(e)})


if __name__ == "__main__":
    print("api on http://localhost:8787")
    ThreadingHTTPServer(("127.0.0.1", 8787), Handler).serve_forever()
