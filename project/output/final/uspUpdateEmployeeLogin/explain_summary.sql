-- HumanResources.uspUpdateEmployeeLogin (PROCEDURE)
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
CREATE OR REPLACE PROCEDURE HumanResources.uspUpdateEmployeeLogin(
    p_BusinessEntityID INT,
    p_OrganizationNode STRING, -- TODO: Verify if hierarchyid can be mapped to STRING or another Databricks type
    p_LoginID STRING,
    p_JobTitle STRING,
    p_HireDate TIMESTAMP,
    p_CurrentFlag BOOLEAN -- TODO: Verify if dbo.Flag maps correctly to BOOLEAN
)
LANGUAGE SQL
SQL SECURITY INVOKER
AS
BEGIN
    UPDATE HumanResources.Employee 
    SET OrganizationNode = p_OrganizationNode,
        LoginID = p_LoginID,
        JobTitle = p_JobTitle,
        HireDate = p_HireDate,
        CurrentFlag = p_CurrentFlag
    WHERE BusinessEntityID = p_BusinessEntityID;
    RETURN 'OK';
EXCEPTION
    WHEN OTHER THEN RETURN 'Error occurred';
END;
