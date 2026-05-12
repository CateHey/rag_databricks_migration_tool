-- HumanResources.uspUpdateEmployeeHireInfo (PROCEDURE)
-- ===============================================
-- Translation summary (SQL Server to Databricks)
-- Citations:
--   - Databricks Python UDF Reference > Using spark.sql() for data operations > Example: Update with error handling
--   - Databricks Python UDF Reference > Using spark.sql() for data operations > Example: Multiple operations
--   - Databricks SQL Scripting Reference > Exception handling > Example
--   - Databricks SQL Scripting Reference > Variable declaration and assignment > Example
--   - Databricks Python UDF Reference > CREATE FUNCTION > Simple example
--   - Databricks SQL Scripting Reference > CREATE PROCEDURE > Example
--   - Databricks SQL Scripting Reference > CREATE PROCEDURE > Syntax
--   - Databricks Python UDF Reference > CREATE FUNCTION > Syntax
-- Applied fixes: (none)
-- TODOs: (none)
-- ===============================================
CREATE OR REPLACE PROCEDURE HumanResources.uspUpdateEmployeeHireInfo(
    p_BusinessEntityID INT, 
    p_JobTitle STRING, 
    p_HireDate TIMESTAMP, 
    p_RateChangeDate TIMESTAMP, 
    p_Rate DECIMAL(19,4), 
    p_PayFrequency TINYINT, 
    p_CurrentFlag BOOLEAN
)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    UPDATE HumanResources.Employee 
    SET JobTitle = p_JobTitle, 
        HireDate = p_HireDate, 
        CurrentFlag = p_CurrentFlag 
    WHERE BusinessEntityID = p_BusinessEntityID;

    INSERT INTO HumanResources.EmployeePayHistory 
        (BusinessEntityID, RateChangeDate, Rate, PayFrequency) 
    VALUES (p_BusinessEntityID, p_RateChangeDate, p_Rate, p_PayFrequency);

    RETURN 'OK';
EXCEPTION
    WHEN OTHER THEN RETURN 'Error occurred';
END;
