---
topic: datatypes
page_title: Data Type Conversion
section_path: "SQL Data Types > Conversion"
tags: [cast, try_cast, convert, implicit, explicit, coercion, type_conversion]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# Data type conversion

Databricks SQL supports both explicit and implicit type conversions (casting) between compatible data types.

---

## Explicit casting

### CAST(expr AS type)

The standard SQL function for converting a value from one type to another. Raises an error if the conversion fails.

```sql
SELECT CAST('2026-05-12' AS DATE);
SELECT CAST(42 AS STRING);
SELECT CAST('123.45' AS DECIMAL(10, 2));
```

### TRY_CAST(expr AS type)

Same as `CAST`, but returns `NULL` instead of raising an error when the conversion fails.

```sql
SELECT TRY_CAST('not-a-number' AS INT);   -- Returns NULL
SELECT TRY_CAST('2026-05-12' AS DATE);    -- Returns 2026-05-12
```

### :: operator

The `::` shorthand operator for casting is supported in Databricks Runtime 14.1 and above.

```sql
SELECT '2026-05-12'::DATE;
SELECT 42::STRING;
SELECT '123.45'::DECIMAL(10, 2);
```

---

## Implicit casting (coercion)

Databricks automatically converts values between compatible types when needed by an operator or function. For example:

- `INT` is promoted to `BIGINT` or `DOUBLE` when combined with those types.
- `STRING` can be implicitly cast to `DATE` or `TIMESTAMP` in date functions.
- Numeric types widen automatically: `TINYINT` -> `SMALLINT` -> `INT` -> `BIGINT` -> `DECIMAL` -> `FLOAT` -> `DOUBLE`.

```sql
-- Implicit promotion: INT + DOUBLE -> DOUBLE
SELECT 1 + 2.5;

-- Implicit string-to-date conversion in date functions
SELECT DATEDIFF(DAY, '2026-01-01', '2026-05-12');
```

---

## Common conversion functions

| Function | Description |
|----------|-------------|
| `CAST(expr AS type)` | Standard explicit cast; errors on failure |
| `TRY_CAST(expr AS type)` | Safe cast; returns NULL on failure |
| `TO_DATE(expr, fmt)` | Convert string to DATE with optional format |
| `TO_TIMESTAMP(expr, fmt)` | Convert string to TIMESTAMP with optional format |
| `DATE_FORMAT(expr, fmt)` | Format a date/timestamp as a string |
| `INT(expr)`, `DOUBLE(expr)`, etc. | Type constructor functions |

---

## Notes

- The `::` operator is convenient but requires Databricks Runtime 14.1+. Use `CAST()` for broader compatibility.
- `TRY_CAST` is the safe conversion mechanism -- it never raises errors, returning `NULL` for invalid conversions.
- Implicit casting follows a well-defined type precedence hierarchy. When in doubt, use explicit casts.
- Databricks does not support SQL Server's `CONVERT(type, expr, style)` syntax.

---

## Translator guidance (LLM-facing)

- SQL Server `CONVERT(type, expr, style)` -> `CAST(expr AS type)` for simple conversions, or `DATE_FORMAT(expr, pattern)` when a date style code is involved.
  - Style 101 (`MM/dd/yyyy`) -> `DATE_FORMAT(expr, 'MM/dd/yyyy')`
  - Style 120 (`yyyy-MM-dd HH:mm:ss`) -> `DATE_FORMAT(expr, 'yyyy-MM-dd HH:mm:ss')`
  - Style 112 (`yyyyMMdd`) -> `DATE_FORMAT(expr, 'yyyyMMdd')`
  - For non-date CONVERT calls, use `CAST(expr AS type)`.
- SQL Server `CAST(expr AS type)` -> `CAST(expr AS type)` (same syntax, adjust the target type name).
- SQL Server `TRY_CAST(expr AS type)` -> `TRY_CAST(expr AS type)` (same behavior: returns NULL on failure).
- SQL Server `TRY_CONVERT(type, expr)` -> `TRY_CAST(expr AS type)`.
- The `::` operator is supported in Databricks (Runtime 14.1+) but `CAST()` is more portable and recommended for generated SQL.
- SQL Server `STR(number)` -> `CAST(number AS STRING)`.
- SQL Server `ISNULL(a, b)` -> `COALESCE(a, b)` or `IFNULL(a, b)`.
- SQL Server `NULLIF(a, b)` -> `NULLIF(a, b)` (same syntax).
- SQL Server `PARSE(string AS type USING culture)` -> `TO_DATE(string, format)` or `TO_TIMESTAMP(string, format)` with explicit format patterns.
- Always prefer `CAST()` over `::` in generated output for maximum compatibility.
