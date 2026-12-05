# 🐍 Python Guide 2: Control Flow, Functions & Exception Handling
================================================================================

# 🐍 Python Guide 2: Control Flow, Functions & Exception Handling

Control flow patterns (`enumerate`, `zip`, `match/case`), functional arguments (`*args`, `**kwargs`), scoping,
type hints, and robust domain exception handling.

## 6. Control Flow
### 6.1 `if / elif / else` Conditional
Standard conditional branching.

```python
# basic
# status_code = 404

# if status_code == 200:
#     msg = "Success"
# elif 400 <= status_code < 500:
#     msg = f"Client Error: {status_code}"
# else:
#     msg = f"Other Status: {status_code}"

# print("Status evaluated:", msg)
```

```text
[Cell Execution Output]
Status evaluated: Client Error: 404
```

---

### 6.2 `for` Loop with `enumerate` & `zip`
Iterating with indices and combining multiple sequences.

```python
companies = ["Databricks", "Snowflake", "Stripe"]
tiers = ["Tier 1", "Tier 1", "Tier 2"]

for idx, (company, tier) in enumerate(zip(companies, tiers), start=1):
    print(f"#{idx}: {company} -> {tier}")
```

```text
[Cell Execution Output]
#1: Databricks -> Tier 1
#2: Snowflake -> Tier 1
#3: Stripe -> Tier 2
```

---

### 6.3 Loop `break`, `continue`, and `else`
Using `else` on loops (executes only when no `break` occurred).

```python
target = 7
numbers = [2, 4, 6, 8, 10]

for n in numbers:
    if n == target:
        print(f"Found {target}!")
        break
else:
    print(f"Target {target} not found in list (loop else executed).")
```

```text
[Cell Execution Output]
Target 7 not found in list (loop else executed).
```

---

### 6.4 `while` Loop
Iterating until a condition is met.

```python
counter = 3
while counter > 0:
    print(f"Countdown: {counter}")
    counter -= 1
print("Launch!")
```

```text
[Cell Execution Output]
Countdown: 3
Countdown: 2
Countdown: 1
Launch!
```

---

### 6.5 Structural Pattern Matching (`match / case`)
Pattern matching with wildcards and guards (Python 3.10+).

```python
def handle_event(event: dict) -> str:
    match event:
        case {"type": "read", "table": str(t)}:
            return f"Reading from table {t}"
        case {"type": "write", "table": str(t), "rows": int(n)} if n > 0:
            return f"Writing {n} rows to {t}"
        case _:
            return "Unhandled event format"

print(handle_event({"type": "read", "table": "fct_article"}))
print(handle_event({"type": "write", "table": "dim_company", "rows": 26}))
```

```text
[Cell Execution Output]
Reading from table fct_article
Writing 26 rows to dim_company
```

---

## 7. Functions, Scope & Type Hints
### 7.1 Arguments & Default Parameters
Defining functions with positional, default, and keyword arguments.

```python
def create_connection(host: str = "localhost", port: int = 5432, timeout: int = 30) -> str:
    return f"Connecting to {host}:{port} with timeout={timeout}s"

print(create_connection())
print(create_connection(port=5433, host="db.internal"))
```

```text
[Cell Execution Output]
Connecting to localhost:5432 with timeout=30s
Connecting to db.internal:5433 with timeout=30s
```

---

### 7.2 Positional-Only (`/`) & Keyword-Only (`*`) Parameters
Enforcing calling conventions on function parameters.

```python
# # Arguments before '/' are positional-only; arguments after '*' are keyword-only #idkin
# def configure_job(job_id: str, /, priority: int, *, retries: int = 3) -> str:
#     return f"Job={job_id}, Priority={priority}, Retries={retries}"

# print(configure_job("JOB_001", 1, retries=5))
```

---

### 7.3 Arbitrary Arguments (`*args` and `**kwargs`)
Accepting variable numbers of positional and keyword arguments.

```python
def aggregate_stats(name: str, *values: float, **tags) -> dict:
    return {
        "metric": name,
        "count": len(values),
        "total": sum(values),
        "tags": tags
    }

print(aggregate_stats("api_latency", 12.5, 14.2, 11.0, env="prod", region="us-west"))
```

```text
[Cell Execution Output]
{'metric': 'api_latency', 'count': 3, 'total': 37.7, 'tags': {'env': 'prod', 'region': 'us-west'}}
```

---

### 7.4 Anonymous Functions (`lambda`)
Inline lightweight single-expression functions.

```python
multiplier = lambda x, factor=2: x * factor
print("Lambda multiplier(7, 3):", multiplier(7, 3))
print("Lambda default multiplier(7):", multiplier(7))
```

```text
[Cell Execution Output]
Lambda multiplier(7, 3): 21
Lambda default multiplier(7): 14
```

---

### 7.5 Variable Scope (`global` & `nonlocal`)
Modifying enclosing and global scope variables.

```python
def make_counter(start: int = 0):
    count = start
    def step():
        nonlocal count
        count += 1
        return count
    return step

counter = make_counter(10)
print(f"Step 1: {counter()}, Step 2: {counter()}, Step 3: {counter()}")
```

```text
[Cell Execution Output]
Step 1: 11, Step 2: 12, Step 3: 13
```

---

### 7.6 Type Annotations & Type Hints
Static type annotations with Python's typing system.

```python
# from typing import Optional, Union, List, Dict #idkin

# def parse_record(record_id: int, tags: List[str], score: Optional[float] = None) -> Dict[str, Union[int, List[str], float, None]]:
#     return {"id": record_id, "tags": tags, "score": score}

# print("Typed record:", parse_record(101, ["data", "etl"], 98.5))
```

```text
[Cell Execution Output]
Typed record: {'id': 101, 'tags': ['data', 'etl'], 'score': 98.5}
```

---

## 8. Error & Exception Handling
### 8.1 `try / except / else / finally`
Complete structure of exception management.

```python
def safe_divide(a: float, b: float) -> float:
    try:
        result = a / b
    except ZeroDivisionError as err:
        print(f"Error caught: {err}")
        return 0.0
    else:
        print("Division succeeded without error.")
        return result
    finally:
        print("Cleanup block (always executed).")

print("Result 10 / 2:", safe_divide(10, 2))
print("Result 10 / 0:", safe_divide(10, 0))
```

```text
[Cell Execution Output]
Division succeeded without error.
Cleanup block (always executed).
Result 10 / 2: 5.0
Error caught: division by zero
Cleanup block (always executed).
Result 10 / 0: 0.0
```

---

### 8.2 Custom Exceptions & `raise ... from`
Creating user-defined exceptions and exception chaining.

```python
# class DataQualityError(Exception): #No classes    
#     """Raised when data validation fails."""
#     pass

# def validate_positive(num: float):
#     try:
#         if num < 0:
#             raise ValueError(f"Value {num} is negative")
#     except ValueError as e:
#         raise DataQualityError("Validation failed during ingestion") from e

# try:
#     validate_positive(-45)
# except DataQualityError as err:
#     print(f"Caught Custom Exception: {err}")
#     print(f"Root cause: {err.__cause__}")
```

```text
[Cell Execution Output]
Caught Custom Exception: Validation failed during ingestion
Root cause: Value -45 is negative
```

---
