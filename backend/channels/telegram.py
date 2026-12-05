import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://api.telegram.org/bot{token}/{method}"
LONG_SENDS = {}
agent = None


def load_env(path=ROOT / ".env"):
    values = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip().removeprefix("export ").strip()] = value.strip().strip("'\"")
    return values


def setting(name):
    return os.environ.get(name) or load_env().get(name) or ""


def callback_data(send):
    if len(send.encode()) <= 64:
        return send
    key = "k:" + hashlib.sha1(send.encode()).hexdigest()[:16]
    LONG_SENDS[key] = send
    return key


def resolve(data):
    return LONG_SENDS.get(data, data)


def keyboard(buttons):
    if not buttons:
        return None
    return {"inline_keyboard": [[{"text": b["label"], "callback_data": callback_data(b["send"])}] for b in buttons]}


def call(token, method, payload, timeout=10):
    request = urllib.request.Request(
        API.format(token=token, method=method),
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response).get("result")


def send(token, chat, reply):
    payload = {"chat_id": chat, "text": reply.get("text") or "(no reply)"}
    markup = keyboard(reply.get("buttons") or [])
    if markup:
        payload["reply_markup"] = markup
    call(token, "sendMessage", payload)


def replies(update, allowed):
    query = update.get("callback_query")
    message = query.get("message", {}) if query else update.get("message", {})
    sender = (query or message).get("from", {})
    chat = message.get("chat", {}).get("id")
    text = resolve(query.get("data", "")) if query else message.get("text", "")
    if chat is None or not text:
        return chat, []
    if allowed and str(chat) != str(allowed):
        return chat, [{"text": "Sorry, this desk is private.", "buttons": []}]
    if text.strip().split("@")[0] == "/start":
        return chat, [{"text": "Fiona's Desk here. These are waiting for you.", "buttons": []}] + list(agent.open_items())
    user = sender.get("first_name") or sender.get("username") or "unknown"
    return chat, [agent.handle("telegram", user, text)]


def main():
    global agent
    token = setting("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Set TELEGRAM_BOT_TOKEN in the environment or in .env")
        return 1
    allowed = setting("TELEGRAM_ALLOWED_CHAT")
    if agent is None:
        from backend import agent as agent
    offset = 0
    print("telegram: polling")
    while True:
        try:
            updates = call(token, "getUpdates", {"offset": offset, "timeout": 25}, timeout=35) or []
        except Exception as error:
            print(f"telegram: poll failed ({type(error).__name__})")
            time.sleep(3)
            continue
        sent = 0
        for update in updates:
            offset = max(offset, update["update_id"] + 1)
            try:
                if update.get("callback_query"):
                    call(token, "answerCallbackQuery", {"callback_query_id": update["callback_query"]["id"]})
                chat, out = replies(update, allowed)
                for reply in out:
                    send(token, chat, reply)
                    sent += 1
            except Exception as error:
                print(f"telegram: update failed ({type(error).__name__})")
        if updates:
            print(f"telegram: {len(updates)} updates, {sent} replies")


if __name__ == "__main__":
    sys.exit(main())
