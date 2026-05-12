-- HumanResources.vEmployeeDepartmentHistory (VIEW)
-- ===============================================
-- Translation summary (SQL Server to Databricks)
-- Citations:
--   - JOIN > Join types and semantics > LATERAL JOIN
--   - JOIN > Examples
--   - JOIN > Notes
--   - SELECT > Notes
--   - Operators > Examples
--   - SELECT > Examples
--   - JOIN > Join types and semantics > LEFT SEMI JOIN
--   - JOIN > Join types and semantics > CROSS JOIN
-- Applied fixes: (none)
-- TODOs: (none)
-- ===============================================
CREATE OR REPLACE VIEW HumanResources.vEmployeeDepartmentHistory
AS
SELECT 
    e.BusinessEntityID, 
    p.Title, 
    p.FirstName, 
    p.MiddleName, 
    p.LastName, 
    p.Suffix, 
    s.Name AS Shift, 
    d.Name AS Department, 
    d.GroupName, 
    edh.StartDate, 
    edh.EndDate
FROM HumanResources.Employee e
INNER JOIN Person.Person p
    ON p.BusinessEntityID = e.BusinessEntityID
INNER JOIN HumanResources.EmployeeDepartmentHistory edh 
    ON e.BusinessEntityID = edh.BusinessEntityID
INNER JOIN HumanResources.Department d 
    ON edh.DepartmentID = d.DepartmentID
INNER JOIN HumanResources.Shift s
    ON s.ShiftID = edh.ShiftID;
