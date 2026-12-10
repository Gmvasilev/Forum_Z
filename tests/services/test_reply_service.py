import unittest
from datetime import datetime
from unittest.mock import patch

from pydantic import ValidationError

from exceptions.app_errors import AuthorizationError, RefferenceNotFoundError, ResourceLockedError
from models.reply import ReplyCreate, ReplyResponse, ReplyUpdate
from models.topic import TopicDetail
from services import replies_service

AUTHOR = {"user_id": 1, "username": "author", "role": "user"}
OTHER = {"user_id": 2, "username": "other", "role": "user"}
ADMIN = {"user_id": 3, "username": "admin", "role": "admin"}

TOPIC_ID = 10
REPLY_ID = 100
CREATED_AT = datetime(2026, 1, 1, 12, 0)


def reply_row(reply_id=REPLY_ID, author_id=AUTHOR["user_id"], content="Nice build!", likes=0, dislikes=0):
    """A row shaped like replies_repository.get_by_id / get_by_topic."""
    return reply_id, TOPIC_ID, author_id, "author", content, CREATED_AT, likes, dislikes


def topic(is_locked=False):
    return TopicDetail(
        topic_id=TOPIC_ID,
        title="Best RPG of the year",
        author={"user_id": 1, "username": "author"},
        category={"category_id": 1, "category_name": "RPG"},
        is_locked=is_locked,
        is_private=False,
        reply_count=1,
        created_at=CREATED_AT,
        content="Which one did you enjoy the most and why?",
    )


class RepliesServiceTestCase(unittest.TestCase):
    """Replaces the repository and the topics service, so no database is touched."""

    def setUp(self):
        repository_patcher = patch.object(replies_service, "replies_repository", autospec=True)
        topics_patcher = patch.object(replies_service, "topics_service", autospec=True)

        self.repository = repository_patcher.start()
        self.addCleanup(repository_patcher.stop)
        self.topics = topics_patcher.start()
        self.addCleanup(topics_patcher.stop)

        self.repository.get_by_id.return_value = reply_row()
        self.topics.get_topic.return_value = topic()

    def hide_topic(self):
        """topics_service raises for a topic that is missing or hidden from the user."""
        self.topics.get_topic.side_effect = RefferenceNotFoundError("The topic does not exist")


class GetReplyTests(RepliesServiceTestCase):

    def test_returns_reply_built_from_row(self):
        self.repository.get_by_id.return_value = reply_row(likes=4, dislikes=2)

        reply = replies_service.get_reply(REPLY_ID, OTHER)

        self.assertIsInstance(reply, ReplyResponse)
        self.assertEqual(
            (reply.reply_id, reply.topic_id, reply.author_id, reply.likes, reply.dislikes),
            (REPLY_ID, TOPIC_ID, AUTHOR["user_id"], 4, 2),
        )
        self.topics.get_topic.assert_called_once_with(TOPIC_ID, OTHER)

    def test_guest_can_read_reply_of_visible_topic(self):
        reply = replies_service.get_reply(REPLY_ID)

        self.assertEqual(reply.reply_id, REPLY_ID)
        self.topics.get_topic.assert_called_once_with(TOPIC_ID, None)

    def test_returns_none_when_reply_is_missing(self):
        self.repository.get_by_id.return_value = None

        self.assertIsNone(replies_service.get_reply(REPLY_ID, OTHER))
        self.topics.get_topic.assert_not_called()

    def test_returns_none_for_hidden_topic(self):
        # same result as a missing reply, so the reply's existence isn't leaked
        self.hide_topic()

        self.assertIsNone(replies_service.get_reply(REPLY_ID, OTHER))


class GetRepliesTests(RepliesServiceTestCase):

    def test_returns_all_replies_in_repository_order(self):
        self.repository.get_by_topic.return_value = [reply_row(reply_id=1), reply_row(reply_id=2)]

        replies = replies_service.get_replies(TOPIC_ID, OTHER)

        self.assertEqual([r.reply_id for r in replies], [1, 2])
        self.repository.get_by_topic.assert_called_once_with(TOPIC_ID)

    def test_returns_empty_list_for_topic_without_replies(self):
        self.repository.get_by_topic.return_value = []

        self.assertEqual(replies_service.get_replies(TOPIC_ID), [])

    def test_hidden_topic_raises_before_reading_replies(self):
        self.hide_topic()

        with self.assertRaises(RefferenceNotFoundError):
            replies_service.get_replies(TOPIC_ID, OTHER)

        self.repository.get_by_topic.assert_not_called()


class CreateReplyTests(RepliesServiceTestCase):

    def test_stores_reply_for_current_user_and_returns_it(self):
        self.repository.create_reply.return_value = REPLY_ID
        self.repository.get_by_id.return_value = reply_row(author_id=OTHER["user_id"], content="I agree")

        reply = replies_service.create_reply(TOPIC_ID, ReplyCreate(content="I agree"), OTHER)

        self.repository.create_reply.assert_called_once_with("I agree", TOPIC_ID, OTHER["user_id"])
        self.repository.get_by_id.assert_called_once_with(REPLY_ID)
        self.assertEqual(reply.content, "I agree")

    def test_locked_topic_rejects_new_replies(self):
        self.topics.get_topic.return_value = topic(is_locked=True)

        for user in (AUTHOR, OTHER, ADMIN):
            with self.subTest(user=user["username"]), self.assertRaises(ResourceLockedError):
                replies_service.create_reply(TOPIC_ID, ReplyCreate(content="I agree"), user)

        self.repository.create_reply.assert_not_called()

    def test_hidden_topic_rejects_new_replies(self):
        self.hide_topic()

        with self.assertRaises(RefferenceNotFoundError):
            replies_service.create_reply(TOPIC_ID, ReplyCreate(content="I agree"), OTHER)

        self.repository.create_reply.assert_not_called()


class UpdateReplyTests(RepliesServiceTestCase):

    def test_author_can_edit_own_reply(self):
        self.repository.get_by_id.side_effect = [reply_row(), reply_row(content="Edited")]

        reply = replies_service.update_reply(AUTHOR, REPLY_ID, ReplyUpdate(content="Edited"))

        self.repository.update_reply.assert_called_once_with(REPLY_ID, "Edited")
        self.assertEqual(reply.content, "Edited")

    def test_nobody_else_can_edit_the_reply(self):
        for user in (OTHER, ADMIN):
            with self.subTest(user=user["username"]), self.assertRaises(AuthorizationError):
                replies_service.update_reply(user, REPLY_ID, ReplyUpdate(content="Edited"))

        self.repository.update_reply.assert_not_called()

    def test_missing_reply_raises_not_found(self):
        self.repository.get_by_id.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            replies_service.update_reply(AUTHOR, REPLY_ID, ReplyUpdate(content="Edited"))

        self.repository.update_reply.assert_not_called()


class DeleteReplyTests(RepliesServiceTestCase):

    def test_author_and_admin_can_delete(self):
        for user in (AUTHOR, ADMIN):
            with self.subTest(user=user["username"]):
                self.repository.delete_reply.reset_mock()

                replies_service.delete_reply(user, REPLY_ID)

                self.repository.delete_reply.assert_called_once_with(REPLY_ID)

    def test_other_user_cannot_delete(self):
        with self.assertRaises(AuthorizationError):
            replies_service.delete_reply(OTHER, REPLY_ID)

        self.repository.delete_reply.assert_not_called()

    def test_missing_reply_raises_not_found(self):
        self.repository.get_by_id.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            replies_service.delete_reply(ADMIN, REPLY_ID)

        self.repository.delete_reply.assert_not_called()


class ReplyModelTests(unittest.TestCase):

    def test_content_length_limits(self):
        for model in (ReplyCreate, ReplyUpdate):
            for length in (2, 8192):
                with self.subTest(model=model.__name__, length=length):
                    self.assertEqual(len(model(content="a" * length).content), length)

            for length in (1, 8193):
                with self.subTest(model=model.__name__, length=length), self.assertRaises(ValidationError):
                    model(content="a" * length)

    def test_surrounding_whitespace_is_stripped(self):
        self.assertEqual(ReplyCreate(content="  hello  ").content, "hello")

    def test_whitespace_does_not_count_towards_minimum_length(self):
        with self.assertRaises(ValidationError):
            ReplyCreate(content="   a   ")


if __name__ == "__main__":
    unittest.main()
