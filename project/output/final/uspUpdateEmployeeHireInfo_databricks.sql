-- HumanResources.uspUpdateEmployeeHireInfo (PROCEDURE)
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
