---
topic: datatypes
page_title: Date and Time Data Types
section_path: "SQL Data Types > Date and Time"
tags: [date, timestamp, timestamp_ntz, datetime, datetime2, interval, time, getdate, current_timestamp]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# Date and time data types

Databricks SQL supports date, timestamp, and interval types for temporal data. There is no standalone `TIME` type.

---

## DATE

Stores a calendar date (year, month, day) without time or timezone information.

- **Range:** 0001-01-01 to 9999-12-31
- **Format:** `YYYY-MM-DD`

### Example

```sql
SELECT CAST('2026-05-12' AS DATE);
SELECT DATE'2026-05-12';
```

---

## TIMESTAMP

Stores a date and time with session timezone semantics. Internally stored as a point in time (UTC microseconds), but displayed in the session's local timezone.

- **Precision:** Microsecond (6 fractional digits)
- Also known as `TIMESTAMP_LTZ` (timestamp with local timezone)

### Example

```sql
SELECT CAST('2026-05-12 14:30:00' AS TIMESTAMP);
SELECT TIMESTAMP'2026-05-12 14:30:00';
```

---

## TIMESTAMP_NTZ

Stores a date and time without any timezone information (wall-clock time). This type does not adjust for timezone changes.

- **Precision:** Microsecond (6 fractional digits)
- Available in Databricks Runtime 13.3 LTS and above.
- Also known as `TIMESTAMP WITHOUT TIME ZONE`.

### Example

```sql
SELECT CAST('2026-05-12 14:30:00' AS TIMESTAMP_NTZ);
```

---

## INTERVAL

Represents a duration of time. Databricks supports two categories of intervals:

### Year-month intervals

```sql
INTERVAL value YEAR [TO MONTH]
INTERVAL value MONTH
```

### Day-time intervals

```sql
INTERVAL value DAY [TO HOUR | TO MINUTE | TO SECOND]
INTERVAL value HOUR [TO MINUTE | TO SECOND]
INTERVAL value MINUTE [TO SECOND]
INTERVAL value SECOND
```

### Example

```sql
SELECT CURRENT_TIMESTAMP() + INTERVAL 1 DAY;
SELECT CURRENT_DATE() - INTERVAL 3 MONTH;
```

---

## Notes

- Databricks has no standalone `TIME` data type. Time-only values must be stored as `STRING` or as a `TIMESTAMP` with an arbitrary date component.
- `TIMESTAMP` in Databricks is timezone-aware by default (session timezone). Use `TIMESTAMP_NTZ` for timezone-naive storage.
- Fractional seconds precision is fixed at microseconds (6 digits); SQL Server's `DATETIME2(7)` with 100-nanosecond precision will be truncated to microseconds.
- `CURRENT_TIMESTAMP()` returns a `TIMESTAMP` (timezone-aware) value.
- `CURRENT_DATE()` returns a `DATE` value.

---

## Translator guidance (LLM-facing)

- SQL Server `DATETIME` / `DATETIME2` / `SMALLDATETIME` -> `TIMESTAMP` (or `TIMESTAMP_NTZ` if timezone-naive semantics are required).
- SQL Server `DATE` -> `DATE` (direct mapping).
- SQL Server `TIME` -> `STRING` (no `TIME` type in Databricks). Format as `'HH:mm:ss'` string.
- SQL Server `DATETIMEOFFSET` -> `TIMESTAMP` (timezone-aware).
- `GETDATE()` -> `CURRENT_TIMESTAMP()`.
- `GETUTCDATE()` -> `CURRENT_TIMESTAMP()` when session is set to UTC, or use `date_format(current_timestamp(), 'yyyy-MM-dd HH:mm:ss', 'UTC')` for explicit UTC conversion.
- `SYSDATETIME()` -> `CURRENT_TIMESTAMP()`.
- `DATEADD(unit, n, date)` -> `date + INTERVAL n unit` (e.g., `col + INTERVAL 1 DAY`, `col + INTERVAL 3 MONTH`). For negative intervals use `col - INTERVAL n unit`.
- `DATEDIFF(unit, start, end)` -> `DATEDIFF(unit, start, end)` (same syntax in Databricks).
- `CONVERT(type, expr, style)` for date formatting -> `DATE_FORMAT(expr, pattern)` or `CAST(expr AS type)`.
  - Common style mappings: style 101 -> `'MM/dd/yyyy'`, style 120 -> `'yyyy-MM-dd HH:mm:ss'`, style 112 -> `'yyyyMMdd'`.
- `ISDATE(expr)` -> `TRY_CAST(expr AS DATE) IS NOT NULL`.
- `EOMONTH(date)` -> `LAST_DAY(date)`.
- `FORMAT(date, pattern)` -> `DATE_FORMAT(date, pattern)` (adjust format tokens: SQL Server `yyyy` = Databricks `yyyy`, SQL Server `MM` = Databricks `MM`, etc.).
