from data.database import delete_query, read_query, update_query, insert_query


_INVITATION_COLUMNS = """i.topic_id, u.user_id, u.username, i.is_accepted, i.answered_at"""


def get_topic_invitations(topic_id: int, limit: int, offset: int) -> list[tuple]:
    return read_query(
        f"""
        SELECT {_INVITATION_COLUMNS}
        FROM topics_invited_users i
        JOIN users u ON u.user_id = i.user_id
        WHERE topic_id = ? 
        ORDER BY u.username
        LIMIT ? OFFSET ?
        """,
        (topic_id,limit,offset))


def count_for_topic(topic_id: int) -> int:
    return read_query(
        "SELECT COUNT(*) FROM topics_invited_users WHERE topic_id = ?",
        (topic_id,),
    )[0][0]


def get_invitation(topic_id: int, user_id: int) -> tuple | None:
    rows = read_query(
        f"""
        SELECT {_INVITATION_COLUMNS}
        FROM topics_invited_users i
        JOIN users u ON u.user_id = i.user_id
        WHERE i.topic_id = ? AND i.user_id = ?
        """,
        (topic_id, user_id)
    )

    return rows[0] if rows else None


def create_invitation(topic_id: int, user_id: int) -> None:
    insert_query(
        "INSERT INTO topics_invited_users (topic_id, user_id) VALUES(?, ?)",
        (topic_id,user_id)
    )


def reset_to_pending(topic_id: int, user_id: int) -> bool:
    return update_query(
        """
        UPDATE topics_invited_users
        SET is_accepted = 0, answered_at = NULL
        WHERE topic_id = ? and user_id = ?
        """,
        (topic_id, user_id)
    )


def set_answer(topic_id: int, user_id: int, accepted: bool) -> bool:
    return update_query(
        """
        UPDATE topics_invited_users 
        SET is_accepted = ?, answered_at = NOW()
        WHERE topic_id = ? AND user_id = ?
        """,
        (int(accepted), topic_id, user_id)
    )


def delete_invitation(topic_id: int, user_id: int) -> bool:
    return delete_query(
        """DELETE FROM topics_invited_users WHERE topic_id = ? and user_id = ?""",
        (topic_id,user_id)
    )


def get_my_invitations(user_id: int, limit: int, offset: int) -> list[tuple]:
    return read_query(
        """
        SELECT t.topic_id, t.title, u.user_id, u.username
        FROM topics_invited_users i
        JOIN topics t ON t.topic_id = i.topic_id
        JOIN users u ON u.user_id = t.author_id
        WHERE i.user_id = ? AND i.is_accepted = 0 AND i.answered_at IS NULL
        ORDER BY i.topic_id DESC
        LIMIT ? OFFSET ?
        """,
        (user_id, limit, offset)
    )


def count_my_invitations(user_id: int) -> int:
    return read_query(
        """
        SELECT COUNT(*) FROM topics_invited_users
        WHERE user_id = ? AND is_accepted = 0 AND answered_at IS NULL
        """,
        (user_id,),
    )[0][0]