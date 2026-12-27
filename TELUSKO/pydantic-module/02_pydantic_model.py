# NOTES: Pydantic models and strict types
#
# 1. A Pydantic model is a class that inherits from BaseModel.
#    Each field is declared as `name: type`, and the data is validated
#    when the object is created.
#
# 2. A field with no default value is required.
#
# 3. By default Pydantic runs in "lax" mode: it converts values when it
#    safely can. With `age: int`, age='23' becomes 23.
#
# 4. Strict types (StrictInt, StrictBool, StrictStr, StrictFloat) turn that
#    conversion off for a field. The value must already be the right type.
#
#        Value passed       int field     StrictInt field
#        23                 23            23
#        '23'               23            error
#        'Tom'              error         error
#
#        Value passed       bool field    StrictBool field
#        True               True          True
#        'yes' or 1         True          error
#
# 5. `name: str` does not turn numbers into strings, even in lax mode:
#    name=29 is an error.
#
# 6. Invalid data raises ValidationError. It reports every failing field at
#    once, with the field name, a message, the error type and the input.

from pydantic import BaseModel, StrictInt, StrictBool

class Student(BaseModel):
    name: str                  # normal str
    age:  StrictInt            # only a real int
    is_enrolled: StrictBool    # only True or False

# Example 1: valid data, so the object is created
# student = Student(name='Tom', age=23, is_enrolled=True)
# print(student.name)          # Tom
# print(student.age)           # 23
# print(student.is_enrolled)   # True

# Example 2: two wrong types, so two errors are reported
# student = Student(name=29, age="Tom", is_enrolled=True)
#
# name
#   Input should be a valid string [type=string_type, input_value=29, input_type=int]
# age
#   Input should be a valid integer [type=int_type, input_value='Tom', input_type=str]

# Example 3: name='10' is fine (it is a string), but age='23' fails
# because StrictInt does not convert strings
# student = Student(name='10', age='23', is_enrolled=True)
#
# age
#   Input should be a valid integer [type=int_type, input_value='23', input_type=str]
