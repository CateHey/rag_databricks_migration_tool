---
topic: datatypes
page_title: Logical Data Types
section_path: "SQL Data Types > Logical"
tags: [boolean, bit, true, false, logical]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# Logical data types

Databricks SQL supports a single logical data type: `BOOLEAN`.

---

## BOOLEAN

`BOOLEAN` stores a truth value: `TRUE`, `FALSE`, or `NULL` (unknown).

### Characteristics

- Accepts literal values `TRUE` and `FALSE` (case-insensitive).
- `NULL` represents an unknown or missing truth value.
- Supports standard three-valued logic (ternary logic) with `AND`, `OR`, and `NOT` operators.
- Can be used in expressions (SELECT lists) and predicates (WHERE, HAVING, CASE WHEN).

### Example

```sql
CREATE TABLE test_boolean (
  is_active  BOOLEAN,
  is_deleted BOOLEAN
);

INSERT INTO test_boolean VALUES (TRUE, FALSE), (FALSE, TRUE), (NULL, NULL);

SELECT * FROM test_boolean WHERE is_active = TRUE;
SELECT * FROM test_boolean WHERE is_active IS NOT NULL;
```

### Casting behavior

- `CAST(1 AS BOOLEAN)` -> `TRUE`
- `CAST(0 AS BOOLEAN)` -> `FALSE`
- `CAST(TRUE AS INT)` -> `1`
- `CAST(FALSE AS INT)` -> `0`
- `CAST('true' AS BOOLEAN)` -> `TRUE`
- `CAST('false' AS BOOLEAN)` -> `FALSE`

---

## Notes

- Databricks does not have a `BIT` data type. The SQL Server `BIT` type maps directly to `BOOLEAN`.
- Boolean columns are stored efficiently in Delta Lake's Parquet format.
- In conditional expressions, Databricks supports `IF(condition, true_val, false_val)` as an alternative to `CASE WHEN`.

---

## Translator guidance (LLM-facing)

- SQL Server `BIT` -> `BOOLEAN`.
- SQL Server literal `1` / `0` used as boolean values -> `TRUE` / `FALSE`.
- SQL Server comparisons like `WHERE flag = 1` -> `WHERE flag = TRUE` or simply `WHERE flag`.
- SQL Server comparisons like `WHERE flag = 0` -> `WHERE flag = FALSE` or `WHERE NOT flag`.
- SQL Server `IIF(condition, true_val, false_val)` -> `IF(condition, true_val, false_val)` or `CASE WHEN condition THEN true_val ELSE false_val END`.
- When SQL Server uses `BIT` columns in arithmetic (e.g., `SUM(bit_col)`), cast to INT first: `SUM(CAST(bool_col AS INT))`.
- Do not emit `BIT` in Databricks DDL; always use `BOOLEAN`.
