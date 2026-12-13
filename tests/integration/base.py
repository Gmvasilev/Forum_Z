"""Shared setup for the end-to-end API tests.

The tests send real HTTP requests through FastAPI's TestClient and the app writes to a real MariaDB.
They never touch the dev database: a separate one (forum_z_test_db, or FORUM_Z_TEST_DB) is rebuilt from
build_sql/db_build_script.sql once per test run, and emptied before every test.
"""

import os
import unittest
from pathlib import Path

import mariadb
from fastapi.testclient import TestClient

from config import settings

TEST_DB_NAME = os.environ.get("FORUM_Z_TEST_DB", "forum_z_test_db")
SOURCE_DB_NAME = "forum_z_db"  # the name hard-coded in the build script
BUILD_SCRIPT = Path(__file__).resolve().parents[2] / "build_sql" / "db_build_script.sql"

PASSWORD = "Password123!"

# Lookup tables the app expects to be filled; everything else is emptied between tests.
LOOKUP_TABLES = ("user_roles", "topic_categories")
DATA_TABLES = ("reactions", "topics_invited_users", "refresh_tokens", "replies", "topics", "users")

GENERAL_CATEGORY = 1
ISSUES_CATEGORY = 2

if TEST_DB_NAME == SOURCE_DB_NAME or "test" not in TEST_DB_NAME.lower():
    raise RuntimeError(f"Refusing to run integration tests against '{TEST_DB_NAME}': use a *test* database.")

# Point the app at the test database. data.database reads settings on every connection,
# so this must happen before any request, not necessarily before the import.
settings.db_name = TEST_DB_NAME


def _server_connection(database: str | None = None) -> mariadb.Connection:
    return mariadb.connect(
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
        database=database,
        autocommit=True,
    )


def _split_sql_script(script: str) -> list[str]:
    """Split a dump into statements, honouring the DELIMITER lines used around triggers."""
    statements, buffer, delimiter = [], [], ";"

    for line in script.splitlines():
        stripped = line.strip()

        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1]
            continue
        if not buffer and (not stripped or stripped.startswith("--")):
            continue

        buffer.append(line)
        if stripped.endswith(delimiter):
            statement = "\n".join(buffer).rstrip()[: -len(delimiter)].strip()
            # The connector manages the client charset itself and rejects SET NAMES utf8 (utf8mb3).
            if statement and "SET NAMES" not in statement and "CHARACTER_SET_CLIENT" not in statement:
                statements.append(statement)
            buffer = []

    return statements


_database_ready = False


def build_test_database() -> None:
    """Drop and recreate the test database from the build script (once per process)."""
    global _database_ready
    if _database_ready:
        return

    script = BUILD_SCRIPT.read_text(encoding="utf-8").replace(SOURCE_DB_NAME, TEST_DB_NAME)

    with _server_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(f"DROP DATABASE IF EXISTS `{TEST_DB_NAME}`")
        for statement in _split_sql_script(script):
            cursor.execute(statement)

        cursor.execute(f"USE `{TEST_DB_NAME}`")
        cursor.execute("INSERT INTO user_roles (user_role_id, user_role) VALUES (1, 'admin'), (2, 'user')")
        cursor.execute(
            "INSERT INTO topic_categories (category_id, category_name) VALUES (?, 'General Discussion'), (?, 'Issues')",
            (GENERAL_CATEGORY, ISSUES_CATEGORY),
        )

    _database_ready = True


def clear_data_tables() -> None:
    with _server_connection(TEST_DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in DATA_TABLES:
            cursor.execute(f"TRUNCATE TABLE `{table}`")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")


class ApiIntegrationTestCase(unittest.TestCase):
    """Each test starts with empty data tables. `self.guest` is a client with no cookies;
    `self.client_for(username)` returns a client logged in as that user."""

    @classmethod
    def setUpClass(cls):
        build_test_database()

        from main import app  # imported late so the settings change above is in place
        cls.app = app

    def setUp(self):
        clear_data_tables()
        self.guest = self.new_client()

    # ----- HTTP helpers -----

    def new_client(self) -> TestClient:
        client = TestClient(self.app)
        self.addCleanup(client.close)
        return client

    def register(self, username: str, password: str = PASSWORD, **overrides) -> int:
        body = {
            "first_name": "Test",
            "last_name": "User",
            "username": username,
            "email": f"{username}@example.com",
            "password": password,
            **overrides,
        }
        response = self.new_client().post("/api/users", json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()["user_id"]

    def login(self, client: TestClient, username: str, password: str = PASSWORD):
        return client.post("/api/sessions", json={"username": username, "password": password})

    def client_for(self, username: str, password: str = PASSWORD) -> TestClient:
        client = self.new_client()
        response = self.login(client, username, password)
        self.assertEqual(response.status_code, 201, response.text)
        return client

    def create_user(self, username: str, role: str = "user") -> tuple[int, TestClient]:
        """Register, optionally promote, then log in (so the token carries the role)."""
        user_id = self.register(username)
        if role == "admin":
            self.db_execute(
                "UPDATE users SET user_role_id = (SELECT user_role_id FROM user_roles WHERE user_role = 'admin') "
                "WHERE user_id = ?",
                (user_id,),
            )
        return user_id, self.client_for(username)

    def create_topic(self, client: TestClient, is_private: bool = False, **overrides) -> int:
        body = {
            "title": "A topic about games",
            "content": "Long enough content to pass the topic content check.",
            "is_private": is_private,
            "category_id": GENERAL_CATEGORY,
            **overrides,
        }
        response = client.post("/api/topics", json=body)
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["topic_id"]

    def create_reply(self, client: TestClient, topic_id: int, content: str = "A reply to the topic") -> int:
        response = client.post(f"/api/topics/{topic_id}/replies", json={"content": content})
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["reply_id"]

    # ----- Direct DB access, to check what the requests really stored -----

    def db_rows(self, sql: str, params: tuple = ()) -> list[tuple]:
        with _server_connection(TEST_DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            return cursor.fetchall()

    def db_one(self, sql: str, params: tuple = ()) -> tuple | None:
        rows = self.db_rows(sql, params)
        return rows[0] if rows else None

    def db_value(self, sql: str, params: tuple = ()):
        row = self.db_one(sql, params)
        return row[0] if row else None

    def db_execute(self, sql: str, params: tuple = ()) -> None:
        with _server_connection(TEST_DB_NAME) as conn:
            conn.cursor().execute(sql, params)

    def db_count(self, table: str, where: str = "1", params: tuple = ()) -> int:
        return self.db_value(f"SELECT COUNT(*) FROM `{table}` WHERE {where}", params)
