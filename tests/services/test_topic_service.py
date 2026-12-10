import unittest
from datetime import datetime
from unittest.mock import patch

from pydantic import ValidationError

from exceptions.app_errors import AuthorizationError, InvalidInputError, RefferenceNotFoundError
from models.topic import Page, TopicCreate, TopicDetail, TopicListItem, TopicListQuery, TopicUpdate
from services import topics_service

# Write paths get the user from users_service.load_user, so these carry is_blocked too.
AUTHOR = {"user_id": 1, "username": "author", "role": "user", "is_blocked": False}
OTHER = {"user_id": 2, "username": "other", "role": "user", "is_blocked": False}
ADMIN = {"user_id": 3, "username": "admin", "role": "admin", "is_blocked": False}
BLOCKED_AUTHOR = {**AUTHOR, "is_blocked": True}

TOPIC_ID = 10
REPLY_ID = 100
CATEGORY_ID = 1
CREATED_AT = datetime(2026, 1, 1, 12, 0)

TITLE = "Best RPG of the year"
CONTENT = "Which one did you enjoy the most and why?"


def stored_row(is_private=False, is_locked=False, author_id=AUTHOR["user_id"], best_reply_id=None):
    """A row shaped like topics_repository.get_by_id."""
    return TOPIC_ID, TITLE, CONTENT, is_locked, is_private, author_id, CATEGORY_ID, best_reply_id, CREATED_AT


def list_row(topic_id=TOPIC_ID, title=TITLE, is_private=False):
    """A row shaped like topics_repository.get_all items."""
    return topic_id, title, False, is_private, CREATED_AT, AUTHOR["user_id"], "author", CATEGORY_ID, "RPG", 3


def detail_row(title=TITLE, content=CONTENT, best_reply_id=None, is_private=False):
    """A row shaped like topics_repository.get_detail."""
    return (TOPIC_ID, title, False, is_private, CREATED_AT, AUTHOR["user_id"], "author",
            CATEGORY_ID, "RPG", 3, content, best_reply_id)


class TopicsServiceTestCase(unittest.TestCase):
    """Replaces the topics and replies repositories, so no database is touched."""

    def setUp(self):
        topics_patcher = patch.object(topics_service, "topics_repository", autospec=True)
        replies_patcher = patch.object(topics_service, "replies_repository", autospec=True)

        self.repository = topics_patcher.start()
        self.addCleanup(topics_patcher.stop)
        self.replies = replies_patcher.start()
        self.addCleanup(replies_patcher.stop)

        self.repository.get_by_id.return_value = stored_row()
        self.repository.get_detail.return_value = detail_row()
        self.repository.check_category_exists.return_value = True
        self.repository.is_accepted_invitee.return_value = False

    def make_private(self):
        self.repository.get_by_id.return_value = stored_row(is_private=True)

    def remove_topic(self):
        self.repository.get_by_id.return_value = None


class GetAllTests(TopicsServiceTestCase):

    def test_returns_page_built_from_rows(self):
        self.repository.get_all.return_value = ([list_row(topic_id=1), list_row(topic_id=2)], 25)
        query = TopicListQuery(page=2, limit=10)

        page = topics_service.get_all(query, OTHER)

        self.assertIsInstance(page, Page)
        self.assertEqual([item.topic_id for item in page.items], [1, 2])
        self.assertTrue(all(isinstance(item, TopicListItem) for item in page.items))
        self.assertEqual((page.total, page.page, page.limit), (25, 2, 10))

    def test_passes_user_id_and_admin_flag_to_repository(self):
        self.repository.get_all.return_value = ([], 0)
        query = TopicListQuery()

        cases = ((None, None, False), (OTHER, OTHER["user_id"], False), (ADMIN, ADMIN["user_id"], True))
        for user, user_id, is_admin in cases:
            with self.subTest(user=user and user["username"]):
                self.repository.get_all.reset_mock()

                topics_service.get_all(query, user)

                self.repository.get_all.assert_called_once_with(query, user_id, is_admin)

    def test_empty_result(self):
        self.repository.get_all.return_value = ([], 0)

        page = topics_service.get_all(TopicListQuery())

        self.assertEqual((page.items, page.total), ([], 0))


class GetTopicTests(TopicsServiceTestCase):

    def test_public_topic_is_visible_to_everyone(self):
        for user in (None, AUTHOR, OTHER, ADMIN):
            with self.subTest(user=user and user["username"]):
                topic = topics_service.get_topic(TOPIC_ID, user)

                self.assertIsInstance(topic, TopicDetail)
                self.assertEqual((topic.topic_id, topic.content), (TOPIC_ID, CONTENT))

    def test_private_topic_is_visible_to_author_and_admin(self):
        self.make_private()

        for user in (AUTHOR, ADMIN):
            with self.subTest(user=user["username"]):
                self.assertEqual(topics_service.get_topic(TOPIC_ID, user).topic_id, TOPIC_ID)

        self.repository.is_accepted_invitee.assert_not_called()

    def test_private_topic_is_visible_to_accepted_invitee(self):
        self.make_private()
        self.repository.is_accepted_invitee.return_value = True

        self.assertEqual(topics_service.get_topic(TOPIC_ID, OTHER).topic_id, TOPIC_ID)
        self.repository.is_accepted_invitee.assert_called_once_with(TOPIC_ID, OTHER["user_id"])

    def test_private_topic_is_hidden_from_guest_and_non_invitee(self):
        # hidden looks the same as missing, so the topic's existence isn't leaked
        self.make_private()

        for user in (None, OTHER):
            with self.subTest(user=user and user["username"]), self.assertRaises(RefferenceNotFoundError):
                topics_service.get_topic(TOPIC_ID, user)

        self.repository.get_detail.assert_not_called()

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.get_topic(TOPIC_ID, ADMIN)


class CreateTopicTests(TopicsServiceTestCase):

    def data(self, is_private=False):
        return TopicCreate(title=TITLE, content=CONTENT, is_private=is_private, category_id=CATEGORY_ID)

    def test_stores_topic_for_current_user_and_returns_detail(self):
        self.repository.create_topic.return_value = TOPIC_ID

        topic = topics_service.create_topic(OTHER, self.data(is_private=True))

        self.repository.create_topic.assert_called_once_with(TITLE, CONTENT, True, OTHER["user_id"], CATEGORY_ID)
        self.repository.get_detail.assert_called_once_with(TOPIC_ID)
        self.assertEqual(topic.topic_id, TOPIC_ID)

    def test_missing_category_raises_not_found(self):
        self.repository.check_category_exists.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.create_topic(OTHER, self.data())

        self.repository.create_topic.assert_not_called()


class UpdateTopicTests(TopicsServiceTestCase):

    def test_author_can_update_only_given_fields(self):
        self.repository.get_detail.return_value = detail_row(title="A brand new title here")

        topic = topics_service.update_topic(TOPIC_ID, AUTHOR, TopicUpdate(title="A brand new title here"))

        self.repository.update_topic.assert_called_once_with(TOPIC_ID, {"title": "A brand new title here"})
        self.repository.check_category_exists.assert_not_called()
        self.assertEqual(topic.title, "A brand new title here")

    def test_new_category_must_exist(self):
        self.repository.check_category_exists.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.update_topic(TOPIC_ID, AUTHOR, TopicUpdate(category_id=99))

        self.repository.check_category_exists.assert_called_once_with(99)
        self.repository.update_topic.assert_not_called()

    def test_valid_new_category_is_saved(self):
        topics_service.update_topic(TOPIC_ID, AUTHOR, TopicUpdate(category_id=2))

        self.repository.update_topic.assert_called_once_with(TOPIC_ID, {"category_id": 2})

    def test_only_author_can_update(self):
        # admins can delete a topic but not edit it
        for user in (OTHER, ADMIN, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]), \
                    self.assertRaises(AuthorizationError):
                topics_service.update_topic(TOPIC_ID, user, TopicUpdate(title="A brand new title here"))

        self.repository.update_topic.assert_not_called()

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.update_topic(TOPIC_ID, AUTHOR, TopicUpdate(title="A brand new title here"))

        self.repository.update_topic.assert_not_called()


class DeleteTopicTests(TopicsServiceTestCase):

    def test_author_admin_and_blocked_author_can_delete(self):
        for user in (AUTHOR, ADMIN, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]):
                self.repository.delete_topic.reset_mock()

                self.assertTrue(topics_service.delete_topic(TOPIC_ID, user))

                self.repository.delete_topic.assert_called_once_with(TOPIC_ID)

    def test_other_user_cannot_delete(self):
        with self.assertRaises(AuthorizationError):
            topics_service.delete_topic(TOPIC_ID, OTHER)

        self.repository.delete_topic.assert_not_called()

    def test_hidden_or_missing_topic_raises_not_found(self):
        for setup in (self.make_private, self.remove_topic):
            with self.subTest(case=setup.__name__), self.assertRaises(RefferenceNotFoundError):
                setup()
                topics_service.delete_topic(TOPIC_ID, OTHER)

        self.repository.delete_topic.assert_not_called()


class CountTopicsTests(TopicsServiceTestCase):

    def test_returns_repository_count(self):
        self.repository.count_topics.return_value = 42

        self.assertEqual(topics_service.cnt_topics(), 42)


class LockTopicTests(TopicsServiceTestCase):
    """The admin check lives in the router (require_admin); the service only checks visibility."""

    def test_sets_lock_flag_and_returns_detail(self):
        for is_locked in (True, False):
            with self.subTest(is_locked=is_locked):
                self.repository.set_locked.reset_mock()

                topic = topics_service.lock_topic(TOPIC_ID, ADMIN, is_locked)

                self.repository.set_locked.assert_called_once_with(TOPIC_ID, is_locked)
                self.assertEqual(topic.topic_id, TOPIC_ID)

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.lock_topic(TOPIC_ID, ADMIN, True)

        self.repository.set_locked.assert_not_called()


class SetPrivateTests(TopicsServiceTestCase):

    def test_author_can_change_visibility(self):
        for is_private in (True, False):
            with self.subTest(is_private=is_private):
                self.repository.set_is_private.reset_mock()

                topics_service.set_private(TOPIC_ID, AUTHOR, is_private)

                self.repository.set_is_private.assert_called_once_with(TOPIC_ID, is_private)

    def test_only_author_can_change_visibility(self):
        for user in (OTHER, ADMIN, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]), \
                    self.assertRaises(AuthorizationError):
                topics_service.set_private(TOPIC_ID, user, True)

        self.repository.set_is_private.assert_not_called()

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.set_private(TOPIC_ID, AUTHOR, True)


class SetBestReplyTests(TopicsServiceTestCase):

    def reply_row(self, topic_id=TOPIC_ID):
        """Only the topic_id at index 1 matters to the service."""
        return REPLY_ID, topic_id, OTHER["user_id"], "other", "Nice build!", CREATED_AT, 0, 0

    def test_author_can_pick_reply_from_own_topic(self):
        self.replies.get_by_id.return_value = self.reply_row()
        self.repository.get_detail.return_value = detail_row(best_reply_id=REPLY_ID)

        topic = topics_service.set_best_reply(TOPIC_ID, AUTHOR, REPLY_ID)

        self.replies.get_by_id.assert_called_once_with(REPLY_ID)
        self.repository.set_best_reply.assert_called_once_with(TOPIC_ID, REPLY_ID)
        self.assertEqual(topic.best_reply_id, REPLY_ID)

    def test_reply_from_another_topic_is_rejected(self):
        self.replies.get_by_id.return_value = self.reply_row(topic_id=TOPIC_ID + 1)

        with self.assertRaises(InvalidInputError):
            topics_service.set_best_reply(TOPIC_ID, AUTHOR, REPLY_ID)

        self.repository.set_best_reply.assert_not_called()

    def test_missing_reply_is_rejected(self):
        self.replies.get_by_id.return_value = None

        with self.assertRaises(InvalidInputError):
            topics_service.set_best_reply(TOPIC_ID, AUTHOR, REPLY_ID)

        self.repository.set_best_reply.assert_not_called()

    def test_only_author_can_pick_best_reply(self):
        for user in (OTHER, ADMIN, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]), \
                    self.assertRaises(AuthorizationError):
                topics_service.set_best_reply(TOPIC_ID, user, REPLY_ID)

        self.replies.get_by_id.assert_not_called()
        self.repository.set_best_reply.assert_not_called()

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.set_best_reply(TOPIC_ID, AUTHOR, REPLY_ID)


class ClearBestReplyTests(TopicsServiceTestCase):

    def test_author_can_clear_best_reply(self):
        self.repository.get_by_id.return_value = stored_row(best_reply_id=REPLY_ID)

        self.assertTrue(topics_service.clear_best_reply(TOPIC_ID, AUTHOR))
        self.repository.set_best_reply.assert_called_once_with(TOPIC_ID, None)

    def test_only_author_can_clear_best_reply(self):
        for user in (OTHER, ADMIN, BLOCKED_AUTHOR):
            with self.subTest(user=user["username"], blocked=user["is_blocked"]), \
                    self.assertRaises(AuthorizationError):
                topics_service.clear_best_reply(TOPIC_ID, user)

        self.repository.set_best_reply.assert_not_called()

    def test_missing_topic_raises_not_found(self):
        self.remove_topic()

        with self.assertRaises(RefferenceNotFoundError):
            topics_service.clear_best_reply(TOPIC_ID, AUTHOR)


class TopicModelTests(unittest.TestCase):

    def test_title_and_content_length_limits(self):
        for field, low, high in (("title", 16, 128), ("content", 32, 8192)):
            base = {"title": TITLE, "content": CONTENT, "category_id": CATEGORY_ID}

            for length in (low, high):
                with self.subTest(field=field, length=length):
                    TopicCreate(**{**base, field: "a" * length})

            for length in (low - 1, high + 1):
                with self.subTest(field=field, length=length), self.assertRaises(ValidationError):
                    TopicCreate(**{**base, field: "a" * length})

    def test_unknown_fields_are_rejected(self):
        with self.assertRaises(ValidationError):
            TopicCreate(title=TITLE, content=CONTENT, category_id=CATEGORY_ID, author_id=1)

    def test_update_needs_at_least_one_field(self):
        with self.assertRaises(ValidationError):
            TopicUpdate()

    def test_list_query_offset(self):
        self.assertEqual(TopicListQuery(page=3, limit=20).offset, 40)


if __name__ == "__main__":
    unittest.main()
