"""Shared pieces for the server-rendered (Jinja) pages.

Web routers call services directly (never our own /api over HTTP) and render a template with `render`.
Clickable parts that shouldn't reload the page live in app/static/js and call /api with fetch.
"""

from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, Request, Response
from fastapi.templating import Jinja2Templates

from exceptions.app_errors import AuthenticationError, AuthorizationError, WebRedirect
from routers.router_helpers import authenticate
from routers.web.icons import icon
from models.invitation import InvitationListQuery
from services import invitations_service, users_service


TEMPLATES_DIR = Path(__file__).resolve().parents[2] / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)


# There is no categories endpoint: the ids come from build_sql/db_seed_script.sql
CATEGORIES = [
    {"category_id": 1, "category_name": "General Discussion", "description": "Anything about the game"},
    {"category_id": 2, "category_name": "Issues", "description": "Bugs, crashes and problems"},
]


# ----------------------------------------------------------------------------------------------------------------------
# Template filters
# ----------------------------------------------------------------------------------------------------------------------


def time_ago(value: datetime | None) -> str:
    """'just now', '15m ago', '5h ago', '3d ago', then the date. DB timestamps are naive UTC."""
    if value is None:
        return ""

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    seconds = int((datetime.now(timezone.utc) - value).total_seconds())

    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    if seconds < 30 * 86400:
        return f"{seconds // 86400}d ago"

    return value.strftime("%d %b %Y")


def thousands(value: int) -> str:
    """2897 -> '2,897'"""
    return f"{value:,}"


def initials(username: str | None) -> str:
    """Avatar text: the first two letters of the username."""
    return (username or "?")[:2]


templates.env.filters["ago"] = time_ago
templates.env.filters["thousands"] = thousands
templates.env.filters["initials"] = initials
templates.env.globals["icon"] = icon


# ----------------------------------------------------------------------------------------------------------------------
# Dependencies (the web versions of require_auth / require_guest / require_admin)
# ----------------------------------------------------------------------------------------------------------------------


def optional_user(user: dict | None = Depends(authenticate)) -> dict | None:
    """Pages anyone can open (top users, error page)."""
    return user


def require_web_auth(user: dict | None = Depends(authenticate)) -> dict:
    """Guests are sent to /login (the global handler turns AuthenticationError into a redirect for web pages)."""
    if user is None:
        raise AuthenticationError("Authentication required.")

    return user


def require_web_guest(user: dict | None = Depends(authenticate)) -> None:
    """Logged-in users opening /login or /register are sent to the board."""
    if user is not None:
        raise WebRedirect("/")


def require_web_admin(user: dict = Depends(require_web_auth)) -> dict:
    if user.get("role") != "admin":
        raise AuthorizationError("Admin access required.")

    return user


# ----------------------------------------------------------------------------------------------------------------------
# Rendering
# ----------------------------------------------------------------------------------------------------------------------


def header_context(user: dict | None) -> dict:
    """What the shared header needs: the account (fresh from the DB, for the email, role and blocked flag)
    and the pending invitations badge."""
    if user is None:
        return {"current_user": None, "invitation_count": 0}

    return {
        "current_user": users_service.get_user_fullinfo(user),
        "invitation_count": invitations_service.get_my_invitations(user, InvitationListQuery(limit=1)).total,
    }


def render(
    request: Request,
    response: Response,
    template: str,
    user: dict | None = None,
    status_code: int = 200,
    **context,
):
    """Render a page with the shared header context.

    `response` is the one FastAPI gives the dependencies: `authenticate` sets a refreshed access_token
    cookie on it. FastAPI drops those headers when the endpoint returns its own Response, so they are
    copied onto the page here.
    """
    page = templates.TemplateResponse(
        request,
        template,
        {**header_context(user), **context},
        status_code=status_code,
    )

    for key, value in response.headers.raw:
        if key == b"set-cookie":
            page.headers.raw.append((key, value))

    return page


# ----------------------------------------------------------------------------------------------------------------------
# Error page (404 / 403 / 503 / anything else), rendered by the global handlers for non-/api requests
# ----------------------------------------------------------------------------------------------------------------------


def _error_content(status_code: int, message: str, path: str) -> dict:
    if status_code == 404:
        if path.startswith("/topics/"):
            return {
                "icon": "search",
                "title": "We couldn't find that topic",
                "text": "It may have been deleted, or it's a private topic you haven't been invited to.",
            }
        return {
            "icon": "compass",
            "title": "We couldn't find that page",
            "text": "Check the address, or head back to the board.",
        }

    if status_code == 403:
        return {"icon": "lock", "title": "You don't have permission to do that", "text": message}

    if status_code == 503:
        return {
            "icon": "database",
            "title": "Forum Z is temporarily unavailable",
            "text": "We can't reach the database right now. Your data is safe. Try again in a moment.",
            "down": True,
        }

    return {"icon": "alert", "title": "Something went wrong", "text": message or "Please try again in a moment."}


def _error_header_context(request: Request) -> dict:
    """The header for the error page. When the database itself is the problem, fall back to the token's claims."""
    try:
        user = authenticate(request, Response())
    except Exception:
        return header_context(None)

    if user is None:
        return header_context(None)

    try:
        return header_context(user)
    except Exception:
        return {
            "current_user": {"username": user.get("username"), "email": "", "role": user.get("role"), "is_blocked": False},
            "invitation_count": 0,
        }


def render_error(request: Request, status_code: int, message: str = ""):
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            **_error_header_context(request),
            "status_code": status_code,
            "error": _error_content(status_code, message, request.url.path),
        },
        status_code=status_code,
    )
