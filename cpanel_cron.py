"""Command-line cPanel cron runner; reads credentials from the private config file."""
import json
import logging

import telebot

from medieval_app.config import load
from medieval_app.cron import run_due_jobs


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load()
    bot = telebot.TeleBot(settings.token, parse_mode="HTML", threaded=False)
    result = run_due_jobs(bot)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
