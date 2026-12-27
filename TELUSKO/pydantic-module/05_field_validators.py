from pydantic import BaseModel, StrictInt, StrictBool, ConfigDict, Field, EmailStr, field_validator
from typing import Optional
from pydantic_extra_types.phone_numbers import PhoneNumber

class Student(BaseModel):
    model_config = ConfigDict(validate_default=True)

    name: str | None = Field(min_length=2, max_length=50)
    age:  int = Field (gt=18, lt=50)
    email: EmailStr
    phone_number: str | None

    @field_validator('name', mode='after')
    @classmethod
    def clean_name(cls, name):
        if any(ch.isdigit() for ch in name):
            raise ValueError('name must not contain digits')
        return name

    @field_validator('phone_number', mode='before')
    @classmethod
    def format_phone_number(cls, phone_number):
        if isinstance(phone_number, str):
            return phone_number.replace('-', '').replace('+', '')
        return phone_number

    @field_validator('email', mode='wrap')
    @classmethod
    def validate_email_domains(cls, email, handler):
        email = email.strip().lower()
        validated_email = handler(email)
        blocked_domains = {'example.org', 'test.org'}
        domain = validated_email.split('@')[-1]
        if domain in blocked_domains:
            raise ValueError('Emails from domain not allowed')

    @field_validator('age', mode='plain')
    @classmethod
    def validate_age(cls, age):
        if isinstance(age, int):
            raise ValueError('age must be int')
        if not (18 < age < 50):
            raise ValueError('age b/e 18 50')

student = Student(name='Akshay', age=33, email='ravi@gm.com', phone_number='+919014-880880')
print(student.name)
print(student.age)
print(student.email)
print(student.phone_number)