---
topic: commands
page_title: QUALIFY
section_path: "SQL Command Reference > QUALIFY"
tags: [qualify, window, row_number, rank, dense_rank, filter, dedup]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select-qualify.html
version: "2026-05-12"
---

# QUALIFY

In a SELECT statement, the QUALIFY clause filters the results of window functions.

QUALIFY does with window functions what HAVING does with aggregate functions and GROUP BY clauses. It provides a concise way to filter rows based on the output of window functions without requiring a subquery.

Supported since Databricks Runtime 10.4.

In the logical execution order, QUALIFY is evaluated after window functions are computed:

1. FROM
2. WHERE
3. GROUP BY
4. HAVING
5. WINDOW (analytic functions)
6. QUALIFY
7. DISTINCT
8. ORDER BY
9. LIMIT / OFFSET

## Syntax

    SELECT column_list
      FROM data_source
      [ WHERE ... ]
      [ GROUP BY ... ]
      [ HAVING ... ]
      QUALIFY predicate
      [ ORDER BY ... ]
      [ LIMIT ... ]

## Parameters

**column_list** -- The columns and expressions in the SELECT projection.

**data_source** -- A table, view, subquery, or table-valued function.

**predicate** -- A boolean expression evaluated after window functions have been computed. Must reference at least one window function, either directly in the predicate or via a column alias from the SELECT list.

## Requirements

- QUALIFY requires at least one window function to be present, either in the SELECT list or inside the QUALIFY predicate itself.
- The QUALIFY predicate **cannot** contain aggregate functions directly; aggregates must be computed in a prior phase (GROUP BY / HAVING).
- Expressions in the SELECT list (including window functions) may be referenced by column alias in QUALIFY.

## Notes

- QUALIFY is not part of the ANSI SQL standard but is widely supported (Databricks, Snowflake, and others).
- Prior to QUALIFY, the typical pattern was to wrap the query in a subquery and filter with WHERE. QUALIFY eliminates this nesting.
- QUALIFY is especially useful for deduplication patterns (e.g., keeping the first row per partition).

## Examples

### Basic deduplication with ROW_NUMBER

Keep only the most recent order per customer:

    SELECT customer_id, order_id, order_date, amount
      FROM orders
      QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) = 1;

### Using a SELECT alias in QUALIFY

    SELECT customer_id, order_id, order_date,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) AS rn
      FROM orders
      QUALIFY rn = 1;

### Equivalent subquery pattern (before QUALIFY)

    SELECT *
      FROM (
        SELECT customer_id, order_id, order_date, amount,
               ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) AS rn
          FROM orders
      ) sub
      WHERE rn = 1;

### QUALIFY with RANK for top-N per group

Get the top 3 highest-paid employees per department:

    SELECT dept_id, employee_name, salary
      FROM employees
      QUALIFY RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) <= 3;

### QUALIFY with DENSE_RANK

    SELECT product_id, category, revenue,
           DENSE_RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS dr
      FROM products
      QUALIFY dr <= 5;

### QUALIFY after GROUP BY and HAVING

    SELECT category, SUM(amount) AS total,
           RANK() OVER (ORDER BY SUM(amount) DESC) AS revenue_rank
      FROM sales
      GROUP BY category
      HAVING SUM(amount) > 1000
      QUALIFY revenue_rank <= 10;

## Translator guidance (LLM-facing)

- Use QUALIFY instead of a subquery + WHERE pattern for window function filtering. This is the preferred Databricks idiom and produces cleaner, more readable SQL.
- When translating T-SQL patterns like `SELECT * FROM (SELECT ..., ROW_NUMBER() OVER(...) AS rn FROM t) sub WHERE rn = 1`, rewrite using `QUALIFY ROW_NUMBER() OVER(...) = 1`.
- Prefer aliasing window results (e.g., `AS rn`) and writing `QUALIFY rn = 1` for clarity.
- QUALIFY cannot contain aggregate functions directly. If the source mixes aggregates and window functions in a filter, split them: aggregates go in HAVING, window predicates go in QUALIFY.
- QUALIFY requires at least one window function either in the SELECT list or in the QUALIFY predicate itself. If neither is present, the query will fail.
- SQL Server does not support QUALIFY, so all migrations from T-SQL involving window function filtering are candidates for QUALIFY rewriting.
