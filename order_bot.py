import json
import os
import time
import urllib.error
import urllib.request

from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
COMPANY_ACCOUNT_ID = int(os.getenv("COMPANY_ACCOUNT_ID") or 0)
OPERATORS_GROUP_ID = int(os.getenv("OPERATORS_GROUP_ID") or 0)

MEDIA = ("animation", "photo", "video", "document", "audio", "voice", "video_note", "sticker")


def api(method, **params):
    """Call Telegram. If Telegram says we are too fast, wait and try again."""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    request = urllib.request.Request(url, json.dumps(params).encode(),
                                     {"Content-Type": "application/json"})
    while True:
        try:
            with urllib.request.urlopen(request, timeout=70) as response:
                return json.load(response)["result"]
        except urllib.error.HTTPError as error:
            details = json.load(error)
            wait = details.get("parameters", {}).get("retry_after")
            if not wait:
                raise RuntimeError(f"{method}: {details.get('description')}")
            time.sleep(wait)


def send(text):
    for start in range(0, len(text), 4000):  # split very long messages
        api("sendMessage", chat_id=OPERATORS_GROUP_ID, text=text[start:start + 4000])


def describe(message, title):
    """Name and username of the sender, followed by the message."""
    user = message["from"]
    contact = message.get("contact")
    location = message.get("location")
    name = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
    lines = [f"Name: {name}",
             f"Username: @{user['username']}" if user.get("username") else "Username: none"]
    if title:
        lines.insert(0, title)
    body = message.get("text") or message.get("caption")
    if body:
        lines += ["", body]
    if contact:  # a contact or location the customer sent as the message
        lines += ["", f"{contact.get('first_name', '')} {contact['phone_number']}"]
    if location:
        lines += ["", "https://maps.google.com/?q="
                  f"{location['latitude']},{location['longitude']}"]
    return "\n".join(lines)


def forward_to_operators(message, title):
    send(describe(message, title))
    for kind in MEDIA:
        if kind in message:
            item = message[kind][-1] if kind == "photo" else message[kind]
            method = "send" + "".join(word.capitalize() for word in kind.split("_"))
            api(method, chat_id=OPERATORS_GROUP_ID, **{kind: item["file_id"]})
            break


def is_from_customer(message):
    customer_id = message["chat"]["id"]
    sender = message.get("from", {})
    if sender.get("id") != customer_id or sender.get("is_bot"):
        return False  # our own reply, or another bot
    if customer_id in (777000, COMPANY_ACCOUNT_ID):
        return False  # Telegram login codes and Saved Messages
    connection = api("getBusinessConnection",
                     business_connection_id=message["business_connection_id"])
    return connection["user"]["id"] == COMPANY_ACCOUNT_ID  # ignore strangers


def handle(update):
    if "message" in update:  # send /id to see the ID numbers
        message = update["message"]
        if message.get("text", "").startswith(("/id", "/start")):
            api("sendMessage", chat_id=message["chat"]["id"],
                text=f"This chat's ID: {message['chat']['id']}\nYour ID: {message['from']['id']}")
        return
    for key, title in (("business_message", ""),
                       ("edited_business_message", "✏️ EDITED MESSAGE")):
        if key in update and OPERATORS_GROUP_ID and is_from_customer(update[key]):
            forward_to_operators(update[key], title)


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN is missing. Add it to the .env file.")
    print("Bot is running. Press Ctrl+C to stop.")
    offset = 0
    while True:
        try:
            updates = api("getUpdates", offset=offset, timeout=50, allowed_updates=[
                "message", "business_message", "edited_business_message"])
            for update in updates:
                offset = update["update_id"] + 1
                try:
                    handle(update)
                except Exception as error:  # one bad message must not block the rest
                    print("Could not copy a message:", error)
        except Exception as error:  # internet problem
            print("Error:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
