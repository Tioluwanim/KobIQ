import re
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)


class Request(BaseModel):
    # Unknown fields are rejected, so a client cannot slip in `role` or `status`.
    model_config = ConfigDict(extra="forbid")


def _normalise_email(value: str) -> str:
    return value.lower()


def _clean_name(value: str) -> str:
    value = " ".join(value.split())
    if not value or not value.isprintable():
        raise ValueError("Must be printable text")
    return value


def _normalise_phone(value: str) -> str:
    compact = re.sub(r"[\s()-]", "", value)
    if re.fullmatch(r"0[789][01]\d{8}", compact):  # Nigerian local format
        compact = "+234" + compact[1:]
    if not re.fullmatch(r"\+[1-9]\d{7,14}", compact):
        raise ValueError("Enter a Nigerian mobile number or an international +number")
    return compact


Email = Annotated[EmailStr, AfterValidator(_normalise_email)]
Name = Annotated[str, StringConstraints(max_length=100), AfterValidator(_clean_name)]
PhoneNumber = Annotated[str, StringConstraints(max_length=24), AfterValidator(_normalise_phone)]
NewPassword = Annotated[str, Field(min_length=10, max_length=128)]
# No minimum on login: policy changes must not lock out older passwords.
Password = Annotated[str, Field(min_length=1, max_length=128)]
Token = Annotated[str, Field(min_length=20, max_length=200)]


class RegisterRequest(Request):
    email: Email
    password: NewPassword
    first_name: Name
    last_name: Name
    phone_number: PhoneNumber

    @model_validator(mode="after")
    def password_is_not_the_email(self) -> "RegisterRequest":
        if self.password.lower() == self.email:
            raise ValueError("Password must not be your email address")
        return self


class LoginRequest(Request):
    email: Email
    password: Password


class EmailRequest(Request):
    email: Email


class VerifyEmailRequest(Request):
    token: Token
    password: Password


class ResetPasswordRequest(Request):
    token: Token
    new_password: NewPassword


class ChangePasswordRequest(Request):
    current_password: Password
    new_password: NewPassword


class RefreshRequest(Request):
    refresh_token: Token


class FirebaseRequest(Request):
    id_token: str = Field(min_length=20, max_length=4096)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105 - the scheme name
    expires_in: int


class Message(BaseModel):
    message: str
