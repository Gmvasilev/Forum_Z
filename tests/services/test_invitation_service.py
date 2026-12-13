import unittest
from datetime import datetime
from unittest.mock import patch

from pydantic import ValidationError

from exceptions.app_errors import AuthorizationError, InvalidInputError, RefferenceNotFoundError, \
    UniqueConstraintError
from models.invitation import InvitationAnswerRequest, InvitationListQuery, InvitationResponse, InvitationStatus, \
    MyInvitation, TopicInviteRequest
from models.topic import CategorySummary, Page, TopicDetail, UserSummary
from services import invitations_service

# Token claims. The role and blocked flag the service trusts come from users_service.load_user.
AUTHOR = {"user_id": 1, "username": "author", "role": "user", "is_blocked": False}
OTHER = {"user_id": 2, "username": "other", "role": "user", "is_blocked": False}
ADMIN = {"user_id": 3, "username": "admin", "role": "admin", "is_blocked": False}
INVITEE = {"user_id": 4, "username": "invitee", "role": "user", "is_blocked": False}
BLOCKED_AUTHOR = {**AUTHOR, "is_blocked": True}
BLOCKED_ADMIN = {**ADMIN, "is_blocked": True}

TOPIC_ID = 10
CREATED_AT = datetime(2026, 1, 1, 12, 0)
ANSWERED_AT = datetime(2026, 1, 2, 9, 30)


def topic(is_private=True, author=AUTHOR):
    return TopicDetail(
        topic_id=TOPIC_ID, title="Secret raid planning", is_locked=False, is_private=is_private,
        created_at=CREATED_AT, author=UserSummary(user_id=author["user_id"], username=author["username"]),
        category=CategorySummary(category_id=1, category_name="MMO"), reply_count=0, content="Raid night plans.",
    )


def invitation_row(user=INVITEE, is_accepted=0, answered_at=None):
    """A row shaped like invitations_repository.get_invitation."""
    return TOPIC_ID, user["user_id"], user["username"], is_accepted, answered_at


PENDING = invitation_row()
ACCEPTED = invitation_row(is_accepted=1, answered_at=ANSWERED_AT)
DECLINED = invitation_row(is_accepted=0, answered_at=ANSWERED_AT)


def user_row(user):
    """A row shaped like users_repository.get_user_by_username."""
    return user["user_id"], user["username"], "hash", user["role"]


class InvitationsServiceTestCase(unittest.TestCase):
    """Replaces the repositories and the topics/users services, so no database is touched."""

    def setUp(self):
        self.invitations = self.patch("invitations_repository")
        self.users_repository = self.patch("users_repository")
        self.topics_service = self.patch("topics_service")
        self.users_service = self.patch("users_service")

        self.topics_service.get_topic.return_value = topic()
        # by default the database agrees with the token
        self.users_service.load_user.side_effect = lambda user: user
        self.users_repository.get_user_by_username.return_value = user_row(INVITEE)

    def patch(self, name):
        patcher = patch.object(invitations_service, name, autospec=True)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def db_says(self, user):
        """Make users_service.load_user return a different (fresher) user than the token."""
        self.users_service.load_user.side_effect = None
        self.users_service.load_user.return_value = user


class InvitationStatusTests(unittest.TestCase):

    def test_three_states_are_derived_from_two_columns(self):
        cases = (
            ((0, None), InvitationStatus.PENDING),
            ((None, None), InvitationStatus.PENDING),
            ((1, ANSWERED_AT), InvitationStatus.ACCEPTED),
            ((0, ANSWERED_AT), InvitationStatus.DECLINED),
        )
        for (is_accepted, answered_at), expected in cases:
            with self.subTest(is_accepted=is_accepted, answered_at=answered_at):
                self.assertIs(InvitationStatus.from_db(is_accepted, answered_at), expected)

    def test_response_is_built_from_row(self):
        response = InvitationResponse.from_row(ACCEPTED)

        self.assertEqual(response.topic_id, TOPIC_ID)
        self.assertEqual((response.user.user_id, response.user.username), (INVITEE["user_id"], "invitee"))
        self.assertIs(response.status, InvitationStatus.ACCEPTED)
        self.assertEqual(response.answered_at, ANSWERED_AT)

    def test_my_invitation_is_built_from_row(self):
        item = MyInvitation.from_row((TOPIC_ID, "Secret raid planning", AUTHOR["user_id"], "author"))

        self.assertEqual((item.topic_id, item.topic_title), (TOPIC_ID, "Secret raid planning"))
        self.assertEqual((item.author.user_id, item.author.username), (AUTHOR["user_id"], "author"))


class InvitationModelTests(unittest.TestCase):

    def test_answer_accepts_only_accepted_or_declined(self):
        for status in ("accepted", "declined"):
            with self.subTest(status=status):
                self.assertEqual(InvitationAnswerRequest(status=status).status, status)

        for status in ("pending", "ACCEPTED", "", "maybe"):
            with self.subTest(status=status), self.assertRaises(ValidationError):
                InvitationAnswerRequest(status=status)

    def test_unknown_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            TopicInviteRequest(username="invitee", role="admin")
        with self.assertRaises(ValidationError):
            InvitationAnswerRequest(status="accepted", user_id=1)

    def test_list_query_defaults_limits_and_offset(self):
        self.assertEqual((InvitationListQuery().page, InvitationListQuery().limit), (1, 10))
        self.assertEqual(InvitationListQuery(page=3, limit=20).offset, 40)

        for kwargs in ({"page": 0}, {"limit": 0}, {"limit": 101}):
            with self.subTest(**kwargs), self.assertRaises(ValidationError):
                InvitationListQuery(**kwargs)


class GetTopicInvitationsTests(InvitationsServiceTestCase):

    def test_author_gets_page_of_invitations(self):
        self.invitations.get_topic_invitations.return_value = [PENDING, invitation_row(OTHER, 1, ANSWERED_AT)]
        self.invitations.count_for_topic.return_value = 12

        page = invitations_service.get_topic_invitations(TOPIC_ID, AUTHOR, InvitationListQuery(page=2, limit=2))

        self.assertIsInstance(page, Page)
        self.assertEqual([item.user.username for item in page.items], ["invitee", "other"])
        self.assertEqual([item.status for item in page.items], [InvitationStatus.PENDING, InvitationStatus.ACCEPTED])
        self.assertEqual((page.total, page.page, page.limit), (12, 2, 2))
        self.invitations.get_topic_invitations.assert_called_once_with(TOPIC_ID, 2, 2)
        self.invitations.count_for_topic.assert_called_once_with(TOPIC_ID)

    def test_admin_can_list(self):
        self.invitations.get_topic_invitations.return_value = []
        self.invitations.count_for_topic.return_value = 0

        page = invitations_service.get_topic_invitations(TOPIC_ID, ADMIN, InvitationListQuery())

        self.assertEqual((page.items, page.total), ([], 0))

    def test_other_users_cannot_list(self):
        for user in (OTHER, INVITEE, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]):
                self.db_says(user)

                with self.assertRaises(AuthorizationError):
                    invitations_service.get_topic_invitations(TOPIC_ID, user, InvitationListQuery())

        self.invitations.get_topic_invitations.assert_not_called()

    def test_hidden_or_missing_topic_raises_not_found(self):
        self.topics_service.get_topic.side_effect = RefferenceNotFoundError("Topic not found")

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.get_topic_invitations(TOPIC_ID, OTHER, InvitationListQuery())

        self.invitations.get_topic_invitations.assert_not_called()


class ManagePermissionTests(InvitationsServiceTestCase):
    """_can_manage / _ensure_can_manage: role and blocked flag must come from the database."""

    def test_author_and_admins_can_manage(self):
        for user in (AUTHOR, ADMIN, BLOCKED_ADMIN):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]):
                self.assertTrue(invitations_service._can_manage(topic(), user))

    def test_others_blocked_author_and_guest_cannot_manage(self):
        for user in (OTHER, BLOCKED_AUTHOR, None):
            with self.subTest(user=user and user["username"]):
                self.assertFalse(invitations_service._can_manage(topic(), user))

    def test_author_blocked_in_database_is_refused_even_with_clean_token(self):
        self.db_says(BLOCKED_AUTHOR)

        with self.assertRaises(AuthorizationError):
            invitations_service.invite_user(TOPIC_ID, AUTHOR, "invitee")

        self.users_service.load_user.assert_called_with(AUTHOR)
        self.invitations.create_invitation.assert_not_called()

    def test_admin_role_in_token_is_not_trusted(self):
        # the token says admin, the database says the role was revoked
        self.db_says({**ADMIN, "role": "user"})

        with self.assertRaises(AuthorizationError):
            invitations_service.invite_user(TOPIC_ID, ADMIN, "invitee")

    def test_user_promoted_in_database_can_manage(self):
        self.db_says({**OTHER, "role": "admin"})
        self.invitations.get_invitation.side_effect = [None, PENDING]

        invitations_service.invite_user(TOPIC_ID, OTHER, "invitee")

        self.invitations.create_invitation.assert_called_once_with(TOPIC_ID, INVITEE["user_id"])


class InviteUserTests(InvitationsServiceTestCase):

    def test_author_invites_new_user(self):
        self.invitations.get_invitation.side_effect = [None, PENDING]

        response = invitations_service.invite_user(TOPIC_ID, AUTHOR, "invitee")

        self.assertIsInstance(response, InvitationResponse)
        self.assertIs(response.status, InvitationStatus.PENDING)
        self.assertEqual(response.user.username, "invitee")
        self.users_repository.get_user_by_username.assert_called_once_with("invitee")
        self.invitations.create_invitation.assert_called_once_with(TOPIC_ID, INVITEE["user_id"])
        self.invitations.reset_to_pending.assert_not_called()

    def test_admin_can_invite_to_someone_elses_topic(self):
        self.invitations.get_invitation.side_effect = [None, PENDING]

        invitations_service.invite_user(TOPIC_ID, ADMIN, "invitee")

        self.invitations.create_invitation.assert_called_once_with(TOPIC_ID, INVITEE["user_id"])

    def test_declined_user_can_be_reinvited(self):
        self.invitations.get_invitation.side_effect = [DECLINED, PENDING]

        response = invitations_service.invite_user(TOPIC_ID, AUTHOR, "invitee")

        self.assertIs(response.status, InvitationStatus.PENDING)
        self.invitations.reset_to_pending.assert_called_once_with(TOPIC_ID, INVITEE["user_id"])
        self.invitations.create_invitation.assert_not_called()

    def test_pending_or_accepted_invitation_cannot_be_repeated(self):
        for existing, status in ((PENDING, "pending"), (ACCEPTED, "accepted")):
            with self.subTest(status=status):
                self.invitations.get_invitation.side_effect = None
                self.invitations.get_invitation.return_value = existing

                with self.assertRaisesRegex(UniqueConstraintError, status):
                    invitations_service.invite_user(TOPIC_ID, AUTHOR, "invitee")

        self.invitations.create_invitation.assert_not_called()
        self.invitations.reset_to_pending.assert_not_called()

    def test_public_topic_cannot_have_invitations(self):
        self.topics_service.get_topic.return_value = topic(is_private=False)

        with self.assertRaises(InvalidInputError):
            invitations_service.invite_user(TOPIC_ID, AUTHOR, "invitee")

        self.users_repository.get_user_by_username.assert_not_called()
        self.invitations.create_invitation.assert_not_called()

    def test_unknown_or_deactivated_user_raises_not_found(self):
        self.users_repository.get_user_by_username.return_value = None

        with self.assertRaisesRegex(RefferenceNotFoundError, "ghost"):
            invitations_service.invite_user(TOPIC_ID, AUTHOR, "ghost")

        self.invitations.create_invitation.assert_not_called()

    def test_author_cannot_be_invited_to_own_topic(self):
        self.users_repository.get_user_by_username.return_value = user_row(AUTHOR)

        for user in (AUTHOR, ADMIN):
            with self.subTest(user=user["username"]), self.assertRaises(InvalidInputError):
                invitations_service.invite_user(TOPIC_ID, user, "author")

        self.invitations.create_invitation.assert_not_called()

    def test_non_managers_cannot_invite(self):
        for user in (OTHER, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]):
                self.db_says(user)

                with self.assertRaises(AuthorizationError):
                    invitations_service.invite_user(TOPIC_ID, user, "invitee")

        self.users_repository.get_user_by_username.assert_not_called()
        self.invitations.create_invitation.assert_not_called()

    def test_hidden_or_missing_topic_raises_not_found(self):
        self.topics_service.get_topic.side_effect = RefferenceNotFoundError("Topic not found")

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.invite_user(TOPIC_ID, OTHER, "invitee")

        self.topics_service.get_topic.assert_called_once_with(TOPIC_ID, OTHER)
        self.invitations.create_invitation.assert_not_called()


class DeleteInvitedUserTests(InvitationsServiceTestCase):

    def test_author_and_admin_can_remove_invitee(self):
        self.invitations.delete_invitation.return_value = True

        for user in (AUTHOR, ADMIN):
            with self.subTest(user=user["username"]):
                self.invitations.delete_invitation.reset_mock()

                self.assertIsNone(invitations_service.delete_invited_user(TOPIC_ID, INVITEE["user_id"], user))

                self.invitations.delete_invitation.assert_called_once_with(TOPIC_ID, INVITEE["user_id"])

    def test_removing_user_who_is_not_invited_raises_not_found(self):
        self.invitations.delete_invitation.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.delete_invited_user(TOPIC_ID, OTHER["user_id"], AUTHOR)

    def test_non_managers_cannot_remove(self):
        for user in (OTHER, INVITEE, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]):
                self.db_says(user)

                with self.assertRaises(AuthorizationError):
                    invitations_service.delete_invited_user(TOPIC_ID, INVITEE["user_id"], user)

        self.invitations.delete_invitation.assert_not_called()

    def test_hidden_or_missing_topic_raises_not_found(self):
        self.topics_service.get_topic.side_effect = RefferenceNotFoundError("Topic not found")

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.delete_invited_user(TOPIC_ID, INVITEE["user_id"], AUTHOR)

        self.invitations.delete_invitation.assert_not_called()


class AnswerInvitationTests(InvitationsServiceTestCase):

    def answer(self, current, status, after=None):
        self.invitations.get_invitation.side_effect = [current] + ([after] if after else [])
        return invitations_service.answer_invitation(TOPIC_ID, INVITEE, status)

    def test_pending_invitation_can_be_accepted(self):
        response = self.answer(PENDING, "accepted", after=ACCEPTED)

        self.assertIs(response.status, InvitationStatus.ACCEPTED)
        self.invitations.get_invitation.assert_any_call(TOPIC_ID, INVITEE["user_id"])
        self.invitations.set_answer.assert_called_once_with(TOPIC_ID, INVITEE["user_id"], True)

    def test_pending_invitation_can_be_declined(self):
        response = self.answer(PENDING, "declined", after=DECLINED)

        self.assertIs(response.status, InvitationStatus.DECLINED)
        self.invitations.set_answer.assert_called_once_with(TOPIC_ID, INVITEE["user_id"], False)

    def test_accepted_invitee_leaves_by_declining(self):
        response = self.answer(ACCEPTED, "declined", after=DECLINED)

        self.assertIs(response.status, InvitationStatus.DECLINED)
        self.invitations.set_answer.assert_called_once_with(TOPIC_ID, INVITEE["user_id"], False)

    def test_declined_invitation_cannot_be_accepted(self):
        with self.assertRaises(UniqueConstraintError):
            self.answer(DECLINED, "accepted")

        self.invitations.set_answer.assert_not_called()

    def test_repeating_the_same_answer_changes_nothing(self):
        for current, status in ((ACCEPTED, "accepted"), (DECLINED, "declined")):
            with self.subTest(status=status):
                self.invitations.set_answer.reset_mock()

                response = self.answer(current, status)

                self.assertEqual(response.status.value, status)
                self.invitations.set_answer.assert_not_called()

    def test_user_without_invitation_raises_not_found(self):
        self.invitations.get_invitation.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.answer_invitation(TOPIC_ID, OTHER, "accepted")

        self.invitations.set_answer.assert_not_called()

    def test_user_id_comes_from_database_user(self):
        self.db_says({**INVITEE, "username": "renamed"})
        self.answer(PENDING, "accepted", after=ACCEPTED)

        self.users_service.load_user.assert_called_once_with(INVITEE)
        self.invitations.set_answer.assert_called_once_with(TOPIC_ID, INVITEE["user_id"], True)

    def test_deleted_user_cannot_answer(self):
        self.users_service.load_user.side_effect = RefferenceNotFoundError("User not found")

        with self.assertRaises(RefferenceNotFoundError):
            invitations_service.answer_invitation(TOPIC_ID, INVITEE, "accepted")

        self.invitations.get_invitation.assert_not_called()

    def test_does_not_require_seeing_the_topic(self):
        # a pending invitee cannot view a private topic yet, so answering must not go through get_topic
        self.answer(PENDING, "accepted", after=ACCEPTED)

        self.topics_service.get_topic.assert_not_called()


class GetMyInvitationsTests(InvitationsServiceTestCase):

    def test_returns_page_of_pending_invitations(self):
        self.invitations.get_my_invitations.return_value = [
            (11, "Secret raid planning", AUTHOR["user_id"], "author"),
            (TOPIC_ID, "Guild drama", ADMIN["user_id"], "admin"),
        ]
        self.invitations.count_my_invitations.return_value = 7

        page = invitations_service.get_my_invitations(INVITEE, InvitationListQuery(page=2, limit=5))

        self.assertIsInstance(page, Page)
        self.assertTrue(all(isinstance(item, MyInvitation) for item in page.items))
        self.assertEqual([item.topic_id for item in page.items], [11, TOPIC_ID])
        self.assertEqual(page.items[1].author.username, "admin")
        self.assertEqual((page.total, page.page, page.limit), (7, 2, 5))
        self.invitations.get_my_invitations.assert_called_once_with(INVITEE["user_id"], 5, 5)
        self.invitations.count_my_invitations.assert_called_once_with(INVITEE["user_id"])

    def test_empty_inbox(self):
        self.invitations.get_my_invitations.return_value = []
        self.invitations.count_my_invitations.return_value = 0

        page = invitations_service.get_my_invitations(INVITEE, InvitationListQuery())

        self.assertEqual((page.items, page.total), ([], 0))


if __name__ == "__main__":
    unittest.main()