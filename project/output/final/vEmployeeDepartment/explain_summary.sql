-- HumanResources.vEmployeeDepartment (VIEW)
-- ===============================================
-- Translation summary (SQL Server to Databricks)
-- Citations:
--   - JOIN > Join types and semantics > LATERAL JOIN
--   - JOIN > Notes
--   - JOIN > Examples
--   - SELECT > Notes
--   - Operators > Examples
--   - SELECT > Examples
--   - JOIN > Join types and semantics > LEFT SEMI JOIN
--   - JOIN > Join types and semantics > FULL OUTER JOIN
-- Applied fixes: (none)
-- TODOs: (none)
-- ===============================================
CREATE OR REPLACE VIEW HumanResources.vEmployeeDepartment
AS
SELECT 
    e.BusinessEntityID, 
    p.Title, 
    p.FirstName, 
    p.MiddleName, 
    p.LastName, 
    p.Suffix, 
    e.JobTitle, 
    d.Name AS Department, 
    d.GroupName, 
    edh.StartDate
FROM HumanResources.Employee e
INNER JOIN Person.Person p
    ON p.BusinessEntityID = e.BusinessEntityID
INNER JOIN HumanResources.EmployeeDepartmentHistory edh
    ON e.BusinessEntityID = edh.BusinessEntityID
INNER JOIN HumanResources.Department d
    ON edh.DepartmentID = d.DepartmentID
WHERE edh.EndDate IS NULL;
