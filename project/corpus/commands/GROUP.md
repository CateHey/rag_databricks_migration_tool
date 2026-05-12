---
topic: commands
page_title: GROUP BY
section_path: "SQL Command Reference > GROUP BY"
tags: [group, group_by, rollup, cube, grouping_sets, having, filter]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select-groupby.html
version: "2026-05-12"
---

# GROUP BY

Groups rows with the same group-by-item expressions and computes aggregate functions for each resulting group.

A GROUP BY expression can be:
- A column name.
- A number referencing a position in the SELECT list (1-based).
- A general expression.

## Syntax

    SELECT select_list
      FROM table_or_source
      [ WHERE predicate ]
      GROUP BY { group_item | ALL } [ , group_item , ... ]
      [ HAVING aggregate_predicate ]
      [ ORDER BY expr [ ASC | DESC ] ]
      [ LIMIT n ]

Where `group_item` is one of:
- A column reference (e.g., `city`)
- A positional index (e.g., `1` for the first projected column)
- An expression (e.g., `DATE_TRUNC('MONTH', ts)`)
- `ROLLUP ( expr [ , ... ] )`
- `CUBE ( expr [ , ... ] )`
- `GROUPING SETS ( ( expr [ , ... ] ) [ , ... ] )`

## GROUP BY ALL

    SELECT dept, status, COUNT(*) AS cnt
      FROM employees
      GROUP BY ALL;

`GROUP BY ALL` automatically groups by all non-aggregate expressions in the SELECT list. Available in Databricks Runtime 12.2 LTS and above. This is a convenience shorthand that avoids repeating column names.

## ROLLUP

    GROUP BY ROLLUP (expr1, expr2, ...)

Produces hierarchical subtotals. A ROLLUP with N expressions generates N+1 grouping sets, progressively aggregating from the most detailed level to the grand total.

Example: `GROUP BY ROLLUP (state, city)` generates:
1. (state, city) -- detail
2. (state) -- subtotal per state
3. () -- grand total

## CUBE

    GROUP BY CUBE (expr1, expr2, ...)

Produces all possible combinations of grouping sets. A CUBE with N expressions generates 2^N grouping sets. Useful for multi-dimensional summaries.

Example: `GROUP BY CUBE (state, city)` generates:
1. (state, city)
2. (state)
3. (city)
4. () -- grand total

## GROUPING SETS

    GROUP BY GROUPING SETS ( (expr1, expr2), (expr1), () )

Computes multiple independent group-by clauses in a single query. Each grouping set is a parenthesized list of dimensions.

Equivalences:
- `GROUP BY GROUPING SETS (a)` is equivalent to `GROUP BY a`
- `GROUP BY GROUPING SETS (a, b)` is equivalent to `(GROUP BY a) UNION ALL (GROUP BY b)`

## FILTER clause on aggregates

    SELECT dept,
           COUNT(*) AS total,
           COUNT(*) FILTER (WHERE status = 'active') AS active_count
      FROM employees
      GROUP BY dept;

The `FILTER (WHERE ...)` clause restricts an aggregate to rows matching the condition. This replaces the common `CASE WHEN ... END` pattern inside aggregates and is cleaner and more readable.

Equivalent CASE WHEN pattern:

    COUNT(CASE WHEN status = 'active' THEN 1 END) AS active_count

## HAVING

    HAVING aggregate_predicate

Filters groups **after** aggregation. Can only reference grouped columns, aggregate expressions, or expressions derived from them.

## GROUPING function

    GROUPING(expr)

Returns 1 if the row is a subtotal for the given expression (i.e., the expression is aggregated away), 0 otherwise. Useful with ROLLUP, CUBE, and GROUPING SETS to identify subtotal rows.

## Notes

- Columns in the SELECT list must be either grouped (appear in GROUP BY), aggregated, or constants.
- Positional references (e.g., `GROUP BY 1, 2`) are supported but less readable; prefer explicit column names.
- `GROUP BY ALL` requires Databricks Runtime 12.2 LTS or above.
- The `FILTER` clause is supported on all aggregate functions in Databricks SQL.
- `HAVING` filters after grouping; `WHERE` filters before grouping.

## Examples

Basic grouping with HAVING:

    SELECT dept, COUNT(*) AS n, SUM(salary) AS payroll
      FROM employees
      GROUP BY dept
      HAVING COUNT(*) > 5;

GROUP BY ALL:

    SELECT dept, status, AVG(salary) AS avg_sal
      FROM employees
      GROUP BY ALL;

ROLLUP with NULLS LAST:

    SELECT state, city,
           SUM(revenue) AS total_revenue
      FROM sales
      GROUP BY ROLLUP (state, city)
      ORDER BY state, city NULLS LAST;

CUBE:

    SELECT state, city, SUM(profit) AS profit
      FROM sales
      GROUP BY CUBE (state, city)
      ORDER BY state, city NULLS LAST;

GROUPING SETS:

    SELECT COUNT(*), medical_license, radio_license
      FROM nurses
      GROUP BY GROUPING SETS (medical_license, radio_license);

FILTER clause:

    SELECT dept,
           SUM(salary) AS total_sal,
           SUM(salary) FILTER (WHERE tenure_years > 5) AS senior_sal
      FROM employees
      GROUP BY dept;

## Translator guidance (LLM-facing)

- Preserve GROUP BY semantics; avoid inventing columns or grouping keys.
- When source uses positional references (e.g., `GROUP BY 1, 2`), maintain them only if unambiguous; prefer explicit column names when clarity matters.
- For T-SQL migrations that simulate `GROUPING SETS` with `UNION ALL`, prefer Databricks `GROUP BY GROUPING SETS` directly.
- For hierarchical summaries, translate T-SQL multi-step rollups to a single `GROUP BY ROLLUP`.
- Keep `ORDER BY` consistent with expected subtotal layout; consider `NULLS LAST` for rollups.
- `GROUP BY ALL` is a convenient shorthand available in Runtime 12.2+; use it when all non-aggregate SELECT expressions should be grouped and the target runtime supports it.
- Replace `CASE WHEN ... END` inside aggregates with the `FILTER (WHERE ...)` clause for cleaner syntax. For example, `COUNT(CASE WHEN x > 0 THEN 1 END)` becomes `COUNT(*) FILTER (WHERE x > 0)`.
- `GROUPING()` and `GROUPING_ID()` work identically to SQL Server for identifying subtotal rows in ROLLUP/CUBE/GROUPING SETS output.
