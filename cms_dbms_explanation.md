# Hospital Management System — Complete DBMS Explanation Guide

> **Purpose:** This document explains every aspect of the database project so you can confidently answer any question about your schema, relationships, queries, transactions, and application logic.

---

## 1. Project Overview

This is a **Hospital Management System (HMS)** — a clinical portal that manages:

- Patient registration and profiles
- Physician onboarding with admin approval
- Appointment booking, scheduling, and completion
- Medical records (diagnosis, prescriptions, lab tests)
- Billing and payment tracking
- Role-based access control (Admin, Physician, Patient)

**Tech Stack:**
| Layer | Technology |
|-------|-----------|
| Backend | Python Flask (no framework ORM — raw SQL) |
| Database | MySQL 8 |
| Frontend | Jinja2 templates + Bootstrap 5 + custom CSS |
| Auth | SHA-256 hashing, Flask session-based login |

---

## 2. Entity-Relationship Overview

The system has **13 tables** organized into 3 logical groups:

### Group A — People & Auth
| Table | Purpose |
|-------|---------|
| `department` | Hospital departments (Cardiology, Neurology, etc.) |
| `physician` | Doctors linked to departments |
| `patient` | Patient demographics and medical info |
| `app_user` | Login accounts with role mapping |

### Group B — Clinical Workflow
| Table | Purpose |
|-------|---------|
| `appointment` | Patient-physician appointments with status tracking |
| `medical_record` | Diagnosis, symptoms, treatment for completed appointments |
| `prescription` | Prescription header (instructions, date) |
| `prescription_detail` | Individual medication lines in a prescription |
| `medication` | Master list of available medications |
| `lab_test` | Lab tests ordered during appointments |
| `test_result` | Results for completed lab tests |

### Group C — Financial
| Table | Purpose |
|-------|---------|
| `bill` | Generated when appointment is completed |
| `payment` | Individual payments against a bill |

---

## 3. Every Table Explained (Columns, PKs, FKs)

### 3.1 `department`
```
department_id   INT AUTO_INCREMENT  PRIMARY KEY
department_name VARCHAR(100)        NOT NULL, UNIQUE
description     VARCHAR(255)        nullable
created_at      DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `department_id`
- **No FKs** — this is a top-level reference table
- **Referenced by:** `physician.department_id`

**Why it exists:** Physicians must belong to a department. This normalizes department data so we don't repeat "Cardiology" as a string in every physician row.

---

### 3.2 `physician`
```
physician_id    INT AUTO_INCREMENT  PRIMARY KEY
department_id   INT                 NOT NULL  → FK to department
first_name      VARCHAR(60)         NOT NULL
last_name       VARCHAR(60)         NOT NULL
email           VARCHAR(120)        NOT NULL, UNIQUE
phone           VARCHAR(25)         NOT NULL, UNIQUE
specialization  VARCHAR(120)        NOT NULL
license_number  VARCHAR(50)         NOT NULL, UNIQUE
years_experience INT                NOT NULL, DEFAULT 0, CHECK >= 0
created_at      DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `physician_id`
- **FK:** `department_id` → `department(department_id)` with `ON UPDATE CASCADE`
- **Unique constraints:** `email`, `phone`, `license_number`
- **Check constraint:** `years_experience >= 0`
- **Referenced by:** `app_user`, `appointment`, `prescription`, `lab_test`

**Why ON UPDATE CASCADE:** If a department's ID changes, all physician records automatically update. No orphan rows.

---

### 3.3 `patient`
```
patient_id              INT AUTO_INCREMENT  PRIMARY KEY
first_name              VARCHAR(60)         NOT NULL
last_name               VARCHAR(60)         NOT NULL
date_of_birth           DATE                NOT NULL
gender                  ENUM('Male','Female','Other')  NOT NULL
email                   VARCHAR(120)        UNIQUE (nullable)
phone                   VARCHAR(25)         NOT NULL, UNIQUE
blood_group             VARCHAR(5)          nullable
emergency_contact_name  VARCHAR(120)        nullable
emergency_contact_phone VARCHAR(25)         nullable
allergies               TEXT                nullable
chronic_conditions      TEXT                nullable
created_at              DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `patient_id`
- **No FKs** — top-level entity
- **ENUM:** `gender` restricts values to exactly Male/Female/Other
- **Referenced by:** `app_user`, `appointment`, `bill`

**Why ENUM for gender:** Prevents invalid data like typos ("Mal", "femal"). The database itself enforces allowed values.

---

### 3.4 `app_user`
```
user_id       INT AUTO_INCREMENT  PRIMARY KEY
username      VARCHAR(60)         NOT NULL, UNIQUE
password_hash CHAR(64)            NOT NULL
role          ENUM('admin','physician','patient')  NOT NULL
patient_id    INT                 nullable, UNIQUE → FK to patient
physician_id  INT                 nullable, UNIQUE → FK to physician
is_active     BOOLEAN             NOT NULL, DEFAULT TRUE
created_at    DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `user_id`
- **FKs:**
  - `patient_id` → `patient(patient_id)` with `ON DELETE SET NULL, ON UPDATE CASCADE`
  - `physician_id` → `physician(physician_id)` with `ON DELETE SET NULL, ON UPDATE CASCADE`
- **UNIQUE on FKs:** Each patient/physician can have at most ONE login account

**Key design decision:** `username` stores the user's email address. The `role` ENUM controls what pages they can access. `is_active = FALSE` means the account is pending admin approval (used for new physician signups).

**Why ON DELETE SET NULL:** If a patient/physician record is deleted, the app_user row survives (just loses the link) instead of being cascade-deleted.

---

### 3.5 `appointment`
```
appointment_id          INT AUTO_INCREMENT  PRIMARY KEY
patient_id              INT                 NOT NULL → FK to patient
physician_id            INT                 NOT NULL → FK to physician
appointment_datetime    DATETIME            nullable
appointment_end_datetime DATETIME           nullable
reason                  VARCHAR(255)        NOT NULL
consultation_fee        DECIMAL(10,2)       nullable
status                  ENUM('Queued','Scheduled','Completed','Cancelled')  DEFAULT 'Queued'
notes                   VARCHAR(500)        nullable
requested_at            DATETIME            DEFAULT CURRENT_TIMESTAMP
approved_at             DATETIME            nullable
completed_at            DATETIME            nullable
created_at              DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `appointment_id`
- **FKs:**
  - `patient_id` → `patient(patient_id)` ON UPDATE CASCADE
  - `physician_id` → `physician(physician_id)` ON UPDATE CASCADE
- **Status lifecycle:** `Queued → Scheduled → Completed` or `Queued/Scheduled → Cancelled`

**Why datetime is nullable:** When a patient books, the appointment starts as "Queued" with NO time set. The physician later approves it and sets the datetime, changing status to "Scheduled".

---

### 3.6 `medical_record`
```
medical_record_id  INT AUTO_INCREMENT  PRIMARY KEY
appointment_id     INT                 NOT NULL, UNIQUE → FK to appointment
diagnosis          TEXT                NOT NULL
symptoms           TEXT                NOT NULL
treatment_plan     TEXT                NOT NULL
follow_up_date     DATE                nullable
created_at         DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `medical_record_id`
- **FK:** `appointment_id` → `appointment(appointment_id)` ON UPDATE CASCADE
- **UNIQUE on appointment_id:** Each appointment produces exactly ONE medical record (1:1 relationship)
- **Referenced by:** `prescription`, `lab_test`

---

### 3.7 `medication`
```
medication_id   INT AUTO_INCREMENT  PRIMARY KEY
medication_name VARCHAR(150)        NOT NULL, UNIQUE
medication_type VARCHAR(80)         NOT NULL
manufacturer    VARCHAR(120)        NOT NULL
unit_price      DECIMAL(10,2)       NOT NULL, CHECK >= 0
is_active       BOOLEAN             NOT NULL, DEFAULT TRUE
```
- **PK:** `medication_id`
- **No FKs** — master reference table
- **Referenced by:** `prescription_detail.medication_id`
- **CHECK constraint:** `unit_price >= 0` prevents negative prices

---

### 3.8 `prescription`
```
prescription_id    INT AUTO_INCREMENT  PRIMARY KEY
medical_record_id  INT                 NOT NULL → FK to medical_record
physician_id       INT                 NOT NULL → FK to physician
prescription_date  DATE                NOT NULL
instructions       TEXT                nullable
created_at         DATETIME            DEFAULT CURRENT_TIMESTAMP
```
- **PK:** `prescription_id`
- **FKs:**
  - `medical_record_id` → `medical_record(medical_record_id)` ON UPDATE CASCADE
  - `physician_id` → `physician(physician_id)` ON UPDATE CASCADE

---

### 3.9 `prescription_detail`
```
prescription_detail_id  INT AUTO_INCREMENT  PRIMARY KEY
prescription_id         INT                 NOT NULL → FK to prescription
medication_id           INT                 NOT NULL → FK to medication
dosage                  VARCHAR(80)         NOT NULL
frequency               VARCHAR(80)         NOT NULL
duration_days           INT                 NOT NULL, CHECK > 0
route                   VARCHAR(50)         NOT NULL, DEFAULT 'Oral'
quantity                INT                 NOT NULL, CHECK > 0
line_note               VARCHAR(255)        nullable
```
- **PK:** `prescription_detail_id`
- **FKs:**
  - `prescription_id` → `prescription(prescription_id)` ON DELETE CASCADE, ON UPDATE CASCADE
  - `medication_id` → `medication(medication_id)` ON UPDATE CASCADE
- **Composite UNIQUE:** `(prescription_id, medication_id)` — same medication can't appear twice in one prescription
- **ON DELETE CASCADE:** If a prescription is deleted, all its line items are auto-deleted

---

### 3.10 `lab_test`
```
lab_test_id             INT AUTO_INCREMENT  PRIMARY KEY
medical_record_id       INT                 NOT NULL → FK to medical_record
test_name               VARCHAR(120)        NOT NULL
ordered_date            DATE                NOT NULL
status                  ENUM('Ordered','Sample Collected','Completed')  DEFAULT 'Ordered'
ordered_by_physician_id INT                 NOT NULL → FK to physician
```
- **PK:** `lab_test_id`
- **FKs:**
  - `medical_record_id` → `medical_record(medical_record_id)` ON UPDATE CASCADE
  - `ordered_by_physician_id` → `physician(physician_id)` ON UPDATE CASCADE

---

### 3.11 `test_result`
```
test_result_id   INT AUTO_INCREMENT  PRIMARY KEY
lab_test_id      INT                 NOT NULL, UNIQUE → FK to lab_test
result_date      DATE                NOT NULL
result_summary   TEXT                NOT NULL
result_value     VARCHAR(120)        nullable
reference_range  VARCHAR(120)        nullable
interpretation   VARCHAR(255)        nullable
```
- **PK:** `test_result_id`
- **FK:** `lab_test_id` → `lab_test(lab_test_id)` ON DELETE CASCADE, ON UPDATE CASCADE
- **UNIQUE on lab_test_id:** One result per test (1:1)

---

### 3.12 `bill`
```
bill_id        INT AUTO_INCREMENT  PRIMARY KEY
patient_id     INT                 NOT NULL → FK to patient
appointment_id INT                 NOT NULL, UNIQUE → FK to appointment
bill_date      DATE                NOT NULL
total_amount   DECIMAL(12,2)       NOT NULL, CHECK >= 0
status         ENUM('Unpaid','Partially Paid','Paid')  DEFAULT 'Unpaid'
due_date       DATE                NOT NULL
```
- **PK:** `bill_id`
- **FKs:**
  - `patient_id` → `patient(patient_id)` ON UPDATE CASCADE
  - `appointment_id` → `appointment(appointment_id)` ON UPDATE CASCADE
- **UNIQUE on appointment_id:** One bill per appointment (1:1)

---

### 3.13 `payment`
```
payment_id     INT AUTO_INCREMENT  PRIMARY KEY
bill_id        INT                 NOT NULL → FK to bill
payment_date   DATE                NOT NULL
amount         DECIMAL(12,2)       NOT NULL, CHECK > 0
payment_method ENUM('Cash','Card','Online','Insurance')  NOT NULL
transaction_ref VARCHAR(100)       UNIQUE (nullable)
recorded_by    VARCHAR(80)         NOT NULL, DEFAULT 'system'
```
- **PK:** `payment_id`
- **FK:** `bill_id` → `bill(bill_id)` ON DELETE CASCADE, ON UPDATE CASCADE
- **CHECK:** `amount > 0` — payments must be positive
- **One bill can have MANY payments** (partial payment support)

---

## 4. Relationship Map (All Foreign Keys)

```
department ──1:N──► physician
patient    ──1:1──► app_user (via patient_id)
physician  ──1:1──► app_user (via physician_id)
patient    ──1:N──► appointment
physician  ──1:N──► appointment
appointment──1:1──► medical_record
medical_record──1:N──► prescription
medical_record──1:N──► lab_test
prescription──1:N──► prescription_detail
medication  ──1:N──► prescription_detail
lab_test   ──1:1──► test_result
physician  ──1:N──► prescription
physician  ──1:N──► lab_test
patient    ──1:N──► bill
appointment──1:1──► bill
bill       ──1:N──► payment
```

### Relationship Types Explained

| Relationship | Type | How Enforced |
|-------------|------|-------------|
| department → physician | 1:N | FK `physician.department_id` |
| patient → app_user | 1:1 | FK + UNIQUE on `app_user.patient_id` |
| physician → app_user | 1:1 | FK + UNIQUE on `app_user.physician_id` |
| patient → appointment | 1:N | FK `appointment.patient_id` |
| physician → appointment | 1:N | FK `appointment.physician_id` |
| appointment → medical_record | 1:1 | FK + UNIQUE on `medical_record.appointment_id` |
| appointment → bill | 1:1 | FK + UNIQUE on `bill.appointment_id` |
| medical_record → prescription | 1:N | FK `prescription.medical_record_id` |
| prescription → prescription_detail | 1:N | FK with ON DELETE CASCADE |
| medication → prescription_detail | 1:N | FK `prescription_detail.medication_id` |
| medical_record → lab_test | 1:N | FK `lab_test.medical_record_id` |
| lab_test → test_result | 1:1 | FK + UNIQUE on `test_result.lab_test_id` |
| bill → payment | 1:N | FK with ON DELETE CASCADE |

---

## 5. Normalization Analysis

Our schema is in **Third Normal Form (3NF)**:

### 1NF (First Normal Form) ✓
- Every column contains atomic (single) values
- No repeating groups — medications are in a separate `prescription_detail` table, not comma-separated in `prescription`

### 2NF (Second Normal Form) ✓
- Every non-key column depends on the entire primary key
- Example: `prescription_detail` has composite UNIQUE `(prescription_id, medication_id)` — dosage, frequency, etc. depend on BOTH, not just one

### 3NF (Third Normal Form) ✓
- No transitive dependencies
- Example: `physician.department_name` is NOT stored — instead we store `department_id` and JOIN to get the name. The department name depends on the department, not on the physician

**Why this matters:** Normalization prevents data anomalies:
- **Insert anomaly:** Can't add a department without a physician
- **Update anomaly:** Changing a department name requires updating one row, not hundreds
- **Delete anomaly:** Deleting all physicians in a department doesn't lose the department info

---

## 6. Indexes Created and Why

```sql
CREATE INDEX idx_appointment_patient    ON appointment(patient_id);
CREATE INDEX idx_appointment_physician  ON appointment(physician_id);
CREATE INDEX idx_appointment_datetime   ON appointment(appointment_datetime);
CREATE INDEX idx_appointment_end_datetime ON appointment(appointment_end_datetime);
CREATE INDEX idx_prescription_medical_record ON prescription(medical_record_id);
CREATE INDEX idx_lab_test_medical_record ON lab_test(medical_record_id);
CREATE INDEX idx_bill_patient           ON bill(patient_id);
CREATE INDEX idx_payment_bill           ON payment(bill_id);
```

**Why indexes?** Without them, MySQL scans every row (full table scan). With indexes, it jumps directly to matching rows using a B-tree structure. We index:
- **Foreign key columns** used in JOINs (patient_id, physician_id, bill_id, etc.)
- **Datetime columns** used in ORDER BY and WHERE filters

---

## 7. SQL Queries Explained (03_queries.sql)

### Query 1: Aggregation + ORDER BY
```sql
SELECT d.department_name, COUNT(a.appointment_id) AS total_appointments
FROM department d
JOIN physician p ON p.department_id = d.department_id
JOIN appointment a ON a.physician_id = p.physician_id
WHERE a.status = 'Completed'
GROUP BY d.department_name
ORDER BY d.department_name ASC;
```
**What it does:** Counts completed appointments per department.
**Concepts:** `JOIN` (combining tables), `COUNT()` aggregate, `GROUP BY`, `WHERE` filter, `ORDER BY`.

### Query 2: CTE (Common Table Expression) + Unpaid Balances
```sql
WITH patient_billing AS (
    SELECT pt.patient_id,
           CONCAT(pt.first_name, ' ', pt.last_name) AS patient_name,
           SUM(b.total_amount) AS billed_amount,
           COALESCE(SUM(pm.amount), 0) AS paid_amount
    FROM patient pt
    JOIN bill b ON b.patient_id = pt.patient_id
    LEFT JOIN payment pm ON pm.bill_id = b.bill_id
    GROUP BY pt.patient_id, pt.first_name, pt.last_name
)
SELECT patient_id, patient_name, billed_amount, paid_amount,
       (billed_amount - paid_amount) AS outstanding_amount
FROM patient_billing
WHERE (billed_amount - paid_amount) > 0
ORDER BY patient_name ASC;
```
**What it does:** Finds patients who owe money.
**Concepts:** `WITH` (CTE), `LEFT JOIN`, `SUM()`, `COALESCE()` (replaces NULL with 0), calculated column.

### Query 3: SELECT + WHERE + AND
```sql
SELECT a.appointment_id, a.appointment_datetime, ...
FROM appointment a
JOIN patient pt ON pt.patient_id = a.patient_id
JOIN physician ph ON ph.physician_id = a.physician_id
WHERE a.status = 'Scheduled' AND a.appointment_datetime >= '2025-06-01'
ORDER BY a.appointment_datetime ASC;
```
**What it does:** Finds future scheduled appointments after a specific date.

### Query 4: UPDATE
```sql
UPDATE appointment SET status = 'Completed'
WHERE status = 'Scheduled' AND appointment_datetime < NOW();
```
**What it does:** Auto-completes past scheduled appointments.

### Query 5: DELETE
```sql
DELETE FROM appointment
WHERE status = 'Cancelled' AND notes IS NULL;
```
**What it does:** Cleans up cancelled appointments with no notes.

---

## 8. Transactions Explained (04_transactions.sql)

### What is a Transaction?
A transaction is a group of SQL statements that must ALL succeed or ALL fail. This ensures data consistency.

**ACID Properties:**
- **Atomicity:** All or nothing — if one step fails, everything rolls back
- **Consistency:** Database moves from one valid state to another
- **Isolation:** Concurrent transactions don't interfere
- **Durability:** Once committed, changes are permanent

### Successful Transaction (COMMIT)
```sql
START TRANSACTION;
INSERT INTO bill (...) VALUES (...);          -- Step 1: Create bill
SET @new_bill_id = LAST_INSERT_ID();
INSERT INTO payment (...) VALUES (...);       -- Step 2: Record payment
COMMIT;                                        -- Both succeed → save
```
**Why transaction?** If the payment INSERT fails, we don't want a bill with no payment. The transaction ensures both happen or neither happens.

### Failed Transaction (ROLLBACK)
```sql
START TRANSACTION;
UPDATE bill SET total_amount = total_amount + 1000 ...;   -- Overcharge!
UPDATE payment SET amount = amount + 500 ...;             -- Wrong amount!
ROLLBACK;                                                  -- Cancel everything
```
**Why rollback?** We detected a pricing error. ROLLBACK undoes both updates as if they never happened.

---

## 9. RBAC Explained (05_rbac.sql)

### What is RBAC?
**Role-Based Access Control** — different users get different permissions based on their role.

Our system has TWO layers of RBAC:

### Layer 1: MySQL Database Users
```sql
CREATE USER 'hms_admin'@'localhost'     -- Full access
CREATE USER 'hms_clinician'@'localhost' -- Clinical tables only
CREATE USER 'hms_billing'@'localhost'   -- Financial tables only
```

| User | SELECT | INSERT | UPDATE | DELETE |
|------|--------|--------|--------|--------|
| hms_admin | ALL tables | ALL tables | ALL tables | ALL tables |
| hms_clinician | patient, appointment, medical_record, prescription, lab_test, medication, physician, department | patient, appointment, medical_record, prescription, lab_test | patient, appointment, medical_record, prescription, lab_test | ✗ |
| hms_billing | patient, appointment, bill, payment | bill, payment | bill, payment | ✗ |

**REVOKE example:**
```sql
REVOKE DELETE ON hospital_management.payment FROM 'hms_billing'@'localhost';
```
This explicitly removes DELETE permission — billing staff can record payments but never delete them (audit safety).

### Layer 2: Application-Level Roles (Flask)
The `app_user.role` column controls what pages users see:
- `admin` → Dashboard, all patient/physician/appointment/billing management
- `physician` → Own appointments, approve/reject/complete workflow
- `patient` → Own dashboard, book checkups, view records, edit profile

**Why two layers?** Defense in depth. Even if someone bypasses the Flask app, the MySQL user permissions still protect the data.

---

## 10. Application Architecture

### How Login Works
1. User enters email + password on `/login`
2. Flask hashes the password with SHA-256
3. Queries `app_user` table: `WHERE username=%s AND password_hash=%s`
4. If found AND `is_active=TRUE`, stores user info in Flask session
5. Session data controls what pages they can access

### Appointment Lifecycle
```
Patient books → Status: QUEUED (no datetime set)
       ↓
Physician approves → Status: SCHEDULED (datetime + fee set)
       ↓
Physician completes → Status: COMPLETED
  → Creates: medical_record
  → Creates: prescription + prescription_details (optional)
  → Creates: lab_test (optional)
  → Creates: bill (auto-generated if fee > 0)
       ↓
Admin records payment → bill status: UNPAID → PARTIALLY PAID → PAID
```

### Key Decorators in app.py
- `@login_required` — redirects to login if no session
- `@role_required("admin")` — blocks non-admin users
- `@safe_db` — catches database errors gracefully

---

## 11. Seed Data Strategy (02_seed.sql)

The seed file inserts:
- **8 departments** (Cardiology, Neurology, Orthopedics, Pediatrics, Dermatology, Endocrinology, Pulmonology, General Medicine)
- **1 admin account** (`admin@example.com` / `admin$123`)
- **20 medications** with realistic names, types, manufacturers, and prices

Additional sample data can be loaded from `06_reseed_sample_data.sql`:
- **5 sample physicians** with department assignments
- **3 sample patients** with demographics
- **Corresponding app_user accounts** for each

---

## 12. Data Integrity Mechanisms Summary

| Mechanism | Example | Purpose |
|-----------|---------|---------|
| PRIMARY KEY | `patient_id` | Unique row identifier |
| FOREIGN KEY | `appointment.patient_id → patient` | Referential integrity |
| UNIQUE | `physician.email` | No duplicate emails |
| NOT NULL | `patient.first_name` | Required fields |
| CHECK | `medication.unit_price >= 0` | Domain validation |
| ENUM | `appointment.status` | Controlled vocabulary |
| DEFAULT | `app_user.is_active = TRUE` | Sensible defaults |
| ON DELETE CASCADE | `prescription_detail → prescription` | Auto-cleanup child rows |
| ON DELETE SET NULL | `app_user → patient` | Preserve parent, clear link |
| ON UPDATE CASCADE | All FKs | Auto-propagate PK changes |
| INDEX | `idx_appointment_patient` | Query performance |
| Composite UNIQUE | `(prescription_id, medication_id)` | No duplicate med lines |

---

## 13. Common Viva/Exam Questions & Answers

**Q: Why did you use a separate `app_user` table instead of adding login fields to `patient`/`physician`?**
A: Because admin users have no patient or physician record. A separate table cleanly handles all three roles with optional FK links. This is called a **polymorphic association** pattern.

**Q: Why is `appointment_datetime` nullable?**
A: Because when a patient first requests an appointment, it goes into "Queued" status with no time. The physician sets the time when approving. This models a real clinical workflow.

**Q: Why ON DELETE CASCADE on prescription_detail but ON DELETE SET NULL on app_user?**
A: Prescription details are meaningless without their prescription — they should be auto-deleted. But an app_user might have audit significance even if the patient/physician record is removed.

**Q: What is the difference between your MySQL RBAC and Flask role checks?**
A: MySQL RBAC operates at the database level (controls which SQL commands a DB user can run). Flask role checks operate at the application level (controls which web pages a logged-in user can see). Both together provide defense in depth.

**Q: How does billing work?**
A: When a physician completes an appointment with a consultation fee > 0, the app automatically creates a bill. The admin can then record partial or full payments. The bill status auto-updates based on total paid vs. total amount.

**Q: What normalization form is your database in?**
A: Third Normal Form (3NF). Every non-key attribute depends only on the primary key, with no transitive dependencies. For example, department name is stored in the `department` table, not repeated in `physician`.

---

*This document covers all DBMS concepts used in the project. Review it alongside the actual SQL files for complete understanding.*
