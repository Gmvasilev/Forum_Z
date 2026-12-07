from datetime import datetime
import re
from typing import Annotated, Literal
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    EmailStr,
    SecretStr,
    AfterValidator,
    model_validator,
    field_validator
)



# ------------------------------------------------------------------------
# -   Internal field validator
# ------------------------------------------------------------------------


def _validate_password_strength(value: SecretStr) -> SecretStr:
    raw = value.get_secret_value()
    if not re.search(r"[A-Z]", raw):
        raise ValueError("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", raw):
        raise ValueError("Password must contain at least one lowercase letter")
    if not re.search(r"\d", raw):
        raise ValueError("Password must contain at least one number")
    return value



# ------------------------------------------------------------------------
# -   Reusable Field Types (Validation & OpenAPI Metadata)  
# ------------------------------------------------------------------------

PositiveId = Annotated[
    int,
    Field(gt=0)
]

FirstName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=32),
    Field(examples=["Joshua"])
]

LastName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=32),
    Field(examples=["Bolduin"])
]

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=16),
    Field(examples=["zoomer123"])
]

Email = Annotated[
    EmailStr,
    Field(min_length=6, max_length=254, examples=["zoomer123@abv.bg"])
]


#--- Stricter validation on creating password
PasswordCreate = Annotated[
    SecretStr,
    Field(min_length=8, max_length=254, examples=["StrongPassword123!"])
    # AfterValidator(_validate_password_strength)
]

#--- Used for comparison with the saved password
PasswordLogin = Annotated[
    SecretStr,
    Field(min_length=8, max_length=254)
]



# ------------------------------------------------------------------------
# -   Pydantic Models
# ------------------------------------------------------------------------


# -- --- --- IN --- --- -- ## -- --- --- IN --- --- -- #
# -- --- --- IN --- --- -- ## -- --- --- IN --- --- -- #
# -- --- --- IN --- --- -- ## -- --- --- IN --- --- -- #


class UserLogin(BaseModel):
    username: Username
    password: PasswordLogin


class UserIn(BaseModel):
    first_name: FirstName
    last_name: LastName
    username: Username
    email: Email
    password: PasswordCreate
    #todo add password_confirm checked in the front end
    
    
class UserUpdate(BaseModel):
    current_password: PasswordLogin
    first_name: FirstName | None = Field(default=None, examples=[""])
    last_name: LastName | None = Field(default=None, examples=[""])
    email: Email | None = Field(default=None, examples=[""])
    new_password: PasswordCreate | None = Field(default=None, examples=[""])
    
    @field_validator(
        "first_name",
        "last_name",
        "email",
        "new_password",
        mode="before"
    )
    @classmethod
    def empty_string_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value
    
    @model_validator(mode="after")
    def at_least_one_field(self):
        if not any((self.first_name, self.last_name, self.email, self.new_password)):
            raise ValueError("At least one field is required to Update.")
        return self
    
    def get_update_fields(self) -> dict:
        changes: dict = {}
        if self.first_name:
            changes["first_name"] = self.first_name
        if self.last_name:
            changes["last_name"] = self.last_name
        if self.email:
            changes["email"] = self.email
        if self.new_password:
            changes["password_hash"] = self.new_password
        return changes
    
class UserSearchQuery(BaseModel):
    first_name: FirstName | None = Field(default=None, examples=[""])
    last_name: LastName | None = Field(default=None, examples=[""])
    email: str | None = Field(default=None, examples=[""])
    username: Username | None = Field(default=None, examples=[""])
    
    @field_validator(
        "first_name",
        "last_name",
        "email",
        "username",
        mode="before"
    )
    @classmethod
    def empty_string_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value
    
    def get_search_fields(self) -> dict:
        changes: dict = {}
        if self.first_name:
            changes["first_name"] = self.first_name
        if self.last_name:
            changes["last_name"] = self.last_name
        if self.email:
            changes["email"] = self.email
        if self.username:
            changes["username"] = self.username
        return changes
    
    
class UserBlockedStatus(BaseModel):
    is_blocked: bool
    
    
class UserRoleUpdate(BaseModel):
    role: Literal["user", "admin"]




# -- --- --- OUT --- --- -- ## -- --- --- OUT --- --- -- #
# -- --- --- OUT --- --- -- ## -- --- --- OUT --- --- -- #
# -- --- --- OUT --- --- -- ## -- --- --- OUT --- --- -- #
    
    
class UserIdMixin(BaseModel):
    """Mixin class for multiple inheritance to achieve id as first attribute."""
    user_id: PositiveId
    
class UserRatingOut(UserIdMixin):
    username: Username
    rating: float  # likes/disslikes ratio
    
    @classmethod
    def from_query_result(cls, user_id: int, username: str, rating: float):
        return cls(
            user_id=user_id,
            username=username,
            rating=rating
        )

class UserFullOut(UserIdMixin):
    user_id: PositiveId
    first_name: FirstName
    last_name: LastName
    username: Username
    email: Email
    role: str
    created_at: datetime
    is_blocked: bool
    is_confirmed: bool
    
    
    @classmethod
    def from_query_result(
        cls,
        user_id: int,
        firstname: str,
        lastname: str,
        username: str,
        email: str,
        role: str,
        created_at: datetime,
        is_blocked: bool,
        is_confirmed: bool
    ):
        
        return cls(
            user_id = user_id,
            first_name = firstname,
            last_name = lastname,
            username = username,
            email = email,
            role = role,
            created_at = created_at,
            is_blocked = is_blocked,
            is_confirmed = is_confirmed
        )
        
    
    

# class UserWithPostsOut(UserRatingOut):
#     posts_ids: list[int] #TODO: list of Posts with id + title


    
    
    