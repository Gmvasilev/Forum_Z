
from routers.router_helpers import authenticate

from fastapi import Depends
from exceptions.app_errors import AuthenticationError, AuthorizationError
from services import users_service


def require_auth(user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_401_UNATHORIZED if user is not authenticated.\n
    Or returns the result from authenticate"""
    
    if user_data is None:
        raise AuthenticationError("Authentication required.")
        
    return user_data
    
    
def require_admin(user_data: dict | None = Depends(require_auth)):
    """ Raises HTTP_403_FORBIDEN if user is not admin.\n
    Or returns the result from authenticate"""
    
    if user_data.get("role") != "admin":
        raise AuthorizationError("Admin access required.")
    
    return user_data
    
    
def require_guest(
    user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_409_CONFLICT if user is authenticated.\n
    Or returns the result from authenticate"""

    if user_data is not None:
        raise AuthorizationError("You cannot perform this action while logged in.")
        
    return user_data

def require_not_blocked(user_data: dict = Depends(require_auth)):
    """Special user data reload from database for sensitive requests.
    Overwrites token value for role and adds is_blocked.
    Raises HTTP_403_UNATHORIZED if user is blocked.\n"""

    user_data = users_service.load_user(user_data)
    if user_data.get('is_blocked'):
        raise AuthorizationError("User is blocked")
    return user_data