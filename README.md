# Auri States Bot

Telegram MVP for @AuriStatesBot.

## Files
- `bot.py` — Telegram bot and lightweight health endpoint.
- `requirements.txt` — Python dependencies.
- `render.yaml` — Render web service blueprint.

## Environment
Set `BOT_TOKEN` in the hosting provider's environment variables. Never commit the token to GitHub.

## Important MVP behavior
- Every `/start` begins a new game from question 1.
- The four category letters are randomly assigned once per game and remain consistent across all five questions.
- 3 or more `well` answers route to the TARO QUEST branch.
- Otherwise the bot scores energy/desire/action; ties are broken by the first occurrence among tied categories.
- Session data is held in memory and is lost on service restart. This is intentional for the first MVP; no progress restoration is implemented.
- TARO QUEST order details and links are placeholders until the owner supplies the approved order information.

## Deploy
Create a Render Web Service from this repository and add `BOT_TOKEN` as a secret environment variable.

Note: Render's free web services can spin down after inactivity. This is not an always-on guarantee.
