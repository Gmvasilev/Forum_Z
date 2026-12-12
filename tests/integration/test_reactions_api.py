from tests.integration.base import ApiIntegrationTestCase


class ReactionApiTests(ApiIntegrationTestCase):
    """PUT and DELETE /api/replies/{reply_id}/reactions"""

    def setUp(self):
        super().setUp()
        self.author_id, self.author = self.create_user("author")
        self.fan_id, self.fan = self.create_user("fan")
        self.admin_id, self.admin = self.create_user("admin1", role="admin")
        self.topic_id = self.create_topic(self.author)
        self.reply_id = self.create_reply(self.author, self.topic_id)
        self.url = f"/api/replies/{self.reply_id}/reactions"

    def stored_reaction(self, user_id):
        return self.db_value("SELECT reaction FROM reactions WHERE user_id = ? AND reply_id = ?", (user_id, self.reply_id))

    def test_like_stores_reaction(self):
        response = self.fan.put(self.url, json={"reaction_type": "like"})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {
            "reply_id": self.reply_id, "like_count": 1, "dislike_count": 0, "current_user_reaction": "like",
        })
        self.assertEqual(self.stored_reaction(self.fan_id), 1)

    def test_switching_reaction_updates_the_same_row(self):
        self.fan.put(self.url, json={"reaction_type": "like"})

        response = self.fan.put(self.url, json={"reaction_type": "dislike"})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual((response.json()["like_count"], response.json()["dislike_count"]), (0, 1))
        self.assertEqual(self.stored_reaction(self.fan_id), 0)
        self.assertEqual(self.db_count("reactions"), 1)

    def test_same_reaction_twice_is_idempotent(self):
        self.fan.put(self.url, json={"reaction_type": "like"})

        response = self.fan.put(self.url, json={"reaction_type": "like"})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.db_count("reactions"), 1)

    def test_counts_from_several_users(self):
        self.fan.put(self.url, json={"reaction_type": "like"})
        self.admin.put(self.url, json={"reaction_type": "dislike"})

        response = self.guest.get(self.url)

        self.assertEqual((response.json()["like_count"], response.json()["dislike_count"]), (1, 1))

    def test_remove_reaction(self):
        self.fan.put(self.url, json={"reaction_type": "like"})

        response = self.fan.delete(self.url)

        self.assertEqual(response.status_code, 200, response.text)
        self.assertIsNone(response.json()["current_user_reaction"])
        self.assertIsNone(self.stored_reaction(self.fan_id))

    def test_remove_when_nothing_to_remove_is_ok(self):
        self.assertEqual(self.fan.delete(self.url).status_code, 200)

    def test_remove_only_touches_own_reaction(self):
        self.fan.put(self.url, json={"reaction_type": "like"})
        self.admin.put(self.url, json={"reaction_type": "like"})

        self.fan.delete(self.url)

        self.assertEqual(self.stored_reaction(self.admin_id), 1)

    def test_cannot_react_to_own_reply(self):
        self.assertEqual(self.author.put(self.url, json={"reaction_type": "like"}).status_code, 403)
        self.assertEqual(self.db_count("reactions"), 0)

    def test_cannot_react_in_locked_topic(self):
        self.admin.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": True})

        self.assertEqual(self.fan.put(self.url, json={"reaction_type": "like"}).status_code, 403)
        self.assertEqual(self.db_count("reactions"), 0)

    def test_guest_cannot_react(self):
        self.assertEqual(self.guest.put(self.url, json={"reaction_type": "like"}).status_code, 401)
        self.assertEqual(self.guest.delete(self.url).status_code, 401)

    def test_unknown_reply_is_not_found(self):
        self.assertEqual(self.fan.put("/api/replies/9999/reactions", json={"reaction_type": "like"}).status_code, 404)

    def test_reply_in_hidden_private_topic_is_not_found(self):
        private_id = self.create_topic(self.author, is_private=True)
        private_reply = self.create_reply(self.author, private_id)

        response = self.fan.put(f"/api/replies/{private_reply}/reactions", json={"reaction_type": "like"})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db_count("reactions"), 0)

    def test_invalid_reaction_type_is_rejected(self):
        self.assertEqual(self.fan.put(self.url, json={"reaction_type": "love"}).status_code, 422)
