# Telegram order bot

Copies customer messages from the company Telegram account to the operators' group,
showing the sender's name and username.

## Setup
1. `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and fill in the values.
3. `python order_bot.py`

Never commit `.env`: it holds the bot token.
