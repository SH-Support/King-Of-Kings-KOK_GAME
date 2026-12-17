import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

from medieval_app import installer


class FakeConnection:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, params=None):
        return None


class InstallerRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.secret_key = "test-session-secret"
        installer.register_installer(self.app)
        self.client = self.app.test_client()
        self.settings = SimpleNamespace(
            token="test-token",
            database_url="postgresql://test",
            owner_id=123456,
            session_secret="s" * 64,
        )
        self.load_patch = patch("medieval_app.installer.load", return_value=self.settings)
        self.connect_patch = patch("medieval_app.installer.connect", side_effect=FakeConnection)
        self.load_patch.start()
        self.connect_patch.start()
        self.addCleanup(self.load_patch.stop)
        self.addCleanup(self.connect_patch.stop)

    def test_installer_page_is_served_at_install_path(self):
        response = self.client.get("/install/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"KING OF KINGS", response.data)
        self.assertIn(b"IMPERIAL INSTALLATION SYSTEM", response.data)

    def test_status_returns_csrf_and_unlocked_state(self):
        response = self.client.get("/install/api/status")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["csrf"])
        self.assertFalse(payload["locked"])
        self.assertTrue(payload["configured"])

    def test_preflight_requires_owner_verification(self):
        status = self.client.get("/install/api/status").get_json()
        response = self.client.post(
            "/install/api/check",
            json={"csrf": status["csrf"]},
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn("Verify the project owner", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
