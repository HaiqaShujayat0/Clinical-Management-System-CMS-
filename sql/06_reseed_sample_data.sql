-- Re-seed sample doctors and patients (run after clearing data)
USE hospital_management;

-- Sample Physicians (password: Doctor@123 for all)
INSERT INTO physician (department_id, first_name, last_name, email, phone, specialization, license_number, years_experience, created_at)
VALUES
(1, 'Ahmed',  'Khan',    'ahmed.khan@hospital.com',    '03001234501', 'Interventional Cardiology', 'LIC-CARD-001', 12, NOW()),
(2, 'Sara',   'Malik',   'sara.malik@hospital.com',    '03001234502', 'Clinical Neurology',        'LIC-NEUR-001',  8, NOW()),
(3, 'Usman',  'Sheikh',  'usman.sheikh@hospital.com',  '03001234503', 'Joint Replacement',         'LIC-ORTH-001', 15, NOW()),
(4, 'Fatima', 'Raza',    'fatima.raza@hospital.com',    '03001234504', 'Neonatal Pediatrics',        'LIC-PEDI-001',  6, NOW()),
(8, 'Ali',    'Hassan',  'ali.hassan@hospital.com',     '03001234505', 'General Practitioner',       'LIC-GENM-001', 10, NOW());

INSERT INTO app_user (username, password_hash, role, patient_id, physician_id, is_active) VALUES
('ahmed.khan@hospital.com',   SHA2('Doctor@123', 256), 'physician', NULL, 1, TRUE),
('sara.malik@hospital.com',   SHA2('Doctor@123', 256), 'physician', NULL, 2, TRUE),
('usman.sheikh@hospital.com', SHA2('Doctor@123', 256), 'physician', NULL, 3, TRUE),
('fatima.raza@hospital.com',  SHA2('Doctor@123', 256), 'physician', NULL, 4, TRUE),
('ali.hassan@hospital.com',   SHA2('Doctor@123', 256), 'physician', NULL, 5, TRUE);

-- Sample Patients (password: Patient@123 for all)
INSERT INTO patient (first_name, last_name, date_of_birth, gender, email, phone, created_at)
VALUES
('Zain',   'Ahmed',   '1990-05-14', 'Male',   'zain.ahmed@gmail.com',   '03211234501', NOW()),
('Ayesha', 'Siddiqui','1985-11-22', 'Female', 'ayesha.s@gmail.com',     '03211234502', NOW()),
('Hassan', 'Ali',     '2000-03-08', 'Male',   'hassan.ali@gmail.com',   '03211234503', NOW());

INSERT INTO app_user (username, password_hash, role, patient_id, physician_id, is_active) VALUES
('zain.ahmed@gmail.com', SHA2('Patient@123', 256), 'patient', 1, NULL, TRUE),
('ayesha.s@gmail.com',   SHA2('Patient@123', 256), 'patient', 2, NULL, TRUE),
('hassan.ali@gmail.com', SHA2('Patient@123', 256), 'patient', 3, NULL, TRUE);

SELECT 'Sample data re-seeded successfully' AS result;
