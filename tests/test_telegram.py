from types import SimpleNamespace

from backend.channels import telegram

long_send = "decide " + "x" * 80
markup = telegram.keyboard([{"label": "Credit note", "send": "decide credit_note"}, {"label": "Long", "send": long_send}])
rows = markup["inline_keyboard"]
assert len(rows) == 2 and all(len(row) == 1 for row in rows)
assert rows[0][0] == {"text": "Credit note", "callback_data": "decide credit_note"}
assert len(rows[1][0]["callback_data"].encode()) <= 64
assert telegram.resolve(rows[1][0]["callback_data"]) == long_send
assert telegram.resolve("decide credit_note") == "decide credit_note"
assert telegram.keyboard([]) is None

seen = []
telegram.agent = SimpleNamespace(
    handle=lambda channel, user, text: seen.append((channel, user, text)) or {"text": "ok", "buttons": []},
    open_items=lambda: [{"text": "flag", "buttons": [{"label": "A", "send": "a"}]}],
)
message = {"message": {"chat": {"id": 7}, "from": {"first_name": "Fiona"}, "text": "why is box 5 down"}}
assert telegram.replies(message, "") == (7, [{"text": "ok", "buttons": []}])
assert seen == [("telegram", "Fiona", "why is box 5 down")]
press = {"callback_query": {"id": "1", "from": {"username": "fk"}, "data": rows[1][0]["callback_data"], "message": {"chat": {"id": 7}}}}
telegram.replies(press, "7")
assert seen[-1] == ("telegram", "fk", long_send)
chat, out = telegram.replies(message, "99")
assert len(out) == 1 and len(seen) == 2
chat, out = telegram.replies({"message": {"chat": {"id": 7}, "from": {}, "text": "/start"}}, "")
assert len(out) == 2 and out[1]["text"] == "flag"
print("telegram ok")
