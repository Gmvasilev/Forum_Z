from tests.integration.base import ApiIntegrationTestCase, GENERAL_CATEGORY, ISSUES_CATEGORY


TOPIC_ROW = "SELECT title, content, is_locked, is_private, author_id, category_id, best_reply_id FROM topics WHERE topic_id = ?"

TITLE = "Best RPG of the year so far"
CONTENT = "Which one did you enjoy the most and why? Tell us everything."


class TopicApiTestCase(ApiIntegrationTestCase):

    def setUp(self):
        super().setUp()
        self.author_id, self.author = self.create_user("author")
        self.other_id, self.other = self.create_user("other")
        self.admin_id, self.admin = self.create_user("admin1", role="admin")

    def topic(self, topic_id):
        return self.db_one(TOPIC_ROW, (topic_id,))

    def block(self, user_id):
        self.db_execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (user_id,))


class CreateTopicApiTests(TopicApiTestCase):
    """POST /api/topics"""

    def test_create_topic_stores_it(self):
        response = self.author.post("/api/topics", json={
            "title": TITLE, "content": CONTENT, "is_private": True, "category_id": ISSUES_CATEGORY,
        })

        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["author"]["username"], "author")
        self.assertEqual(self.topic(body["topic_id"]), (TITLE, CONTENT, 0, 1, self.author_id, ISSUES_CATEGORY, None))

    def test_guest_cannot_create(self):
        response = self.guest.post("/api/topics", json={"title": TITLE, "content": CONTENT, "category_id": 1})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.db_count("topics"), 0)

    def test_blocked_user_cannot_create(self):
        self.block(self.author_id)

        response = self.author.post("/api/topics", json={"title": TITLE, "content": CONTENT, "category_id": 1})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.db_count("topics"), 0)

    def test_unknown_category_is_not_found(self):
        response = self.author.post("/api/topics", json={"title": TITLE, "content": CONTENT, "category_id": 999})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db_count("topics"), 0)

    def test_too_short_title_is_rejected(self):
        response = self.author.post("/api/topics", json={"title": "short", "content": CONTENT, "category_id": 1})

        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.db_count("topics"), 0)


class UpdateTopicApiTests(TopicApiTestCase):
    """PATCH /api/topics/{id}"""

    def setUp(self):
        super().setUp()
        self.topic_id = self.create_topic(self.author)

    def test_author_updates_fields(self):
        response = self.author.patch(f"/api/topics/{self.topic_id}", json={
            "title": TITLE, "content": CONTENT, "category_id": ISSUES_CATEGORY,
        })

        self.assertEqual(response.status_code, 200, response.text)
        title, content, _, _, _, category_id, _ = self.topic(self.topic_id)
        self.assertEqual((title, content, category_id), (TITLE, CONTENT, ISSUES_CATEGORY))

    def test_partial_update_keeps_other_fields(self):
        before = self.topic(self.topic_id)

        response = self.author.patch(f"/api/topics/{self.topic_id}", json={"title": TITLE})

        self.assertEqual(response.status_code, 200, response.text)
        after = self.topic(self.topic_id)
        self.assertEqual(after[0], TITLE)
        self.assertEqual(after[1:], before[1:])

    def test_other_user_cannot_update(self):
        before = self.topic(self.topic_id)

        response = self.other.patch(f"/api/topics/{self.topic_id}", json={"title": TITLE})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.topic(self.topic_id), before)

    def test_admin_cannot_update_someone_elses_topic(self):
        response = self.admin.patch(f"/api/topics/{self.topic_id}", json={"title": TITLE})

        self.assertEqual(response.status_code, 403)

    def test_blocked_author_cannot_update(self):
        self.block(self.author_id)

        response = self.author.patch(f"/api/topics/{self.topic_id}", json={"title": TITLE})

        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(self.topic(self.topic_id)[0], TITLE)

    def test_unknown_category_changes_nothing(self):
        before = self.topic(self.topic_id)

        response = self.author.patch(f"/api/topics/{self.topic_id}", json={"title": TITLE, "category_id": 999})

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.topic(self.topic_id), before)

    def test_unknown_topic_is_not_found(self):
        self.assertEqual(self.author.patch("/api/topics/9999", json={"title": TITLE}).status_code, 404)

    def test_empty_update_is_rejected(self):
        self.assertEqual(self.author.patch(f"/api/topics/{self.topic_id}", json={}).status_code, 422)


class DeleteTopicApiTests(TopicApiTestCase):
    """DELETE /api/topics/{id}"""

    def setUp(self):
        super().setUp()
        self.topic_id = self.create_topic(self.author, is_private=True)

    def test_author_deletes_topic_and_its_dependants(self):
        reply_id = self.create_reply(self.author, self.topic_id)
        self.db_execute("INSERT INTO topics_invited_users (topic_id, user_id) VALUES (?, ?)", (self.topic_id, self.other_id))
        self.db_execute("INSERT INTO reactions (user_id, reply_id, reaction) VALUES (?, ?, 1)", (self.admin_id, reply_id))

        response = self.author.delete(f"/api/topics/{self.topic_id}")

        self.assertEqual(response.status_code, 204, response.text)
        self.assertIsNone(self.topic(self.topic_id))
        self.assertEqual(self.db_count("replies", "topic_id = ?", (self.topic_id,)), 0)
        self.assertEqual(self.db_count("topics_invited_users", "topic_id = ?", (self.topic_id,)), 0)
        self.assertEqual(self.db_count("reactions", "reply_id = ?", (reply_id,)), 0)

    def test_topic_with_best_reply_can_be_deleted(self):
        reply_id = self.create_reply(self.author, self.topic_id)
        self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": reply_id})

        response = self.author.delete(f"/api/topics/{self.topic_id}")

        self.assertEqual(response.status_code, 204, response.text)
        self.assertIsNone(self.topic(self.topic_id))

    def test_admin_deletes_any_topic(self):
        self.assertEqual(self.admin.delete(f"/api/topics/{self.topic_id}").status_code, 204)
        self.assertIsNone(self.topic(self.topic_id))

    def test_blocked_author_can_still_delete(self):
        self.block(self.author_id)

        self.assertEqual(self.author.delete(f"/api/topics/{self.topic_id}").status_code, 204)
        self.assertIsNone(self.topic(self.topic_id))

    def test_other_user_cannot_see_or_delete_private_topic(self):
        self.assertEqual(self.other.delete(f"/api/topics/{self.topic_id}").status_code, 404)
        self.assertIsNotNone(self.topic(self.topic_id))

    def test_other_user_cannot_delete_public_topic(self):
        public_id = self.create_topic(self.author)

        self.assertEqual(self.other.delete(f"/api/topics/{public_id}").status_code, 403)
        self.assertIsNotNone(self.topic(public_id))

    def test_guest_cannot_delete(self):
        self.assertEqual(self.guest.delete(f"/api/topics/{self.topic_id}").status_code, 401)
        self.assertIsNotNone(self.topic(self.topic_id))


class LockTopicApiTests(TopicApiTestCase):
    """PUT /api/topics/{id}/lock"""

    def setUp(self):
        super().setUp()
        self.topic_id = self.create_topic(self.author)

    def test_admin_locks_and_unlocks(self):
        response = self.admin.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.topic(self.topic_id)[2], 1)

        response = self.admin.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": False})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.topic(self.topic_id)[2], 0)

    def test_locked_topic_rejects_new_replies(self):
        self.admin.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": True})

        response = self.other.post(f"/api/topics/{self.topic_id}/replies", json={"content": "Let me in"})

        self.assertEqual(response.status_code, 423)
        self.assertEqual(self.db_count("replies"), 0)

    def test_author_cannot_lock(self):
        self.assertEqual(self.author.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": True}).status_code, 403)
        self.assertEqual(self.topic(self.topic_id)[2], 0)

    def test_lock_unknown_topic_is_not_found(self):
        self.assertEqual(self.admin.put("/api/topics/9999/lock", json={"is_locked": True}).status_code, 404)

    def test_non_boolean_is_rejected(self):
        self.assertEqual(self.admin.put(f"/api/topics/{self.topic_id}/lock", json={"is_locked": "yes"}).status_code, 422)


class VisibilityApiTests(TopicApiTestCase):
    """PUT /api/topics/{id}/visibility"""

    def setUp(self):
        super().setUp()
        self.topic_id = self.create_topic(self.author)

    def test_author_makes_topic_private_and_public_again(self):
        response = self.author.put(f"/api/topics/{self.topic_id}/visibility", json={"is_private": True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.topic(self.topic_id)[3], 1)
        self.assertEqual(self.other.get(f"/api/topics/{self.topic_id}").status_code, 404)

        response = self.author.put(f"/api/topics/{self.topic_id}/visibility", json={"is_private": False})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.topic(self.topic_id)[3], 0)
        self.assertEqual(self.other.get(f"/api/topics/{self.topic_id}").status_code, 200)

    def test_other_user_cannot_change_visibility(self):
        response = self.other.put(f"/api/topics/{self.topic_id}/visibility", json={"is_private": True})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.topic(self.topic_id)[3], 0)

    def test_blocked_author_cannot_change_visibility(self):
        self.block(self.author_id)

        response = self.author.put(f"/api/topics/{self.topic_id}/visibility", json={"is_private": True})

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.topic(self.topic_id)[3], 0)


class BestReplyApiTests(TopicApiTestCase):
    """PUT and DELETE /api/topics/{id}/best-reply"""

    def setUp(self):
        super().setUp()
        self.topic_id = self.create_topic(self.author)
        self.reply_id = self.create_reply(self.other, self.topic_id)

    def test_author_sets_and_clears_best_reply(self):
        response = self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": self.reply_id})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["best_reply_id"], self.reply_id)
        self.assertEqual(self.topic(self.topic_id)[6], self.reply_id)

        response = self.author.delete(f"/api/topics/{self.topic_id}/best-reply")
        self.assertEqual(response.status_code, 204, response.text)
        self.assertIsNone(self.topic(self.topic_id)[6])

    def test_reply_from_another_topic_is_rejected(self):
        other_topic = self.create_topic(self.other)
        foreign_reply = self.create_reply(self.other, other_topic)

        response = self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": foreign_reply})

        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.topic(self.topic_id)[6])

    def test_unknown_reply_is_rejected(self):
        response = self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": 9999})

        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.topic(self.topic_id)[6])

    def test_other_user_cannot_set_best_reply(self):
        response = self.other.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": self.reply_id})

        self.assertEqual(response.status_code, 403)
        self.assertIsNone(self.topic(self.topic_id)[6])

    def test_other_user_cannot_clear_best_reply(self):
        self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": self.reply_id})

        self.assertEqual(self.other.delete(f"/api/topics/{self.topic_id}/best-reply").status_code, 403)
        self.assertEqual(self.topic(self.topic_id)[6], self.reply_id)

    def test_deleting_the_best_reply_clears_it_on_the_topic(self):
        self.author.put(f"/api/topics/{self.topic_id}/best-reply", json={"reply_id": self.reply_id})

        self.assertEqual(self.other.delete(f"/api/replies/{self.reply_id}").status_code, 204)
        self.assertIsNone(self.topic(self.topic_id)[6])
