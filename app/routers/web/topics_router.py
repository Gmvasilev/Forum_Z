from fastapi import APIRouter, Depends, Request, Response

from models.topic import TopicDetail
from routers.web.web_helpers import render, require_web_auth
from services import reactions_service, replies_service, topics_service, users_service


topics_router = APIRouter(prefix="/topics", tags=["Web: Topics"], include_in_schema=False)


def _topic_view(topic: TopicDetail, me: dict) -> dict:
    """Which buttons the page shows. The API enforces the same rules (topics_service, replies_service,
    reactions_service); this only hides what would be refused."""
    is_author = me["user_id"] == topic.author.user_id
    is_admin = me["role"] == "admin"
    blocked = me["is_blocked"]

    return {
        "user_id": me["user_id"],
        "is_author": is_author,
        "is_admin": is_admin,
        "is_blocked": blocked,
        "can_reply": not blocked and not topic.is_locked,
        "can_edit_replies": not blocked,                  # own replies only, still allowed when locked
        "can_delete_any_reply": is_admin,
        "can_react": not topic.is_locked,                 # never on your own reply
        "can_modify_topic": is_author and not blocked,    # edit, visibility, best reply
        "can_delete_topic": is_author or is_admin,
        "can_lock": is_admin,
    }


@topics_router.get("/{topic_id}")
def topic_page(topic_id: int, request: Request, response: Response, user: dict = Depends(require_web_auth)):
    topic = topics_service.get_topic(topic_id, user)            # 404 when missing or private and hidden
    replies = replies_service.get_replies(topic_id, user)
    my_reactions = reactions_service.get_my_reactions(topic_id, user)
    me = users_service.load_user(user)                           # fresh role / blocked flag

    numbered = [(index + 2, reply) for index, reply in enumerate(replies)]   # the opening post is #1
    best = next(((n, r) for n, r in numbered if r.reply_id == topic.best_reply_id), None)

    return render(
        request, response, "topics/detail.html", user=user,
        nav="board",
        topic=topic,
        replies=numbered,
        best=best,
        my_reactions={reply_id: reaction.value for reply_id, reaction in my_reactions.items()},
        view=_topic_view(topic, me),
    )
