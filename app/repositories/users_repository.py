from data.database import (
    exists_query,
    read_query,
    insert_query,
    update_query,
    start_transaction
)

from typing import Any
DEFAULT_USER_ROLE = "user"


def insert(user_data: dict[str, Any]):
    """
    Register a new user and their refresh token atomically.
    user_data keys: first_name, last_name, username, email, password(hash)
    """
    
    with start_transaction() as connection:
        
        # 1. Insert User
        generated_user_id = insert_query(
            """
            INSERT INTO 
                users(
                    first_name,
                    last_name,
                    username,
                    email,
                    password_hash,
                    user_role_id
                )
            VALUES
                (?,?,?,?,?,
                    (SELECT user_role_id FROM user_roles WHERE user_role = ?)
                )
            """, 
            (
                user_data["first_name"],
                user_data["last_name"],
                user_data["username"],
                user_data["email"],
                user_data["password"],
                DEFAULT_USER_ROLE
            ),
            connection
        )
        
        # 2. Insert refresh token 
        insert_query(
            """
            INSERT INTO
                refresh_tokens(
                    user_id
                )
            VALUES
                (?)
            """,
            (generated_user_id, ),
            connection
        )
 
    return generated_user_id


def is_user_data_taken(username: str, email: str) -> bool:
    """ Checks user table unique constraints, values already exists ? """
    
    return exists_query(
        """
        SELECT
            1
        FROM
            users
        WHERE
            username = ?
            OR email = ?
        """,
        (username, email)
    )

def get_user_by_username(username: str) -> tuple:
    """Returns (user_id, username, password_hash, user_role)\n
        or None if NOT found or deactivated."""
    
    user_row = read_query(
        """
        SELECT
            u.user_id,
            u.username,
            u.password_hash,
            u_r.user_role
        FROM
            users u
        JOIN
            user_roles u_r on u.user_role_id = u_r.user_role_id
        WHERE username = ?
        AND is_deactivated = FALSE
        """, 
        (username, )
    )
    
    if not user_row or not user_row[0]: # No result
        return None
    
    return user_row[0]


def get_user_full_by_username(username: str) -> tuple | None:
    """
    Search user by username.\n
    Returns (user_id, first_name, last_name, email, user_role, created_at, is_blocked, is_confirmed)\n
    Or returns None if not found\n
    """
    result = read_query(
        """
        SELECT
            u.user_id,
            u.first_name,
            u.last_name,
            u.username,
            u.email,
            u_r.user_role,
            u.created_at,
            u.is_blocked,
            u.is_confirmed
        FROM
            users u
        JOIN user_roles u_r
            ON u.user_role_id = u_r.user_role_id
        WHERE
            username = ?
        """,
        (username, )
    )
    
    return result[0] if result else None


def get_status(user_id: int) -> tuple | None:
    """Returns (user_role: str, is_blocked: bool)"""
    
    result = read_query(
        """
        SELECT
            u_r.user_role,
            u.is_blocked
        FROM 
            users u
        JOIN user_roles u_r ON u.user_role_id = u_r.user_role_id
        WHERE 
            u.user_id = ?
        AND
            u.is_deactivated = FALSE
        """,
        (user_id,)
    )

    return result[0] if result else None



def count_active_users() -> int:
    """Returns count of actuall users.
    Soft deleted users are skipped."""
    return read_query(
        """
        SELECT
            COUNT(*) 
        FROM
            users
        WHERE 
            is_deactivated = FALSE;
        """
    )[0][0]
    
    
def get_user_leaderboard_data() -> list[tuple]:
    """Returns list of all users including(user_id, username, likes,dislikes)"""
    
    result = read_query(
        """
        SELECT
            u.user_id,
            u.username,
            COUNT(CASE WHEN r.reaction = 1 THEN 1 END) AS likes,
            COUNT(CASE WHEN r.reaction = 0 THEN 1 END) AS dislikes
        FROM users u
        JOIN replies rep
            ON rep.author_id = u.user_id
        JOIN reactions r
           ON r.reply_id = rep.reply_id
        WHERE u.is_deactivated = 0
        GROUP BY
            u.user_id,
            u.first_name,
            u.last_name,
            u.username;
        """
    )
    
    return result



def update_user_by_username(username: str, changes: dict):
    """
    Param[1]: changes-  dict keys should be actual database columns names from users.
    """
    
    
    if not changes:
        return False
    
    set_parts = []
    params = []
    
    for column, value in changes.items():
        set_parts.append(f"{column} = ?")
        params.append(value)
        
    params.append(username)

    set_clause = ", ".join(set_parts)
    
    return update_query(
        f"""
        UPDATE 
            users
        SET 
            {set_clause}
        WHERE 
            username = ?
        """,
        tuple(params)
    )
    
def set_user_is_blocked(username: str, is_blocked: bool):
    return update_query(
        """
        UPDATE
            users
        SET
            is_blocked = ?
        WHERE
            username = ?
        """,
        (is_blocked, username)
    )
    
    
def set_user_role(username: str, role: str):
    return update_query(
        """
        UPDATE
            users
        SET
            user_role_id = (
                SELECT
                    user_role_id
                FROM
                    user_roles
                WHERE
                    user_role = ?
            )
        WHERE
            username = ?
        """,
        (role, username)
    )
        
def deactivate_user(username: str):
    
    return update_query(
        """
        UPDATE
            users
        SET
            is_deactivated = True
        WHERE
            username = ?
        """,
        (username, ) 
    )
    

def search_users(search_data: dict):
    where_parts = []   
    params = []
    
    for column, value in search_data.items():
        where_parts.append(f"{column} LIKE ?")
        params.append(f"%{value}%")
            
    where_clause =  f"WHERE is_deactivated = FALSE {'AND ' if where_parts else ""}{' AND '.join(where_parts) }"

    return read_query(
        f"""
        SELECT
            u.user_id,
            u.first_name,
            u.last_name,
            u.username,
            u.email,
            u_r.user_role,
            u.created_at,
            u.is_blocked,
            u.is_confirmed
        FROM
            users u
        JOIN
            user_roles u_r
            ON u.user_role_id = u_r.user_role_id
        {where_clause}
        """,
        tuple(params)
    )