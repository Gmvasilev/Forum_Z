from fastapi import Request, Response, HTTPException, status
from routers.router_helpers import authenticate


def require_api_user(
    request: Request,
    response: Response
) -> dict:
    """Returns user_payload on success, raises HTTP 401 if not authenticated.

    Use this for API endpoints that require a logged-in user.
    API clients (JS/mobile) expect a JSON 401 response, not a redirect.
    """
    user_data = authenticate(request, response)
    if user_data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    return user_data