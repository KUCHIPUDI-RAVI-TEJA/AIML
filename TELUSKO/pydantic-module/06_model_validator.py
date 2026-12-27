
from pydantic import BaseModel, StrictInt, StrictBool, ConfigDict, Field, EmailStr, field_validator
from typing import Optional
from pydantic_extra_types.phone_numbers import PhoneNumber

class Student(BaseModel):
    model_config = ConfigDict(validate_default=True)

    name: str | None = Field(min_length=2, max_length=50)
    pasword: str
    confirm_password: str

    @model_validator(mode='before')
    