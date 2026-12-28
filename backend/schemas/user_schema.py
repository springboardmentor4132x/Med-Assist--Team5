
from typing import Literal, Optional
import re

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")


class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["patient", "doctor", "clinic"] = "patient"

    age: Optional[int] = Field(default=None, ge=0, le=125)
    gender: Optional[str] = None
    contact_number: Optional[str] = Field(default=None, max_length=25)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return value

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value):
        if value is not None:
            value = value.strip()
            allowed = [
                "Male",
                "Female",
                "Other",
                "Prefer not to say",
            ]
            if value not in allowed:
                raise ValueError("Invalid gender.")
        return value

    @field_validator("contact_number")
    @classmethod
    def validate_contact_number(cls, value):
        if value is not None:
            value = value.strip()
            if not PHONE_REGEX.fullmatch(value):
                raise ValueError("Invalid contact number.")
        return value

    @model_validator(mode="after")
    def validate_patient_details(self):
        if self.role == "patient":
            if self.age is None:
                raise ValueError("Age is required for patient registration.")
            if self.gender is None:
                raise ValueError("Gender is required for patient registration.")
            if not self.contact_number:
                raise ValueError("Contact number is required for patient registration.")
        return self


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str

class AdminUserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: Literal["patient", "doctor", "clinic"]

    age: Optional[int] = Field(default=None, ge=0, le=125)
    gender: Optional[str] = None
    contact_number: Optional[str] = Field(default=None, max_length=25)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError(
                "Full name must contain at least 2 characters."
            )
        return value

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, value):
        if value is not None:
            value = value.strip()
            allowed = [
                "Male",
                "Female",
                "Other",
                "Prefer not to say",
            ]
            if value not in allowed:
                raise ValueError("Invalid gender.")
        return value

    @field_validator("contact_number")
    @classmethod
    def validate_contact_number(cls, value):
        if value is not None:
            value = value.strip()
            if not PHONE_REGEX.fullmatch(value):
                raise ValueError("Invalid contact number.")
        return value

    @model_validator(mode="after")
    def validate_patient_details(self):
        if self.role == "patient":
            if self.age is None:
                raise ValueError(
                    "Age is required for patient creation."
                )
            if self.gender is None:
                raise ValueError(
                    "Gender is required for patient creation."
                )
            if not self.contact_number:
                raise ValueError(
                    "Contact number is required for patient creation."
                )
        return self
