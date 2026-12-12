from tests.integration.base import ApiIntegrationTestCase


class LoginApiTests(ApiIntegrationTestCase):
    """POST /api/sessions stores a refresh-token hash; DELETE /api/sessions/current revokes it."""

    def setUp(self):
        super().setUp()
        self.user_id = self.register("player1")

    def test_login_stores_refresh_token_and_sets_cookies(self):
        response = self.login(self.guest, "player1")

        self.assertEqual(response.status_code, 201, response.text)
        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

        token_hash, expires_at, is_revoked = self.db_one(
            "SELECT token_hash, expires_at, is_revoked FROM refresh_tokens WHERE user_id = ?", (self.user_id,)
        )
        self.assertIsNotNone(token_hash)
        self.assertIsNotNone(expires_at)
        self.assertEqual(is_revoked, 0)

    def test_login_with_wrong_password_is_rejected_and_stores_nothing(self):
        response = self.login(self.guest, "player1", "WrongPassword1")

        self.assertEqual(response.status_code, 401)
        self.assertIsNone(self.db_value("SELECT token_hash FROM refresh_tokens WHERE user_id = ?", (self.user_id,)))

    def test_login_while_logged_in_is_forbidden(self):
        client = self.client_for("player1")

        self.assertEqual(self.login(client, "player1").status_code, 403)

    def test_logout_revokes_refresh_token_and_clears_cookies(self):
        client = self.client_for("player1")

        response = client.delete("/api/sessions/current")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.db_value("SELECT is_revoked FROM refresh_tokens WHERE user_id = ?", (self.user_id,)), 1)
        self.assertNotIn("access_token", client.cookies)
        self.assertEqual(client.get("/api/users/me").status_code, 401)

    def test_logout_requires_login(self):
        self.assertEqual(self.guest.delete("/api/sessions/current").status_code, 401)

    def test_revoked_refresh_token_cannot_renew_an_expired_access_token(self):
        client = self.client_for("player1")
        refresh_token = client.cookies.get("refresh_token")
        client.delete("/api/sessions/current")

        from services import auth_service
        from datetime import timedelta
        expired = auth_service.create_access_token(
            {"user_id": self.user_id, "username": "player1", "role": "user"}, timedelta(seconds=-10)
        )
        client.cookies.set("access_token", expired)
        client.cookies.set("refresh_token", refresh_token)

        self.assertEqual(client.get("/api/users/me").status_code, 401)
