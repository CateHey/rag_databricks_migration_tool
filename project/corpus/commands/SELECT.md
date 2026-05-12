---
topic: commands
page_title: SELECT
section_path: "SQL Command Reference > SELECT"
tags: [select, all, distinct, limit, except, projection, qualify, lateral_alias]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select.html
version: "2026-05-12"
---

# SELECT

SELECT retrieves result sets from one or more tables, views, or subqueries. It is the most commonly used SQL statement and can serve as a standalone query or as a clause within other statements.

## Syntax

    SELECT [ hints ] [ ALL | DISTINCT ] { named_expression [ , ... ] }
      FROM relation [ , ... ]
      [ LATERAL VIEW ... ]
      [ WHERE boolean_expression ]
      [ GROUP BY expression [ , ... ] ]
      [ HAVING boolean_expression ]
      [ QUALIFY boolean_expression ]
      [ ORDER BY { expression [ ASC | DESC ] [ NULLS { FIRST | LAST } ] } [ , ... ] ]
      [ SORT BY ... ]
      [ CLUSTER BY ... ]
      [ DISTRIBUTE BY ... ]
      [ LIMIT { ALL | expression } ]
      [ OFFSET expression ]

    named_expression:
        expression [ AS alias ]

### Selecting all columns

    SELECT * FROM table_name
    SELECT table_alias.* FROM table_name AS table_alias

### Star with EXCEPT clause

    SELECT * EXCEPT (col1, col2) FROM table_name

This projects all columns except those listed. Databricks does not support `ILIKE`, `REPLACE`, or `RENAME` on star expressions (those are Snowflake-specific).

### Column aliases and lateral alias references

    SELECT col1, col1 + 1 AS col1_plus, col1_plus * 2 AS col1_doubled
      FROM t

Databricks supports lateral column aliases: a column alias defined earlier in the same SELECT list can be referenced by a later expression in that same SELECT list.

### Subqueries

    SELECT *
      FROM (SELECT col1, col2 FROM t) AS sub

Scalar subqueries and correlated subqueries are also supported in the SELECT list and WHERE clause.

## Notes

- `ALL` (default) returns all qualifying rows; `DISTINCT` removes duplicate rows from the projection.
- Databricks uses `LIMIT n` at the end of the query to restrict row counts. There is no `TOP n` keyword.
- `SELECT * EXCEPT (col_list)` removes columns from `*`. This is the only star modifier supported in Databricks SQL.
- Lateral alias references allow expressions later in the SELECT list to reference aliases defined earlier in the same SELECT list (available in Databricks Runtime 12.2 LTS+).
- `QUALIFY` is supported for filtering on window function results (see QUALIFY command).
- Type conversions should use `CAST(expr AS type)` or `expr :: type` syntax.

## Examples

Retrieve all columns:

    SELECT * FROM employees;

Distinct projection:

    SELECT DISTINCT department FROM employees;

Using LIMIT instead of TOP:

    -- SQL Server: SELECT TOP 10 * FROM employees ORDER BY hire_date DESC
    -- Databricks:
    SELECT * FROM employees ORDER BY hire_date DESC LIMIT 10;

Star with EXCEPT:

    SELECT * EXCEPT (ssn, salary) FROM employees;

Lateral alias reference:

    SELECT price, price * 0.1 AS tax, price + tax AS total FROM items;

Subquery in SELECT:

    SELECT e.name,
           (SELECT d.name FROM departments d WHERE d.id = e.dept_id) AS dept_name
      FROM employees e;

## Translator guidance (LLM-facing)

- Replace `TOP N` with `LIMIT N` and position it after `ORDER BY` (if present). If `TOP N WITH TIES` is used, rewrite using a window function with `QUALIFY` or a subquery with `RANK()`.
- Databricks supports `QUALIFY` for window function filtering. When the source filters on window functions in `WHERE` (e.g., `WHERE ROW_NUMBER() OVER(...) = 1`), rewrite using `QUALIFY`.
- Databricks does **not** support `ILIKE`, `REPLACE`, or `RENAME` on star expressions (those are Snowflake-only). Use explicit column lists or `SELECT * EXCEPT (...)` instead.
- Use `CAST(expr AS type)` for type conversions. `TRY_CAST()` is available for safe casting that returns NULL on failure.
- Lateral alias references are available in Runtime 12.2+; for older runtimes, repeat the expression or use a CTE/subquery.
- `SELECT * EXCEPT (...)` is the Databricks equivalent of Snowflake's `EXCLUDE`. Map `EXCLUDE` to `EXCEPT`.
