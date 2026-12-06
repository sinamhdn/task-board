import uuid
from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import InitErrorDetails, PydanticCustomError
from typer import FileBinaryWrite


class UserBase(BaseModel):
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=120)


class UserCreateRequest(UserBase):
    """schema for creating a new user"""

    password: str = Field(min_length=8, max_length=100)
    confirm: str = Field(min_length=8, max_length=100)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str):
        """validate password complexity"""
        if v is None:
            return v
        if not any(char.isdigit() for char in v):
            raise ValueError("Password must contain at least one digit.")
        if not any(char.isupper() for char in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(char.islower() for char in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        return v

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm:
            raise ValidationError.from_exception_data(
                "UserCreateRequest",  # The model name
                [
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "passwords_do_not_match",
                            "Passwords do not match.",
                        ),
                        loc=("confirm",),  # <-- This points to the field
                        input=self.confirm,  # Optional: the value that caused the error
                    ),
                ],
            )
        return self

    # cleaner if you want it to show confirm at loc
    # info.data only contains fields that have already been validated. Since password is declared before confirm, this works — but if you reorder the fields, info.data["password"] will be missing and the check silently skips
    # It couples your validation logic to field declaration order, which is easy to break later
    # @field_validator("confirm", mode="after")
    # @classmethod
    # def passwords_match(cls, value: str, info: ValidationInfo) -> str:
    #     if "password" in info.data and value != info.data["password"]:
    #         raise ValueError("Passwords do not match")
    #     return value

    # @model_validator(mode="after")
    # def passwords_match(self):
    #     if self.password != self.confirm:
    #         raise PydanticCustomError(
    #             "passwords_do_not_match",
    #             "Passwords do not match",
    #         )
    #     return self

    #  @model_validator(mode="after")
    # def passwords_match(self):
    #     if self.password != self.confirm:
    #         raise ValueError("Passwords do not match")
    #     return self


class UserUpdateRequest(BaseModel):
    """Schema for updating user"""

    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = Field(default=None, max_length=255)
    oldpass: Optional[str] = Field(default=None, min_length=8, max_length=100)
    password: Optional[str] = Field(default=None, min_length=8, max_length=100)
    confirm: Optional[str] = Field(default=None, min_length=8, max_length=100)
    # cant have image_file in update schema because we manage image update with a different endpoint
    # image_file: Optional[str] = Field(default=None, min_length=1, max_length=200)

    # this runs before field validators mode="before" and skip field validator check if min_length if password is empty string
    @field_validator("oldpass", "password", "confirm", mode="before")
    @classmethod
    def blank_to_none(cls, v):
        if v == "":
            return None
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str):
        """validate password complexity"""
        if v is None:
            return v
        if not any(char.isdigit() for char in v):
            raise ValueError("Password must contain at least one digit.")
        if not any(char.isupper() for char in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(char.islower() for char in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        return v

    @model_validator(mode="after")
    def validate_password_change(self):
        changing = self.password is not None or self.confirm is not None
        if not changing:
            return self
        if self.oldpass is None:
            # simpler way is to use PydanticCustomError
            # raise PydanticCustomError(
            #     "oldpass_required",
            #     "Current password is required to set a new password",
            # )
            raise ValidationError.from_exception_data(
                "UserUpdateRequest",
                [
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "oldpass_required",
                            "Current password is required to set a new password.",
                        ),
                        loc=("oldpass",),
                        input=None,
                    ),
                ],
            )
        if self.password != self.confirm:
            # simpler way is to use PydanticCustomError
            # raise PydanticCustomError(
            #     "passwords_do_not_match",
            #     "Passwords do not match",
            # )
            raise ValidationError.from_exception_data(
                "UserUpdateRequest",
                [
                    InitErrorDetails(
                        type=PydanticCustomError(
                            "passwords_do_not_match",
                            "Passwords do not match.",
                        ),
                        loc=("confirm",),
                        input=self.confirm,
                    ),
                ],
            )
        return self


class UserPublicResponse(UserBase):
    """Schema for returning user data (excludes sensitive info)"""

    id: int
    uid: uuid.UUID
    full_name: str
    image_file: str | None
    image_path: str | None
    model_config = ConfigDict(from_attributes=True)
    # first_name: str = Field(min_length=2, max_length=100)
    # last_name: str = Field(min_length=2, max_length=100)
    # email: str
    # model_config = ConfigDict(
    #     json_encoders={datetime: lambda v: v.isoformat(), uuid.UUID: lambda v: str(v)}
    # )


class UserPrivateResponse(UserPublicResponse):
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: Optional[datetime]
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
