-- HumanResources.uspUpdateEmployeePersonalInfo (PROCEDURE)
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
