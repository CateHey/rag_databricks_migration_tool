---
topic: scripting
page_title: Databricks SQL Scripting Reference
section_path: "Databricks SQL > Scripting"
tags: [procedure, create_procedure, declare, set, begin, end, if, elseif, case, while, for, loop, iterate, leave, exception, return, variable, cursor, compound, scripting]
url: https://docs.databricks.com/en/sql/language-manual/sql-ref-syntax-compound.html
version: "2026-05-12"
---

# Databricks SQL Scripting Reference

Databricks SQL scripting provides compound statements that allow you to write procedural logic directly in SQL. This includes stored procedures, variable declarations, control flow, loops, and exception handling. SQL scripting is the primary mechanism for migrating T-SQL stored procedures to Databricks.

## CREATE PROCEDURE

Creates a stored procedure. Procedures encapsulate reusable SQL logic and support input, output, and bidirectional parameters.

### Syntax

```sql
CREATE [OR REPLACE] PROCEDURE procedure_name(
    [IN | OUT | INOUT] param_name data_type [DEFAULT expr] [, ...]
)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    -- procedure body
END;
```

### Parameter modes

- **IN** (default): Input-only. The caller passes a value in; modifications inside the procedure are not visible to the caller.
- **OUT**: Output-only. The procedure assigns a value that is returned to the caller.
- **INOUT**: Bidirectional. The caller passes a value in, and the procedure can modify it and return the updated value.

### Example

```sql
CREATE OR REPLACE PROCEDURE update_salary(
    IN p_employee_id INT,
    IN p_new_salary DECIMAL(10,2),
    OUT p_status STRING
)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    UPDATE employees SET salary = p_new_salary WHERE employee_id = p_employee_id;
    SET p_status = 'Success';
END;
```

### Calling a procedure

```sql
CALL update_salary(101, 75000.00, p_status);
```

## Variable declaration and assignment

### DECLARE

Declares a local variable within a compound statement (BEGIN...END block). Variables must be declared before any executable statements in the block.

```sql
DECLARE var_name data_type [DEFAULT value];
```

### SET

Assigns a value to a previously declared variable.

```sql
SET var_name = expression;
```

### SET from query

```sql
SET var_name = (SELECT column FROM table WHERE condition LIMIT 1);
```

### Example

```sql
BEGIN
    DECLARE v_count INT DEFAULT 0;
    DECLARE v_name STRING;

    SET v_count = (SELECT COUNT(*) FROM employees);
    SET v_name = 'John';
END;
```

## Control flow

### IF / ELSEIF / ELSE

Conditional branching based on boolean expressions.

```sql
IF condition THEN
    statements;
ELSEIF condition THEN
    statements;
ELSE
    statements;
END IF;
```

### Example

```sql
IF v_count > 100 THEN
    SET v_status = 'Large';
ELSEIF v_count > 10 THEN
    SET v_status = 'Medium';
ELSE
    SET v_status = 'Small';
END IF;
```

### CASE statement

Conditional branching using a CASE expression matched against values.

```sql
CASE expression
    WHEN value1 THEN
        statements;
    WHEN value2 THEN
        statements;
    ELSE
        statements;
END CASE;
```

### Searched CASE

```sql
CASE
    WHEN condition1 THEN
        statements;
    WHEN condition2 THEN
        statements;
    ELSE
        statements;
END CASE;
```

## Loops

### WHILE loop

Repeats statements while a condition is true.

```sql
WHILE condition DO
    statements;
END WHILE;
```

### Example

```sql
DECLARE v_i INT DEFAULT 1;
WHILE v_i <= 10 DO
    INSERT INTO log_table VALUES (v_i, CURRENT_TIMESTAMP());
    SET v_i = v_i + 1;
END WHILE;
```

### FOR loop

Iterates over rows returned by a query.

```sql
FOR var IN (query) DO
    statements;
END FOR;
```

### Example

```sql
FOR emp IN (SELECT employee_id, name FROM employees WHERE active = TRUE) DO
    INSERT INTO audit_log VALUES (emp.employee_id, emp.name, CURRENT_TIMESTAMP());
END FOR;
```

### LOOP with LEAVE

An unconditional loop that requires an explicit LEAVE to exit. Use a label to identify the loop.

```sql
label: LOOP
    statements;
    IF condition THEN
        LEAVE label;
    END IF;
END LOOP;
```

### Example

```sql
DECLARE v_counter INT DEFAULT 0;
process_loop: LOOP
    SET v_counter = v_counter + 1;
    IF v_counter > 5 THEN
        LEAVE process_loop;
    END IF;
    INSERT INTO results VALUES (v_counter);
END LOOP;
```

### ITERATE (continue)

Skips the remaining statements in the current loop iteration and continues with the next iteration. Equivalent to SQL Server's CONTINUE.

```sql
label: LOOP
    SET v_counter = v_counter + 1;
    IF v_counter = 3 THEN
        ITERATE label;
    END IF;
    INSERT INTO results VALUES (v_counter);
    IF v_counter >= 5 THEN
        LEAVE label;
    END IF;
END LOOP;
```

### LEAVE (break)

Exits the named loop immediately. Equivalent to SQL Server's BREAK.

```sql
LEAVE label;
```

## Exception handling

Databricks SQL uses EXCEPTION blocks within compound statements to handle errors. This replaces SQL Server's TRY/CATCH pattern.

### Syntax

```sql
BEGIN
    -- statements that may raise errors
EXCEPTION
    WHEN OTHER THEN
        -- error handling logic
        RETURN 'Error occurred';
END;
```

### Example

```sql
CREATE OR REPLACE PROCEDURE safe_insert(IN p_id INT, IN p_name STRING)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    INSERT INTO employees (id, name) VALUES (p_id, p_name);
EXCEPTION
    WHEN OTHER THEN
        RETURN 'Error: Insert failed';
END;
```

### Nested exception handling

```sql
BEGIN
    BEGIN
        -- inner operation
        INSERT INTO table_a VALUES (1, 'test');
    EXCEPTION
        WHEN OTHER THEN
            SET v_error_a = 'Failed on table_a';
    END;

    BEGIN
        -- another operation
        INSERT INTO table_b VALUES (1, 'test');
    EXCEPTION
        WHEN OTHER THEN
            SET v_error_b = 'Failed on table_b';
    END;
END;
```

## RETURN

Returns a value from a stored procedure. Note that unlike Snowflake, the procedure header does not include a RETURNS clause; the RETURN statement is used inside the body only.

```sql
RETURN expression;
```

### Example

```sql
CREATE OR REPLACE PROCEDURE get_employee_count()
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    DECLARE v_count INT;
    SET v_count = (SELECT COUNT(*) FROM employees);
    RETURN v_count;
END;
```

## Cursors

Cursors allow row-by-row processing of query results.

```sql
DECLARE cursor_name CURSOR FOR select_statement;
OPEN cursor_name;
FETCH cursor_name INTO var1 [, var2, ...];
CLOSE cursor_name;
```

### Example

```sql
BEGIN
    DECLARE v_id INT;
    DECLARE v_name STRING;
    DECLARE done BOOLEAN DEFAULT FALSE;
    DECLARE emp_cursor CURSOR FOR SELECT id, name FROM employees;

    OPEN emp_cursor;
    fetch_loop: LOOP
        FETCH emp_cursor INTO v_id, v_name;
        IF done THEN
            LEAVE fetch_loop;
        END IF;
        INSERT INTO processed VALUES (v_id, v_name);
    END LOOP;
    CLOSE emp_cursor;
END;
```

## Translator guidance (LLM-facing)

- SQL Server `CREATE PROCEDURE` -> `CREATE OR REPLACE PROCEDURE` with `LANGUAGE SQL` and `SQL SECURITY INVOKER` clauses added after the parameter list.
- Remove the `@` prefix from ALL parameter and variable names. SQL Server `@emp_id` becomes `emp_id` or `p_emp_id`.
- SQL Server `BEGIN TRY ... END TRY BEGIN CATCH ... END CATCH` -> single `BEGIN ... EXCEPTION WHEN OTHER THEN ... END;` block.
- SQL Server `SET NOCOUNT ON` -> remove entirely. Databricks does not have this concept.
- SQL Server `@@TRANCOUNT`, `BEGIN TRAN`, `BEGIN TRANSACTION`, `COMMIT`, `COMMIT TRANSACTION`, `ROLLBACK`, `ROLLBACK TRANSACTION` -> remove all transaction management statements. Databricks handles transactions differently and these are not used in procedures.
- SQL Server `RAISERROR` and `THROW` -> not directly supported. Use `RETURN` with an error message string, or let the exception propagate.
- SQL Server `EXEC procedure_name` or `EXECUTE procedure_name` -> `CALL procedure_name(...)`. Always use parentheses around arguments.
- SQL Server `PRINT` -> `SELECT` (for debugging output).
- No `$$` delimiters around the procedure body (unlike Snowflake). Databricks uses `BEGIN ... END;` directly.
- No `RETURNS` clause in the procedure header (unlike Snowflake). Procedures use `RETURN` inside the body but do not declare a return type in the signature.
- Parameter modes: `IN` (default, can be omitted), `OUT`, and `INOUT` are supported.
- SQL Server `EXECUTE AS CALLER` -> `SQL SECURITY INVOKER`.
- SQL Server `EXECUTE AS OWNER` -> `SQL SECURITY DEFINER`.
- SQL Server `IF @@ROWCOUNT = 0` -> use a variable: `DECLARE v_rc INT; SET v_rc = (SELECT COUNT(*) FROM ...);`
- SQL Server `WHILE` loops translate directly but use `DO ... END WHILE` instead of `BEGIN ... END`.
- SQL Server `BREAK` -> `LEAVE label;` (requires a labeled loop).
- SQL Server `CONTINUE` -> `ITERATE label;` (requires a labeled loop).
- SQL Server `GOTO` -> not supported. Refactor into loops or conditionals.
- SQL Server temp tables (`#table`) -> use regular tables, temporary views, or CTEs.
- SQL Server `OUTPUT` clause in DML -> not directly supported. Use separate SELECT after DML.
- Always terminate compound statements with semicolons.
- SQL Server `ISNULL()` -> `COALESCE()` or `IFNULL()`.
- SQL Server `SCOPE_IDENTITY()` -> not applicable. Use surrogate key generation strategies appropriate for Databricks.
