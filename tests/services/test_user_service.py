import unittest
from datetime import datetime
from unittest.mock import patch

from pydantic import ValidationError

from exceptions.app_errors import RefferenceNotFoundError
from models.user_models import UserFullOut, UserIn, UserRatingOut, UserUpdate
from services import users_service

USER_ID = 1
USERNAME = "zoomer123"
CREATED_AT = datetime(2026, 1, 1, 12, 0)


def full_row(user_id=USER_ID, username=USERNAME, first_name="Joshua", email="zoomer123@abv.bg",
             role="user", is_blocked=False):
    """A row shaped like users_repository.get_user_full_by_username / search_users."""
    return user_id, first_name, "Bolduin", username, email, role, CREATED_AT, is_blocked, True


def leaderboard_row(user_id, likes, dislikes):
    """A row shaped like users_repository.get_user_leaderboard_data: (id, username, likes, dislikes)."""
    return user_id, f"user{user_id}", likes, dislikes


class UsersServiceTestCase(unittest.TestCase):
    """Replaces the users repository, so no database is touched."""

    def setUp(self):
        patcher = patch.object(users_service, "users_repository", autospec=True)
        self.repository = patcher.start()
        self.addCleanup(patcher.stop)

        self.repository.get_user_full_by_username.return_value = full_row()


class CountActiveUsersTests(UsersServiceTestCase):

    def test_returns_repository_count(self):
        self.repository.count_active_users.return_value = 7

        self.assertEqual(users_service.cnt_active_users(), 7)


class CreateTests(UsersServiceTestCase):

    def test_inserts_user_and_returns_new_id_with_zero_rating(self):
        self.repository.is_user_data_taken.return_value = False
        self.repository.insert.return_value = 5
        user = UserIn(first_name="Joshua", last_name="Bolduin", username=USERNAME,
                      email="zoomer123@abv.bg", password="StrongPassword123!")

        created = users_service.create(user)

        self.repository.insert.assert_called_once_with(user.model_dump())
        self.assertEqual(created, UserRatingOut(user_id=5, username=USERNAME, rating=0))


class GetTop10UsersTests(UsersServiceTestCase):

    def test_no_users_returns_empty_list(self):
        self.repository.get_user_leaderboard_data.return_value = []

        self.assertEqual(users_service.get_top10_users(), [])

    def test_orders_by_rating_descending(self):
        self.repository.get_user_leaderboard_data.return_value = [
            leaderboard_row(1, likes=1, dislikes=0),   # 1.0
            leaderboard_row(2, likes=9, dislikes=0),   # 3.0
            leaderboard_row(3, likes=0, dislikes=0),   # 0.0
            leaderboard_row(4, likes=2, dislikes=2),   # 1.0
        ]

        top = users_service.get_top10_users()

        self.assertTrue(all(isinstance(u, UserRatingOut) for u in top))
        self.assertEqual(top[0].user_id, 2)
        self.assertEqual([u.rating for u in top], [3.0, 1.0, 1.0, 0.0])

    def test_keeps_only_ten_best(self):
        # user N has N likes and no dislikes, so rating grows with N
        self.repository.get_user_leaderboard_data.return_value = [
            leaderboard_row(n, likes=n, dislikes=0) for n in range(1, 16)
        ]

        top = users_service.get_top10_users()

        self.assertEqual([u.user_id for u in top], list(range(15, 5, -1)))


class CalculateRatingTests(unittest.TestCase):

    def test_rating_values(self):
        cases = (
            (0, 0, 0.0),     # no votes, no zero division
            (0, 5, 0.0),
            (1, 0, 1.0),
            (9, 0, 3.0),
            (2, 2, 1.0),
            (3, 1, 1.5),
            (10, 0, 3.16),   # rounded to 2 decimals
        )
        for likes, dislikes, expected in cases:
            with self.subTest(likes=likes, dislikes=dislikes):
                self.assertEqual(users_service._calculate_rating(likes, dislikes), expected)

    def test_more_votes_with_same_ratio_rank_higher(self):
        self.assertGreater(users_service._calculate_rating(100, 0), users_service._calculate_rating(1, 0))


class GetUserFullInfoTests(UsersServiceTestCase):

    def test_returns_user_for_token_username(self):
        user = users_service.get_user_fullinfo({"user_id": USER_ID, "username": USERNAME})

        self.repository.get_user_full_by_username.assert_called_once_with(USERNAME)
        self.assertIsInstance(user, UserFullOut)
        self.assertEqual((user.user_id, user.username, user.first_name, user.last_name),
                         (USER_ID, USERNAME, "Joshua", "Bolduin"))

    def test_missing_user_raises_not_found(self):
        self.repository.get_user_full_by_username.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            users_service.get_user_fullinfo({"username": "ghost"})


class UpdateUserTests(UsersServiceTestCase):

    def test_saves_only_filled_fields_and_returns_fresh_user(self):
        self.repository.get_user_full_by_username.return_value = full_row(first_name="Josh")
        data = UserUpdate(current_password="OldPassword1", first_name="Josh", last_name="", email=None)

        user = users_service.update_user(USERNAME, data)

        self.repository.update_user_by_username.assert_called_once_with(USERNAME, {"first_name": "Josh"})
        self.assertEqual(user.first_name, "Josh")

    def test_new_password_is_saved_as_password_hash(self):
        data = UserUpdate(current_password="OldPassword1", new_password="NewPassword1")

        users_service.update_user(USERNAME, data)

        changes = self.repository.update_user_by_username.call_args.args[1]
        self.assertEqual(list(changes), ["password_hash"])
        self.assertEqual(changes["password_hash"].get_secret_value(), "NewPassword1")


class DeactivateUserTests(UsersServiceTestCase):

    def test_deactivates_existing_user(self):
        self.repository.deactivate_user.return_value = True

        self.assertIsNone(users_service.deactivate_user(USERNAME))
        self.repository.deactivate_user.assert_called_once_with(USERNAME)

    def test_missing_user_raises_not_found(self):
        self.repository.deactivate_user.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            users_service.deactivate_user("ghost")


class SetUserBlockedStatusTests(UsersServiceTestCase):

    def test_passes_status_to_repository(self):
        self.repository.set_user_is_blocked.return_value = True

        for is_blocked in (True, False):
            with self.subTest(is_blocked=is_blocked):
                self.repository.set_user_is_blocked.reset_mock()

                users_service.set_user_blocked_status(USERNAME, is_blocked)

                self.repository.set_user_is_blocked.assert_called_once_with(USERNAME, is_blocked)

    def test_missing_user_raises_not_found(self):
        self.repository.set_user_is_blocked.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            users_service.set_user_blocked_status("ghost", True)


class SetUserRoleTests(UsersServiceTestCase):

    def test_passes_role_to_repository(self):
        self.repository.set_user_role.return_value = True

        for role in ("admin", "user"):
            with self.subTest(role=role):
                self.repository.set_user_role.reset_mock()

                users_service.set_user_role(USERNAME, role)

                self.repository.set_user_role.assert_called_once_with(USERNAME, role)

    def test_missing_user_raises_not_found(self):
        self.repository.set_user_role.return_value = False

        with self.assertRaises(RefferenceNotFoundError):
            users_service.set_user_role("ghost", "admin")


class GetAllUsersTests(UsersServiceTestCase):

    def test_returns_users_built_from_rows(self):
        search = {"first_name": "Joshua"}
        self.repository.search_users.return_value = [
            full_row(user_id=1, username="first"),
            full_row(user_id=2, username="second", role="admin"),
        ]

        users = users_service.get_all_users(search)

        self.repository.search_users.assert_called_once_with(search)
        self.assertEqual([(u.user_id, u.username, u.role) for u in users],
                         [(1, "first", "user"), (2, "second", "admin")])

    def test_no_match_returns_empty_list(self):
        self.repository.search_users.return_value = []

        self.assertEqual(users_service.get_all_users({}), [])


class LoadUserTests(UsersServiceTestCase):

    def test_role_and_blocked_status_come_from_database(self):
        # the token still says "user", but the DB has since promoted and blocked them
        self.repository.get_status.return_value = ("admin", 1)
        token = {"user_id": USER_ID, "username": USERNAME, "role": "user"}

        user = users_service.load_user(token)

        self.repository.get_status.assert_called_once_with(USER_ID)
        self.assertEqual(user, {"user_id": USER_ID, "username": USERNAME, "role": "admin", "is_blocked": True})

    def test_is_blocked_is_converted_to_bool(self):
        self.repository.get_status.return_value = ("user", 0)

        self.assertIs(users_service.load_user({"user_id": USER_ID, "username": USERNAME})["is_blocked"], False)

    def test_missing_or_deactivated_user_raises_not_found(self):
        self.repository.get_status.return_value = None

        with self.assertRaises(RefferenceNotFoundError):
            users_service.load_user({"user_id": 99, "username": "ghost"})


class UserModelTests(unittest.TestCase):

    def test_update_needs_at_least_one_field(self):
        for blank in ({}, {"first_name": "", "email": "   "}):
            with self.subTest(fields=blank), self.assertRaises(ValidationError):
                UserUpdate(current_password="OldPassword1", **blank)

    def test_update_requires_current_password(self):
        with self.assertRaises(ValidationError):
            UserUpdate(first_name="Josh")

    def test_username_length_limits(self):
        base = {"first_name": "Joshua", "last_name": "Bolduin", "email": "zoomer123@abv.bg",
                "password": "StrongPassword123!"}

        for username in ("ab", "a" * 16):
            with self.subTest(username=username):
                UserIn(username=username, **base)

        for username in ("a", "a" * 17):
            with self.subTest(username=username), self.assertRaises(ValidationError):
                UserIn(username=username, **base)


if __name__ == "__main__":
    unittest.main()