from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

from models.topic import PositiveId, StrictInput, UserSummary, Username


class InvitationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"

    @classmethod
    def from_db(cls, is_accepted: int | None, answered_at: datetime | None) -> InvitationStatus:
        """The table only stores two columns, so the three states are derived for them.
        Accepted = (1, date), Declined = (0, date), Pending = (0, NULL)"""

        if is_accepted == 1:
            return cls.ACCEPTED
        if answered_at is not None:
            return cls.DECLINED

        return cls.PENDING


#------- Requests ------------------------------------------------------------------------------------------------------


class TopicInviteRequest(StrictInput):
    username: Username


class InvitationAnswerRequest(StrictInput):
    """Only an answer can be set. 'Pending' is a state the system sets, never the client."""
    status: Literal['accepted', 'declined']


class InvitationListQuery(StrictInput):
    search: str | None = Field(default=None, max_length=128)
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=10, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.limit


#------- Responses -----------------------------------------------------------------------------------------------------


class InvitationResponse(BaseModel):
    """One invited user of a topic, as the author or admin sees it."""
    topic_id: PositiveId
    user: UserSummary
    status: InvitationStatus
    answered_at: datetime | None = None

    @classmethod
    def from_row(cls, row: tuple) -> InvitationResponse:
        return cls(
            topic_id=row[0],
            user=UserSummary(user_id=row[1], username=row[2]),
            status=InvitationStatus.from_db(row[3], row[4]),
            answered_at=row[4]
        )


class MyInvitation(BaseModel):
    """A pending invitation as the user sees it. The invitee cannot yet view the contents of the topic, only its title
    and author."""
    topic_id: PositiveId
    topic_title: str
    author: UserSummary

    @classmethod
    def from_row(cls, row: tuple) -> MyInvitation:
        return cls(
            topic_id=row[0],
            topic_title=row[1],
            author=UserSummary(user_id=row[2], username=row[3]),
        )
