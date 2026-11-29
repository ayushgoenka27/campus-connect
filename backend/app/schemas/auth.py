import re
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100, description="User's full name")
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_.-]+$",
        description="Unique username containing letters, numbers, underscores, dots or hyphens",
    )
    email: EmailStr = Field(..., description="Valid institutional Thapar email address (@thapar.edu)")
    password: str = Field(..., min_length=8, max_length=128, description="Password with minimum 8 characters")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_and_validate_email(cls, v: str) -> str:
        if isinstance(v, str):
            v = v.strip().lower()
            pattern = r"^[a-zA-Z0-9._%+-]+@thapar\.edu$"
            if not re.match(pattern, v):
                raise ValueError("Registration is restricted to official Thapar email addresses (@thapar.edu)")
        return v


class RegisterResponse(BaseModel):
    message: str
    user_id: int


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered email address")
    password: str = Field(..., min_length=1, description="Account password")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if isinstance(v, str):
            return v.strip().lower()
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AuthMeResponse(BaseModel):
    id: int
    full_name: str
    username: str
    email: EmailStr
    role: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, description="Current account password")
    new_password: str = Field(..., min_length=8, max_length=128, description="New password with minimum 8 characters")
    confirm_password: Optional[str] = Field(None, min_length=8, max_length=128, description="Confirm new password")

    @model_validator(mode="after")
    def validate_password_confirmation(self):
        if self.confirm_password is not None and self.new_password != self.confirm_password:
            raise ValueError("New password and confirm password do not match")
        return self


class ChangePasswordResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"
