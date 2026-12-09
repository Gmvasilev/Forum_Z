from data.database import (
    read_query,
    update_query,
)

from datetime import datetime


def grant_user_refresh_token(user_id: int, refresh_token_hash: str, expiration: datetime) -> bool:
    """Returns wheter token singleton associated with user_id was found and updated."""
    
    return update_query(
        """
        UPDATE
            refresh_tokens
        SET
            token_hash = ?,
            expires_at = ?,
            is_revoked = FALSE
        WHERE
            user_id = ?
        """,
        (refresh_token_hash, expiration, user_id)
    )
    

    
def revoke_user_refresh_token(user_id: int):
    """Returns whether the token(hash) was found and updated."""
    
    return update_query(
        """
        UPDATE
            refresh_tokens
        SET
            is_revoked = TRUE
        WHERE
            user_id = ? 
        """,
        (user_id, )
    )
    
    
def validate_refresh_token(user_id: int, refresh_token_hash: str, current_time: datetime) -> tuple | None:
    """Returns the user(id, username, role) if the token is valid, else None"""
    
    res = read_query(
        """
        SELECT
            u.user_id,
            u.username,
            u_r.user_role
        FROM
            refresh_tokens r_t
        JOIN
            users u ON r_t.user_id = u.user_id
        JOIN
            user_roles u_r ON u.user_role_id = u_r.user_role_id
        WHERE
            u.user_id = ?
        AND r_t.token_hash = ? 
        AND r_t.expires_at > ?
        AND r_t.is_revoked = FALSE
        AND u.is_deactivated = FALSE
        """,
        (user_id, refresh_token_hash, current_time)
    )
    
    return res[0] if res else None
    
    
    
    
#-- Previously used for auth_service.is_user_refresh_token_revoked
# def is_user_refresh_token_revoked(user_id: int):
#     """Returns if the user's refresh_token has is_revoked set to True """
    
#     return exists_query(
#         """
#         SELECT
#             1
#         FROM
#             refresh_tokens
#         WHERE
#             user_id = ?
#             AND is_revoked = TRUE
#         """,
#         (user_id, )
#     )
    
    
    