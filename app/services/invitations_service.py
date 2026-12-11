from exceptions.app_errors import RefferenceNotFoundError, AuthorizationError, InvalidInputError, \
    UniqueConstraintError
from models.invitation import InvitationResponse, MyInvitation, InvitationStatus, InvitationListQuery
from models.topic import TopicDetail, Page
from repositories import users_repository, invitations_repository
from services import topics_service, users_service


def _can_manage(topic: TopicDetail, user: dict | None) -> bool:
    """Any admin, or the topic's author if not blocked."""
    return user is not None and (
        user["role"] == "admin"
        or (user["user_id"] == topic.author.user_id and not user["is_blocked"])
    )


def _ensure_can_manage(topic: TopicDetail, user: dict | None) -> None:
    # The role and the blocked flag come from the database, never from the token.
    if not _can_manage(topic, users_service.load_user(user)):
        raise AuthorizationError("Only the author of the topic or an admin can manage its invitations.")


def get_topic_invitations(topic_id: int, user: dict | None, query: InvitationListQuery) -> Page[InvitationResponse]:
    topic = topics_service.get_topic(topic_id, user)

    _ensure_can_manage(topic, user)

    rows = invitations_repository.get_topic_invitations(topic_id, query.limit, query.offset)
    total = invitations_repository.count_for_topic(topic_id)

    return Page[InvitationResponse](
        items=[InvitationResponse.from_row(row) for row in rows],
        total=total,
        page=query.page,
        limit=query.limit
    )


def invite_user(topic_id: int, user: dict | None, username: str) -> InvitationResponse:
    topic = topics_service.get_topic(topic_id, user)
    _ensure_can_manage(topic, user)

    if not topic.is_private:
        raise InvalidInputError('Invitations are for private topics only.')

    invitee = users_repository.get_user_by_username(username)
    if invitee is None:
        raise RefferenceNotFoundError(f"User {username} does not exist.")
    invitee_id = invitee[0]

    if invitee_id == topic.author.user_id:
        raise InvalidInputError("The author of a topic cannot be invited to it.")

    existing = invitations_repository.get_invitation(topic_id, invitee_id)

    if existing is None:
        invitations_repository.create_invitation(topic_id, invitee_id)
    else:
        status = InvitationStatus.from_db(existing[3], existing[4])
        if status is not InvitationStatus.DECLINED:
            raise UniqueConstraintError(f"'{username}' already has a {status.value} invitation to this topic.")
        invitations_repository.reset_to_pending(topic_id, invitee_id)  # re-inviting a user who declined

    return InvitationResponse.from_row(invitations_repository.get_invitation(topic_id, invitee_id))


def delete_invited_user(topic_id: int, user_id: int, user: dict | None) -> None:
    """user_id is the invited user to remove; user is the one making the request."""
    topic = topics_service.get_topic(topic_id, user)
    _ensure_can_manage(topic, user)

    if not invitations_repository.delete_invitation(topic_id, user_id):
        raise RefferenceNotFoundError("This user is not invited to the topic.")


def answer_invitation(topic_id: int, user: dict | None, status: str) -> InvitationResponse:
    """status is 'accepted' or 'declined' (InvitationAnswerRequest.status)."""
    actor = users_service.load_user(user)
    if actor is None:
        raise AuthorizationError("You need to log-in to answer invitations.")

    row = invitations_repository.get_invitation(topic_id, actor["user_id"])
    if row is None:
        raise RefferenceNotFoundError("You are not invited to this topic.")

    current = InvitationStatus.from_db(row[3], row[4])
    answer = InvitationStatus(status)

    if answer is current:
        return InvitationResponse.from_row(row)  # repeating an answer changes nothing.

    if current is InvitationStatus.DECLINED:
        raise UniqueConstraintError("A declined invitation cannot be accepted. Request a new invitation.")

    invitations_repository.set_answer(topic_id, actor["user_id"], answer is InvitationStatus.ACCEPTED)

    return InvitationResponse.from_row(invitations_repository.get_invitation(topic_id, actor["user_id"]))


def get_my_invitations(user: dict | None, query: InvitationListQuery) -> Page[MyInvitation]:
    rows = invitations_repository.get_my_invitations(user["user_id"], query.limit, query.offset)
    total = invitations_repository.count_my_invitations(user["user_id"])

    return Page[MyInvitation](
        items=[MyInvitation.from_row(row) for row in rows],
        total=total,
        page=query.page,
        limit=query.limit,
    )
