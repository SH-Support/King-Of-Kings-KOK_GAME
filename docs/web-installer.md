# King of Kings Web Installer

The guided installer is available at:

```
https://YOUR-DOMAIN/install/
```

The installer keeps the selected royal dark theme, crown mark, wordmark, compact layout, and Persian/English guided flow.

## First run on cPanel

When no runtime configuration exists, Passenger serves a first-run setup page before importing the main bot application. The first-run page requires the one-time access key from `~/.kok_game/install.key` to prevent an unauthenticated visitor from claiming the public installer. Read it in the cPanel terminal, enter it in the installer, then enter these values:

- Telegram bot token
- Numeric owner Telegram ID
- PostgreSQL connection URL
- Database SSL mode (auto, disabled, or required)

The installer checks PostgreSQL and Telegram Bot API, sends a one-time verification code to the supplied owner, and saves the configuration only after the code is verified.

The following values are generated automatically:

- `WEB_ADMIN_SESSION_SECRET`
- `CPANEL_CRON_SECRET`
- `PUBLIC_BASE_URL` (derived from the HTTPS installer request)

On cPanel, configuration is stored in `~/.kok_game/config.json`, outside the public web root, with restrictive directory/file permissions. Pending verification data, the one-time installer key and the bootstrap signing key are also stored outside `public_html`. The one-time key and bootstrap key are deleted after successful configuration. The app requests a Passenger restart after the configuration is saved.

No manual Environment Variables are required for the cPanel first-run flow. Railway continues to use Railway Variables because Railway controls its service environment.

## Guided installation after first-run setup

1. Open `/install/`.
2. Request an owner verification code.
3. Verify the owner.
4. The installer checks PostgreSQL, Telegram Bot API authentication, HTTPS and runtime settings.
5. Confirm the final step. The database initializer is idempotent and preserves existing player tables and records.
6. A completion marker is written to `kok_settings`. Subsequent installation actions are locked.

The final step displays a ready-to-use cPanel Cron command. Add it to cPanel Cron Jobs with a one-minute interval. The command invokes `cpanel_cron.py`, which reads the private config file; secrets do not need to be pasted into the Cron command.

## Security notes

- The owner verification code expires after five minutes and is limited to five guesses.
- A pending verification can be requested only once per five-minute window.
- CSRF protection is required for bootstrap and installer actions.
- Tokens and database URLs are not written to browser storage or returned by API responses.
- Private configuration is stored outside `public_html` with restrictive permissions.
- The install lock is stored in PostgreSQL, so it survives app restarts and deployments.
- Reinstalling an existing project is intentionally not exposed through the public installer.

A successful GitHub commit does not itself deploy or live-test the installer. Update the cPanel source and verify the URL on the target host.
