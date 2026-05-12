---
topic: datatypes
page_title: Semi-Structured Data Types
section_path: "SQL Data Types > Semi-Structured"
tags: [array, map, struct, variant, json, semi_structured, complex]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-datatypes.html
version: "2026-05-12"
---

# Semi-structured data types

Databricks SQL provides complex (semi-structured) data types for storing nested, hierarchical, and key-value data: `ARRAY`, `MAP`, `STRUCT`, and `VARIANT`.

---

## ARRAY

An ordered collection of elements, all of the same type.

### Syntax

```sql
ARRAY<element_type>
```

### Example

```sql
CREATE TABLE test_array (
  tags ARRAY<STRING>
);

INSERT INTO test_array VALUES (ARRAY('sql', 'databricks', 'migration'));

SELECT tags[0] FROM test_array;  -- 'sql'
SELECT EXPLODE(tags) FROM test_array;
```

---

## MAP

A collection of key-value pairs where all keys share one type and all values share one type.

### Syntax

```sql
MAP<key_type, value_type>
```

### Example

```sql
CREATE TABLE test_map (
  properties MAP<STRING, STRING>
);

INSERT INTO test_map VALUES (MAP('color', 'blue', 'size', 'large'));

SELECT properties['color'] FROM test_map;  -- 'blue'
```

---

## STRUCT

A named collection of fields, each with its own name and type. Similar to a row or record.

### Syntax

```sql
STRUCT<field1: type1, field2: type2, ...>
```

### Example

```sql
CREATE TABLE test_struct (
  address STRUCT<street: STRING, city: STRING, zip: STRING>
);

INSERT INTO test_struct VALUES (NAMED_STRUCT('street', '123 Main St', 'city', 'Seattle', 'zip', '98101'));

SELECT address.city FROM test_struct;  -- 'Seattle'
```

---

## VARIANT

A semi-structured type that can hold any value including nested structures, similar to JSON. Available in Databricks Runtime 15.3 and above.

### Characteristics

- Can store strings, numbers, booleans, nulls, arrays, and objects.
- Accessed using `:` (colon) notation for field extraction.
- Useful for ingesting raw JSON data without a predefined schema.

### Example

```sql
CREATE TABLE test_variant (
  raw_data VARIANT
);

INSERT INTO test_variant VALUES (PARSE_JSON('{"name": "Alice", "age": 30}'));

SELECT raw_data:name FROM test_variant;    -- 'Alice'
SELECT raw_data:age::INT FROM test_variant; -- 30
```

---

## Notes

- `ARRAY`, `MAP`, and `STRUCT` are strongly typed -- element/field types are declared and enforced.
- `VARIANT` is dynamically typed and schema-on-read (Runtime 15.3+).
- The `:` (colon) operator is the primary way to extract fields from `VARIANT` and nested `STRUCT` data in Databricks.
- Delta Lake natively supports complex types in its Parquet-based storage.
- `EXPLODE()` can be used to unnest `ARRAY` and `MAP` columns into rows.

---

## Translator guidance (LLM-facing)

- SQL Server `XML` -> `STRING` (store as text; parse with `from_json()` if the content is JSON, or use string functions for XML).
- SQL Server JSON operations using `JSON_VALUE(expr, '$.path')` -> Databricks `:` operator: `expr:path` or `GET_JSON_OBJECT(expr, '$.path')`.
- SQL Server `JSON_QUERY(expr, '$.path')` -> `expr:path` (when extracting a nested object or array).
- SQL Server `OPENJSON(expr)` -> `from_json(expr, schema)` combined with `EXPLODE()` to unnest.
- SQL Server `FOR JSON PATH` / `FOR JSON AUTO` -> `TO_JSON(expr)` or `STRUCT`/`MAP` construction with `TO_JSON()`.
- SQL Server `ISJSON(expr)` -> `TRY_CAST(expr AS VARIANT) IS NOT NULL` (Runtime 15.3+) or wrap `from_json()` in a TRY and check for NULL.
- When the source uses a flat relational model but the target benefits from nesting, consider using `STRUCT` to group related columns.
- Prefer `VARIANT` (Runtime 15.3+) for raw JSON ingestion where the schema is unknown or evolving.
- For older runtimes without `VARIANT`, store JSON as `STRING` and use `from_json()` / `get_json_object()` for extraction.
