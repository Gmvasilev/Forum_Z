from exceptions.app_errors import AuthorizationError, RefferenceNotFoundError
from models.topic import TopicCreate, TopicDetail, TopicListItem, TopicListQuery, Page, StoredTopic, TopicUpdate
from repositories import topics_repository, users_repository, replies_repository


# ----------------------------------------------------------------------------------------------
#  Policies
# ----------------------------------------------------------------------------------------------


def _is_admin_token(user: dict | None) -> bool:
    """Extracts the role from the token for reading. Role for writing will be handled by _load_user instead."""
    return bool(user) and user['role'] == 'admin'


def _load_user(user: dict | None) -> dict | None:
    if not user:
        return None

    status = users_repository.get_status(user['user_id'])
    if status is None:
        return None

    role, is_blocked, is_deactivated = status
    if is_deactivated:
        return None

    return {
        "user_id": user['user_id'],
        "is_admin": role == 'admin',
        "is_blocked": bool(is_blocked)
    }



def _can_view(topic: StoredTopic, user: dict | None) -> bool:

    if not topic.is_private:
        return True
    if not user:
        return False
    if topic.author_id == user['user_id'] or _is_admin_token(user):
        return True

    return topics_repository.is_accepted_invitee(topic.topic_id, user['user_id'])


def _can_create(user: dict | None) -> bool:
    return user is not None and not user["is_blocked"]


def _can_modify(topic: StoredTopic, user: dict | None) -> bool:
    return (
        user is not None
        and not user["is_blocked"]
        and user['user_id'] == topic.author_id
    )


def _can_delete(topic: StoredTopic, user: dict | None) -> bool:
    """The author or any admin (being blocked still allows you to delete your own topics)."""
    return user is not None and (user['role'] == 'admin' or user['user_id'] == topic.author_id)


def _can_lock(user: dict | None) -> bool:
    return user is not None and user['role'] == 'admin'


# ----------------------------------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------------------------------


def _load_visible(topic_id: int, user: dict | None = None) -> StoredTopic | None:
    """The topic, or None if it is missing or hidden from this user."""
    row = topics_repository.get_by_id(topic_id)
    if row is None:
        return None

    topic = StoredTopic.from_row(row)

    return topic if _can_view(topic, user) else None


def _ensure_category_exists(category_id: int) -> None:
    if not topics_repository.check_category_exists(category_id):
        raise RefferenceNotFoundError('The category does not exist')


def _detail(topic_id: int) -> TopicDetail | None:

    row = topics_repository.get_detail(topic_id)

    return TopicDetail.from_row(row) if row else None


# -----------------------------------------------------------------------------------------------------------------------
# Core services
# -----------------------------------------------------------------------------------------------------------------------


def get_all(query: TopicListQuery, user: dict | None = None) -> Page[TopicListItem]:

    user_id = user['user_id'] if user else None

    rows, total = topics_repository.get_all(query, user_id, _is_admin_token(user))

    return Page[TopicListItem](
        items = [TopicListItem.from_row(row) for row in rows],
        total = total,
        page = query.page,
        limit = query.limit,
    )


def get_topic(topic_id: int, user: dict | None = None) -> TopicDetail | None:

    topic = _load_visible(topic_id, user)
    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")

    return _detail(topic_id)


def create_topic(user: dict | None, data: TopicCreate) -> TopicDetail | None:
    actor = _load_user(user)
    if not _can_create(actor):
        raise AuthorizationError('You do not have permission to create this topic.')

    _ensure_category_exists(data.category_id)

    topic_id = topics_repository.create_topic(
        data.title, data.content,
        data.is_private, user["user_id"],
        data.category_id
    )

    return _detail(topic_id)


def update_topic(topic_id: int, user: dict | None, data: TopicUpdate) -> TopicDetail | bool | None:
    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")

    if not _can_modify(topic, _load_user(user)):
        raise AuthorizationError('You do not have permission to modify this topic.')

    changes = data.model_dump(exclude_none = True)

    if "category_id" in changes:
        _ensure_category_exists(changes['category_id'])

    topics_repository.update_topic(topic_id, changes)

    return _detail(topic_id)


def delete_topic(topic_id: int, user: dict | None) -> bool | None:
    """True when deleted, None when not found, False when not allowed."""
    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")

    if not _can_delete(topic, _load_user(user)):
        raise AuthorizationError('You do not have permission to delete this topic.')

    topics_repository.delete_topic(topic_id)

    return True


def cnt_topics():
    return topics_repository.count_topics()


def lock_topic(topic_id: int, user: dict | None, is_locked: bool) -> TopicDetail | bool | None :

    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")
    if not _can_lock(user):
        raise AuthorizationError('You do not have permission to perform this action.')

    topics_repository.set_locked(topic_id, is_locked)

    return _detail(topic_id)


def set_private(topic_id: int, user: dict | None, is_private: bool) -> TopicDetail | bool | None:

    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")
    if not _can_modify(topic, user):
        raise AuthorizationError("You do not have permission to modify this topic's visibility.")

    topics_repository.set_is_private(topic_id, is_private)

    return _detail(topic_id)


def set_best_reply(topic_id: int, user: dict | None, reply_id: int) -> TopicDetail | bool | None:

    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")
    if not _can_modify(topic, user):
        raise AuthorizationError("You do not have permission to perform this action.")

    reply = replies_repository.get_by_id(reply_id)

    if reply is None or reply[1] != topic_id:
        raise ReferenceError("The reply does not belong to this topic.")

    topics_repository.set_best_reply(topic_id, reply_id)

    return _detail(topic_id)


def clear_best_reply(topic_id: int, user: dict | None) -> bool | None:
    """Returns True when cleared (or set to None), None when not found and False when not allowed."""
    topic = _load_visible(topic_id, user)

    if topic is None:
        raise RefferenceNotFoundError("The topic does not exist")
    if not _can_modify(topic, user):
        raise AuthorizationError("You do not have permission to perform this action.")

    topics_repository.set_best_reply(topic_id, None)
    return True

