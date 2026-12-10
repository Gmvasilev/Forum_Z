import unittest
from datetime import datetime
from unittest.mock import patch

from pydantic import ValidationError

from exceptions.app_errors import AuthorizationError, RefferenceNotFoundError
from models.reactions import ReactionRequest, ReactionType, StoredReaction
from models.reply import ReplyResponse
from models.topic import TopicDetail
from services import reactions_service

AUTHOR = {"user_id": 1, "username": "author", "role": "user"}
OTHER = {"user_id": 2, "username": "other", "role": "user"}

TOPIC_ID = 10
REPLY_ID = 100
CREATED_AT = datetime(2026, 1, 1, 12, 0)


def reply():
    return ReplyResponse(
        reply_id=REPLY_ID,
        topic_id=TOPIC_ID,
        author_id=AUTHOR["user_id"],
        author_username="author",
        content="Nice build!",
        created_at=CREATED_AT,
        likes=0,
        dislikes=0,
    )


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


def stored(reaction_type):
    return StoredReaction(user_id=OTHER["user_id"], reply_id=REPLY_ID, reaction_type=reaction_type)


class ReactionsServiceTestCase(unittest.TestCase):
    """Replaces the repository and the other services, so no database is touched."""

    def setUp(self):
        repository_patcher = patch.object(reactions_service, "reactions_repository", autospec=True)
        replies_patcher = patch.object(reactions_service, "replies_service", autospec=True)
        topics_patcher = patch.object(reactions_service, "topics_service", autospec=True)

        self.repository = repository_patcher.start()
        self.addCleanup(repository_patcher.stop)
        self.replies = replies_patcher.start()
        self.addCleanup(replies_patcher.stop)
        self.topics = topics_patcher.start()
        self.addCleanup(topics_patcher.stop)

        self.replies.get_reply.return_value = reply()
        self.topics.get_topic.return_value = topic()
        self.repository.get_reaction.return_value = None
        self.repository.counts_for_reply.return_value = (0, 0)

    def assert_nothing_written(self):
        self.repository.create_reaction.assert_not_called()
        self.repository.update_reaction.assert_not_called()
        self.repository.delete_reaction.assert_not_called()


class GetReplyReactionsTests(ReactionsServiceTestCase):

    def test_guest_gets_counts_without_own_reaction(self):
        self.repository.counts_for_reply.return_value = (3, 1)

        result = reactions_service.get_reply_reactions(REPLY_ID)

        self.assertEqual((result.reply_id, result.like_count, result.dislike_count), (REPLY_ID, 3, 1))
        self.assertIsNone(result.current_user_reaction)
        self.repository.get_reaction.assert_not_called()

    def test_user_sees_own_reaction(self):
        self.repository.get_reaction.return_value = stored(ReactionType.DISLIKE)

        result = reactions_service.get_reply_reactions(REPLY_ID, OTHER)

        self.assertEqual(result.current_user_reaction, ReactionType.DISLIKE)
        self.repository.get_reaction.assert_called_once_with(OTHER["user_id"], REPLY_ID)

    def test_user_without_reaction_gets_none(self):
        result = reactions_service.get_reply_reactions(REPLY_ID, OTHER)

        self.assertIsNone(result.current_user_reaction)

    def test_locked_topic_can_still_be_read(self):
        self.topics.get_topic.return_value = topic(is_locked=True)

        self.assertEqual(reactions_service.get_reply_reactions(REPLY_ID, OTHER).reply_id, REPLY_ID)

    def test_missing_reply_raises_not_found(self):
        self.replies.get_reply.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            reactions_service.get_reply_reactions(REPLY_ID, OTHER)

        self.repository.counts_for_reply.assert_not_called()


class SetReactionTests(ReactionsServiceTestCase):

    def test_first_reaction_is_created(self):
        self.repository.get_reaction.side_effect = [None, stored(ReactionType.LIKE)]
        self.repository.counts_for_reply.return_value = (1, 0)

        result = reactions_service.set_reaction(OTHER, REPLY_ID, ReactionType.LIKE)

        self.repository.create_reaction.assert_called_once_with(OTHER["user_id"], REPLY_ID, ReactionType.LIKE)
        self.repository.update_reaction.assert_not_called()
        self.assertEqual((result.like_count, result.dislike_count), (1, 0))
        self.assertEqual(result.current_user_reaction, ReactionType.LIKE)

    def test_different_reaction_switches_the_old_one(self):
        self.repository.get_reaction.side_effect = [stored(ReactionType.LIKE), stored(ReactionType.DISLIKE)]
        self.repository.counts_for_reply.return_value = (0, 1)

        result = reactions_service.set_reaction(OTHER, REPLY_ID, ReactionType.DISLIKE)

        self.repository.update_reaction.assert_called_once_with(OTHER["user_id"], REPLY_ID, ReactionType.DISLIKE)
        self.repository.create_reaction.assert_not_called()
        self.assertEqual(result.current_user_reaction, ReactionType.DISLIKE)

    def test_same_reaction_again_changes_nothing(self):
        self.repository.get_reaction.return_value = stored(ReactionType.LIKE)

        result = reactions_service.set_reaction(OTHER, REPLY_ID, ReactionType.LIKE)

        self.assert_nothing_written()
        self.assertEqual(result.current_user_reaction, ReactionType.LIKE)

    def test_cannot_react_to_own_reply(self):
        with self.assertRaises(AuthorizationError):
            reactions_service.set_reaction(AUTHOR, REPLY_ID, ReactionType.LIKE)

        self.assert_nothing_written()

    def test_cannot_react_in_locked_topic(self):
        self.topics.get_topic.return_value = topic(is_locked=True)

        with self.assertRaises(AuthorizationError):
            reactions_service.set_reaction(OTHER, REPLY_ID, ReactionType.LIKE)

        self.assert_nothing_written()

    def test_missing_reply_raises_not_found(self):
        self.replies.get_reply.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            reactions_service.set_reaction(OTHER, REPLY_ID, ReactionType.LIKE)

        self.assert_nothing_written()


class RemoveReactionTests(ReactionsServiceTestCase):

    def test_removes_reaction_and_returns_new_counts(self):
        self.repository.counts_for_reply.return_value = (2, 0)

        result = reactions_service.remove_reaction(OTHER, REPLY_ID)

        self.repository.delete_reaction.assert_called_once_with(OTHER["user_id"], REPLY_ID)
        self.assertEqual(result.like_count, 2)
        self.assertIsNone(result.current_user_reaction)

    def test_removing_when_there_is_no_reaction_is_not_an_error(self):
        self.repository.delete_reaction.return_value = False

        result = reactions_service.remove_reaction(OTHER, REPLY_ID)

        self.assertIsNone(result.current_user_reaction)

    def test_cannot_remove_in_locked_topic(self):
        self.topics.get_topic.return_value = topic(is_locked=True)

        with self.assertRaises(AuthorizationError):
            reactions_service.remove_reaction(OTHER, REPLY_ID)

        self.assert_nothing_written()

    def test_missing_reply_raises_not_found(self):
        self.replies.get_reply.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            reactions_service.remove_reaction(OTHER, REPLY_ID)

        self.assert_nothing_written()


class ReactionModelTests(unittest.TestCase):

    def test_database_values_round_trip(self):
        for reaction_type, value in ((ReactionType.LIKE, 1), (ReactionType.DISLIKE, 0)):
            with self.subTest(reaction_type=reaction_type):
                self.assertEqual(reaction_type.to_db(), value)
                self.assertEqual(ReactionType.from_db(value), reaction_type)

    def test_unknown_database_value_is_rejected(self):
        with self.assertRaises(ValueError):
            ReactionType.from_db(2)

    def test_request_rejects_unknown_type_and_extra_fields(self):
        for body in ({"reaction_type": "love"}, {"reaction_type": "like", "user_id": 5}, {}):
            with self.subTest(body=body), self.assertRaises(ValidationError):
                ReactionRequest(**body)


if __name__ == "__main__":
    unittest.main()
