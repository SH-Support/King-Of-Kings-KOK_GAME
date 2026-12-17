# King of Kings Web Installer

The guided installer is available at:

```
https://YOUR-DOMAIN/install/
```

It uses the bespoke charcoal / royal-red / bronze design, the KING OF KINGS wordmark, a horizontal four-step progress indicator, Persian/English switching, combined status reporting, and a guided workflow.

## Before opening the installer

The installer deliberately does not collect, display, or write runtime secrets through a public web form. Configure these values in the hosting provider's private environment settings first:

- `BOT_TOKEN`
- `OWNER_TELEGRAM_ID`
- `DATABASE_URL`
- `WEB_ADMIN_SESSION_SECRET` (at least 32 random characters)

For cPanel / Passenger, also configure:

- `PUBLIC_BASE_URL` (the full public HTTPS origin)
- `CPANEL_CRON_SECRET` (at least 32 random characters)
- `DATABASE_SSL=false` when the host's local PostgreSQL does not support SSL

For Railway, use the Railway Variables page. Railway's service environment is controlled by Railway; the web installer cannot safely mutate Railway service variables. The running service continues to use the configured Telegram polling mode.

## Guided flow

1. Open `/install/`.
2. Request an owner verification code. The bot sends a short-lived code to the configured owner Telegram account.
3. Verify the code to unlock the checks.
4. The installer checks PostgreSQL, Telegram Bot API authentication, and platform-specific runtime settings.
5. Confirm the final step. The database initializer is idempotent and preserves existing player tables and records.
6. A completion marker is written to `kok_settings`. Subsequent installation actions are locked.

The installer does not create the cPanel Cron Job automatically. On cPanel, create the once-per-minute job described in [cpanel-deploy.md](cpanel-deploy.md). Passenger remains Webhook-based; do not run a second polling process for the same bot token.

## Safety notes

- The owner verification code expires after five minutes and is limited to five guesses.
- Code sending is limited to three requests per browser session per 15-minute window.
- CSRF protection is required for installer actions.
- The installer never prints tokens, database URLs, or session secrets into the page.
- The install lock is stored in PostgreSQL, so it survives app restarts and deployments.
- Reinstalling an existing project is intentionally not exposed through the public installer.

The installer is part of the existing Flask application and is served by both the Railway runtime and cPanel Passenger deployment. A successful GitHub commit does not itself deploy or live-test the installer; deploy the new source and verify the URL on the target host.
