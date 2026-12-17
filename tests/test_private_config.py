import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from medieval_app.config import config_path, load, save_private_config
from medieval_app.bootstrap import create_bootstrap_app


class PrivateConfigTests(unittest.TestCase):
    def test_private_config_round_trip_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"KOK_CONFIG_DIR": directory}, clear=True):
                values = {
                    "BOT_TOKEN": "123456:example-token",
                    "DATABASE_URL": "postgresql://user:pass@localhost/game",
                    "OWNER_TELEGRAM_ID": "123456",
                    "WEB_ADMIN_SESSION_SECRET": "s" * 64,
                    "DATABASE_SSL": "disable",
                    "PUBLIC_BASE_URL": "https://example.test",
                    "CPANEL_CRON_SECRET": "c" * 64,
                }
                save_private_config(values)
                settings = load()
                self.assertEqual(settings.token, values["BOT_TOKEN"])
                self.assertEqual(settings.database_url, values["DATABASE_URL"])
                self.assertEqual(settings.owner_id, 123456)
                self.assertEqual(settings.database_ssl, "disable")
                self.assertEqual(settings.public_base_url, "https://example.test")
                self.assertEqual(settings.cpanel_cron_secret, "c" * 64)
                self.assertEqual(config_path().stat().st_mode & 0o777, 0o600)
                self.assertEqual(config_path().parent.stat().st_mode & 0o777, 0o700)

    def test_environment_variables_override_private_file(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"KOK_CONFIG_DIR": directory}, clear=True):
                save_private_config({
                    "BOT_TOKEN": "file-token",
                    "DATABASE_URL": "postgresql://user:pass@localhost/game",
                    "OWNER_TELEGRAM_ID": "123456",
                    "WEB_ADMIN_SESSION_SECRET": "s" * 64,
                    "PUBLIC_BASE_URL": "https://example.test",
                    "CPANEL_CRON_SECRET": "c" * 64,
                })
                with patch.dict(os.environ, {"BOT_TOKEN": "environment-token"}):
                    self.assertEqual(load().token, "environment-token")

    def test_bootstrap_page_is_available_without_runtime_variables(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"KOK_CONFIG_DIR": directory}, clear=True):
                app = create_bootstrap_app()
                response = app.test_client().get("/install/")
                self.assertEqual(response.status_code, 200)
                self.assertIn("DATABASE_URL".encode(), response.data)
                self.assertIn("OWNER_TELEGRAM_ID".encode(), response.data)
                self.assertTrue((Path(directory) / "bootstrap.key").exists())
                self.assertTrue((Path(directory) / "install.key").exists())


if __name__ == "__main__":
    unittest.main()
