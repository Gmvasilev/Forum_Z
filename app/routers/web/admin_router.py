from fastapi import APIRouter, Depends, Request, Response

from routers.web.web_helpers import render, require_web_admin
from services import users_service


admin_router = APIRouter(prefix="/admin", tags=["Web: Admin"], include_in_schema=False)

# The segmented control picks which UserSearchQuery field the search box fills
SEARCH_FIELDS = {
    "username": "Username",
    "email": "Email",
    "first_name": "First name",
    "last_name": "Last name",
}


@admin_router.get("/users")
def admin_users_page(
    request: Request,
    response: Response,
    q: str = "",
    field: str = "username",
    user: dict = Depends(require_web_admin),
):
    """Role and block changes call /api/users/{username}/role and /access with fetch (static/js/admin_users.js)."""
    if field not in SEARCH_FIELDS:
        field = "username"
    q = q.strip()[:254]

    users = users_service.get_all_users({field: q} if q else {})

    return render(
        request, response, "admin/users.html", user=user,
        nav="admin",
        users=users,
        blocked_count=sum(1 for u in users if u.is_blocked),
        q=q,
        field=field,
        search_fields=SEARCH_FIELDS,
        me_id=user["user_id"],
    )
