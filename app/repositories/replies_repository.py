# TODO: reply repository (raw SQL)
#Here is pure sql and return a result from sql cursor as a List of tuples with possiblity of minor modification
from data.database import read_query,insert_query,update_query,delete_query,start_transaction

def get_by_user_id(user_id: int):
    
    return read_query(
        """
        SELECT
            content
        FROM
            replies
        WHERE
            author_id = ?
        """,
        (user_id, )
    )
    

def get_by_topic(topic_id: int):
    return read_query(
        """
        SELECT r.reply_id, r.topic_id, r.author_id,
            u.username,r.content,r.created_at,
            COUNT(CASE WHEN rx.reaction = TRUE THEN 1 END) AS likes,
            COUNT(CASE WHEN rx.reaction = FALSE THEN 1 END) AS dislikes
        FROM replies r 
        JOIN users u ON u.user_id = r.author_id
        LEFT JOIN reactions rx ON rx.reply_id = r.reply_id
        WHERE r.topic_id = ?
        GROUP BY r.reply_id, r.topic_id, r.author_id,
            u.username,r.content,r.created_at
        ORDER BY r.created_at, r.reply_id
        """,
        (topic_id,)

    )

def get_by_id(reply_id: int):
    rows = read_query(
        """
        SELECT r.reply_id, r.topic_id, r.author_id,
            u.username,r.content,r.created_at,
            COUNT(CASE WHEN rx.reaction = TRUE THEN 1 END) AS likes,
            COUNT(CASE WHEN rx.reaction = FALSE THEN 1 END) AS dislikes
        FROM replies r 
        JOIN users u ON u.user_id = r.author_id
        LEFT JOIN reactions rx ON rx.reply_id = r.reply_id
        WHERE r.reply_id = ?
        GROUP BY r.reply_id, r.topic_id, r.author_id,
            u.username,r.content,r.created_at
        """,
        (reply_id,)

    )
    return rows[0] if rows else None

def create_reply(content: str, topic_id: int, author_id: int) -> int:
    return insert_query(
        "INSERT INTO replies (content,topic_id,author_id) VALUES (?,?,?) ",
        (content,topic_id,author_id),
    )

def update_reply(reply_id: int, content: str) -> bool:
    return update_query(
        "UPDATE replies SET content = ? WHERE reply_id =? ",
        (content,reply_id),

    )

def delete_reply(reply_id: int) -> bool:
    # a topic pointing at this reply as its best reply would block the delete (foreign key)
    with start_transaction() as conn:
        update_query(
            "UPDATE topics SET best_reply_id = NULL WHERE best_reply_id = ?",
            (reply_id,),
            conn,
        )
        return delete_query(
            "DELETE FROM replies WHERE reply_id = ?",
            (reply_id,),
            conn,
        )