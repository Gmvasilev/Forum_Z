
from routers.router_helpers import authenticate

from fastapi import status, Depends, HTTPException


def require_auth(user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_401_UNATHORIZED if user is not authenticated.\n
    Or returns the result from authenticate"""
    
    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required."
        )
        
    return user_data
    
    
def require_admin(user_data: dict | None = Depends(require_auth)):
    """ Raises HTTP_403_FORBIDEN if user is not admin.\n
    Or returns the result from authenticate"""
    
    if user_data.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required."
        )
    
    return user_data
    
def require_guest(
    user_data: dict | None = Depends(authenticate)):
    """ Raises HTTP_409_CONFLICT if user is authenticated.\n
    Or returns the result from authenticate"""

    if user_data is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already authenticated"
        )
        
    return user_data