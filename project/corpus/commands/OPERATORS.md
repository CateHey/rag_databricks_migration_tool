---
topic: commands
page_title: Operators
section_path: "SQL Reference > Operators"
tags: [union, intersect, except, minus, exists, in, any, all, between, like, rlike, operators]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select-setops.html
version: "2026-05-12"
---

# Operators

Databricks SQL supports a comprehensive set of operators including arithmetic, comparison, logical, set, and subquery operators.

## Arithmetic operators

- `+` (addition)
- `-` (subtraction / unary negation)
- `*` (multiplication)
- `/` (division)
- `%` (modulo)
- `div` (integer division)

## Comparison operators

- `=` (equal to)
- `!=`, `<>` (not equal to)
- `<` (less than)
- `<=` (less than or equal to)
- `>` (greater than)
- `>=` (greater than or equal to)
- `<=>` (null-safe equality; returns TRUE when both sides are NULL)

## Logical operators

- `AND` -- True if both conditions are true.
- `OR` -- True if at least one condition is true.
- `NOT` -- Negates a condition.
- `BETWEEN low AND high` -- True if value is within the range (inclusive).
- `NOT BETWEEN low AND high` -- Negation of BETWEEN.

## Pattern matching

- `LIKE pattern` -- Case-sensitive pattern matching. `%` matches any sequence of characters; `_` matches a single character.
- `NOT LIKE pattern` -- Negation of LIKE.
- `ILIKE pattern` -- Case-insensitive LIKE (Databricks Runtime 10.4+).
- `RLIKE pattern` / `REGEXP pattern` -- Regular expression matching (Java regex syntax).
- `NOT RLIKE pattern` -- Negation of RLIKE.

## Set operators

Set operators combine the results of two or more SELECT statements.

### UNION and UNION ALL

    select_statement UNION [ ALL | DISTINCT ] select_statement

- `UNION ALL` -- Combines all rows from both queries, including duplicates.
- `UNION` or `UNION DISTINCT` -- Combines rows and removes duplicates.

### INTERSECT

    select_statement INTERSECT [ ALL | DISTINCT ] select_statement

Returns rows that appear in both result sets.

### EXCEPT (also MINUS)

    select_statement EXCEPT [ ALL | DISTINCT ] select_statement
    select_statement MINUS [ ALL | DISTINCT ] select_statement

Returns rows from the first result set that do not appear in the second. `EXCEPT` and `MINUS` are synonyms in Databricks.

### Precedence

`INTERSECT` has higher precedence than `UNION` and `EXCEPT`/`MINUS`. Use parentheses to override the default precedence:

    (SELECT ... UNION ALL SELECT ...) INTERSECT SELECT ...

## Subquery operators

### EXISTS / NOT EXISTS

    WHERE [NOT] EXISTS (subquery)

Returns TRUE if the subquery returns at least one row.

### IN / NOT IN

    WHERE expr [NOT] IN (subquery)
    WHERE expr [NOT] IN (value1, value2, ...)

Tests membership. Be cautious with `NOT IN` when the subquery can return NULLs -- a NULL in the list causes `NOT IN` to return NULL (not TRUE). Prefer `NOT EXISTS` to avoid this pitfall.

### ANY / SOME / ALL

    WHERE expr operator ANY (subquery)
    WHERE expr operator ALL (subquery)

- `ANY` / `SOME` -- True if the comparison is true for at least one value returned by the subquery.
- `ALL` -- True if the comparison is true for every value returned by the subquery.

## Null-related operators

- `IS NULL` / `IS NOT NULL` -- Tests for NULL.
- `<=>` -- Null-safe equality (both NULL returns TRUE, NULL vs non-NULL returns FALSE).
- `COALESCE(expr1, expr2, ...)` -- Returns the first non-NULL expression.
- `NULLIF(expr1, expr2)` -- Returns NULL if the expressions are equal.
- `NVL(expr1, expr2)` -- Alias for `COALESCE` with two arguments.
- `NVL2(expr1, expr2, expr3)` -- Returns expr2 if expr1 is not NULL, else expr3.
- `IFNULL(expr1, expr2)` -- Alias for `COALESCE` with two arguments.

## Notes

- `<>` and `!=` are both "not equal to"; both are supported.
- Set operators require matching column counts and compatible types across the combined queries.
- `EXCEPT` and `MINUS` are interchangeable in Databricks.
- Use parentheses to control evaluation order when mixing logical operators or set operators.
- The `<=>` null-safe equality operator has no equivalent in SQL Server; it replaces patterns like `(a = b OR (a IS NULL AND b IS NULL))`.

## Examples

UNION ALL:

    SELECT name, dept FROM employees_us
    UNION ALL
    SELECT name, dept FROM employees_eu;

INTERSECT:

    SELECT customer_id FROM orders_2024
    INTERSECT
    SELECT customer_id FROM orders_2025;

EXCEPT:

    SELECT product_id FROM all_products
    EXCEPT
    SELECT product_id FROM discontinued_products;

EXISTS:

    SELECT e.name
      FROM employees e
      WHERE EXISTS (SELECT 1 FROM managers m WHERE m.id = e.manager_id);

RLIKE (regex):

    SELECT * FROM logs WHERE message RLIKE '(?i)error|warn|fatal';

BETWEEN:

    SELECT * FROM orders WHERE order_date BETWEEN '2025-01-01' AND '2025-12-31';

Null-safe equality:

    SELECT * FROM t1 JOIN t2 ON t1.key <=> t2.key;

## Translator guidance (LLM-facing)

- `EXCEPT` is the same as `MINUS` in Databricks; both are valid. Prefer `EXCEPT` for ANSI SQL compatibility.
- `INTERSECT` has higher precedence than `UNION` and `EXCEPT`; when mixing set operators, use parentheses to make intent clear.
- For membership tests, preserve the source pattern (`IN`, `EXISTS`, `ANY`, `ALL`); avoid unnecessary rewrites unless the source has a known pitfall (e.g., `NOT IN` with NULLs).
- `= ANY(subquery)` is equivalent to `IN (subquery)`; both work in Databricks. Retain whichever form appears in the source for clarity.
- SQL Server's `ISNULL(a, b)` should be translated to `COALESCE(a, b)` or `IFNULL(a, b)` in Databricks (both work). Do not use `ISNULL` as it is not a Databricks function.
- Databricks supports `ILIKE` for case-insensitive pattern matching (Runtime 10.4+). SQL Server patterns using `LIKE` with `COLLATE` for case insensitivity can be simplified to `ILIKE`.
- `RLIKE` / `REGEXP` use Java regex syntax. SQL Server `LIKE` patterns with `[a-z]` character classes do not work; translate to `RLIKE '[a-z]'` regex equivalent.
- The null-safe equality operator `<=>` replaces verbose null-check patterns from SQL Server.
