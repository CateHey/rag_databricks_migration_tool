---
topic: datatypes
page_title: Numeric Data Types
section_path: "SQL Data Types > Numeric"
tags: [tinyint, smallint, int, bigint, float, double, decimal, numeric, number, money]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# Numeric data types

Databricks SQL supports a full set of numeric data types for storing integers, fixed-point decimals, and floating-point numbers.

---

## Integer types

Databricks provides four distinct integer types, each with a fixed byte width and range:

### TINYINT

- **Size:** 1 byte (8 bits)
- **Range:** -128 to 127

### SMALLINT

- **Size:** 2 bytes (16 bits)
- **Range:** -32,768 to 32,767

### INT (INTEGER)

- **Size:** 4 bytes (32 bits)
- **Range:** -2,147,483,648 to 2,147,483,647

### BIGINT

- **Size:** 8 bytes (64 bits)
- **Range:** -9,223,372,036,854,775,808 to 9,223,372,036,854,775,807

### Example -- integer types in a table

```sql
CREATE TABLE test_integers (
  tiny_col   TINYINT,
  small_col  SMALLINT,
  int_col    INT,
  big_col    BIGINT
);
```

---

## Fixed-point type

### DECIMAL (NUMERIC, DEC)

`DECIMAL(p, s)` stores exact numeric values with user-defined precision and scale.

- **Precision (p):** Total number of digits. Maximum is 38. Default is 10.
- **Scale (s):** Number of digits to the right of the decimal point. Default is 0.

`NUMERIC` and `DEC` are synonyms for `DECIMAL`.

### Example -- fixed-point type in a table

```sql
CREATE TABLE test_decimal (
  price      DECIMAL(10, 2),
  quantity   DECIMAL(18, 0),
  ratio      DECIMAL(38, 10)
);
```

---

## Floating-point types

Databricks supports two IEEE 754 floating-point types:

### FLOAT (REAL)

- **Size:** 4 bytes (32 bits), single precision
- **Precision:** Approximately 7 decimal digits
- `REAL` is a synonym for `FLOAT`

### DOUBLE (DOUBLE PRECISION)

- **Size:** 8 bytes (64 bits), double precision
- **Precision:** Approximately 15 decimal digits
- `DOUBLE PRECISION` is a synonym for `DOUBLE`

### Special floating-point values

- `NaN` -- Not a Number
- `Infinity` / `-Infinity`

### Example -- floating-point types in a table

```sql
CREATE TABLE test_float (
  float_col   FLOAT,
  double_col  DOUBLE
);
```

---

## Notes

- Databricks uses `DECIMAL` as the primary fixed-point type, not `NUMBER` (unlike Snowflake).
- Integer types (TINYINT, SMALLINT, INT, BIGINT) are true fixed-width types with distinct storage sizes, not aliases for a single numeric type.
- Arithmetic overflow on integer types raises an error at runtime.
- `FLOAT` and `DOUBLE` are distinct sizes (4-byte vs 8-byte), unlike Snowflake where all float variants map to 64-bit.

---

## Translator guidance (LLM-facing)

- SQL Server `MONEY` / `SMALLMONEY` -> `DECIMAL(19,4)`.
- SQL Server `NUMERIC(p,s)` -> `DECIMAL(p,s)` (direct replacement).
- SQL Server `REAL` -> `FLOAT` (4-byte) or `DOUBLE` (8-byte) depending on precision needs.
- SQL Server `FLOAT` (which is 8-byte by default) -> `DOUBLE`.
- SQL Server `FLOAT(n)` where n <= 24 -> `FLOAT`; where n > 24 -> `DOUBLE`.
- Databricks uses `DECIMAL` not `NUMBER` (unlike Snowflake). Never emit `NUMBER(p,s)`.
- `TINYINT`, `SMALLINT`, `INT`, `BIGINT` exist natively in Databricks with true fixed-width storage (unlike Snowflake which aliases them all to `NUMBER(38,0)`).
- Preserve precision and scale from SQL Server `DECIMAL`/`NUMERIC` declarations exactly.
- SQL Server `BIT` is not a numeric type in Databricks; map it to `BOOLEAN` instead.
