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


