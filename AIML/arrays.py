from array import *

# arr1 = array('i', [33, 44, 35, 34])
# print(type(arr1))
# print(arr1)
# print(arr1.tolist())

# for n in arr1:
#     print(n)

# arr1 = array('i', [33, 34, 35, 36, 37])
# arr2 = array(arr1.typecode, (n for n in arr1))

# arr1[1] = 43
# print(arr1)
# print(arr2)

arrSize = int(input('Enter Size Of Array: '))
res = array('i', (n for n in range(arrSize)))
print(res)
