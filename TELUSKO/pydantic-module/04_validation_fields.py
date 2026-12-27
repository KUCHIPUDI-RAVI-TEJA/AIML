# NOTES: Field validation with Field(), EmailStr and PhoneNumber
#
# 1. Field() adds a default, a description and limits to a field.
#
#        min_length, max_length    length of a string
#        gt, lt                    greater than, less than (limit excluded)
#        ge, le                    same, but the limit is allowed
#        pattern                   the string must match a regex
#
#    Here name needs 2 to 50 characters, and age must be 19 to 49.
#
# 2. EmailStr checks that the value is a valid email address.
#    Install: uv add email-validator
#
# 3. PhoneNumber checks a phone number. Include the country code (+91...).
#    It is stored in a formatted way: tel:+91-90148-80880
#    Install: uv add pydantic-extra-types phonenumbers
#
# 4. email and phone_number have no default, so they are required.
#
# 5. name and age have defaults of the wrong type (True and None). Because
#    validate_default=True, leaving them out raises an error:
#        name omitted -> Input should be a valid string
#        age omitted  -> Input should be a valid integer
#    To make a field required, give Field() no default. To make it optional,
#    use a default that fits the type, such as name: str | None = None.
#
# 6. Passing name=None is allowed because the type is str | None.

from pydantic import BaseModel, StrictInt, StrictBool, ConfigDict, Field, EmailStr
from typing import Optional
from pydantic_extra_types.phone_numbers import PhoneNumber

class Student(BaseModel):
    model_config = ConfigDict(validate_default=True)

    name: str | None = Field(
            default=True, 
            description='This is name of the student',
            min_length=2,
            max_length=50
        )
    age:  StrictInt = Field (
        default=None,
        gt=18,
        lt=50
    )
    is_enrolled: Optional[StrictBool] = False 
    # email: str | None = Field(
    #     pattern=r'^\S+@\S+\.\S+$',
    #     description='This is the Student Email'
    # )
    email: EmailStr
    phone_number: PhoneNumber


student = Student(name='Akshy', age=33, email='ravi@gm.com', phone_number='+919014880880')
print(student.name)
print(student.age)
print(student.is_enrolled)
print(student.email)
print(student.phone_number)