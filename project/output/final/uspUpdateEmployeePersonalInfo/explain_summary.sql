-- HumanResources.uspUpdateEmployeePersonalInfo (PROCEDURE)
-- ===============================================
-- Translation summary (SQL Server to Databricks)
-- Citations:
--   - Databricks Python UDF Reference > Using spark.sql() for data operations > Example: Multiple operations
--   - Databricks Python UDF Reference > Using spark.sql() for data operations > Example: Update with error handling
--   - Databricks Python UDF Reference > CREATE FUNCTION > Simple example
--   - Databricks Python UDF Reference > Using spark.sql() for data operations > Example: Query and return a result
--   - Databricks Python UDF Reference > CREATE FUNCTION > Calling a Python UDF
--   - Databricks Python UDF Reference > TEMPORARY functions
--   - Databricks Python UDF Reference > CREATE FUNCTION > Syntax
--   - DML Statements > Examples
-- Applied fixes: (none)
-- TODOs: (none)
-- ===============================================
CREATE OR REPLACE PROCEDURE HumanResources.uspUpdateEmployeePersonalInfo(
    p_BusinessEntityID INT,
    p_NationalIDNumber STRING,
    p_BirthDate TIMESTAMP,
    p_MaritalStatus STRING,
    p_Gender STRING
)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    UPDATE HumanResources.Employee 
    SET NationalIDNumber = p_NationalIDNumber,
        BirthDate = p_BirthDate,
        MaritalStatus = p_MaritalStatus,
        Gender = p_Gender
    WHERE BusinessEntityID = p_BusinessEntityID;
    RETURN 'OK';
EXCEPTION
    WHEN OTHER THEN RETURN 'Error occurred';
END;
