---
topic: scripting
page_title: Databricks Python UDF Reference
section_path: "Databricks SQL > Functions > Python UDFs"
tags: [python, udf, create_function, language_python, returns, dollar_quote, spark_sql, function]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-ddl-create-sql-function.html
version: "2026-05-12"
---

# Databricks Python UDF Reference

Databricks supports Python User-Defined Functions (UDFs) registered via SQL. Python UDFs provide an alternative to SQL procedures for complex logic, especially when Python libraries or advanced string/data manipulation is needed. The function body is written in Python and wrapped in dollar-quoted delimiters (`$$`).

## CREATE FUNCTION

### Syntax

```sql
CREATE [OR REPLACE] FUNCTION function_name(
    param_name data_type [, ...]
)
RETURNS return_type
LANGUAGE PYTHON
AS $$
    # Python code here
    return result
$$;
```

### Key elements

- **RETURNS**: Required. Specifies the SQL data type of the value the function returns. Unlike SQL procedures, Python UDFs must declare their return type.
- **LANGUAGE PYTHON**: Required. Tells Databricks to execute the body as Python code.
- **$$ ... $$**: Dollar-quote delimiters that wrap the Python body. Unlike SQL procedures (which use `BEGIN...END`), Python UDFs require these delimiters.

### Simple example

```sql
CREATE OR REPLACE FUNCTION add_numbers(a INT, b INT)
RETURNS INT
LANGUAGE PYTHON
AS $$
    return a + b
$$;
```

### Calling a Python UDF

```sql
SELECT add_numbers(10, 20);
-- Result: 30

SELECT name, add_numbers(base_salary, bonus) AS total_comp
FROM employees;
```

## Using spark.sql() for data operations

Python UDFs can execute SQL statements against Databricks tables using `spark.sql()`. This is particularly useful when migrating T-SQL stored procedures that perform DML operations.

### Example: Update with error handling

```sql
CREATE OR REPLACE FUNCTION update_employee(p_id INT, p_name STRING)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    try:
        spark.sql(f"UPDATE employees SET name = '{p_name}' WHERE id = {p_id}")
        return 'OK'
    except Exception as e:
        return f'Error: {str(e)}'
$$;
```

### Example: Query and return a result

```sql
CREATE OR REPLACE FUNCTION get_employee_name(p_id INT)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    result = spark.sql(f"SELECT name FROM employees WHERE id = {p_id}").collect()
    if len(result) > 0:
        return result[0]['name']
    else:
        return None
$$;
```

### Example: Multiple operations

```sql
CREATE OR REPLACE FUNCTION transfer_employee(
    p_emp_id INT,
    p_new_dept STRING,
    p_effective_date STRING
)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    try:
        # Get current department
        current = spark.sql(f"""
            SELECT department FROM employees WHERE id = {p_emp_id}
        """).collect()

        if len(current) == 0:
            return 'Error: Employee not found'

        old_dept = current[0]['department']

        # Update employee department
        spark.sql(f"""
            UPDATE employees
            SET department = '{p_new_dept}',
                transfer_date = '{p_effective_date}'
            WHERE id = {p_emp_id}
        """)

        # Log the transfer
        spark.sql(f"""
            INSERT INTO transfer_log (employee_id, from_dept, to_dept, transfer_date)
            VALUES ({p_emp_id}, '{old_dept}', '{p_new_dept}', '{p_effective_date}')
        """)

        return 'OK'
    except Exception as e:
        return f'Error: {str(e)}'
$$;
```

## Parameter type mapping

SQL types declared in the function signature are automatically converted to Python types when the function is called.

| SQL Type | Python Type |
|----------|-------------|
| INT, BIGINT | int |
| FLOAT, DOUBLE | float |
| DECIMAL | decimal.Decimal |
| STRING | str |
| BOOLEAN | bool |
| DATE | datetime.date |
| TIMESTAMP | datetime.datetime |
| ARRAY<T> | list |
| MAP<K,V> | dict |
| STRUCT | dict (named fields) |
| BINARY | bytearray |

## Available libraries

Python UDFs have access to the following libraries by default, with no additional configuration:

- **NumPy** - numerical computing
- **Pandas** - data manipulation and analysis
- **Scikit-learn** - machine learning
- **Standard library** - all built-in Python modules (json, re, datetime, math, etc.)

### Using default libraries

```sql
CREATE OR REPLACE FUNCTION parse_json_field(p_json STRING, p_key STRING)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    import json
    data = json.loads(p_json)
    return str(data.get(p_key, ''))
$$;
```

### Example with Pandas

```sql
CREATE OR REPLACE FUNCTION calculate_stats(p_values STRING)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    import pandas as pd
    import json

    values = json.loads(p_values)
    series = pd.Series(values)
    stats = {
        'mean': float(series.mean()),
        'std': float(series.std()),
        'median': float(series.median())
    }
    return json.dumps(stats)
$$;
```

## Custom dependencies with ENVIRONMENT

For libraries not available by default, use the `ENVIRONMENT` clause to specify a Conda environment YAML.

```sql
CREATE OR REPLACE FUNCTION custom_function(p_input STRING)
RETURNS STRING
LANGUAGE PYTHON
ENVIRONMENT (
    dependencies = '["requests==2.31.0", "beautifulsoup4==4.12.0"]'
)
AS $$
    import requests
    from bs4 import BeautifulSoup
    # custom logic using external libraries
    return result
$$;
```

## TEMPORARY functions

Temporary functions exist only for the duration of the session.

```sql
CREATE OR REPLACE TEMPORARY FUNCTION temp_format(val DOUBLE)
RETURNS STRING
LANGUAGE PYTHON
AS $$
    return f"${val:,.2f}"
$$;
```

## Dropping a function

```sql
DROP FUNCTION [IF EXISTS] function_name;
```

## Translator guidance (LLM-facing)

- Use `CREATE FUNCTION` (not `CREATE PROCEDURE`) for Python UDFs. Python code must be in a function, not a procedure.
- `RETURNS` is REQUIRED for Python UDFs. Unlike SQL procedures, the return type must be declared in the header.
- The body must be wrapped in `$$ ... $$` dollar-quote delimiters. Unlike SQL procedures which use `BEGIN...END`, Python UDFs always use dollar quoting.
- `LANGUAGE PYTHON` is required and must appear in the header.
- Convert T-SQL procedural logic to Python. Use Python's native control flow (`if/elif/else`, `for`, `while`) instead of SQL control flow.
- SQL operations within Python use `spark.sql()`. Wrap SQL strings with f-strings or `.format()` to inject parameter values.
- Error handling: use Python `try/except` instead of SQL Server `TRY/CATCH`. Catch `Exception` as a general handler.
- Parameter names do not need the `@` prefix. SQL Server `@param_name` becomes just `param_name`.
- All SQL Server types map to Python types automatically via the parameter type mapping. No explicit casting is needed in the Python body.
- Return values must match the declared `RETURNS` type. Return `None` for SQL NULL.
- For procedures that perform multiple DML operations, wrap all `spark.sql()` calls in a single `try/except` block.
- SQL Server `EXEC`/`EXECUTE` for dynamic SQL -> `spark.sql(sql_string)` in Python.
- SQL Server cursor logic -> Python list comprehensions or `spark.sql().collect()` iteration.
- SQL Server string concatenation with `+` -> Python f-strings or `+` operator (both work in Python).
- SQL Server `ISNULL(a, b)` -> Python `a if a is not None else b` or use `COALESCE` inside `spark.sql()`.
- Prefer Python UDFs over SQL procedures when the logic involves complex string manipulation, JSON parsing, mathematical computations, or when Python libraries provide clearer implementation.
- When the translated procedure needs to return a table/result set, consider using a SQL procedure with `FOR` loop instead, as Python UDFs return scalar values.
