---
topic: datatypes
page_title: String and Binary Formats
section_path: "SQL Data Types > String and Binary"
tags: [string, varchar, nvarchar, char, binary, varbinary, text, collation]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# String and binary data types

Databricks SQL provides `STRING` for all character data and `BINARY` for raw byte sequences. There are no length-limited string types; all strings are variable-length with no declared maximum.

---

## STRING

`STRING` stores UTF-8 encoded character data of arbitrary length.

### Characteristics

- No maximum length limit (bounded only by the maximum row/column size in Delta).
- Fully supports Unicode (UTF-8).
- `VARCHAR` and `VARCHAR(n)` are accepted as syntax but are treated as aliases for `STRING`; the length constraint is informational only and not enforced at runtime.
- `CHAR(n)` and `CHARACTER(n)` are also accepted as aliases for `STRING`.

### Example

```sql
CREATE TABLE test_string (
  name        STRING,
  description STRING,
  code        STRING
);
```

---

## BINARY

`BINARY` stores raw byte sequences (binary data) of arbitrary length.

### Characteristics

- Stores raw bytes without character encoding interpretation.
- No maximum length limit.
- Ordering and comparison is byte-by-byte (unsigned).

### Example

```sql
CREATE TABLE test_binary (
  data     BINARY,
  checksum BINARY
);
```

---

## Notes

- Databricks does not distinguish between `VARCHAR`, `NVARCHAR`, `CHAR`, `NCHAR`, `TEXT`, or `NTEXT`. They all map to `STRING`.
- There is no `VARBINARY(n)` or `IMAGE` type; use `BINARY`.
- Collation is session-level or can be controlled via expressions but is not declared on a column type.
- String comparisons are case-sensitive by default in Databricks SQL.

---

## Translator guidance (LLM-facing)

- ALL SQL Server string types (`VARCHAR`, `VARCHAR(n)`, `VARCHAR(MAX)`, `NVARCHAR`, `NVARCHAR(n)`, `NVARCHAR(MAX)`, `CHAR(n)`, `NCHAR(n)`, `TEXT`, `NTEXT`) -> `STRING`.
- No length specifiers are needed. `STRING` has no max length in Databricks; drop all `(n)` and `(MAX)` suffixes.
- SQL Server `VARBINARY`, `VARBINARY(n)`, `VARBINARY(MAX)`, `IMAGE` -> `BINARY`.
- SQL Server `UNIQUEIDENTIFIER` -> `STRING` (store GUIDs as plain strings).
- SQL Server `XML` -> `STRING` (store XML content as text; parse with XPath functions or string manipulation if needed).
- Do not emit `VARCHAR(n)` or `NVARCHAR(n)` in Databricks DDL; always use `STRING`.
- When translating string concatenation, SQL Server `+` operator -> Databricks `CONCAT()` function or `||` operator.
- SQL Server `LEN()` -> Databricks `LENGTH()` or `CHAR_LENGTH()`.
- SQL Server `CHARINDEX(sub, str)` -> Databricks `INSTR(str, sub)` or `LOCATE(sub, str)`.
