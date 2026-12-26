"""Request bodies. Pydantic rejects anything that does not fit with HTTP 422."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class Strip(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def lowercase(cls, value: str) -> str:
        return value.lower()


class SignupIn(LoginIn):
    # Unknown fields such as "role" are ignored, so nobody can sign up as admin.
    password: str = Field(min_length=8, max_length=72)
    name: str = Field(min_length=1, max_length=50)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("password is longer than 72 bytes")
        return value

    @field_validator("name")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("name is required")
        return value.strip()


class PredictionIn(BaseModel):
    innings: int = Field(ge=1, le=2)
    over: int = Field(ge=1, le=20)
    bucket: Literal["0-5", "6-10", "11+"]


class ChatIn(Strip):
    text: str = Field(min_length=1, max_length=280)


class AskIn(Strip):
    question: str = Field(min_length=1, max_length=300)


class SimulateIn(BaseModel):
    count: int = Field(default=1, ge=1, le=6)
