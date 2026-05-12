---
topic: commands
page_title: JOIN
section_path: "SQL Command Reference > JOIN"
tags: [join, inner, left, right, full, outer, cross, semi, anti, natural, lateral]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-qry-select-join.html
version: "2026-05-12"
---

# JOIN

A JOIN operation combines rows from two tables (or other table-like sources such as views, subqueries, or table-valued functions) to create a new combined row that can be used in the query.

## Syntax

    relation { [ join_type ] JOIN relation join_criteria
             | NATURAL join_type JOIN relation
             | CROSS JOIN relation }

    join_type:
        [ INNER ] | LEFT [ OUTER ] | RIGHT [ OUTER ] | FULL [ OUTER ]
        | LEFT SEMI | RIGHT SEMI | LEFT ANTI | RIGHT ANTI

    join_criteria:
        ON boolean_expression | USING ( column_name [ , ... ] )

## Join types and semantics

### INNER JOIN

    o1 INNER JOIN o2 ON condition

For each row of o1, produces a row for each row of o2 that matches according to the ON condition. The `INNER` keyword is optional; `JOIN` alone defaults to `INNER JOIN`.

### LEFT OUTER JOIN

    o1 LEFT [OUTER] JOIN o2 ON condition

The result of the inner join is augmented with a row for each row of o1 that has no matches in o2. Columns from o2 contain NULL for unmatched rows.

### RIGHT OUTER JOIN

    o1 RIGHT [OUTER] JOIN o2 ON condition

The result of the inner join is augmented with a row for each row of o2 that has no matches in o1. Columns from o1 contain NULL for unmatched rows.

### FULL OUTER JOIN

    o1 FULL [OUTER] JOIN o2 ON condition

Returns all joined rows, plus one row for each unmatched left-side row (extended with NULLs on the right), plus one row for each unmatched right-side row (extended with NULLs on the left).

### CROSS JOIN

    o1 CROSS JOIN o2

Produces a Cartesian product: every possible combination of rows from o1 and o2. Cannot be combined with an ON or USING clause.

### NATURAL JOIN

    o1 NATURAL [join_type] JOIN o2

Joins on all columns that share the same name in both tables. Common columns appear only once in the output. Cannot be combined with an ON or USING clause.

### LEFT SEMI JOIN

    o1 LEFT SEMI JOIN o2 ON condition

Returns rows from o1 where there is at least one matching row in o2. Only columns from o1 are returned. This is the join-based equivalent of `WHERE EXISTS (SELECT 1 FROM o2 WHERE ...)`.

### RIGHT SEMI JOIN

    o1 RIGHT SEMI JOIN o2 ON condition

Returns rows from o2 where there is at least one matching row in o1. Only columns from o2 are returned.

### LEFT ANTI JOIN

    o1 LEFT ANTI JOIN o2 ON condition

Returns rows from o1 that have **no** matching row in o2. Only columns from o1 are returned. This is the join-based equivalent of `WHERE NOT EXISTS (SELECT 1 FROM o2 WHERE ...)`.

### RIGHT ANTI JOIN

    o1 RIGHT ANTI JOIN o2 ON condition

Returns rows from o2 that have **no** matching row in o1. Only columns from o2 are returned.

### LATERAL JOIN

    o1 [LEFT] JOIN LATERAL subquery ON condition

A lateral subquery can reference columns from o1 in its definition. The subquery is re-evaluated for each row of o1. This replaces SQL Server's `CROSS APPLY` and `OUTER APPLY`.

## USING clause

    o1 JOIN o2 USING (col1, col2)

Shorthand for joining on identically named columns. The join columns appear once in the result.

## Notes

- Comma-separated tables (e.g., `FROM t1, t2 WHERE ...`) produce an implicit CROSS JOIN filtered by the WHERE clause.
- INNER JOIN without an ON clause produces a Cartesian product (same as CROSS JOIN).
- SEMI and ANTI joins are natively supported in Databricks SQL. SQL Server does not have explicit SEMI/ANTI JOIN keywords.
- LATERAL subqueries are supported in Databricks Runtime 12.2 LTS+ and replace SQL Server's APPLY syntax.

## Examples

Inner join:

    SELECT e.name, d.department_name
      FROM employees e
      INNER JOIN departments d ON e.dept_id = d.dept_id;

Left outer join:

    SELECT e.name, d.department_name
      FROM employees e
      LEFT JOIN departments d ON e.dept_id = d.dept_id;

Semi join (find employees in active departments):

    SELECT e.*
      FROM employees e
      LEFT SEMI JOIN active_departments ad ON e.dept_id = ad.dept_id;

Anti join (find orphan employees):

    SELECT e.*
      FROM employees e
      LEFT ANTI JOIN departments d ON e.dept_id = d.dept_id;

Lateral join replacing CROSS APPLY:

    -- SQL Server: SELECT o.*, l.* FROM orders o CROSS APPLY get_line_items(o.id) l
    -- Databricks:
    SELECT o.*, l.*
      FROM orders o
      JOIN LATERAL get_line_items(o.id) l;

## Translator guidance (LLM-facing)

- Databricks supports `LEFT SEMI JOIN` and `LEFT ANTI JOIN` natively. When translating SQL Server `WHERE EXISTS (...)` or `WHERE NOT EXISTS (...)`, consider rewriting as SEMI/ANTI JOIN for clarity and performance, or keep the subquery form -- both work.
- Prefer explicit `JOIN ... ON` syntax over comma joins. If the source uses comma-separated tables with WHERE, rewrite as explicit INNER JOIN or CROSS JOIN.
- SQL Server `CROSS APPLY` becomes `JOIN LATERAL (subquery)` or `CROSS JOIN LATERAL (subquery)` in Databricks. `OUTER APPLY` becomes `LEFT JOIN LATERAL (subquery) ON TRUE`.
- Ensure INNER JOIN always has an ON predicate; if missing, warn about Cartesian product risk or convert explicitly to CROSS JOIN.
- NATURAL JOIN cannot have an ON clause; if both appear in the source, prefer explicit `JOIN ... ON` with named columns.
- Databricks does not support the `DIRECTED` keyword (that is Snowflake-specific); omit it during translation.
