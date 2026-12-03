from data.database import (
    read_query,
    insert_query,
    update_query,
    delete_query,
    start_transaction
)
from models.topic import StoredTopic, TopicListQuery


def get_all(query: TopicListQuery, user_id: int) -> list[tuple]:
    sql =   '''SELECT t.topic_id,
                  t.title, 
                  t.is_locked, 
                  t.is_private, 
                  t.created_at, 
                  t.author_id, 
                  u.username, 
                  c.category_id, 
                  c.category_name,
                  (
                    SELECT COUNT(*)
                    FROM replies r
                    WHERE r.topic_id = t.topic_id
                  ) AS reply_count
            FROM topics t
            INNER JOIN users u ON t.author_id = u.user_id
            INNER JOIN topic_categories c ON t.category_id = c.category_id
            WHERE
                (
                t.is_private = FALSE
                OR t.author_id = ?
                OR EXISTS (
                           SELECT 1 
                           FROM topics_invited_users ti
                           WHERE ti.topic_id = t.topic_id
                           AND ti.user_id = ?
                           AND ti.is_accepted = TRUE
                           )
                )
                
                AND (? IS NULL OR t.category_id = ?)
                AND (? IS NULL OR t.title LIKE ?)
            ORDER BY t.created_at, reply_count
            LIMIT ? OFFSET ?;
            '''

    search = query.search.strip() if query.search else None
    search_pattern = f"%{search}%" if search else None

    params = (
        user_id,
        user_id,
        query.category_id,
        query.category_id,
        search,
        search_pattern,
        query.limit,
        query.offset
    )

    return read_query(sql, params)


def count_all(query: TopicListQuery, user_id: int) -> int:
    sql = '''SELECT COUNT(*)
             FROM topics t
             WHERE 
                  (
                   t.is_private = FALSE
                   OR t.author_id = ?
                   OR EXISTS(
                            SELECT 1 
                            FROM topics_invited_users ti
                            WHERE ti.topic_id = t.topic_id
                            AND ti.user_id = ?
                            AND ti.is_accepted = TRUE
                            )
                   )
                   AND (? IS NULL OR t.category_id = ?)
                   AND (? IS NULL OR t.title LIKE ?);
             '''
    search = query.search.strip() if query.search else None
    search_pattern = f"%{search}%" if search else None

    params = (
        user_id,
        user_id,
        query.category_id,
        query.category_id,
        search,
        search_pattern
    )

    rows = read_query(sql, params)

    return rows[0][0] if rows else 0


def get_by_id(topic_id):
    rows = read_query(
        '''SELECT topic_id,
                  title,
                  content,
                  is_locked,
                  is_private,
                  author_id,
                  category_id,
                  best_reply_id,
                  created_at
            FROM topics 
            WHERE topic_id = ?
        ''',
        (topic_id,)
    )

    return rows[0] if rows else None


def check_category_exists(category_id: int) -> bool:
    sql = '''SELECT COUNT(*)
             FROM categories c
             WHERE c.category_id = ?'''
    params = (category_id,)
    rows = read_query(sql, params)

    return bool(rows[0][0]) if rows else False


def create_topic(title, content, is_private, user_id, category_id):
    pass


def update_topic(topic_id: int, changes: dict) -> bool:
    pass


def delete_topic(topic_id: int) -> bool:
    return delete_query('''DELETE FROM topics WHERE topic_id = ?''', (topic_id,))


def get_detail(topic_id: int) -> tuple:
    pass


def is_accepted_invitee(topic_id: int, user_id: int) -> bool:
    rows = read_query('''SELECT is_accepted 
                             FROM topics_invited_users 
                             WHERE topic_id = ? 
                             AND user_id = ?''',
                      (topic_id, user_id))

    return bool(rows and rows[0][0])


#TODO Finish create_topic, update_topic, get_detail and future functions.


def count_topics() -> int:
    return read_query(
        """
        SELECT
            COUNT(*)
        FROM
            topics
        """
    )[0][0]