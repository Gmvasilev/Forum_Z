
"""Password hashing and JWT token utilities."""

from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
import jwt.exceptions as jwt_exceptions
import base64
import hashlib
import secrets
from typing import Any

from config import settings
from repositories import users_repository, auth_repository
from exceptions.app_errors import DatabaseValidationError
from exceptions import handled_errors




def login(username: str, password) -> tuple[str, str] | None:
    """ Returns tuple(jwt_token, refresh_token) or None on fail"""
    
    user_data = users_repository.get_user_by_username(username)
    
    if user_data is None:
        return None
    
    user_id, username, password_hash, user_role = user_data
    if not _verify_password(password, password_hash):
        return None
    
    jwt_payload = _generate_jwt_payload(user_id, username, user_role)
    
    jwt_token = create_access_token(jwt_payload) 
    refresh_token = _create_refresh_token()
    
    # save token hash in db
    refresh_token_hash = _hash_refresh_token(refresh_token)
    expires = _generate_utc_based_expiration_date(
        timedelta(seconds=settings.refresh_token_expire_seconds)
    )
    
    auth_repository.grant_user_refresh_token(
        user_id,
        refresh_token_hash,
        expires
    )

    return (jwt_token, refresh_token)


def try_login(username: str, password: str) -> bool:
    """True when the password matches, False when the user doesn't exist.
    Raises DatabaseValidationError (400) on a wrong password."""

    user_data = users_repository.get_user_by_username(username)
    if user_data is None:
        return False

    _, username, password_hash, _ = user_data

    if not _verify_password(password, password_hash):
        raise DatabaseValidationError("Current password is wrong.")

    return True


def validate_refresh_token(user_id: int, refresh_token: str) -> dict | None:
    """Validate refresh token and return user data from the db."""
    
    hashed_refresh_token = _hash_refresh_token(refresh_token)
    current_time = _generate_utc_based_expiration_date(timedelta(0))
    
    res = auth_repository.validate_refresh_token(user_id, hashed_refresh_token, current_time)
    
    if res is None:
        return None
    
    return _generate_jwt_payload(*res)
    
    
    
# #--- User logged in ? ---
# def is_user_logged_out(user_id: int) -> bool:
#     """ Refresh token is_revoked == True => user logged out"""
    # return auth_repository.is_user_refresh_token_revoked(user_id)
# ---? Reconsider whether checking refresh-token revocation is necessary here.
# Logout already clears the authentication cookies, making this check mostly
# relevant only if a stale access token is presented after logout.


#-------------------------------------------------
# -- Password ------------------------------------
#-------------------------------------------------

def hash_password(password: str) -> str:
    """Hash a string password using SHA-256 pre-hashing and bcrypt."""
    
    prepared = _prepare_password(password)
    salt = bcrypt.gensalt() # salt is contained in the hash
    hashed = bcrypt.hashpw(prepared, salt)
    return hashed.decode("utf-8")


def _verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    
    prepared = _prepare_password(plain_password)
    return bcrypt.checkpw(
        prepared, hashed_password.encode("utf-8")
    )


def _prepare_password(password: str) -> bytes:
    """Return a Base64-encoded SHA-256 digest suitable for bcrypt."""
    
    raw_bytes = password.encode("utf-8") # convert password to bytes
    digest = hashlib.sha256(raw_bytes).digest() # generate 256 bits / 8 = 32 raw bytes
    return base64.b64encode(digest) # re-pack by 6 = 44 safe charecters



#------------------------------------------------
# -- JWT token ----------------------------------
#------------------------------------------------

def create_access_token(payload_data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token with the given payload data.\n
    If expires_delta is ommited fallsback to .env - ACCESS_TOKEN_EXPIRE_MINUTES"""
    
    to_encode = payload_data.copy()
    
    if expires_delta is not None:
        expire = _generate_utc_based_expiration_date(expires_delta)
    else:
        expire = _generate_utc_based_expiration_date(
            timedelta(minutes=settings.access_token_expire_minutes)
        )
        
    to_encode.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token.\n
    Raises AccessTokenExpiredError if token expired\n
    Raises InvalidTokenError if token invalid.\n
    Returns tokens payload."""

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
    except jwt_exceptions.ExpiredSignatureError:
        raise handled_errors.AccessTokenExpiredError("JWT access token expired!")
    except jwt_exceptions.InvalidTokenError:
        raise handled_errors.AccessTokenInvalidError("Received JWT is corrupted or forged!")
        
    return payload


def extract_payload_from_expired_token(token: str) -> dict:
    """Extract payload from an EXPIRED JWT access token.\n
    Ignores expiration, but strictly validates the signature and structure.\n
    Raises AccessTokenInvalidError if the token is corrupted or forged.\n
    Returns tokens payload.
    """
    
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False} # skip time check
        )
    except jwt_exceptions.InvalidTokenError:
        raise handled_errors.AccessTokenInvalidError("Received JWT is corrupted or forged!")
    
    return payload
    

def _generate_jwt_payload(user_id: int, username: str, user_role: str) -> dict[str, Any]:
    """Provide a single, discoverable place to define and review JWT claims."""
    
    return {
        "user_id": user_id, 
        "username": username,
        "role": user_role
    }



#------------------------------------------------
# -- Refresh token ------------------------------
#------------------------------------------------

def revoke_refresh_token(user_data: dict) -> bool:
    """Revoke the refresh token for user.

    Returns whether a matching record was found and updated.
    Safe to call even if the token was already revoked or never existed.
    """
    return auth_repository.revoke_user_refresh_token(user_data.get("user_id"))


def _create_refresh_token() -> str:
    """Generate a cryptographically secure random refresh token."""
    
    return secrets.token_urlsafe(32)


def _hash_refresh_token(token: str) -> str:
    """Return the SHA-256 hash used to store and identify refresh tokens."""
    
    return hashlib.sha256(token.encode("utf-8")).hexdigest()



#------------------------------------------------
# -- Tokens Common ------------------------------
#------------------------------------------------

def _generate_utc_based_expiration_date(time: timedelta) -> datetime:
    """ Calculates a future expiration date and time based on the current UTC time.
    time: """
    return datetime.now(timezone.utc) + time


    
    
    





