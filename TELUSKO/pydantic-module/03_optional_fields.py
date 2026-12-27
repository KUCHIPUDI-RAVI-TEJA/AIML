# NOTES: Optional fields and default values
#
# 1. A field with no default is required. Giving it a default lets you leave
#    it out when creating the object.
#
# 2. `Optional[X]` and `X | None` mean the same thing: the value may be X or
#    None. They do NOT make the field optional to pass. Only a default does.
#
#        Declaration                    Can omit?    Can pass None?
#        x: str                         no           no
#        x: Optional[str]               no           yes
#        x: str = 'NA'                  yes          no
#        x: Optional[str] = None        yes          yes
#
# 3. Pydantic does not check default values unless you ask it to.
#    `model_config = ConfigDict(validate_default=True)` turns the check on,
#    so a wrong default such as `email: str = None` raises ValidationError.
#    Without the setting, email would silently be None.
#
# 4. 'None' (in quotes) is a normal string of four letters. It is not None.
#    To allow a missing email, write `email: str | None = None`.
#
# 5. Optional[StrictBool] accepts True, False or None, but not 'yes' or 1.
#
# Output of this file with Student(age=23):
#    NA
#    23
#    False
#    None      <- this is the string 'None'

from pydantic import BaseModel, StrictInt, StrictBool, ConfigDict
from typing import Optional

class Student(BaseModel):
    model_config = ConfigDict(validate_default=True)

    name: str | None = 'NA'
    age:  StrictInt #int
    is_enrolled: Optional[StrictBool] = False #bool
    email: str = 'None' #None # Optional: We will get error if we not provide default value

# student = Student(name='Tom', age=23, is_enrolled=True)
# print(student.name)
# print(student.age)
# print(student.is_enrolled)

student = Student(age=23)
print(student.name)
print(student.age)
print(student.is_enrolled)
print(student.email)