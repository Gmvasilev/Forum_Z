from tests.integration.base import ApiIntegrationTestCase


REPLY_ROW = "SELECT content, topic_id, author_id FROM replies WHERE reply_id = ?"


class ReplyApiTestCase(ApiIntegrationTestCase):

    def setUp(self):
        super().setUp()
        self.author_id, self.author = self.create_user("author")
        self.other_id, self.other = self.create_user("other")
        self.admin_id, self.admin = self.create_user("admin1", role="admin")
        self.topic_id = self.create_topic(self.author)

    def reply(self, reply_id):
        return self.db_one(REPLY_ROW, (reply_id,))


class CreateReplyApiTests(ReplyApiTestCase):
    """POST /api/topics/{topic_id}/replies"""

    def test_create_reply_stores_it(self):
        response = self.other.post(f"/api/topics/{self.topic_id}/replies", json={"content": "  Great topic!  "})

        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["author_username"], "other")
        self.assertEqual(self.reply(body["reply_id"]), ("Great topic!", self.topic_id, self.other_id))

    def test_guest_cannot_reply(self):
        self.assertEqual(self.guest.post(f"/api/topics/{self.topic_id}/replies", json={"content": "Hi there"}).status_code, 401)
        self.assertEqual(self.db_count("replies"), 0)

    def test_blocked_user_cannot_reply(self):
        self.db_execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (self.other_id,))

        response = self.other.post(f"/api/topics/{self.topic_id}/replies", json={"content": "Hi there"})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.db_count("replies"), 0)

    def test_unknown_topic_is_not_found(self):
        self.assertEqual(self.other.post("/api/topics/9999/replies", json={"content": "Hi there"}).status_code, 404)
        self.assertEqual(self.db_count("replies"), 0)

    def test_private_topic_hidden_from_uninvited_user(self):
        private_id = self.create_topic(self.author, is_private=True)

        response = self.other.post(f"/api/topics/{private_id}/replies", json={"content": "Hi there"})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db_count("replies"), 0)

    def test_accepted_invitee_can_reply_to_private_topic(self):
        private_id = self.create_topic(self.author, is_private=True)
        self.author.post(f"/api/topics/{private_id}/invitations", json={"username": "other"})
        self.other.put(f"/api/topics/{private_id}/invitations/me", json={"status": "accepted"})

        response = self.other.post(f"/api/topics/{private_id}/replies", json={"content": "Thanks for the invite"})

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(self.db_count("replies", "topic_id = ?", (private_id,)), 1)

    def test_too_short_content_is_rejected(self):
        self.assertEqual(self.other.post(f"/api/topics/{self.topic_id}/replies", json={"content": "x"}).status_code, 422)
        self.assertEqual(self.db_count("replies"), 0)


class UpdateReplyApiTests(ReplyApiTestCase):
    """PATCH /api/replies/{reply_id}"""

    def setUp(self):
        super().setUp()
        self.reply_id = self.create_reply(self.other, self.topic_id, "Original reply")

    def test_author_edits_reply(self):
        response = self.other.patch(f"/api/replies/{self.reply_id}", json={"content": "Edited reply"})

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["content"], "Edited reply")
        self.assertEqual(self.reply(self.reply_id)[0], "Edited reply")

    def test_other_user_cannot_edit(self):
        self.assertEqual(self.author.patch(f"/api/replies/{self.reply_id}", json={"content": "Hijacked"}).status_code, 403)
        self.assertEqual(self.reply(self.reply_id)[0], "Original reply")

    def test_admin_cannot_edit_someone_elses_reply(self):
        self.assertEqual(self.admin.patch(f"/api/replies/{self.reply_id}", json={"content": "Hijacked"}).status_code, 403)
        self.assertEqual(self.reply(self.reply_id)[0], "Original reply")

    def test_blocked_author_cannot_edit(self):
        self.db_execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (self.other_id,))

        self.assertEqual(self.other.patch(f"/api/replies/{self.reply_id}", json={"content": "Edited"}).status_code, 403)
        self.assertEqual(self.reply(self.reply_id)[0], "Original reply")

    def test_unknown_reply_is_not_found(self):
        self.assertEqual(self.other.patch("/api/replies/9999", json={"content": "Edited"}).status_code, 404)


class DeleteReplyApiTests(ReplyApiTestCase):
    """DELETE /api/replies/{reply_id}"""

    def setUp(self):
        super().setUp()
        self.reply_id = self.create_reply(self.other, self.topic_id)

    def test_author_deletes_reply_and_its_reactions(self):
        self.db_execute("INSERT INTO reactions (user_id, reply_id, reaction) VALUES (?, ?, 1)", (self.author_id, self.reply_id))

        self.assertEqual(self.other.delete(f"/api/replies/{self.reply_id}").status_code, 204)
        self.assertIsNone(self.reply(self.reply_id))
        self.assertEqual(self.db_count("reactions", "reply_id = ?", (self.reply_id,)), 0)

    def test_admin_deletes_any_reply(self):
        self.assertEqual(self.admin.delete(f"/api/replies/{self.reply_id}").status_code, 204)
        self.assertIsNone(self.reply(self.reply_id))

    def test_topic_author_cannot_delete_others_reply(self):
        self.assertEqual(self.author.delete(f"/api/replies/{self.reply_id}").status_code, 403)
        self.assertIsNotNone(self.reply(self.reply_id))

    def test_guest_cannot_delete(self):
        self.assertEqual(self.guest.delete(f"/api/replies/{self.reply_id}").status_code, 401)
        self.assertIsNotNone(self.reply(self.reply_id))

    def test_unknown_reply_is_not_found(self):
        self.assertEqual(self.other.delete("/api/replies/9999").status_code, 404)
