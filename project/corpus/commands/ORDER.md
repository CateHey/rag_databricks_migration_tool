---
topic: commands
page_title: ORDER BY
section_path: "SQL Command Reference > ORDER BY"
tags: [order, order_by, asc, desc, nulls_first, nulls_last, sort, limit, offset]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select-orderby.html
version: "2026-05-12"
---

# ORDER BY

Specifies the ordering of rows in the result set of a SELECT query.

## Syntax

### Sorting by specific columns

    SELECT ...
      FROM ...
      ORDER BY order_item [ , order_item , ... ]
      [ LIMIT n ]
      [ OFFSET m ]

Where:

    order_item ::= { column_alias | position | expr } [ ASC | DESC ] [ NULLS { FIRST | LAST } ]

### Sorting by all columns

    SELECT ...
      FROM ...
      ORDER BY ALL [ ASC | DESC ] [ NULLS { FIRST | LAST } ]

## Parameters

**column_alias** -- Column alias appearing in the query block's SELECT list.
**position** -- Position of an expression in the SELECT list (1-based).
**expr** -- Any valid expression using tables or aliases in the current scope.
**ASC | DESC** -- Specifies ascending or descending order. Default is ASC.
**NULLS FIRST | NULLS LAST** -- Controls placement of NULLs relative to non-NULL values.
**ALL** -- Sorts by all columns in the SELECT list in the order they appear.

## Default NULL ordering

Databricks follows the SQL standard for NULL ordering:
- `ASC` -- NULLS LAST by default (NULLs sort after all non-NULL values)
- `DESC` -- NULLS FIRST by default (NULLs sort before all non-NULL values)

You can override the default with explicit `NULLS FIRST` or `NULLS LAST`.

Note: SQL Server does not support `NULLS FIRST` / `NULLS LAST` and always sorts NULLs as the smallest values. When migrating, add explicit NULL ordering if the source query depends on SQL Server's NULL sort behavior.

## ORDER BY ALL

    SELECT col_1, col_2, col_3
      FROM my_table
      ORDER BY ALL;

Sorts the result by all columns in the SELECT list in their declaration order. Available in Databricks Runtime 12.2 LTS+.

## LIMIT and OFFSET

    SELECT *
      FROM employees
      ORDER BY hire_date DESC
      LIMIT 10
      OFFSET 20;

`LIMIT` restricts the number of rows returned. `OFFSET` skips the first N rows before returning results. Together they enable pagination.

## Notes

- ORDER BY is evaluated **after** the SELECT list and QUALIFY (if present) have been computed.
- You can sort by column aliases defined in the SELECT projection.
- Sorting by position (e.g., `ORDER BY 1`) is supported but less readable; prefer aliases when possible.
- ORDER BY without LIMIT does not guarantee deterministic results if there are ties in the sort key.
- ORDER BY ALL cannot be combined with expressions or mixed ASC/DESC on individual columns.

## Examples

Basic ordering:

    SELECT name, salary
      FROM employees
      ORDER BY salary DESC;

Explicit NULL ordering:

    SELECT name, commission
      FROM employees
      ORDER BY commission ASC NULLS FIRST;

Ordering by position:

    SELECT name, hire_date, salary
      FROM employees
      ORDER BY 2 DESC, 3 ASC;

ORDER BY ALL:

    SELECT dept, name, salary
      FROM employees
      ORDER BY ALL;

Pagination with LIMIT and OFFSET:

    SELECT *
      FROM products
      ORDER BY product_name
      LIMIT 25 OFFSET 50;

Replacing TOP with LIMIT:

    -- SQL Server: SELECT TOP 5 * FROM employees ORDER BY salary DESC
    -- Databricks:
    SELECT * FROM employees ORDER BY salary DESC LIMIT 5;

## Translator guidance (LLM-facing)

- Preserve explicit ORDER BY order and NULLs placement; do not omit ASC/DESC if meaning could change.
- If T-SQL uses `SELECT TOP n ... ORDER BY`, rewrite as `SELECT ... ORDER BY ... LIMIT n`.
- Databricks supports `NULLS FIRST` / `NULLS LAST` natively, which SQL Server does not. When migrating queries where NULL sort order matters, add explicit NULLS directives. SQL Server treats NULLs as the smallest values (equivalent to `NULLS FIRST` for ASC, which differs from the Databricks default of `NULLS LAST` for ASC).
- Ensure ORDER BY appears **after** QUALIFY when both clauses exist in the Databricks translation.
- `ORDER BY ALL` is a Databricks convenience (Runtime 12.2+); only use it when all SELECT columns should define the sort order.
- `OFFSET ... ROWS FETCH NEXT ... ROWS ONLY` (T-SQL pagination) should be rewritten as `LIMIT ... OFFSET ...`.
