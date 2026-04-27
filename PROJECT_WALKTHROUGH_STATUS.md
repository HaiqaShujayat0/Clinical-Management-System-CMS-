# Hospital Management System - Current Project Walkthrough

## 1) Project Overview

This project is a role-based Hospital Management System built with:

- **Backend:** Python Flask
- **Database:** MySQL 8 (`hospital_management`)
- **Frontend:** Server-rendered HTML templates (Jinja) + custom CSS

The scope is a **clinical portal + billing**, not an operational bed/ward system.  
The data model is normalized around patient care workflow:

`Appointment -> Medical Record -> Prescription / Lab Test -> Billing / Payment`

---

## 2) Tech Stack and Folder Structure

- `app/app.py`: Main Flask application (routes, auth, role guards, DB access)
- `app/templates/`: Jinja HTML views
- `app/static/styles.css`: Shared stylesheet
- `sql/01_schema.sql`: Full schema creation
- `sql/02_seed.sql`: Seed/sample data generation
- `sql/03_queries.sql`: Required SQL query task file
- `sql/04_transactions.sql`: Transaction demo script
- `sql/05_rbac.sql`: MySQL RBAC script

---

## 3) Database Model - What Exists

## Clinical + Billing Tables

1. `department`
2. `physician`
3. `patient`
4. `appointment`
5. `medical_record`
6. `prescription`
7. `prescription_detail`
8. `medication`
9. `lab_test`
10. `test_result`
11. `bill`
12. `payment`

## Auth Table Added

13. `app_user` (for application login and role mapping)

- `role`: `admin | physician | patient`
- optional FK links:
  - `patient_id` for patient users
  - `physician_id` for physician users

---

## 4) Seed Data - What Exists

From `sql/02_seed.sql`:

- Departments: 8
- Physicians: 24
- Patients: 300
- Appointments: 350
- Medical records, prescriptions, prescription details, lab tests, test results, bills, payments generated with relational consistency
- Demo app users:
  - `admin1 / Admin@123`
  - `physician1 / Doctor@123`
  - `patient1 / Patient@123`

This gives a realistic dataset for dashboards, filters, and workflow testing.

---

## 5) Implemented Application Functionality

## Authentication and Session

- Login route: `GET/POST /login`
- Logout route: `GET /logout`
- Password check uses SHA-256 hash in app layer.
- Session stores:
  - `user_id`
  - `username`
  - `role`
  - `patient_id`
  - `physician_id`

## Role Access Control in App

- `login_required` decorator for auth protection
- `role_required(...)` decorator for role-specific route access

Routing behavior:

- `/` redirects by role:
  - admin -> `/admin/dashboard`
  - physician -> `/physician/dashboard`
  - patient -> `/patient/dashboard`
  - unauthenticated -> `/login`

## Admin Features

- Dashboard KPIs:
  - total patients
  - total physicians
  - total appointments
  - total billing amount
- Recent appointments table
- Appointment listing page with:
  - text search
  - status filter
- Payment entry page:
  - create payment against bill
  - validates overpayment
  - updates bill status (`Unpaid/Partially Paid/Paid`)

## Physician Features

- Physician dashboard with "my appointments"
- Per-appointment completion workflow:
  - Enter diagnosis, symptoms, treatment plan (required)
  - Optional follow-up date
  - Optional prescription + medication lines
  - Optional lab test order
  - Marks appointment as completed
  - Uses DB transaction flow for grouped updates

## Patient Features

- Patient dashboard:
  - view own appointments
  - view own bills + paid amount aggregation
- Patient profile page:
  - editable demographics/contacts and medical profile fields
  - non-editable identity basics (name, DOB, gender)

---

## 6) Current UI/UX State (Honest Assessment)

The UI is currently:

- Clean and usable
- Consistent top nav and card/table layout
- Basic professional color palette

But still **MVP/basic**:

- No component design system
- Limited micro-interactions/feedback
- Minimal responsive behavior tuning
- No advanced visual hierarchy per role
- No charting/insight widgets yet

In short: functional and presentable for assignment, but not yet "production-grade clinical UX".

---

## 7) Validation and Backend Checks - Current Status

## Implemented Validations

- Login rejects invalid username/password
- Route-level role access checks
- Physician completion requires:
  - diagnosis
  - symptoms
  - treatment plan
- Payment form checks:
  - bill exists
  - payment does not exceed outstanding amount
  - bill status recalculated after insert

## Database Constraint Layer Implemented

- PK/FK constraints throughout schema
- Unique constraints on key identifiers
- Check constraints (e.g., positive durations/amounts)
- Enums for controlled status fields

## Missing/Weak Validation Areas

- No CSRF protection yet
- No server-side normalization/format validation for phone/email patterns
- No password policy enforcement/change flow
- No lockout/rate limiting on login attempts
- Raw DB exceptions are returned in response strings (developer-friendly, not production-safe)

---

## 8) SQL Assignment Coverage Status

## Completed in Codebase

- **Task 2a (CREATE TABLE):** `sql/01_schema.sql`
- **Task 2b (Sample Data):** `sql/02_seed.sql`
- **Task 2c (Queries):** `sql/03_queries.sql`
- **Task 2d (Transactions):** `sql/04_transactions.sql`
- **Task 2e (RBAC):** `sql/05_rbac.sql`

## Important Note

Application auth (`app_user` + Flask session roles) and MySQL RBAC users are separate concerns and both currently exist:

- App login controls UI access
- MySQL RBAC script demonstrates DB privilege design for assessment

---

## 9) What Has Been Achieved So Far

- Core clinical+billing relational schema implemented
- Realistic high-volume seed data
- Multi-role application with DB-backed login
- Separate dashboards for admin, physician, and patient
- Physician one-flow completion path (record + Rx + lab + appointment update)
- Patient profile editing (demographics-focused)
- Billing/payment workflow with key financial checks
- Assignment scripts for queries, transaction demos, and RBAC

---

## 10) What Is Still Missing to Become a Proper Clinical System

## Security and Reliability

- Move DB credentials to environment variables (`.env`)
- Add CSRF protection (Flask-WTF or equivalent)
- Replace SHA-256 plain hash with salted password hashing (bcrypt/argon2)
- Centralized error handling with friendly error pages
- Add audit logging table for critical actions

## Clinical Workflow Depth

- Physician can edit/review prior records, not only complete flow
- Patient can view prescriptions and test results directly
- Admin can create/manage appointments from UI
- Lab result entry UI for staff/admin
- Bill generation logic linked to visit services rather than static totals

## Data Quality

- Strong form validations (email/phone/date constraints)
- Domain guardrails for state transitions (e.g., Completed -> Cancelled should be blocked)
- Duplicate submission protections

## UI/UX Revamp

- Role-specific visual identity (admin analytics, physician task-centric, patient-friendly)
- Better information density and quick actions
- Improved table UX (sorting, pagination, status badges)
- Better empty states and loading/confirmation feedback
- Mobile responsiveness improvements

## Dev Quality

- Service/repository layer split instead of query logic in route handlers
- Unit/integration tests for key workflows
- Config split by environment (`dev/test/prod`)

---

## 11) Recommended Revamp Roadmap (Phased)

## Phase 1 - Stabilize (short term)

- Add `.env` config and remove hardcoded secrets
- Add global error handlers and safe flash messages
- Add strict server-side input validation utilities

## Phase 2 - Clinical Completeness

- Patient: add prescriptions + lab results view
- Physician: add "edit existing medical record" and "follow-up management"
- Admin: add appointment creation and bill overview actions

## Phase 3 - UX Upgrade

- Introduce design tokens and reusable UI components
- Redesign dashboards per role with actionable cards and status chips
- Add pagination/sort/search enhancements

## Phase 4 - Production Posture

- Password hashing migration (bcrypt)
- CSRF + session hardening
- Add test coverage for auth, physician completion, payment validation

---

## 12) Current Demo Credentials

- Admin: `admin@example.com / admin$123`
- Physician: sign up via portal (password: `Doctor@123` for sample data)
- Patient: sign up via portal (password: `Patient@123` for sample data)

---

## 13) Quick Summary

This project has moved from a static basic prototype to a functional, role-aware clinical management MVP with real DB workflows.  
It is now assignment-ready in structure and function, but it still needs a planned security + UX + workflow depth pass to be considered a proper professional clinical system.
