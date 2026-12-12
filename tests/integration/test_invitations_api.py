from tests.integration.base import ApiIntegrationTestCase


INVITE_ROW = "SELECT is_accepted, answered_at FROM topics_invited_users WHERE topic_id = ? AND user_id = ?"


class InvitationApiTestCase(ApiIntegrationTestCase):

    def setUp(self):
        super().setUp()
        self.author_id, self.author = self.create_user("author")
        self.guest_user_id, self.invitee = self.create_user("invitee")
        self.stranger_id, self.stranger = self.create_user("stranger")
        self.admin_id, self.admin = self.create_user("admin1", role="admin")
        self.topic_id = self.create_topic(self.author, is_private=True)
        self.url = f"/api/topics/{self.topic_id}/invitations"

    def invitation(self, user_id=None):
        return self.db_one(INVITE_ROW, (self.topic_id, user_id or self.guest_user_id))

    def invite(self, client=None, username="invitee"):
        return (client or self.author).post(self.url, json={"username": username})

    def answer(self, status, client=None):
        return (client or self.invitee).put(f"{self.url}/me", json={"status": status})


class InviteUserApiTests(InvitationApiTestCase):
    """POST /api/topics/{topic_id}/invitations"""

    def test_author_invites_user(self):
        response = self.invite()

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["status"], "pending")
        self.assertEqual(self.invitation(), (0, None))

    def test_admin_can_invite(self):
        self.assertEqual(self.invite(self.admin).status_code, 201)
        self.assertIsNotNone(self.invitation())

    def test_stranger_cannot_invite(self):
        # the private topic is hidden from them, so it looks missing
        self.assertEqual(self.invite(self.stranger).status_code, 404)
        self.assertIsNone(self.invitation())

    def test_blocked_author_cannot_invite(self):
        self.db_execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (self.author_id,))

        self.assertEqual(self.invite().status_code, 403)
        self.assertIsNone(self.invitation())

    def test_public_topic_rejects_invitations(self):
        public_id = self.create_topic(self.author)

        response = self.author.post(f"/api/topics/{public_id}/invitations", json={"username": "invitee"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.db_count("topics_invited_users"), 0)

    def test_unknown_user_is_not_found(self):
        self.assertEqual(self.invite(username="nobody").status_code, 404)
        self.assertEqual(self.db_count("topics_invited_users"), 0)

    def test_author_cannot_invite_self(self):
        self.assertEqual(self.invite(username="author").status_code, 400)
        self.assertEqual(self.db_count("topics_invited_users"), 0)

    def test_duplicate_pending_invitation_is_rejected(self):
        self.invite()

        self.assertEqual(self.invite().status_code, 409)
        self.assertEqual(self.db_count("topics_invited_users"), 1)

    def test_reinviting_a_user_who_declined_resets_to_pending(self):
        self.invite()
        self.answer("declined")

        response = self.invite()

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(self.invitation(), (0, None))


class AnswerInvitationApiTests(InvitationApiTestCase):
    """PUT /api/topics/{topic_id}/invitations/me"""

    def setUp(self):
        super().setUp()
        self.invite()

    def test_accept_gives_access_to_topic(self):
        self.assertEqual(self.invitee.get(f"/api/topics/{self.topic_id}").status_code, 404)

        response = self.answer("accepted")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "accepted")
        is_accepted, answered_at = self.invitation()
        self.assertEqual(is_accepted, 1)
        self.assertIsNotNone(answered_at)
        self.assertEqual(self.invitee.get(f"/api/topics/{self.topic_id}").status_code, 200)

    def test_decline(self):
        response = self.answer("declined")

        self.assertEqual(response.status_code, 200, response.text)
        is_accepted, answered_at = self.invitation()
        self.assertEqual(is_accepted, 0)
        self.assertIsNotNone(answered_at)

    def test_leaving_after_accepting_removes_access(self):
        self.answer("accepted")

        self.assertEqual(self.answer("declined").status_code, 200)
        self.assertEqual(self.invitation()[0], 0)
        self.assertEqual(self.invitee.get(f"/api/topics/{self.topic_id}").status_code, 404)

    def test_declined_cannot_be_accepted(self):
        self.answer("declined")

        self.assertEqual(self.answer("accepted").status_code, 409)
        self.assertEqual(self.invitation()[0], 0)

    def test_repeating_an_answer_changes_nothing(self):
        self.answer("accepted")
        before = self.invitation()

        self.assertEqual(self.answer("accepted").status_code, 200)
        self.assertEqual(self.invitation(), before)

    def test_uninvited_user_cannot_answer(self):
        self.assertEqual(self.answer("accepted", self.stranger).status_code, 404)
        self.assertIsNone(self.invitation(self.stranger_id))

    def test_pending_is_not_a_valid_answer(self):
        self.assertEqual(self.answer("pending").status_code, 422)


class RemoveInvitedUserApiTests(InvitationApiTestCase):
    """DELETE /api/topics/{topic_id}/invitations?user_id="""

    def setUp(self):
        super().setUp()
        self.invite()
        self.answer("accepted")

    def test_author_removes_invited_user(self):
        response = self.author.delete(self.url, params={"user_id": self.guest_user_id})

        self.assertEqual(response.status_code, 204, response.text)
        self.assertIsNone(self.invitation())
        self.assertEqual(self.invitee.get(f"/api/topics/{self.topic_id}").status_code, 404)

    def test_admin_removes_invited_user(self):
        self.assertEqual(self.admin.delete(self.url, params={"user_id": self.guest_user_id}).status_code, 204)
        self.assertIsNone(self.invitation())

    def test_invitee_cannot_remove_others(self):
        self.invite(username="stranger")

        response = self.invitee.delete(self.url, params={"user_id": self.stranger_id})

        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(self.invitation(self.stranger_id))

    def test_removing_someone_not_invited_is_not_found(self):
        self.assertEqual(self.author.delete(self.url, params={"user_id": self.stranger_id}).status_code, 404)
