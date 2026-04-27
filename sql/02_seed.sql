USE hospital_management;

INSERT INTO department (department_name, description) VALUES
('Cardiology', 'Heart and vascular care'),
('Neurology', 'Brain and nervous system care'),
('Orthopedics', 'Bones and joint management'),
('Pediatrics', 'Child healthcare services'),
('Dermatology', 'Skin related diagnosis and treatment'),
('Endocrinology', 'Hormone and metabolism management'),
('Pulmonology', 'Respiratory and lung care'),
('General Medicine', 'Primary consultation and chronic disease follow-up');

INSERT INTO app_user (username, password_hash, role, patient_id, physician_id, is_active) VALUES
('admin@example.com', SHA2('admin$123', 256), 'admin', NULL, NULL, TRUE);

INSERT INTO medication (medication_name, medication_type, manufacturer, unit_price, is_active) VALUES
('Paracetamol 500mg', 'Analgesic', 'MediCore Pharma', 2.50, TRUE),
('Ibuprofen 400mg', 'NSAID', 'Wellness Labs', 3.20, TRUE),
('Amoxicillin 500mg', 'Antibiotic', 'NovaCare', 8.10, TRUE),
('Metformin 500mg', 'Antidiabetic', 'Gluco Health', 4.60, TRUE),
('Atorvastatin 20mg', 'Lipid Lowering', 'CardioNova', 7.90, TRUE),
('Omeprazole 20mg', 'PPI', 'GastroMed', 5.30, TRUE),
('Cetirizine 10mg', 'Antihistamine', 'AllerFree', 1.90, TRUE),
('Salbutamol Inhaler', 'Bronchodilator', 'RespiraTech', 16.00, TRUE),
('Losartan 50mg', 'Antihypertensive', 'PressureCare', 6.80, TRUE),
('Azithromycin 500mg', 'Antibiotic', 'NovaCare', 12.40, TRUE),
('Vitamin D3', 'Supplement', 'LifeVitamins', 3.80, TRUE),
('Calcium Tablets', 'Supplement', 'BoneStrong', 4.20, TRUE),
('Insulin Glargine', 'Hormonal', 'EndoLife', 35.00, TRUE),
('Hydrocortisone Cream', 'Dermatology', 'SkinCalm', 9.50, TRUE),
('Levothyroxine', 'Hormonal', 'ThyroHealth', 11.20, TRUE),
('Clopidogrel', 'Antiplatelet', 'CardioNova', 14.00, TRUE),
('Montelukast', 'Respiratory', 'RespiraTech', 10.90, TRUE),
('Doxycycline', 'Antibiotic', 'MediCore Pharma', 9.40, TRUE),
('Furosemide', 'Diuretic', 'PressureCare', 6.10, TRUE),
('Amlodipine', 'Antihypertensive', 'HeartPlus', 5.70, TRUE);

SELECT 'department' AS table_name, COUNT(*) AS total_rows FROM department
UNION ALL SELECT 'physician', COUNT(*) FROM physician
UNION ALL SELECT 'patient', COUNT(*) FROM patient
UNION ALL SELECT 'appointment', COUNT(*) FROM appointment
UNION ALL SELECT 'medical_record', COUNT(*) FROM medical_record
UNION ALL SELECT 'medication', COUNT(*) FROM medication
UNION ALL SELECT 'prescription', COUNT(*) FROM prescription
UNION ALL SELECT 'prescription_detail', COUNT(*) FROM prescription_detail
UNION ALL SELECT 'lab_test', COUNT(*) FROM lab_test
UNION ALL SELECT 'test_result', COUNT(*) FROM test_result
UNION ALL SELECT 'bill', COUNT(*) FROM bill
UNION ALL SELECT 'payment', COUNT(*) FROM payment
UNION ALL SELECT 'app_user', COUNT(*) FROM app_user;
