DROP DATABASE IF EXISTS hospital_management;
CREATE DATABASE hospital_management;
USE hospital_management;

CREATE TABLE department (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE physician (
    physician_id INT AUTO_INCREMENT PRIMARY KEY,
    department_id INT NOT NULL,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(25) NOT NULL UNIQUE,
    specialization VARCHAR(120) NOT NULL,
    license_number VARCHAR(50) NOT NULL UNIQUE,
    years_experience INT NOT NULL DEFAULT 0 CHECK (years_experience >= 0),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_physician_department
        FOREIGN KEY (department_id) REFERENCES department(department_id)
        ON UPDATE CASCADE
);

CREATE TABLE patient (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(60) NOT NULL,
    last_name VARCHAR(60) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    email VARCHAR(120) UNIQUE,
    phone VARCHAR(25) NOT NULL UNIQUE,
    blood_group VARCHAR(5),
    emergency_contact_name VARCHAR(120),
    emergency_contact_phone VARCHAR(25),
    allergies TEXT,
    chronic_conditions TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE app_user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(60) NOT NULL UNIQUE,
    password_hash CHAR(64) NOT NULL,
    role ENUM('admin', 'physician', 'patient') NOT NULL,
    patient_id INT NULL UNIQUE,
    physician_id INT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_app_user_patient
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE,
    CONSTRAINT fk_app_user_physician
        FOREIGN KEY (physician_id) REFERENCES physician(physician_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
);

CREATE TABLE appointment (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    physician_id INT NOT NULL,
    appointment_datetime DATETIME NULL,
    appointment_end_datetime DATETIME NULL,
    reason VARCHAR(255) NOT NULL,
    consultation_fee DECIMAL(10,2) NULL,
    status ENUM('Queued', 'Scheduled', 'Completed', 'Cancelled') NOT NULL DEFAULT 'Queued',
    notes VARCHAR(500),
    requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at DATETIME NULL,
    completed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_appointment_patient
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id)
        ON UPDATE CASCADE,
    CONSTRAINT fk_appointment_physician
        FOREIGN KEY (physician_id) REFERENCES physician(physician_id)
        ON UPDATE CASCADE
);

CREATE TABLE medical_record (
    medical_record_id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL UNIQUE,
    diagnosis TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    treatment_plan TEXT NOT NULL,
    follow_up_date DATE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_medical_record_appointment
        FOREIGN KEY (appointment_id) REFERENCES appointment(appointment_id)
        ON UPDATE CASCADE
);

CREATE TABLE medication (
    medication_id INT AUTO_INCREMENT PRIMARY KEY,
    medication_name VARCHAR(150) NOT NULL UNIQUE,
    medication_type VARCHAR(80) NOT NULL,
    manufacturer VARCHAR(120) NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE prescription (
    prescription_id INT AUTO_INCREMENT PRIMARY KEY,
    medical_record_id INT NOT NULL,
    physician_id INT NOT NULL,
    prescription_date DATE NOT NULL,
    instructions TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_prescription_medical_record
        FOREIGN KEY (medical_record_id) REFERENCES medical_record(medical_record_id)
        ON UPDATE CASCADE,
    CONSTRAINT fk_prescription_physician
        FOREIGN KEY (physician_id) REFERENCES physician(physician_id)
        ON UPDATE CASCADE
);

CREATE TABLE prescription_detail (
    prescription_detail_id INT AUTO_INCREMENT PRIMARY KEY,
    prescription_id INT NOT NULL,
    medication_id INT NOT NULL,
    dosage VARCHAR(80) NOT NULL,
    frequency VARCHAR(80) NOT NULL,
    duration_days INT NOT NULL CHECK (duration_days > 0),
    route VARCHAR(50) NOT NULL DEFAULT 'Oral',
    quantity INT NOT NULL CHECK (quantity > 0),
    line_note VARCHAR(255),
    CONSTRAINT uq_prescription_medication UNIQUE (prescription_id, medication_id),
    CONSTRAINT fk_prescription_detail_prescription
        FOREIGN KEY (prescription_id) REFERENCES prescription(prescription_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_prescription_detail_medication
        FOREIGN KEY (medication_id) REFERENCES medication(medication_id)
        ON UPDATE CASCADE
);

CREATE TABLE lab_test (
    lab_test_id INT AUTO_INCREMENT PRIMARY KEY,
    medical_record_id INT NOT NULL,
    test_name VARCHAR(120) NOT NULL,
    ordered_date DATE NOT NULL,
    status ENUM('Ordered', 'Sample Collected', 'Completed') NOT NULL DEFAULT 'Ordered',
    ordered_by_physician_id INT NOT NULL,
    CONSTRAINT fk_lab_test_medical_record
        FOREIGN KEY (medical_record_id) REFERENCES medical_record(medical_record_id)
        ON UPDATE CASCADE,
    CONSTRAINT fk_lab_test_physician
        FOREIGN KEY (ordered_by_physician_id) REFERENCES physician(physician_id)
        ON UPDATE CASCADE
);

CREATE TABLE test_result (
    test_result_id INT AUTO_INCREMENT PRIMARY KEY,
    lab_test_id INT NOT NULL UNIQUE,
    result_date DATE NOT NULL,
    result_summary TEXT NOT NULL,
    result_value VARCHAR(120),
    reference_range VARCHAR(120),
    interpretation VARCHAR(255),
    CONSTRAINT fk_test_result_lab_test
        FOREIGN KEY (lab_test_id) REFERENCES lab_test(lab_test_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE bill (
    bill_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    appointment_id INT NOT NULL UNIQUE,
    bill_date DATE NOT NULL,
    total_amount DECIMAL(12,2) NOT NULL CHECK (total_amount >= 0),
    status ENUM('Unpaid', 'Partially Paid', 'Paid') NOT NULL DEFAULT 'Unpaid',
    due_date DATE NOT NULL,
    CONSTRAINT fk_bill_patient
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id)
        ON UPDATE CASCADE,
    CONSTRAINT fk_bill_appointment
        FOREIGN KEY (appointment_id) REFERENCES appointment(appointment_id)
        ON UPDATE CASCADE
);

CREATE TABLE payment (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    bill_id INT NOT NULL,
    payment_date DATE NOT NULL,
    amount DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    payment_method ENUM('Cash', 'Card', 'Online', 'Insurance') NOT NULL,
    transaction_ref VARCHAR(100) UNIQUE,
    recorded_by VARCHAR(80) NOT NULL DEFAULT 'system',
    CONSTRAINT fk_payment_bill
        FOREIGN KEY (bill_id) REFERENCES bill(bill_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE INDEX idx_appointment_patient ON appointment(patient_id);
CREATE INDEX idx_appointment_physician ON appointment(physician_id);
CREATE INDEX idx_appointment_datetime ON appointment(appointment_datetime);
CREATE INDEX idx_appointment_end_datetime ON appointment(appointment_end_datetime);
CREATE INDEX idx_prescription_medical_record ON prescription(medical_record_id);
CREATE INDEX idx_lab_test_medical_record ON lab_test(medical_record_id);
CREATE INDEX idx_bill_patient ON bill(patient_id);
CREATE INDEX idx_payment_bill ON payment(bill_id);
