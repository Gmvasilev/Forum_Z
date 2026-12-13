from data.database import (
    read_query,
    insert_query,
    update_query,
    delete_query,
    start_transaction
)
from models.topic import TopicListQuery, SortOrder, TopicSortBy

# -----------------------------------------------------------------------------------------------------------------------
# Fixed SQL fragments for building consistent queries.
# -----------------------------------------------------------------------------------------------------------------------


_LIST_COLUMNS = """
    t.topic_id, t.title, t.is_locked, t.is_private, t.created_at,
    u.user_id, u.username, c.category_id, c.category_name,
    (SELECT COUNT(*) FROM replies r WHERE r.topic_id = t.topic_id) AS reply_count
"""
_DETAIL_COLUMNS = _LIST_COLUMNS + ", t.content, t.best_reply_id"

_JOINS = """
    FROM topics t
    JOIN users u ON u.user_id = t.author_id
    JOIN topic_categories c ON c.category_id = t.category_id
"""

_SORT_COLUMNS = {
    TopicSortBy.CREATED_AT: "t.created_at",
    TopicSortBy.REPLY_COUNT: "reply_count",
}
_SORT_DIRECTIONS = {
    SortOrder.ASC: "ASC",
    SortOrder.DESC: "DESC",
}

_UPDATABLE_COLUMNS = ("title", "content", "category_id")

#-----------------------------------------------------------------------------------------------------------------------
# Reads
#-----------------------------------------------------------------------------------------------------------------------

def get_all_by_author(author_id: int):    

    return read_query(
        """
        SELECT
            title,
            content
        FROM
            topics
        WHERE
            author_id = ?
        """,
        (author_id,)
    )
    
    
    
    

def get_all(query: TopicListQuery, user_id: int | None, is_admin: bool) -> tuple[list[tuple], int]:

    where, params = _build_where(query, user_id, is_admin)


    order_by = (f"ORDER BY {_SORT_COLUMNS[query.sort_by]} {_SORT_DIRECTIONS[query.sort_order]},"
                "t.topic_id DESC")

    rows = read_query(f"SELECT {_LIST_COLUMNS} {_JOINS} {where} {order_by} LIMIT ? OFFSET ?",
                      (*params, query.limit, query.offset),
                      )

    total = read_query(f"SELECT COUNT(*) FROM topics t {where}",
                       tuple(params))[0][0]

    return rows, int(total)


def get_by_id(topic_id) -> tuple | None:

    rows = read_query("""
    SELECT topic_id, title, content, is_locked, is_private, author_id, 
           category_id, best_reply_id, created_at
    FROM topics
    WHERE topic_id = ?
    """,
    (topic_id,))

    return rows[0] if rows else None


def get_detail(topic_id: int) -> tuple | None:

   rows = read_query(f"SELECT {_DETAIL_COLUMNS} {_JOINS} WHERE t.topic_id = ?",
                     (topic_id,))

   return rows[0] if rows else None


def check_category_exists(category_id: int) -> bool:
    sql = '''SELECT COUNT(*)
             FROM topic_categories t_c
             WHERE t_c.category_id = ?'''
    params = (category_id,)
    rows = read_query(sql, params)

    return bool(rows[0][0]) if rows else False


def is_accepted_invitee(topic_id: int, user_id: int) -> bool:
    """True only for accepted invitations. Pending and declined invitees are ignored."""
    rows = read_query('''SELECT is_accepted 
                             FROM topics_invited_users 
                             WHERE topic_id = ? 
                             AND user_id = ?''',
                      (topic_id, user_id))

    return bool(rows and rows[0][0])


def count_topics() -> int:
    return read_query(
        """
        SELECT
            COUNT(*)
        FROM
            topics
        """
    )[0][0]

#-----------------------------------------------------------------------------------------------------------------------
# Writes
#-----------------------------------------------------------------------------------------------------------------------


def create_topic(title: str, content: str, is_private: bool, author_id: int, category_id: int) -> int:
    """Inserts a new topic into the topics table and returns its id."""
    return insert_query(
        '''INSERT INTO topics (title, content, is_private, author_id, category_id)
               VALUES (?, ?, ?, ?, ?)
            ''',
        (title, content, is_private, author_id, category_id),
        )


def update_topic(topic_id: int, changes: dict) -> bool:
    """Updates only the given columns of a topic. `changes` maps column names to new values,
       for example {"title": "New title"}. Returns True if a row was changed. MariaDB can report zero affected rows
       when the new values equal the stored ones, so callers must not read False as "not found".
    """
    if not changes:
        return False

    unknown = set(changes) - set(_UPDATABLE_COLUMNS)
    if unknown:
        raise ValueError(f"These columns cannot be updated: {', '.join(sorted(unknown))}")

    # Follows the whitelist order so the same columns always give the same SQL text.
    columns = [column for column in _UPDATABLE_COLUMNS if column in changes]
    set_clause = ", ".join(f"{column} = ?" for column in columns)

    return update_query(
        f"UPDATE topics SET {set_clause} WHERE topic_id = ?",
        (*(changes[column] for column in columns), topic_id),
    )


def delete_topic(topic_id: int) -> bool:
    with start_transaction() as conn:
        update_query("UPDATE topics SET best_reply_id = NULL WHERE topic_id = ?", (topic_id,), conn)
        return delete_query(f"DELETE FROM topics WHERE topic_id = ?", (topic_id,), conn)


def set_locked(topic_id: int, is_locked: bool) -> bool:
    return update_query(
        '''UPDATE topics SET is_locked = ? WHERE topic_id = ?''',
        (int(is_locked), topic_id),
    )


def set_is_private(topic_id: int, is_private: bool) -> bool:
    return update_query(
        '''UPDATE topics SET is_private = ? WHERE topic_id = ?''',
        (int(is_private), topic_id),
    )


def set_best_reply(topic_id: int, reply_id: int | None) -> bool:
    """Pass None to clear the best reply"""
    return update_query(
        '''UPDATE topics SET best_reply_id = ? WHERE topic_id = ?''',
        (reply_id, topic_id),
    )

#-----------------------------------------------------------------------------------------------------------------------
# Filter and sql build functions
#-----------------------------------------------------------------------------------------------------------------------

def _visibility_filter(user_id: int | None, is_admin: bool) -> tuple[str, list]:
    """Public topics are visible to everyone, private ones are visible to author, invited users that have accepted the
    invitation and admins."""
    if is_admin:
        return '', []
    if user_id is None:
        return 't.is_private = 0', []

    return (
        """(t.is_private = 0
            OR t.author_id = ?
            OR EXISTS (SELECT 1 FROM topics_invited_users i
            WHERE i.topic_id = t.topic_id AND i.user_id = ? AND i.is_accepted = 1)
            )""",
        [user_id, user_id]
    )


def _escape_like(text: str) -> str:
    """Makes % and _ ordinary characters in a LIKE pattern. '!' is the escape character"""
    return text.replace("!", "!!").replace("%", "!%").replace("_", "!_")


def _build_where(query: TopicListQuery, user_id: int | None, is_admin: bool) -> tuple[str, list]:
    """Builds WHERE clauses used to filter the topics table and returns them along with their parameters."""
    conditions: list[str] = []
    params: list = []

    visibility_sql, visibility_params = _visibility_filter(user_id, is_admin)
    if visibility_sql:
        conditions.append(visibility_sql)
        params.extend(visibility_params)

    if query.category_id is not None:
        conditions.append('t.category_id = ?')
        params.append(query.category_id)

    if query.search:
        #Title and content only.
        pattern = f"%{_escape_like(query.search)}%"
        conditions.append("(t.title LIKE ? ESCAPE '!' OR t.content LIKE ? ESCAPE '!')")
        params.extend([pattern, pattern])

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ''

    return where, params

