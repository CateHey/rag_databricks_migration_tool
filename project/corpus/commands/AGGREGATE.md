---
topic: commands
page_title: Aggregate Functions
section_path: "SQL Functions > Aggregate Functions"
tags: [aggregate, count, sum, avg, min, max, stddev, variance, percentile, collect_list, collect_set, array_agg, mode]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-functions-builtin.html#aggregate-functions
version: "2026-05-12"
---

# Aggregate Functions

Aggregate functions operate on values across rows to perform calculations such as sum, average, counts, min/max, standard deviation, percentiles, and estimation. An aggregate function consumes zero, one, or more input rows and produces a **single** output value. (In contrast, scalar functions produce one output per input row.)

## Usage

- Typically used with `GROUP BY`, or over the entire result set if no grouping is specified.
- `DISTINCT` is supported by many aggregates (e.g., `COUNT(DISTINCT col)`).
- The `FILTER (WHERE ...)` clause can restrict any aggregate to a subset of rows.
- Many aggregate functions can also be used as window functions with the `OVER` clause.

## General Aggregation

- `ANY_VALUE(expr)` -- Returns an arbitrary value from the group.
- `AVG(expr)` -- Returns the arithmetic mean.
- `CORR(expr1, expr2)` -- Returns the Pearson correlation coefficient.
- `COUNT(*)` -- Counts all rows. `COUNT(expr)` counts non-NULL values. `COUNT(DISTINCT expr)` counts distinct non-NULL values.
- `COUNT_IF(expr)` -- Counts rows where the boolean expression is true.
- `COVAR_POP(expr1, expr2)` -- Population covariance.
- `COVAR_SAMP(expr1, expr2)` -- Sample covariance.
- `FIRST(expr)` / `FIRST_VALUE(expr)` -- Returns the first value in the group (order-dependent).
- `LAST(expr)` / `LAST_VALUE(expr)` -- Returns the last value in the group (order-dependent).
- `MAX(expr)` -- Returns the maximum value.
- `MAX_BY(expr1, expr2)` -- Returns `expr1` for the row where `expr2` is maximum.
- `MIN(expr)` -- Returns the minimum value.
- `MIN_BY(expr1, expr2)` -- Returns `expr1` for the row where `expr2` is minimum.
- `MODE(expr)` -- Returns the most frequent value.
- `SUM(expr)` -- Returns the sum.

## Statistical Functions

- `STDDEV(expr)` / `STDDEV_SAMP(expr)` -- Sample standard deviation.
- `STDDEV_POP(expr)` -- Population standard deviation.
- `VARIANCE(expr)` / `VAR_SAMP(expr)` -- Sample variance.
- `VAR_POP(expr)` -- Population variance.
- `SKEWNESS(expr)` -- Skewness of the distribution.
- `KURTOSIS(expr)` -- Kurtosis of the distribution.
- `REGR_SLOPE`, `REGR_INTERCEPT`, `REGR_R2`, `REGR_COUNT`, `REGR_AVGX`, `REGR_AVGY`, `REGR_SXX`, `REGR_SXY`, `REGR_SYY` -- Linear regression functions.

## Percentile Functions

- `PERCENTILE(expr, p)` -- Exact percentile (equivalent to `PERCENTILE_CONT`).
- `PERCENTILE_CONT(p) WITHIN GROUP (ORDER BY expr)` -- Continuous percentile (interpolated).
- `PERCENTILE_DISC(p) WITHIN GROUP (ORDER BY expr)` -- Discrete percentile (actual value).
- `PERCENTILE_APPROX(expr, p [, accuracy])` -- Approximate percentile using t-Digest.
- `MEDIAN(expr)` -- Shorthand for the 50th percentile.

## Collection Aggregation

- `COLLECT_LIST(expr)` -- Collects values into an array (duplicates preserved). Equivalent to `ARRAY_AGG`.
- `COLLECT_SET(expr)` -- Collects distinct values into an array.
- `ARRAY_AGG(expr)` -- Alias for `COLLECT_LIST`.

## Approximate / Estimation

- `APPROX_COUNT_DISTINCT(expr)` -- HyperLogLog-based approximate distinct count.
- `APPROX_PERCENTILE(expr, p [, accuracy])` -- Approximate percentile.

## Bitwise Aggregation

- `BIT_AND(expr)` -- Bitwise AND across all values.
- `BIT_OR(expr)` -- Bitwise OR across all values.
- `BIT_XOR(expr)` -- Bitwise XOR across all values.

## Boolean Aggregation

- `BOOL_AND(expr)` -- True if all values are true.
- `BOOL_OR(expr)` -- True if any value is true.
- `EVERY(expr)` -- Alias for `BOOL_AND`.
- `SOME(expr)` / `ANY(expr)` -- Alias for `BOOL_OR`.

## FILTER clause

Any aggregate function can include a FILTER clause:

    aggregate_function(expr) FILTER (WHERE condition)

This restricts the aggregate to rows matching the condition. It is cleaner than the equivalent CASE WHEN pattern.

## Examples

Count and sum by group:

    SELECT dept, COUNT(*) AS n, SUM(salary) AS payroll
      FROM employees
      GROUP BY dept;

Distinct count vs approximate:

    SELECT COUNT(DISTINCT user_id) AS exact_uv,
           APPROX_COUNT_DISTINCT(user_id) AS approx_uv
      FROM events;

String aggregation (replacing SQL Server STRING_AGG):

    -- SQL Server: SELECT dept, STRING_AGG(name, ', ') WITHIN GROUP (ORDER BY name) FROM employees GROUP BY dept
    -- Databricks:
    SELECT dept,
           ARRAY_JOIN(COLLECT_LIST(name), ', ') AS names
      FROM (SELECT dept, name FROM employees ORDER BY name)
      GROUP BY dept;

    -- Alternative using TRANSFORM + SORT_ARRAY:
    SELECT dept,
           ARRAY_JOIN(SORT_ARRAY(COLLECT_LIST(name)), ', ') AS names
      FROM employees
      GROUP BY dept;

Percentile:

    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY latency_ms) AS p50,
           PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95
      FROM request_metrics;

Collecting values into arrays:

    SELECT dept, COLLECT_LIST(employee_name) AS all_names
      FROM employees
      GROUP BY dept;

    SELECT dept, COLLECT_SET(job_title) AS unique_titles
      FROM employees
      GROUP BY dept;

FILTER clause:

    SELECT dept,
           COUNT(*) AS total,
           COUNT(*) FILTER (WHERE status = 'active') AS active_count,
           AVG(salary) FILTER (WHERE tenure > 5) AS senior_avg_salary
      FROM employees
      GROUP BY dept;

MODE:

    SELECT dept, MODE(job_title) AS most_common_title
      FROM employees
      GROUP BY dept;

## Translator guidance (LLM-facing)

- `COUNT_BIG` does not exist in Databricks. Use `COUNT(*)` which returns BIGINT by default in Databricks SQL. Simply remove `_BIG`.
- `STRING_AGG(expr, delimiter)` from SQL Server should be translated to `ARRAY_JOIN(COLLECT_LIST(expr), delimiter)`. If ordering is required, either pre-sort in a subquery or use `ARRAY_JOIN(SORT_ARRAY(COLLECT_LIST(expr)), delimiter)`.
- `STDEV` / `STDEVP` from SQL Server map to `STDDEV` (or `STDDEV_SAMP`) and `STDDEV_POP` respectively.
- `VAR` / `VARP` from SQL Server map to `VARIANCE` (or `VAR_SAMP`) and `VAR_POP` respectively.
- `APPROX_COUNT_DISTINCT` is available for approximate distinct counting with HyperLogLog; use it for large-scale counts where an approximation is acceptable.
- Databricks does not have `LISTAGG`. Use `ARRAY_JOIN(COLLECT_LIST(...), delimiter)` instead.
- Prefer the `FILTER (WHERE ...)` clause over `CASE WHEN ... END` inside aggregates for conditional aggregation.
- `FIRST` and `LAST` return the first/last value in a group; they are non-deterministic without a defined ordering. Use with caution or pair with `ORDER BY` in a subquery.
- `CHECKSUM_AGG` from SQL Server has no direct equivalent; use `BIT_XOR(HASH(expr))` as an approximation or add a `-- TODO:` comment.
- Do not invent `WITHIN GROUP` orderings for percentile functions; if absent in the source and required by Databricks syntax, add a `-- TODO:` note.
