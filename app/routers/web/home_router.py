import math
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request, Response
from pydantic import ValidationError

from exceptions.app_errors import WebRedirect
from models.topic import SortOrder, TopicListQuery, TopicSortBy
from routers.web.web_helpers import render, require_web_auth
from services import topics_service


home_router = APIRouter(tags=["Web: Home"], include_in_schema=False)

PAGE_SIZE = 10

# There is no categories endpoint: the ids come from build_sql/db_seed_script.sql
CATEGORIES = [
    {"category_id": 1, "category_name": "General Discussion"},
    {"category_id": 2, "category_name": "Issues"},
]

_FILTER_KEYS = ("search", "category_id", "sort_by", "page")


def _list_query(request: Request) -> TopicListQuery:
    """Filters from the URL (?search=&category_id=&sort_by=&page=). A bad value is ignored, not a 422 page."""
    accepted: dict = {}
    for key in _FILTER_KEYS:
        value = request.query_params.get(key, "").strip()
        if not value:
            continue
        try:
            TopicListQuery(**accepted, **{key: value})
        except ValidationError:
            continue
        accepted[key] = value

    return TopicListQuery(**accepted, sort_order=SortOrder.DESC, limit=PAGE_SIZE)


def _link(query: TopicListQuery, **changes) -> str:
    """The home URL for these filters, keeping only what differs from the defaults."""
    values = {
        "search": query.search,
        "category_id": query.category_id,
        "sort_by": query.sort_by.value,
        "page": query.page,
    }
    values.update(changes)

    if values["sort_by"] == TopicSortBy.CREATED_AT.value:
        values["sort_by"] = None
    if values["page"] == 1:
        values["page"] = None

    params = {key: value for key, value in values.items() if value not in (None, "")}
    return "/?" + urlencode(params) if params else "/"


def _page_window(current: int, last: int) -> list[int | None]:
    """1 2 3 … 290 / 1 … 49 50 51 … 290. None marks a gap."""
    shown = {1, last, current - 1, current, current + 1}
    if current <= 3:
        shown.update({2, 3})
    if current >= last - 2:
        shown.update({last - 1, last - 2})

    pages: list[int | None] = []
    for number in sorted(n for n in shown if 1 <= n <= last):
        if pages and number - pages[-1] > 1:
            pages.append(None)
        pages.append(number)

    return pages


@home_router.get("/")
def home_page(request: Request, response: Response, user: dict = Depends(require_web_auth)):
    query = _list_query(request)
    result = topics_service.get_all(query, user)

    last_page = max(1, math.ceil(result.total / result.limit))
    if query.page > last_page:
        raise WebRedirect(_link(query, page=last_page))

    return render(
        request, response, "home.html", user=user,
        nav="board",
        show_search=True,
        query=query,
        topics=result.items,
        total=result.total,
        last_page=last_page,
        pages=_page_window(query.page, last_page),
        categories=CATEGORIES,
        link=lambda **changes: _link(query, **changes),
    )
