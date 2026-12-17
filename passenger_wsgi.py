"""Passenger entry point for cPanel: bootstrap first, then Flask admin + Telegram webhook."""
import hashlib
import logging

from medieval_app.config import ConfigurationError, load

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

try:
    _settings = load()
except ConfigurationError:
    # First-run mode must be reachable before BOT_TOKEN / DATABASE_URL exist.
    from medieval_app.bootstrap import create_bootstrap_app
    application = create_bootstrap_app()
    logging.info("King of Kings is awaiting first-run setup at /install/")
else:
    import telebot

    from medieval_app.admin import create_app
    from medieval_app.db import initialize
    from medieval_app.game import register

    initialize()
    _bot = telebot.TeleBot(
        _settings.token,
        parse_mode="HTML",
        threaded=True,
        num_threads=8,
    )
    register(_bot, _settings.owner_id)

    # cPanel Passenger serves the admin UI and receives Telegram updates over HTTPS.
    application = create_app(_bot)

    _public_base_url = (_settings.public_base_url or "").strip().rstrip("/")
    if not _public_base_url.startswith("https://"):
        logging.error(
            "PUBLIC_BASE_URL must be set to the public HTTPS origin; Telegram webhook is not configured."
        )
    else:
        _webhook_secret = hashlib.sha256(
            (_settings.session_secret + ":telegram-webhook").encode("utf-8")
        ).hexdigest()
        _webhook_url = _public_base_url + "/telegram/webhook"
        try:
            _bot.set_webhook(
                url=_webhook_url,
                secret_token=_webhook_secret,
                max_connections=10,
                drop_pending_updates=False,
            )
            logging.info("Telegram webhook configured: %s", _webhook_url)
        except Exception:
            logging.exception("Could not configure Telegram webhook")
