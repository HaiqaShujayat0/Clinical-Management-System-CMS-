USE hospital_management;

-- Create users (adjust host/password policy as needed for your machine)
CREATE USER IF NOT EXISTS 'hms_admin'@'localhost' IDENTIFIED BY 'Admin#12345';
CREATE USER IF NOT EXISTS 'hms_clinician'@'localhost' IDENTIFIED BY 'Clinician#12345';
CREATE USER IF NOT EXISTS 'hms_billing'@'localhost' IDENTIFIED BY 'Billing#12345';

-- Admin role privileges: full system control
GRANT SELECT, INSERT, UPDATE, DELETE ON hospital_management.* TO 'hms_admin'@'localhost';

-- Clinician role privileges: clinical workflow only
GRANT SELECT, INSERT, UPDATE ON hospital_management.patient TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.appointment TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.medical_record TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.prescription TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.prescription_detail TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.lab_test TO 'hms_clinician'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.test_result TO 'hms_clinician'@'localhost';
GRANT SELECT ON hospital_management.medication TO 'hms_clinician'@'localhost';
GRANT SELECT ON hospital_management.physician TO 'hms_clinician'@'localhost';
GRANT SELECT ON hospital_management.department TO 'hms_clinician'@'localhost';

-- Billing role privileges: finance records only
GRANT SELECT ON hospital_management.patient TO 'hms_billing'@'localhost';
GRANT SELECT ON hospital_management.appointment TO 'hms_billing'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.bill TO 'hms_billing'@'localhost';
GRANT SELECT, INSERT, UPDATE ON hospital_management.payment TO 'hms_billing'@'localhost';

-- Demonstrate revocation
REVOKE DELETE ON hospital_management.payment FROM 'hms_billing'@'localhost';

FLUSH PRIVILEGES;

-- Test statement for access denial proof (run while connected as hms_billing user)
-- Expected: ERROR 1142 (42000): DELETE command denied to user 'hms_billing'@'localhost'
-- DELETE FROM payment WHERE payment_id = 1;
