# 🗄️ SQL Guide 3: Subqueries, CTEs & Window Functions
================================================================================

# 🗄️ SQL Guide 3: Subqueries, CTEs & Window Functions

A complete reference for scalar/correlated subqueries, chained ETL CTEs, recursive generators, window
functions, and transaction control (TCL).

## 1. Database Setup & Query Engine
Initialize the in-memory SQLite relational engine with formatting helpers:

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("PRAGMA foreign_keys = ON;")

def run_query(sql: str, title: str = None):
    if title:
        print(f"=== {title} ===")
    cur = conn.cursor()
    cur.execute(sql)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description] if cur.description else []
    if not cols:
        print("(Query executed successfully, no rows returned)\n")
        return
    col_w = [max(len(str(c)), max((len(str(r[i])) for r in rows), default=0)) for i, c in enumerate(cols)]
    print(" | ".join(str(c).ljust(col_w[i]) for i, c in enumerate(cols)))
    print("-+-".join("-" * col_w[i] for i in range(len(cols))))
    for r in rows:
        print(" | ".join(str(r[i]).ljust(col_w[i]) for i in range(len(cols))))
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})\n")

def run_exec(sql: str):
    conn.executescript(sql)
    conn.commit()

print("Relational engine initialized and ready.")
```

---

```python
# Baseline Schema & Seed Dataset for Independent Execution
run_exec("""
CREATE TABLE departments (
    dept_id INTEGER PRIMARY KEY,
    dept_name TEXT NOT NULL UNIQUE,
    budget REAL CHECK (budget >= 0)
);

CREATE TABLE employees (
    emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    dept_id INTEGER REFERENCES departments(dept_id),
    salary REAL CHECK (salary > 0),
    hire_date TEXT DEFAULT (CURRENT_DATE),
    email TEXT UNIQUE,
    salary_annual REAL GENERATED ALWAYS AS (salary * 12) STORED,
    status TEXT DEFAULT 'Active'
);

CREATE INDEX idx_emp_dept ON employees(dept_id);
CREATE UNIQUE INDEX idx_emp_email ON employees(email);
CREATE INDEX idx_emp_dept_salary ON employees(dept_id, salary DESC);
CREATE INDEX idx_emp_high_earners ON employees(salary) WHERE salary >= 10000;
CREATE INDEX idx_emp_lower_email ON employees(LOWER(email));
CREATE INDEX idx_emp_covering ON employees(dept_id, salary, name);

INSERT INTO departments (dept_id, dept_name, budget) VALUES
    (1, 'Engineering', 550000),
    (2, 'Data Platform', 400000),
    (3, 'Marketing', 200000),
    (4, 'Executive', 150000);

INSERT INTO employees (name, dept_id, salary, hire_date, email) VALUES
    ('Alice Smith', 1, 9500, '2021-03-15', 'alice@tech.com'),
    ('Bob Jones', 1, 8500, '2022-06-01', 'bob@tech.com'),
    ('Charlie Brown', 2, 11025, '2020-01-10', 'charlie@tech.com'),
    ('Diana Prince', 2, 11550, '2019-11-20', 'diana@tech.com'),
    ('Evan Wright', 3, 6000, '2023-02-01', 'evan@tech.com'),
    ('Fiona Gallagher', 3, 6500, '2022-09-15', 'fiona@tech.com');
""")
print("Baseline relational schema and seed records ready.")
```

---

## 8. Subqueries & Derived Tables
### 8.1 Scalar Subquery in `SELECT`
Evaluating a single-value subquery in the projection.

```python
run_query("""
SELECT 
    name,
    salary,
    ROUND((SELECT AVG(salary) FROM employees), 2) AS company_avg_salary,
    ROUND(salary - (SELECT AVG(salary) FROM employees), 2) AS diff_from_avg
FROM employees;
""", "Scalar Subquery: Salary Difference from Global Mean")
```

```text
[Cell Execution Output]
=== Scalar Subquery: Salary Difference from Global Mean ===
name            | salary  | company_avg_salary | diff_from_avg
----------------+---------+--------------------+--------------
Bob Jones       | 8500.0  | 8845.83            | -345.83      
Alice Smith     | 9500.0  | 8845.83            | 654.17       
Charlie Brown   | 11025.0 | 8845.83            | 2179.17      
Diana Prince    | 11550.0 | 8845.83            | 2704.17      
Evan Wright     | 6000.0  | 8845.83            | -2845.83     
Fiona Gallagher | 6500.0  | 8845.83            | -2345.83     
(6 rows)
```

---

### 8.2 Subquery in `WHERE` with `IN`
Filtering using a subquery result list.

```python
run_query("""
SELECT name, dept_id, salary
FROM employees
WHERE dept_id IN (
    SELECT dept_id FROM departments WHERE budget >= 400000
);
""", "Employees in High-Budget Departments")
```

```text
[Cell Execution Output]
=== Employees in High-Budget Departments ===
name          | dept_id | salary 
--------------+---------+--------
Bob Jones     | 1       | 8500.0 
Alice Smith   | 1       | 9500.0 
Charlie Brown | 2       | 11025.0
Diana Prince  | 2       | 11550.0
(4 rows)
```

---

### 8.3 Correlated Subquery with `EXISTS`
Subquery referencing values from the outer query.

```python
run_query("""
SELECT d.dept_id, d.dept_name
FROM departments d
WHERE EXISTS (
    SELECT 1 FROM employees e 
    WHERE e.dept_id = d.dept_id AND e.salary >= 10000
);
""", "EXISTS: Departments with Staff Earning >= $10k")
```

```text
[Cell Execution Output]
=== EXISTS: Departments with Staff Earning >= $10k ===
dept_id | dept_name    
--------+--------------
2       | Data Platform
(1 row)
```

---

### 8.4 Derived Table (Subquery in `FROM`)
Treating a subquery like a temporary table.

```python
run_query("""
SELECT 
    dept_summary.dept_id,
    dept_summary.staff_count,
    ROUND(dept_summary.payroll, 2) AS payroll
FROM (
    SELECT dept_id, COUNT(*) AS staff_count, SUM(salary) AS payroll
    FROM employees
    GROUP BY dept_id
) AS dept_summary
WHERE dept_summary.staff_count > 1;
""", "Derived Table in FROM")
```

```text
[Cell Execution Output]
=== Derived Table in FROM ===
dept_id | staff_count | payroll
--------+-------------+--------
1       | 2           | 18000.0
2       | 2           | 22575.0
3       | 2           | 12500.0
(3 rows)
```

---

## 9. Common Table Expressions (CTEs)
### 9.1 Basic `WITH` CTE
Defining a named temporary result set for cleaner, modular queries.

```python
run_query("""
WITH dept_averages AS (
    SELECT dept_id, AVG(salary) AS avg_sal
    FROM employees
    GROUP BY dept_id
)
SELECT d.dept_name, ROUND(da.avg_sal, 2) AS avg_salary
FROM dept_averages da
JOIN departments d ON da.dept_id = d.dept_id;
""", "Basic Single CTE")
```

```text
[Cell Execution Output]
=== Basic Single CTE ===
dept_name     | avg_salary
--------------+-----------
Engineering   | 9000.0    
Data Platform | 11287.5   
Marketing     | 6250.0    
(3 rows)
```

---

### 9.2 Chained Multi-Step CTEs
Passing data through sequential processing steps.

```python
run_query("""
WITH high_earners AS (
    SELECT dept_id, salary FROM employees WHERE salary >= 9000
),
high_earner_dept_counts AS (
    SELECT dept_id, COUNT(*) AS cnt FROM high_earners GROUP BY dept_id
)
SELECT d.dept_name, c.cnt AS high_earners_count
FROM high_earner_dept_counts c
JOIN departments d ON c.dept_id = d.dept_id;
""", "Chained Multi-Stage CTEs")
```

```text
[Cell Execution Output]
=== Chained Multi-Stage CTEs ===
dept_name     | high_earners_count
--------------+-------------------
Engineering   | 1                 
Data Platform | 2                 
(2 rows)
```

---

### 9.3 Recursive CTE: Sequence Generator
Generating a sequence of numbers from anchor to termination.

```python
run_query("""
WITH RECURSIVE seq(n) AS (
    SELECT 1          -- Anchor member
    UNION ALL
    SELECT n + 1      -- Recursive member
    FROM seq
    WHERE n < 5       -- Termination condition
)
SELECT n, n * 10 AS score FROM seq;
""", "Recursive CTE (Sequence Generator)")
```

```text
[Cell Execution Output]
=== Recursive CTE (Sequence Generator) ===
n | score
--+------
1 | 10   
2 | 20   
3 | 30   
4 | 40   
5 | 50   
(5 rows)
```

---

## 10. Window / Analytic Functions
### 10.1 Ranking Window Functions
`ROW_NUMBER`, `RANK`, `DENSE_RANK`, and `NTILE` across the dataset.

```python
run_query("""
SELECT 
    name,
    salary,
    ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_num,
    RANK()       OVER (ORDER BY salary DESC) AS rank_num,
    DENSE_RANK() OVER (ORDER BY salary DESC) AS dense_rank_num,
    NTILE(3)     OVER (ORDER BY salary DESC) AS salary_tercile
FROM employees;
""", "Ranking Window Functions")
```

```text
[Cell Execution Output]
=== Ranking Window Functions ===
name            | salary  | row_num | rank_num | dense_rank_num | salary_tercile
----------------+---------+---------+----------+----------------+---------------
Diana Prince    | 11550.0 | 1       | 1        | 1              | 1             
Charlie Brown   | 11025.0 | 2       | 2        | 2              | 1             
Alice Smith     | 9500.0  | 3       | 3        | 3              | 2             
Bob Jones       | 8500.0  | 4       | 4        | 4              | 2             
Fiona Gallagher | 6500.0  | 5       | 5        | 5              | 3             
Evan Wright     | 6000.0  | 6       | 6        | 6              | 3             
(6 rows)
```

---

### 10.2 Partitioned Window Ranking
Computing rankings independently within each department (`PARTITION BY`).

```python
run_query("""
SELECT 
    dept_id,
    name,
    salary,
    ROW_NUMBER() OVER (PARTITION BY dept_id ORDER BY salary DESC) AS rank_in_dept
FROM employees
ORDER BY dept_id, rank_in_dept;
""", "Rank Within Each Department")
```

```text
[Cell Execution Output]
=== Rank Within Each Department ===
dept_id | name            | salary  | rank_in_dept
--------+-----------------+---------+-------------
1       | Alice Smith     | 9500.0  | 1           
1       | Bob Jones       | 8500.0  | 2           
2       | Diana Prince    | 11550.0 | 1           
2       | Charlie Brown   | 11025.0 | 2           
3       | Fiona Gallagher | 6500.0  | 1           
3       | Evan Wright     | 6000.0  | 2           
(6 rows)
```

---

### 10.3 Offset / Value Window Functions (`LAG` & `LEAD`)
Accessing data from previous or subsequent rows without self-joins.

```python
run_query("""
SELECT 
    name,
    hire_date,
    salary,
    LAG(salary, 1)  OVER (ORDER BY hire_date) AS prev_hired_salary,
    salary - LAG(salary, 1) OVER (ORDER BY hire_date) AS diff_from_prev
FROM employees
ORDER BY hire_date;
""", "LAG: Comparing Against Previous Hired Employee")
```

```text
[Cell Execution Output]
=== LAG: Comparing Against Previous Hired Employee ===
name            | hire_date  | salary  | prev_hired_salary | diff_from_prev
----------------+------------+---------+-------------------+---------------
Diana Prince    | 2019-11-20 | 11550.0 | None              | None          
Charlie Brown   | 2020-01-10 | 11025.0 | 11550.0           | -525.0        
Alice Smith     | 2021-03-15 | 9500.0  | 11025.0           | -1525.0       
Bob Jones       | 2022-06-01 | 8500.0  | 9500.0            | -1000.0       
Fiona Gallagher | 2022-09-15 | 6500.0  | 8500.0            | -2000.0       
Evan Wright     | 2023-02-01 | 6000.0  | 6500.0            | -500.0        
(6 rows)
```

---

### 10.4 Running Cumulative Total
Calculating progressive cumulative sums (`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`).

```python
run_query("""
SELECT 
    name,
    hire_date,
    salary,
    SUM(salary) OVER (
        ORDER BY hire_date 
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_payroll_total
FROM employees
ORDER BY hire_date;
""", "Cumulative Running Total")
```

```text
[Cell Execution Output]
=== Cumulative Running Total ===
name            | hire_date  | salary  | running_payroll_total
----------------+------------+---------+----------------------
Diana Prince    | 2019-11-20 | 11550.0 | 11550.0              
Charlie Brown   | 2020-01-10 | 11025.0 | 22575.0              
Alice Smith     | 2021-03-15 | 9500.0  | 32075.0              
Bob Jones       | 2022-06-01 | 8500.0  | 40575.0              
Fiona Gallagher | 2022-09-15 | 6500.0  | 47075.0              
Evan Wright     | 2023-02-01 | 6000.0  | 53075.0              
(6 rows)
```

---

## 11. Views, Triggers & Transactions (TCL)
### 11.1 `CREATE VIEW`
Saving reusable SQL queries as virtual tables.

```python
run_exec("""
CREATE VIEW IF NOT EXISTS v_active_directory AS
SELECT 
    e.emp_id,
    e.name,
    d.dept_name,
    e.salary,
    e.email
FROM employees e
JOIN departments d ON e.dept_id = d.dept_id
WHERE e.status = 'Active';
""")

run_query("SELECT emp_id, name, dept_name, salary FROM v_active_directory LIMIT 3;", "Querying Relational View")
```

```text
[Cell Execution Output]
=== Querying Relational View ===
emp_id | name          | dept_name     | salary 
-------+---------------+---------------+--------
4      | Diana Prince  | Data Platform | 11550.0
3      | Charlie Brown | Data Platform | 11025.0
1      | Alice Smith   | Engineering   | 9500.0 
(3 rows)
```

---

### 11.2 `CREATE TRIGGER` for Audit Logging
Automatically logging updates when salary changes.

```python
run_exec("""
CREATE TABLE salary_audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    emp_id INTEGER,
    old_salary REAL,
    new_salary REAL,
    changed_at TEXT DEFAULT (CURRENT_TIMESTAMP)
);

CREATE TRIGGER trg_audit_salary_update
AFTER UPDATE OF salary ON employees
FOR EACH ROW
WHEN OLD.salary <> NEW.salary
BEGIN
    INSERT INTO salary_audit_log (emp_id, old_salary, new_salary)
    VALUES (OLD.emp_id, OLD.salary, NEW.salary);
END;
""")

# Trigger the audit by updating a salary
run_exec("UPDATE employees SET salary = salary + 500 WHERE emp_id = 1;")
run_query("SELECT log_id, emp_id, old_salary, new_salary, changed_at FROM salary_audit_log;", "Audit Log Recorded by Trigger")
```

```text
[Cell Execution Output]
=== Audit Log Recorded by Trigger ===
log_id | emp_id | old_salary | new_salary | changed_at         
-------+--------+------------+------------+--------------------
1      | 1      | 9500.0     | 10000.0    | 2026-09-29 07:51:09
(1 row)
```

---

### 11.3 Transaction Control (`BEGIN`, `ROLLBACK`, `COMMIT`)
Ensuring atomicity and safely reverting uncommitted transactions.

```python
conn.execute("BEGIN TRANSACTION;")
conn.execute("UPDATE employees SET salary = 999999 WHERE emp_id = 1;")
conn.execute("ROLLBACK;")  # Revert changes

run_query("SELECT emp_id, name, salary FROM employees WHERE emp_id = 1;", "Salary Preserved After Rollback")
```

```text
[Cell Execution Output]
=== Salary Preserved After Rollback ===
emp_id | name        | salary 
-------+-------------+--------
1      | Alice Smith | 10000.0
(1 row)
```

---
