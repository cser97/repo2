# 🐍 Python Guide 1: Core Syntax, Data Structures & Comprehensions
================================================================================

# 🐍 Python Guide 1: Core Syntax, Data Structures & Comprehensions

Foundational Python ergonomics for Data Engineers: primitive types, walrus operator, string methods, core
collections, and comprehensions.

## 1. Variables, Data Types & Type Casting
### 1.1 Primitive Types
Fundamental scalar types in Python.

```python
# Integers, floats, complex numbers, booleans, strings, and None
x = 42
pi = 3.14159
c = 2 + 3j
flag = True
name = "Data Pipeline"
empty = None

print(f"x: {type(x).__name__}, pi: {type(pi).__name__}, flag: {type(flag).__name__}, empty: {type(empty).__name__}")
```

```text
[Cell Execution Output]
x: int, pi: float, flag: bool, empty: NoneType
```

---

### 1.2 Type Inspection
Inspecting types with `type()` and `isinstance()`.

```python
val = 3.14
print("type is float:", type(val) is float)
print("isinstance check (int or float):", isinstance(val, (int, float)))
```

```text
[Cell Execution Output]
type is float: True
isinstance check (int or float): True
```

---

### 1.3 Type Casting
Converting values explicitly between types.

```python
raw_num = "128"
as_int = int(raw_num)
as_float = float(raw_num)
as_str = str(as_int)

print(f"int: {as_int}, float: {as_float}, str: '{as_str}'")
```

```text
[Cell Execution Output]
int: 128, float: 128.0, str: '128'
```

---

### 1.4 Truthy vs Falsy Values
Evaluation of empty collections, zero, and None as booleans.

```python
falsy_items = [0, 0.0, "", [], {}, set(), None, False]
truthy_items = [1, -5, "hello", [],[0], {"k": "v"}, True]

print("All falsy items evaluate to False:", not any(bool(x) for x in falsy_items))
print( [bool(x) for x in truthy_items])
print("All truthy items evaluate to True:", all(bool(x) for x in truthy_items))
```

```text
[Cell Execution Output]
All falsy items evaluate to False: True
[True, True, True, False, True, True, True]
All truthy items evaluate to True: False
```

---

## 2. Operators & Expressions
### 2.1 Arithmetic Operators
Basic math operations including floor division, modulo, and exponentiation.

```python
a, b = 17, 5 
print(f"Division (a / b): {a / b:.2f}")
print(f"Floor Div (a // b): {a // b}")
print(f"Modulo (a % b): {a % b}")
print(f"Exponent (b ** 3): {b ** 3}")
```

```text
[Cell Execution Output]
Division (a / b): 3.40
Floor Div (a // b): 3
Modulo (a % b): 2
Exponent (b ** 3): 125
```

---

### 2.2 Comparison & Logical Operators
Boolean comparisons and compound conditions (`and`, `or`, `not`).

```python
# x, y = 10, 20   #Basic
# print("Comparison x < y:", x < y)
# print("Equality x == y:", x == y)
# print("Logical and (x > 5 and y < 30):", x > 5 and y < 30)
# print("Logical not:", not (x == y))
```

---

### 2.3 Identity (`is`) vs Equality (`==`) & Membership (`in`)
Comparing memory references vs values, and checking membership.

```python
# list1 = [1, 2, 3]
# list2 = [1, 2, 3]
# list3 = list1

# # print("list1 == list2 (same values):", list1 == list2)#NI
# # print("list1 is list2 (same object in memory):", list1 is list2)#NI
# # print("list1 is list3 (same reference):", list1 is list3) #NI
# print("2 in list1 (membership check):", 2 in list1)
```

---

### 2.4 Ternary Conditional Operator
One-line inline `if-else` expressions.

```python
# score = 82 #basic
# result = "Pass" if score >= 70 else "Fail"#NI
# print(f"Score {score} -> Result: {result}")#NI
```

---

### 2.5 Walrus Operator (`:=`)
Assigning variables inside expressions (Python 3.8+).

```python
pipeline_name = "bronze_to_silver_etl"
if (length := len(pipeline_name)) > 15:
    print(f"Name '{pipeline_name}' is long ({length} chars)")
```

```text
[Cell Execution Output]
Name 'bronze_to_silver_etl' is long (20 chars)
```

---

## 3. Strings & String Methods
### 3.1 String Slicing & Indexing
Accessing characters, substrings, steps, and reversing strings.

```python
text = "DATA_ENGINEERING"  
# print("First 4 chars [0:4]:", text[0:4])
# print("Last 4 chars [-4:]:", text[-4:])
print("Every 2nd char [::2]:", text[::2])
print("Reversed string [::-1]:", text[::-1])
```

```text
[Cell Execution Output]
Every 2nd char [::2]: DT_NIERN
Reversed string [::-1]: GNIREENIGNE_ATAD
```

---

### 3.2 Common String Methods
Cleaning, transforming, splitting, and joining strings.

```python
raw = "   Tech News & ARR Platform   "
clean = raw.strip()
print("Cleaned:", clean)
print("Upper:", clean.upper())
print("Replaced:", clean.replace("Tech", "Modern Tech"))

words = clean.split(" ")
rejoined = "_".join([w for w in words if w])
print("Rejoined with '_':", rejoined)
```

```text
[Cell Execution Output]
Cleaned: Tech News & ARR Platform
Upper: TECH NEWS & ARR PLATFORM
Replaced: Modern Tech News & ARR Platform
Rejoined with '_': Tech_News_&_ARR_Platform
```

---

### 3.3 Formatted Strings (f-strings)
Formatting numbers, decimals, padding, and thousand separators.

```python
revenue = 1450000.758
company = "Databricks"

print(f"Company: {company:>15}")
print(f"Revenue (rounded 2 decimals): ${revenue:,.2f}")
print(f"Hex format for 255: {255:#x}")
```

```text
[Cell Execution Output]
Company:      Databricks
Revenue (rounded 2 decimals): $1,450,000.76
Hex format for 255: 0xff
```

---

### 3.4 Regular Expressions (`re`)
Extracting structured patterns from unstructured text.

```python
import re

log = "2026-09-24 [ERROR] failed at host 192.168.1.42 with code=404 one"
date = re.search(r"\d{4}-\d{2}-\d{2}", log).group(0)
ip = re.search(r"\d+\.\d+\.\d+\.\d+", log).group(0)
code = re.search(r"code=(\d+)", log).group(1)

print(f"Date: {date} | IP: {ip} | Code: {code}")
```

```text
[Cell Execution Output]
Date: 2026-09-24 | IP: 192.168.1.42 | Code: 404
```

---

## 4. Core Data Structures
### 4.1 Lists (Mutable Sequence)
Appending, extending, inserting, popping, and sorting elements.

```python
# basic
# items = [10, 20, 30]
# items.append(40)
# items.extend([50, 60])
# items.insert(1, 15)
# removed = items.pop(2)  # removes element at index 2 (20)

# print(f"List: {items}, Removed: {removed}")
# print(f"Sorted desc: {sorted(items, reverse=True)}")
```

```text
[Cell Execution Output]
List: [10, 15, 30, 40, 50, 60], Removed: 20
Sorted desc: [60, 50, 40, 30, 15, 10]
```

---

### 4.2 Tuples & Unpacking (Immutable Sequence)
Creating tuples, unpacking variables, and using the rest operator `*`.

```python
point = (10, 20, 30)
x, y, z = point
first, *middle, last = (1, 2, 3, 4, 5)

print(f"Unpacked point: x={x}, y={y}, z={z}")
print(f"Head={first}, Middle={middle}, Tail={last}")
```

```text
[Cell Execution Output]
Unpacked point: x=10, y=20, z=30
Head=1, Middle=[2, 3, 4], Tail=5
```

---

### 4.3 NamedTuples
Lightweight, readable immutable record containers.

```python
from collections import namedtuple

Record = namedtuple("Record", ["id", "company", "arr_M"])
rec = Record(id=1, company="Stripe", arr_M=1400.0)

print(f"NamedTuple: {rec.company} -> ARR: ${rec.arr_M}M (id={rec.id})")
```

```text
[Cell Execution Output]
NamedTuple: Stripe -> ARR: $1400.0M (id=1)
```

---

### 4.4 Dictionaries (Key-Value Maps)
Accessing, updating, setting defaults, and merging dictionaries (Python 3.9+ `|`).

```python
dict1 = {"name": "Snowflake", "industry": "Cloud", "arr": 2000}
dict1["founded"] = 2012

# Safe retrieval with fallback default
print("Industry:", dict1.get("industry"))
print("Valuation (with fallback):", dict1.get("valuation", "N/A"))

# Dictionary merge operator (|)
extras = {"valuation": 55000, "stage": "Public"}
merged = dict1 | extras
print("Merged dictionary:", merged)
```

```text
[Cell Execution Output]
Industry: Cloud
Valuation (with fallback): N/A
Merged dictionary: {'name': 'Snowflake', 'industry': 'Cloud', 'arr': 2000, 'founded': 2012, 'valuation': 55000, 'stage': 'Public'}
```

---

### 4.5 Sets & Set Operations
Unordered collections of unique elements and mathematical set operations.

```python
# set_a = {1, 2, 3, 4, 5}
# set_b = {4, 5, 6, 7, 8}

# print("Union (A | B):", set_a | set_b)
# print("Intersection (A & B):", set_a & set_b)
# print("Difference (A - B):", set_a - set_b)
# print("Symmetric Difference (A ^ B):", set_a ^ set_b)

# immutable_set = frozenset([10, 20, 30])
# print("FrozenSet:", immutable_set)
```

---

## 5. Comprehensions
### 5.1 List Comprehension
Filtering and transforming lists in a single readable line.

```python
nums = range(1, 11)
even_squares = [x**2 for x in nums if x % 2 == 0]
print("Even squares:", even_squares)
```

```text
[Cell Execution Output]
Even squares: [4, 16, 36, 64, 100]
```

---

### 5.2 Nested List Comprehension
Flattening multi-dimensional lists.

```python
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
flattened = [val for row in matrix for val in row]
print("Flattened matrix:", flattened)
```

```text
[Cell Execution Output]
Flattened matrix: [1, 2, 3, 4, 5, 6, 7, 8, 9]
```

---

### 5.3 Dict & Set Comprehensions
Constructing dictionaries and sets dynamically from iterables.

```python
# Dict comprehension
id_map = {f"ID_{i}": i * 100 for i in range(1, 5)}
print("Dict comprehension:", id_map)

# Set comprehension
words = ["apple", "banana", "avocado", "cherry", "apricot"]
a_words = {w for w in words if w.startswith("a")}
print("Set comprehension (A-words):", a_words)
```

```text
[Cell Execution Output]
Dict comprehension: {'ID_1': 100, 'ID_2': 200, 'ID_3': 300, 'ID_4': 400}
Set comprehension (A-words): {'apricot', 'apple', 'avocado'}
```

---

### 5.4 Generator Expression
Memory-efficient lazy iterable compared to list comprehension.

```python
import sys

# Generator (lazy) vs List (eager)
gen_exp = (x**2 for x in range(1_000_000))
list_exp = [x**2 for x in range(10_000)]

print(f"Memory: Generator (1M elements) = {sys.getsizeof(gen_exp)} bytes")
print(f"Memory: List (10K elements) = {sys.getsizeof(list_exp)} bytes")
print("First 3 elements from generator:", [next(gen_exp) for _ in range(3)])
```

```text
[Cell Execution Output]
Memory: Generator (1M elements) = 200 bytes
Memory: List (10K elements) = 85176 bytes
First 3 elements from generator: [0, 1, 4]
```

---
