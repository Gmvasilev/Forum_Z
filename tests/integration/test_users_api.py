from tests.integration.base import ApiIntegrationTestCase, PASSWORD


USER_ROW = "SELECT first_name, last_name, email, password_hash, is_blocked, is_deactivated FROM users WHERE username = ?"


class RegisterApiTests(ApiIntegrationTestCase):
    """POST /api/users"""

    def body(self, **overrides):
        return {
            "first_name": "Ella",
            "last_name": "Vator",
            "username": "ellavator",
            "email": "ella@example.com",
            "password": PASSWORD,
            **overrides,
        }

    def test_register_creates_user_with_hashed_password_and_token_row(self):
        response = self.guest.post("/api/users", json=self.body())

        self.assertEqual(response.status_code, 200, response.text)
        user_id = response.json()["user_id"]
        self.assertEqual(response.json()["username"], "ellavator")

        first, last, email, password_hash, is_blocked, is_deactivated = self.db_one(USER_ROW, ("ellavator",))
        self.assertEqual((first, last, email), ("Ella", "Vator", "ella@example.com"))
        self.assertNotEqual(password_hash, PASSWORD)
        self.assertTrue(password_hash.startswith("$2"))
        self.assertEqual((is_blocked, is_deactivated), (0, 0))

        self.assertEqual(
            self.db_value(
                "SELECT r.user_role FROM users u JOIN user_roles r ON r.user_role_id = u.user_role_id "
                "WHERE u.user_id = ?", (user_id,)),
            "user",
        )
        self.assertEqual(self.db_count("refresh_tokens", "user_id = ?", (user_id,)), 1)

    def test_registered_user_can_log_in(self):
        self.guest.post("/api/users", json=self.body())

        self.assertEqual(self.login(self.new_client(), "ellavator").status_code, 201)

    def test_duplicate_username_is_rejected(self):
        self.guest.post("/api/users", json=self.body())

        response = self.guest.post("/api/users", json=self.body(email="other@example.com"))

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.db_count("users"), 1)

    def test_duplicate_email_is_rejected(self):
        self.guest.post("/api/users", json=self.body())

        response = self.guest.post("/api/users", json=self.body(username="someoneelse"))

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.db_count("users"), 1)

    def test_username_with_invalid_characters_is_rejected_by_db(self):
        response = self.guest.post("/api/users", json=self.body(username="bad name!"))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.db_count("users"), 0)
        self.assertEqual(self.db_count("refresh_tokens"), 0)  # the transaction rolled back

    def test_invalid_body_is_rejected(self):
        response = self.guest.post("/api/users", json=self.body(email="not-an-email"))

        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.db_count("users"), 0)

    def test_logged_in_user_cannot_register(self):
        _, client = self.create_user("player1")

        response = client.post("/api/users", json=self.body())

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.db_count("users"), 1)


class ProfileApiTests(ApiIntegrationTestCase):
    """PATCH and DELETE /api/users/me"""

    def setUp(self):
        super().setUp()
        self.user_id, self.client = self.create_user("player1")

    def test_update_profile_fields(self):
        response = self.client.patch("/api/users/me", json={
            "current_password": PASSWORD,
            "first_name": "Newfirst",
            "last_name": "Newlast",
            "email": "new@example.com",
        })

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["email"], "new@example.com")
        first, last, email, *_ = self.db_one(USER_ROW, ("player1",))
        self.assertEqual((first, last, email), ("Newfirst", "Newlast", "new@example.com"))

    def test_change_password(self):
        response = self.client.patch("/api/users/me", json={
            "current_password": PASSWORD,
            "new_password": "BrandNewPass1",
        })

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.login(self.new_client(), "player1", PASSWORD).status_code, 401)
        self.assertEqual(self.login(self.new_client(), "player1", "BrandNewPass1").status_code, 201)

    def test_wrong_current_password_changes_nothing(self):
        before = self.db_one(USER_ROW, ("player1",))

        response = self.client.patch("/api/users/me", json={
            "current_password": "WrongPassword1",
            "first_name": "Hacker",
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.db_one(USER_ROW, ("player1",)), before)

    def test_email_taken_by_another_user_is_rejected(self):
        self.register("player2")

        response = self.client.patch("/api/users/me", json={
            "current_password": PASSWORD,
            "email": "player2@example.com",
        })

        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.db_one(USER_ROW, ("player1",))[2], "player1@example.com")

    def test_update_requires_login(self):
        response = self.guest.patch("/api/users/me", json={"current_password": PASSWORD, "first_name": "Xx"})

        self.assertEqual(response.status_code, 401)

    def test_delete_profile_deactivates_user_and_revokes_token(self):
        response = self.client.delete("/api/users/me")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.db_one(USER_ROW, ("player1",))[5], 1)
        self.assertEqual(self.db_value("SELECT is_revoked FROM refresh_tokens WHERE user_id = ?", (self.user_id,)), 1)
        self.assertEqual(self.login(self.new_client(), "player1").status_code, 401)

    def test_delete_profile_requires_login(self):
        self.assertEqual(self.guest.delete("/api/users/me").status_code, 401)


class AdminUserApiTests(ApiIntegrationTestCase):
    """PUT /api/users/{username}/access and /role"""

    def setUp(self):
        super().setUp()
        _, self.admin = self.create_user("admin1", role="admin")
        self.user_id, self.user = self.create_user("player1")

    def role_of(self, username):
        return self.db_value(
            "SELECT r.user_role FROM users u JOIN user_roles r ON r.user_role_id = u.user_role_id "
            "WHERE u.username = ?", (username,))

    def test_admin_blocks_and_unblocks_user(self):
        response = self.admin.put("/api/users/player1/access", json={"is_blocked": True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.db_one(USER_ROW, ("player1",))[4], 1)

        response = self.admin.put("/api/users/player1/access", json={"is_blocked": False})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.db_one(USER_ROW, ("player1",))[4], 0)

    def test_blocked_user_cannot_create_topics(self):
        self.admin.put("/api/users/player1/access", json={"is_blocked": True})

        # the user's token is unchanged, but writes re-check the DB
        response = self.user.post("/api/topics", json={
            "title": "A topic about games",
            "content": "Long enough content to pass the topic content check.",
            "category_id": 1,
        })

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.db_count("topics"), 0)

    def test_block_unknown_user_is_not_found(self):
        response = self.admin.put("/api/users/nobody/access", json={"is_blocked": True})

        self.assertEqual(response.status_code, 404)

    def test_non_admin_cannot_block(self):
        self.register("player2")

        response = self.user.put("/api/users/player2/access", json={"is_blocked": True})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.db_one(USER_ROW, ("player2",))[4], 0)

    def test_admin_changes_role(self):
        response = self.admin.put("/api/users/player1/role", json={"role": "admin"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.role_of("player1"), "admin")

        response = self.admin.put("/api/users/player1/role", json={"role": "user"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.role_of("player1"), "user")

    def test_invalid_role_is_rejected(self):
        response = self.admin.put("/api/users/player1/role", json={"role": "superuser"})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.role_of("player1"), "user")

    def test_change_role_of_unknown_user_is_not_found(self):
        self.assertEqual(self.admin.put("/api/users/nobody/role", json={"role": "admin"}).status_code, 404)

    def test_non_admin_cannot_change_roles(self):
        response = self.user.put("/api/users/player1/role", json={"role": "admin"})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.role_of("player1"), "user")
