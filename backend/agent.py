import json
import re
from decimal import Decimal
from pathlib import Path

from backend import vat

HELP = "I understand: status, flags, flag <id>, choose <flag id> <option id>, yes, no, log."
MISSING = "I could not find that."


def money(value):
    return f"£{Decimal(value):,.2f}"


def reply(text, buttons=()):
    return {"text": text, "buttons": list(buttons)}


def state_path():
    return vat.DATA / "agent_state.json"


def load_state():
    p = state_path()
    return json.loads(p.read_text()) if p.exists() else {}


def save_state(state):
    vat.DATA.mkdir(exist_ok=True)
    state_path().write_text(json.dumps(state, indent=2))


def open_flags(ret):
    flags = [f for f in ret["flags"] if not f.get("decision") and f.get("decides") == "Fiona" and f.get("options")]
    return sorted(flags, key=lambda f: f["kind"] != "vat")


def flag_line(f):
    return f"{f['title_plain']}: {money(f['amount'])}"


def flag_button(f):
    return {"label": f["title_plain"][:60], "send": f"flag {f['id']}"}


def evidence_line(e):
    what = e.get("doc_ref") or e.get("description") or e.get("quote") or ""
    amount = e.get("vat") or e.get("over_deducted") or e.get("amount")
    parts = [what, money(amount) if amount else "", Path(e["file"]).name if e.get("file") else ""]
    return "- " + ", ".join(p for p in parts if p)


def show_flag(f):
    lines = [flag_line(f)]
    if f.get("question"):
        lines.append(f["question"])
    lines.append(f"Rule: {f['rule_ref']}")
    lines += [evidence_line(e) for e in (f.get("evidence") or f.get("payments") or [])[:3]]
    if f.get("decision"):
        lines.append(f"Already decided: {f['decision']}")
    buttons = [{"label": o["label"], "send": f"choose {f['id']} {o['id']}"} for o in f.get("options", [])]
    return reply("\n".join(lines), buttons)


def still_open(ret):
    flags = open_flags(ret)
    if not flags:
        return "Nothing else is waiting for a decision.", []
    return f"Still open: {vat.plural(len(flags), 'item')}.\n" + "\n".join("- " + flag_line(f) for f in flags), [flag_button(f) for f in flags]


def status(ret):
    b = ret["boxes"]
    flags = open_flags(ret)
    lines = [f"Hughes VAT, {ret['period'][0]} to {ret['period'][1]}",
             f"Owed to HMRC (Box 5): {money(b['5']['value'])}",
             f"VAT on sales (Box 1): {money(b['1']['value'])}",
             f"VAT reclaimed (Box 4): {money(b['4']['value'])}"]
    if ret["notes"]:
        lines.append(ret["notes"][0]["text"])
    lines.append(f"{vat.plural(len(flags), 'item')} waiting for a decision.")
    return reply("\n".join(lines), [flag_button(f) for f in flags])


def propose(me, f, option, ret, channel):
    me["pending"] = {"flag_id": f["id"], "choice": option["id"]}
    me["last"] = f["id"]
    lines = [f"You chose: {option['label']} on {f['title_plain']}."]
    if option.get("effect"):
        lines.append(option["effect"] + ".")
    if f["kind"] == "vat":
        others = [d for d in vat.load_decisions() if d["flag_id"] != f["id"]]
        preview = vat.vat_return(vat.load_rows(), others + [{"flag_id": f["id"], "choice": option["id"]}])
        lines.append(f"Box 5 would be {money(preview['boxes']['5']['value'])} (now {money(ret['boxes']['5']['value'])}).")
    else:
        lines.append("The VAT return does not change.")
    lines.append("Nothing is saved yet. Confirm?")
    return reply("\n".join(lines), [{"label": "Yes", "send": "yes"}, {"label": "No", "send": "no"}])


def respond(me, channel, user, text):
    t = re.sub(r"\s+", " ", str(text)).strip()
    low = t.lower().strip(" .!?")
    words = low.split()
    ret = vat.vat_return()
    flags = {f["id"]: f for f in ret["flags"]}

    if low in {"yes", "y", "confirm", "confirmed"}:
        pending = me.pop("pending", None)
        if not pending:
            return reply("There is nothing to confirm.")
        try:
            d = vat.save_decision(pending["flag_id"], pending["choice"], by=user or "Fiona", note=f"via {channel}")
        except (KeyError, ValueError):
            return reply(MISSING)
        after = vat.vat_return()
        more, buttons = still_open(after)
        return reply(f"Saved: {d['by']} chose {d['choice']} on {d['flag_id']} ({d['note']}).\n"
                     f"Box 5 is now {money(after['boxes']['5']['value'])}.\n{more}", buttons)
    if low in {"no", "n", "cancel"}:
        had = me.pop("pending", None)
        return reply("Cancelled. Nothing was saved." if had else "There is nothing to cancel.")
    if words[:1] == ["choose"]:
        f = flags.get(t.split()[1]) if len(words) == 3 else None
        option = next((o for o in (f or {}).get("options", []) if o["id"] == words[2]), None) if f else None
        return propose(me, f, option, ret, channel) if option else reply(MISSING)
    if words[:1] == ["flag"] and len(words) == 2:
        f = flags.get(t.split()[1])
        if not f:
            return reply(MISSING)
        me["last"] = f["id"]
        return show_flag(f)
    last = flags.get(me.get("last"))
    if last and len(low) >= 3:
        hits = [o for o in last.get("options", []) if low in o["label"].lower() or o["label"].lower() in low or low == o["id"].replace("_", " ")]
        if len(hits) == 1:
            return propose(me, last, hits[0], ret, channel)
    if low in {"status", "vat", "return"} or "how much" in low or ("why" in low and "vat" in low):
        return status(ret)
    if low in {"flags", "queue", "decisions"}:
        waiting = open_flags(ret)
        if not waiting:
            return reply("Nothing is waiting for a decision.")
        return reply("\n".join(flag_line(f) for f in waiting), [flag_button(f) for f in waiting])
    if low == "log":
        p = vat.DATA / "log.jsonl"
        lines = [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
        decided = [l for l in lines if l.get("ref") != "ingest"][-5:]
        return reply("\n".join(f"{l['at'][:16].replace('T', ' ')} {l['text']}" for l in decided) or "No decisions logged yet.")
    named = [f for f in ret["flags"] if any(len(w) >= 5 and w in re.findall(r"[a-z]+", f["title_plain"].lower()) for w in re.findall(r"[a-z]+", low))]
    if len(named) == 1:
        me["last"] = named[0]["id"]
        return show_flag(named[0])
    return reply(HELP)


def handle(channel, user, text):
    state = load_state()
    key = f"{channel}:{user}"
    me = state.get(key, {})
    out = respond(me, channel, user, text)
    state[key] = me
    save_state(state)
    return out


def open_items():
    return [show_flag(f) for f in open_flags(vat.vat_return())]
