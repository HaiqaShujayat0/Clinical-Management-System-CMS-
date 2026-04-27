import hashlib
import re
from functools import wraps
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta

from flask import Flask, flash, redirect, render_template, request, session, url_for
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = "hms-dev-secret"

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "haiqa123",
    "database": "hospital_management",
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


def hash_password(raw_password):
    return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()


def is_valid_email(email):
    if not email:
        return False
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is not None


def is_valid_phone(phone):
    """Phone must be 10-15 digits only (no letters or symbols)."""
    if not phone:
        return False
    return re.fullmatch(r"\d{10,15}", phone) is not None


def is_valid_dob(dob_str):
    """DOB must be a valid date, not in the future, and not before 1900."""
    try:
        dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
        if dob > datetime.now().date():
            return False, "Date of birth cannot be in the future."
        if dob.year < 1900:
            return False, "Date of birth cannot be before 1900."
        return True, ""
    except (ValueError, TypeError):
        return False, "Please enter a valid date of birth."


def parse_slot(date_str, start_time_str, end_time_str):
    start_dt = datetime.strptime(f"{date_str} {start_time_str}", "%Y-%m-%d %H:%M")
    end_dt = datetime.strptime(f"{date_str} {end_time_str}", "%Y-%m-%d %H:%M")
    if end_dt <= start_dt:
        raise ValueError("End time must be after start time.")
    return start_dt, end_dt


def login_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapper


def role_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(*args, **kwargs):
            if session.get("role") not in allowed_roles:
                flash("You do not have permission to access this page.", "error")
                return redirect(url_for("index"))
            return view_func(*args, **kwargs)
        return wrapper
    return decorator


def safe_db(func):
    """Decorator that wraps route in try/except for DB errors."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Error:
            flash("A database error occurred. Please try again.", "error")
            return redirect(url_for("index"))
    return wrapper


# ---------------------------------------------------------------------------
# PUBLIC ROUTES
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    role = session.get("role")
    if role == "admin":
        return redirect(url_for("admin_dashboard"))
    if role == "physician":
        return redirect(url_for("physician_dashboard"))
    if role == "patient":
        return redirect(url_for("patient_dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password_hash = hash_password(request.form.get("password", ""))
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(
                "SELECT user_id, username, role, patient_id, physician_id, is_active "
                "FROM app_user WHERE username=%s AND password_hash=%s",
                (username, password_hash),
            )
            user = cur.fetchone()
            if not user:
                flash("Invalid username or password.", "error")
                return render_template("login.html")
            if not user["is_active"]:
                flash("Your account is pending admin approval.", "error")
                return render_template("login.html")
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["patient_id"] = user["patient_id"]
            session["physician_id"] = user["physician_id"]
            return redirect(url_for("index"))
        finally:
            cur.close()
            conn.close()
    return render_template("login.html")


@app.route("/signup/patient", methods=["GET", "POST"])
def signup_patient():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""
        first_name = (request.form.get("first_name") or "").strip()
        last_name = (request.form.get("last_name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        gender = (request.form.get("gender") or "").strip()
        dob = (request.form.get("date_of_birth") or "").strip()

        if not is_valid_email(email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("signup_patient"))
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect(url_for("signup_patient"))
        if password != confirm:
            flash("Passwords do not match.", "error")
            return redirect(url_for("signup_patient"))
        if not first_name or not last_name:
            flash("First and last name are required.", "error")
            return redirect(url_for("signup_patient"))
        if not phone or not is_valid_phone(phone):
            flash("Phone must be 10–15 digits only (no letters or symbols).", "error")
            return redirect(url_for("signup_patient"))
        if gender not in {"Male", "Female", "Other"}:
            flash("Please select a valid gender.", "error")
            return redirect(url_for("signup_patient"))
        if not dob:
            flash("Date of birth is required.", "error")
            return redirect(url_for("signup_patient"))
        dob_ok, dob_msg = is_valid_dob(dob)
        if not dob_ok:
            flash(dob_msg, "error")
            return redirect(url_for("signup_patient"))

        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute("SELECT 1 FROM app_user WHERE username=%s", (email,))
            if cur.fetchone():
                flash("An account with this email already exists.", "error")
                return redirect(url_for("signup_patient"))
            # Commit the implicit read transaction before starting a write transaction
            conn.commit()
            conn.start_transaction()
            cur.execute(
                "INSERT INTO patient (first_name,last_name,date_of_birth,gender,email,phone,created_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,NOW())",
                (first_name, last_name, dob, gender, email, phone),
            )
            patient_id = cur.lastrowid
            cur.execute(
                "INSERT INTO app_user (username,password_hash,role,patient_id,physician_id,is_active) "
                "VALUES (%s,%s,'patient',%s,NULL,TRUE)",
                (email, hash_password(password), patient_id),
            )
            conn.commit()
            flash("Patient account created. Please log in.", "success")
            return redirect(url_for("login"))
        except Error:
            conn.rollback()
            flash("Registration failed. Please try again.", "error")
            return redirect(url_for("signup_patient"))
        finally:
            cur.close()
            conn.close()
    return render_template("signup_patient.html")


@app.route("/signup/physician", methods=["GET", "POST"])
def signup_physician():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT department_id,department_name FROM department ORDER BY department_name")
        departments = cur.fetchall()
        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm = request.form.get("confirm_password") or ""
            first_name = (request.form.get("first_name") or "").strip()
            last_name = (request.form.get("last_name") or "").strip()
            phone = (request.form.get("phone") or "").strip()
            specialization = (request.form.get("specialization") or "").strip()
            license_number = (request.form.get("license_number") or "").strip()
            department_id = request.form.get("department_id", type=int)
            years_experience = request.form.get("years_experience", type=int) or 0

            if not is_valid_email(email):
                flash("Please enter a valid email address.", "error")
                return redirect(url_for("signup_physician"))
            if len(password) < 6:
                flash("Password must be at least 6 characters.", "error")
                return redirect(url_for("signup_physician"))
            if password != confirm:
                flash("Passwords do not match.", "error")
                return redirect(url_for("signup_physician"))
            if not all([first_name, last_name, phone, specialization, license_number, department_id]):
                flash("All fields are required.", "error")
                return redirect(url_for("signup_physician"))
            if not is_valid_phone(phone):
                flash("Phone must be 10–15 digits only (no letters or symbols).", "error")
                return redirect(url_for("signup_physician"))

            cur.execute("SELECT 1 FROM app_user WHERE username=%s", (email,))
            if cur.fetchone():
                flash("An account with this email already exists.", "error")
                return redirect(url_for("signup_physician"))

            # Commit the implicit read transaction before starting a write transaction
            conn.commit()
            conn.start_transaction()
            cur.execute(
                "INSERT INTO physician (department_id,first_name,last_name,email,phone,"
                "specialization,license_number,years_experience,created_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,NOW())",
                (department_id, first_name, last_name, email, phone,
                 specialization, license_number, years_experience),
            )
            physician_id = cur.lastrowid
            cur.execute(
                "INSERT INTO app_user (username,password_hash,role,patient_id,physician_id,is_active) "
                "VALUES (%s,%s,'physician',NULL,%s,FALSE)",
                (email, hash_password(password), physician_id),
            )
            conn.commit()
            flash("Physician account created. Awaiting admin approval before you can log in.", "success")
            return redirect(url_for("login"))
        return render_template("signup_physician.html", departments=departments)
    except Error as e:
        import traceback
        traceback.print_exc()
        print(f"[PHYSICIAN SIGNUP ERROR] {e}")
        if conn.is_connected():
            conn.rollback()
        flash("Registration failed. Please try again.", "error")
        return redirect(url_for("signup_physician"))
    finally:
        cur.close()
        conn.close()


@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

# ---------------------------------------------------------------------------
# ADMIN ROUTES
# ---------------------------------------------------------------------------
@app.route("/admin/dashboard")
@login_required
@role_required("admin")
def admin_dashboard():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT COUNT(*) AS v FROM patient")
        total_patients = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM physician")
        total_physicians = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM appointment")
        total_appointments = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM appointment WHERE status='Scheduled'")
        scheduled = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM appointment WHERE status='Completed'")
        completed = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM appointment WHERE status='Queued'")
        queued = cur.fetchone()["v"]
        cur.execute("SELECT COALESCE(SUM(total_amount),0) AS v FROM bill")
        total_billing = cur.fetchone()["v"]
        cur.execute("SELECT COALESCE(SUM(amount),0) AS v FROM payment")
        total_collected = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM app_user WHERE role='physician' AND is_active=FALSE")
        pending_physicians = cur.fetchone()["v"]
        cur.execute("SELECT COUNT(*) AS v FROM bill WHERE status IN ('Unpaid','Partially Paid')")
        unpaid_bills = cur.fetchone()["v"]
        cur.execute(
            "SELECT a.appointment_id, a.appointment_datetime, a.requested_at, a.status, "
            "a.consultation_fee, CONCAT(p.first_name,' ',p.last_name) AS patient_name, "
            "CONCAT(ph.first_name,' ',ph.last_name) AS physician_name "
            "FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
            "JOIN physician ph ON ph.physician_id=a.physician_id "
            "ORDER BY COALESCE(a.appointment_datetime,a.requested_at) DESC LIMIT 10"
        )
        recent = cur.fetchall()
        return render_template("admin_dashboard.html",
            total_patients=total_patients, total_physicians=total_physicians,
            total_appointments=total_appointments, scheduled=scheduled,
            completed=completed, queued=queued, total_billing=total_billing,
            total_collected=total_collected, pending_physicians=pending_physicians,
            unpaid_bills=unpaid_bills, recent_appointments=recent)
    finally:
        cur.close()
        conn.close()


@app.route("/admin/departments-doctors")
@login_required
@role_required("admin")
def admin_departments_doctors():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT d.department_id, d.department_name, COUNT(p.physician_id) AS doctor_count "
            "FROM department d LEFT JOIN physician p ON p.department_id=d.department_id "
            "GROUP BY d.department_id, d.department_name ORDER BY d.department_name"
        )
        departments = cur.fetchall()
        cur.execute(
            "SELECT p.physician_id, p.first_name, p.last_name, p.specialization, "
            "p.email, p.phone, d.department_name "
            "FROM physician p JOIN department d ON d.department_id=p.department_id "
            "ORDER BY d.department_name, p.first_name"
        )
        physicians = cur.fetchall()
        return render_template("admin_departments_doctors.html",
            departments=departments, physicians=physicians)
    finally:
        cur.close()
        conn.close()


@app.route("/admin/patients")
@login_required
@role_required("admin")
def admin_patients():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT patient_id, first_name, last_name, email, phone, gender, "
            "date_of_birth, created_at FROM patient ORDER BY created_at DESC"
        )
        patients = cur.fetchall()
        return render_template("admin_patients.html", patients=patients)
    finally:
        cur.close()
        conn.close()


@app.route("/admin/users")
@login_required
@role_required("admin")
def admin_users():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT u.user_id, u.username, u.role, u.is_active, u.patient_id, u.physician_id, "
            "CASE WHEN u.role='patient' THEN CONCAT(pt.first_name,' ',pt.last_name) "
            "     WHEN u.role='physician' THEN CONCAT(ph.first_name,' ',ph.last_name) "
            "     ELSE 'System Admin' END AS full_name "
            "FROM app_user u "
            "LEFT JOIN patient pt ON pt.patient_id=u.patient_id "
            "LEFT JOIN physician ph ON ph.physician_id=u.physician_id "
            "ORDER BY u.role, u.username"
        )
        users = cur.fetchall()
        return render_template("admin_users.html", users=users)
    finally:
        cur.close()
        conn.close()


@app.route("/admin/users/<int:user_id>/reset-password", methods=["POST"])
@login_required
@role_required("admin")
def admin_reset_password(user_id):
    new_password = (request.form.get("new_password") or "").strip()
    if len(new_password) < 6:
        flash("Password must be at least 6 characters.", "error")
        return redirect(url_for("admin_users"))
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, role FROM app_user WHERE user_id=%s", (user_id,))
        user = cur.fetchone()
        if not user or user["role"] == "admin":
            flash("Cannot reset this account.", "error")
            return redirect(url_for("admin_users"))
        cur.execute("UPDATE app_user SET password_hash=%s WHERE user_id=%s",
                     (hash_password(new_password), user_id))
        conn.commit()
        flash(f"Password reset successfully for user #{user_id}.", "success")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@login_required
@role_required("admin")
def admin_delete_user(user_id):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT user_id, role, patient_id, physician_id FROM app_user WHERE user_id=%s", (user_id,))
        user = cur.fetchone()
        if not user or user["role"] == "admin":
            flash("Cannot delete this account.", "error")
            return redirect(url_for("admin_users"))

        # Commit the implicit read transaction before starting a write transaction
        conn.commit()
        conn.start_transaction()
        if user["role"] == "patient" and user["patient_id"]:
            pid = user["patient_id"]
            # Delete in FK order: paymentâ†’billâ†’test_resultâ†’lab_testâ†’prescription_detailâ†’prescriptionâ†’medical_recordâ†’appointment
            cur.execute("DELETE pm FROM payment pm JOIN bill b ON b.bill_id=pm.bill_id WHERE b.patient_id=%s", (pid,))
            cur.execute("DELETE FROM bill WHERE patient_id=%s", (pid,))
            cur.execute(
                "DELETE tr FROM test_result tr JOIN lab_test lt ON lt.lab_test_id=tr.lab_test_id "
                "JOIN medical_record mr ON mr.medical_record_id=lt.medical_record_id "
                "JOIN appointment a ON a.appointment_id=mr.appointment_id WHERE a.patient_id=%s", (pid,))
            cur.execute(
                "DELETE lt FROM lab_test lt JOIN medical_record mr ON mr.medical_record_id=lt.medical_record_id "
                "JOIN appointment a ON a.appointment_id=mr.appointment_id WHERE a.patient_id=%s", (pid,))
            cur.execute(
                "DELETE pd FROM prescription_detail pd JOIN prescription pr ON pr.prescription_id=pd.prescription_id "
                "JOIN medical_record mr ON mr.medical_record_id=pr.medical_record_id "
                "JOIN appointment a ON a.appointment_id=mr.appointment_id WHERE a.patient_id=%s", (pid,))
            cur.execute(
                "DELETE pr FROM prescription pr JOIN medical_record mr ON mr.medical_record_id=pr.medical_record_id "
                "JOIN appointment a ON a.appointment_id=mr.appointment_id WHERE a.patient_id=%s", (pid,))
            cur.execute(
                "DELETE mr FROM medical_record mr JOIN appointment a ON a.appointment_id=mr.appointment_id "
                "WHERE a.patient_id=%s", (pid,))
            cur.execute("DELETE FROM appointment WHERE patient_id=%s", (pid,))
            cur.execute("DELETE FROM app_user WHERE user_id=%s", (user_id,))
            cur.execute("DELETE FROM patient WHERE patient_id=%s", (pid,))

        elif user["role"] == "physician" and user["physician_id"]:
            phid = user["physician_id"]
            cur.execute("DELETE pm FROM payment pm JOIN bill b ON b.bill_id=pm.bill_id "
                        "JOIN appointment a ON a.appointment_id=b.appointment_id WHERE a.physician_id=%s", (phid,))
            cur.execute("DELETE b FROM bill b JOIN appointment a ON a.appointment_id=b.appointment_id "
                        "WHERE a.physician_id=%s", (phid,))
            cur.execute(
                "DELETE tr FROM test_result tr JOIN lab_test lt ON lt.lab_test_id=tr.lab_test_id "
                "WHERE lt.ordered_by_physician_id=%s", (phid,))
            cur.execute("DELETE FROM lab_test WHERE ordered_by_physician_id=%s", (phid,))
            cur.execute(
                "DELETE pd FROM prescription_detail pd JOIN prescription pr ON pr.prescription_id=pd.prescription_id "
                "WHERE pr.physician_id=%s", (phid,))
            cur.execute("DELETE FROM prescription WHERE physician_id=%s", (phid,))
            cur.execute(
                "DELETE mr FROM medical_record mr JOIN appointment a ON a.appointment_id=mr.appointment_id "
                "WHERE a.physician_id=%s", (phid,))
            cur.execute("DELETE FROM appointment WHERE physician_id=%s", (phid,))
            cur.execute("DELETE FROM app_user WHERE user_id=%s", (user_id,))
            cur.execute("DELETE FROM physician WHERE physician_id=%s", (phid,))

        conn.commit()
        flash("User and all related data deleted.", "success")
    except Error:
        conn.rollback()
        flash("Failed to delete user.", "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_users"))


@app.route("/admin/users/<int:user_id>/approve", methods=["POST"])
@login_required
@role_required("admin")
def admin_approve_physician(user_id):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("UPDATE app_user SET is_active=TRUE WHERE user_id=%s AND role='physician'", (user_id,))
        conn.commit()
        flash("Physician account approved.", "success")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_users"))


@app.route("/appointments")
@login_required
@role_required("admin")
def appointments():
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    page = max(1, request.args.get("page", 1, type=int))
    per_page = 20
    offset = (page - 1) * per_page
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        base = (" FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
                "JOIN physician ph ON ph.physician_id=a.physician_id "
                "JOIN department d ON d.department_id=ph.department_id")
        filters, params = [], []
        if search:
            t = f"%{search}%"
            filters.append(
                "(p.first_name LIKE %s OR p.last_name LIKE %s OR "
                "CONCAT(p.first_name,' ',p.last_name) LIKE %s OR "
                "ph.first_name LIKE %s OR ph.last_name LIKE %s OR "
                "CONCAT(ph.first_name,' ',ph.last_name) LIKE %s OR "
                "d.department_name LIKE %s OR a.reason LIKE %s)")
            params.extend([t]*8)
        if status in {"Queued","Scheduled","Completed","Cancelled"}:
            filters.append("a.status=%s")
            params.append(status)
        where = " WHERE " + " AND ".join(filters) if filters else ""

        cur.execute(f"SELECT COUNT(*) AS total {base}{where}", params)
        total_rows = cur.fetchone()["total"]
        total_pages = max(1, (total_rows + per_page - 1) // per_page)

        cur.execute(
            f"SELECT a.appointment_id, a.appointment_datetime, a.appointment_end_datetime, "
            f"a.requested_at, a.status, a.reason, a.consultation_fee, "
            f"CONCAT(p.first_name,' ',p.last_name) AS patient_name, "
            f"CONCAT(ph.first_name,' ',ph.last_name) AS physician_name, "
            f"d.department_name {base}{where} "
            f"ORDER BY COALESCE(a.appointment_datetime,a.requested_at) DESC LIMIT %s OFFSET %s",
            params + [per_page, offset])
        rows = cur.fetchall()
        return render_template("appointments.html", appointments=rows, search=search,
            status=status, page=page, total_pages=total_pages, total_rows=total_rows)
    finally:
        cur.close()
        conn.close()


@app.route("/payments/new", methods=["GET", "POST"])
@login_required
@role_required("admin")
def new_payment():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            bill_id = request.form.get("bill_id", type=int)
            amount_raw = (request.form.get("amount") or "").strip()
            payment_method = request.form.get("payment_method")
            transaction_ref = (request.form.get("transaction_ref") or "").strip()

            if not bill_id:
                flash("Please select a valid bill.", "error")
                return redirect(url_for("new_payment"))
            try:
                amount = Decimal(amount_raw).quantize(Decimal("0.01"))
            except (InvalidOperation, ValueError):
                flash("Please enter a valid amount.", "error")
                return redirect(url_for("new_payment"))
            if amount <= 0:
                flash("Amount must be greater than zero.", "error")
                return redirect(url_for("new_payment"))
            if payment_method not in {"Cash","Card","Online","Insurance"}:
                flash("Invalid payment method.", "error")
                return redirect(url_for("new_payment"))
            if not transaction_ref or not re.fullmatch(r"[A-Za-z0-9_-]{4,100}", transaction_ref):
                flash("Transaction ref must be 4-100 chars (letters, numbers, - or _).", "error")
                return redirect(url_for("new_payment"))

            cur.execute("SELECT total_amount FROM bill WHERE bill_id=%s", (bill_id,))
            bill = cur.fetchone()
            if not bill:
                flash("Invalid bill.", "error")
                return redirect(url_for("new_payment"))
            cur.execute("SELECT COALESCE(SUM(amount),0) AS paid FROM payment WHERE bill_id=%s", (bill_id,))
            already_paid = cur.fetchone()["paid"]
            outstanding = bill["total_amount"] - already_paid
            if outstanding <= 0:
                flash("This bill is already fully paid.", "error")
                return redirect(url_for("new_payment"))
            if already_paid + amount > bill["total_amount"]:
                flash(f"Payment exceeds balance. Remaining: {outstanding:.2f}", "error")
                return redirect(url_for("new_payment"))

            cur.execute(
                "INSERT INTO payment (bill_id,payment_date,amount,payment_method,transaction_ref,recorded_by) "
                "VALUES (%s,CURDATE(),%s,%s,%s,'admin_portal')",
                (bill_id, amount, payment_method, transaction_ref))
            # Update bill status
            cur.execute("SELECT COALESCE(SUM(amount),0) AS tp FROM payment WHERE bill_id=%s", (bill_id,))
            total_paid = cur.fetchone()["tp"]
            new_status = "Paid" if total_paid >= bill["total_amount"] else "Partially Paid"
            cur.execute("UPDATE bill SET status=%s WHERE bill_id=%s", (new_status, bill_id))
            conn.commit()
            flash("Payment recorded successfully.", "success")
            return redirect(url_for("new_payment"))

        cur.execute(
            "SELECT b.bill_id, b.total_amount, b.status, b.bill_date, "
            "CONCAT(p.first_name,' ',p.last_name) AS patient_name, "
            "COALESCE(SUM(pm.amount),0) AS total_paid, "
            "(b.total_amount - COALESCE(SUM(pm.amount),0)) AS outstanding_amount "
            "FROM bill b JOIN patient p ON p.patient_id=b.patient_id "
            "LEFT JOIN payment pm ON pm.bill_id=b.bill_id "
            "GROUP BY b.bill_id ORDER BY "
            "CASE WHEN (b.total_amount-COALESCE(SUM(pm.amount),0))>0 THEN 0 ELSE 1 END, "
            "b.bill_date DESC LIMIT 100")
        bills = cur.fetchall()
        return render_template("payment_form.html", bills=bills)
    finally:
        cur.close()
        conn.close()


@app.route("/admin/clear-data", methods=["POST"])
@login_required
@role_required("admin")
def admin_clear_data():
    conn = get_connection()
    cur = conn.cursor()
    try:
        conn.start_transaction()
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for tbl in ["payment","bill","test_result","lab_test","prescription_detail",
                     "prescription","medical_record","appointment"]:
            cur.execute(f"DELETE FROM {tbl}")
        cur.execute("DELETE FROM app_user WHERE role IN ('physician','patient')")
        cur.execute("DELETE FROM patient")
        cur.execute("DELETE FROM physician")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")
        conn.commit()
        flash("All patient and physician data cleared successfully.", "success")
    except Error:
        conn.rollback()
        flash("Failed to clear data.", "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_dashboard"))

# ---------------------------------------------------------------------------
# PHYSICIAN ROUTES
# ---------------------------------------------------------------------------
@app.route("/physician/dashboard")
@login_required
@role_required("physician")
def physician_dashboard():
    physician_id = session.get("physician_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT a.appointment_id, a.requested_at, a.status, a.reason, "
            "CONCAT(p.first_name,' ',p.last_name) AS patient_name "
            "FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
            "WHERE a.physician_id=%s AND a.status='Queued' "
            "ORDER BY a.requested_at DESC LIMIT 30", (physician_id,))
        queued_requests = cur.fetchall()

        cur.execute(
            "SELECT a.appointment_id, a.appointment_datetime, a.appointment_end_datetime, "
            "a.status, a.reason, a.consultation_fee, "
            "CONCAT(p.first_name,' ',p.last_name) AS patient_name "
            "FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
            "WHERE a.physician_id=%s AND a.status IN ('Scheduled','Completed','Cancelled') "
            "ORDER BY COALESCE(a.appointment_datetime,a.requested_at) DESC LIMIT 50",
            (physician_id,))
        managed = cur.fetchall()
        return render_template("physician_dashboard.html",
            queued_requests=queued_requests, managed_appointments=managed)
    finally:
        cur.close()
        conn.close()


@app.route("/physician/appointments/<int:appointment_id>/approve", methods=["GET", "POST"])
@login_required
@role_required("physician")
def approve_appointment(appointment_id):
    physician_id = session.get("physician_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT a.appointment_id, a.reason, a.status, "
            "CONCAT(p.first_name,' ',p.last_name) AS patient_name "
            "FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
            "WHERE a.appointment_id=%s AND a.physician_id=%s",
            (appointment_id, physician_id))
        appointment = cur.fetchone()
        if not appointment:
            flash("Appointment not found.", "error")
            return redirect(url_for("physician_dashboard"))
        if appointment["status"] != "Queued":
            flash("Only queued appointments can be approved.", "error")
            return redirect(url_for("physician_dashboard"))

        if request.method == "POST":
            date_str = (request.form.get("date") or "").strip()
            start_time = (request.form.get("start_time") or "").strip()
            end_time = (request.form.get("end_time") or "").strip()
            fee_raw = (request.form.get("consultation_fee") or "").strip()

            try:
                start_dt, end_dt = parse_slot(date_str, start_time, end_time)
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("approve_appointment", appointment_id=appointment_id))

            try:
                fee = Decimal(fee_raw).quantize(Decimal("0.01")) if fee_raw else Decimal("0")
            except (InvalidOperation, ValueError):
                flash("Please enter a valid consultation fee.", "error")
                return redirect(url_for("approve_appointment", appointment_id=appointment_id))

            # Check overlap
            cur.execute(
                "SELECT 1 FROM appointment WHERE physician_id=%s AND status='Scheduled' "
                "AND appointment_id<>%s AND appointment_datetime IS NOT NULL "
                "AND COALESCE(appointment_end_datetime, DATE_ADD(appointment_datetime, INTERVAL 30 MINUTE))>%s "
                "AND appointment_datetime<%s LIMIT 1",
                (physician_id, appointment_id, start_dt, end_dt))
            if cur.fetchone():
                flash("Time slot conflict. Choose another time.", "error")
                return redirect(url_for("approve_appointment", appointment_id=appointment_id))

            cur.execute(
                "UPDATE appointment SET appointment_datetime=%s, appointment_end_datetime=%s, "
                "consultation_fee=%s, status='Scheduled', approved_at=NOW(), "
                "notes=CONCAT(COALESCE(notes,''),' | Approved by physician') "
                "WHERE appointment_id=%s",
                (start_dt, end_dt, fee, appointment_id))
            conn.commit()
            flash("Appointment approved and scheduled.", "success")
            return redirect(url_for("physician_dashboard"))

        return render_template("approve_appointment.html", appointment=appointment)
    finally:
        cur.close()
        conn.close()


@app.route("/physician/appointments/<int:appointment_id>/reject", methods=["POST"])
@login_required
@role_required("physician")
def reject_appointment(appointment_id):
    physician_id = session.get("physician_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT status FROM appointment WHERE appointment_id=%s AND physician_id=%s",
            (appointment_id, physician_id))
        apt = cur.fetchone()
        if not apt or apt["status"] != "Queued":
            flash("Cannot reject this appointment.", "error")
            return redirect(url_for("physician_dashboard"))
        cur.execute(
            "UPDATE appointment SET status='Cancelled', "
            "notes=CONCAT(COALESCE(notes,''),' | Rejected by physician') "
            "WHERE appointment_id=%s", (appointment_id,))
        conn.commit()
        flash("Appointment request rejected.", "success")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("physician_dashboard"))


@app.route("/physician/appointments/<int:appointment_id>/complete", methods=["GET", "POST"])
@login_required
@role_required("physician")
def complete_appointment(appointment_id):
    physician_id = session.get("physician_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT a.appointment_id, a.status, a.reason, a.appointment_datetime, "
            "a.consultation_fee, a.patient_id, "
            "CONCAT(p.first_name,' ',p.last_name) AS patient_name "
            "FROM appointment a JOIN patient p ON p.patient_id=a.patient_id "
            "WHERE a.appointment_id=%s AND a.physician_id=%s",
            (appointment_id, physician_id))
        appointment = cur.fetchone()
        if not appointment:
            flash("Appointment not found.", "error")
            return redirect(url_for("physician_dashboard"))
        if appointment["status"] != "Scheduled":
            flash("Only scheduled appointments can be completed.", "error")
            return redirect(url_for("physician_dashboard"))

        cur.execute("SELECT medication_id, medication_name FROM medication WHERE is_active=TRUE ORDER BY medication_name")
        medications = cur.fetchall()

        if request.method == "POST":
            diagnosis = request.form.get("diagnosis", "").strip()
            symptoms = request.form.get("symptoms", "").strip()
            treatment_plan = request.form.get("treatment_plan", "").strip()
            follow_up_date = request.form.get("follow_up_date") or None
            prescription_instructions = request.form.get("prescription_instructions", "").strip()
            med1_id = request.form.get("med1_id", type=int)
            med1_dosage = request.form.get("med1_dosage", "").strip() or "1 tablet"
            med1_freq = request.form.get("med1_frequency", "").strip() or "Twice daily"
            med1_days = request.form.get("med1_days", type=int) or 5
            med2_id = request.form.get("med2_id", type=int)
            med2_dosage = request.form.get("med2_dosage", "").strip() or "1 tablet"
            med2_freq = request.form.get("med2_frequency", "").strip() or "Twice daily"
            med2_days = request.form.get("med2_days", type=int) or 5
            lab_test_name = request.form.get("lab_test_name", "").strip()

            if not diagnosis or not symptoms or not treatment_plan:
                flash("Diagnosis, symptoms, and treatment plan are required.", "error")
                return render_template("complete_appointment.html",
                    appointment=appointment, medications=medications)

            # Commit the implicit read transaction before starting a write transaction
            conn.commit()
            conn.start_transaction()
            # Medical record
            cur.execute(
                "INSERT INTO medical_record (appointment_id,diagnosis,symptoms,treatment_plan,follow_up_date) "
                "VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE "
                "diagnosis=VALUES(diagnosis), symptoms=VALUES(symptoms), "
                "treatment_plan=VALUES(treatment_plan), follow_up_date=VALUES(follow_up_date)",
                (appointment_id, diagnosis, symptoms, treatment_plan, follow_up_date))
            cur.execute("SELECT medical_record_id FROM medical_record WHERE appointment_id=%s", (appointment_id,))
            mr_id = cur.fetchone()["medical_record_id"]

            # Prescription
            if prescription_instructions and (med1_id or med2_id):
                cur.execute(
                    "INSERT INTO prescription (medical_record_id,physician_id,prescription_date,instructions) "
                    "VALUES (%s,%s,CURDATE(),%s)",
                    (mr_id, physician_id, prescription_instructions))
                pres_id = cur.lastrowid
                for mid, dosage, freq, days in [(med1_id, med1_dosage, med1_freq, med1_days),
                                                 (med2_id, med2_dosage, med2_freq, med2_days)]:
                    if mid:
                        cur.execute(
                            "INSERT INTO prescription_detail "
                            "(prescription_id,medication_id,dosage,frequency,duration_days,route,quantity,line_note) "
                            "VALUES (%s,%s,%s,%s,%s,'Oral',%s,'Prescribed by physician')",
                            (pres_id, mid, dosage, freq, days, days * 2))

            # Lab test
            if lab_test_name:
                cur.execute(
                    "INSERT INTO lab_test (medical_record_id,test_name,ordered_date,status,ordered_by_physician_id) "
                    "VALUES (%s,%s,CURDATE(),'Ordered',%s)",
                    (mr_id, lab_test_name, physician_id))

            # Update appointment status
            cur.execute(
                "UPDATE appointment SET status='Completed', completed_at=NOW(), "
                "notes='Completed via physician workflow' WHERE appointment_id=%s",
                (appointment_id,))

            # Auto-generate bill
            fee = appointment["consultation_fee"] or Decimal("0")
            if fee > 0:
                cur.execute(
                    "INSERT INTO bill (patient_id,appointment_id,bill_date,total_amount,status,due_date) "
                    "VALUES (%s,%s,CURDATE(),%s,'Unpaid',DATE_ADD(CURDATE(), INTERVAL 30 DAY))",
                    (appointment["patient_id"], appointment_id, fee))

            conn.commit()
            flash("Appointment completed. Medical record saved.", "success")
            return redirect(url_for("physician_dashboard"))

        return render_template("complete_appointment.html",
            appointment=appointment, medications=medications)
    except Error:
        if conn.is_connected():
            conn.rollback()
        flash("An error occurred. Please try again.", "error")
        return redirect(url_for("physician_dashboard"))
    finally:
        cur.close()
        conn.close()

# ---------------------------------------------------------------------------
# PATIENT ROUTES
# ---------------------------------------------------------------------------
@app.route("/patient/dashboard")
@login_required
@role_required("patient")
def patient_dashboard():
    patient_id = session.get("patient_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT a.appointment_id, a.appointment_datetime, a.requested_at, "
            "a.reason, a.status, a.consultation_fee, "
            "CONCAT(ph.first_name,' ',ph.last_name) AS physician_name "
            "FROM appointment a JOIN physician ph ON ph.physician_id=a.physician_id "
            "WHERE a.patient_id=%s "
            "ORDER BY COALESCE(a.appointment_datetime,a.requested_at) DESC LIMIT 15",
            (patient_id,))
        appointments = cur.fetchall()
        cur.execute(
            "SELECT b.bill_id, b.bill_date, b.total_amount, b.status, "
            "COALESCE(SUM(pm.amount),0) AS total_paid, "
            "(b.total_amount - COALESCE(SUM(pm.amount),0)) AS outstanding_amount "
            "FROM bill b LEFT JOIN payment pm ON pm.bill_id=b.bill_id "
            "WHERE b.patient_id=%s "
            "GROUP BY b.bill_id ORDER BY b.bill_date DESC LIMIT 15",
            (patient_id,))
        bills = cur.fetchall()
        cur.execute(
            "SELECT pm.payment_id, pm.payment_date, pm.amount, pm.payment_method, "
            "pm.transaction_ref, b.bill_id "
            "FROM payment pm JOIN bill b ON b.bill_id=pm.bill_id "
            "WHERE b.patient_id=%s ORDER BY pm.payment_date DESC LIMIT 20",
            (patient_id,))
        payment_history = cur.fetchall()
        return render_template("patient_dashboard.html",
            appointments=appointments, bills=bills, payment_history=payment_history)
    finally:
        cur.close()
        conn.close()


@app.route("/patient/book", methods=["GET", "POST"])
@login_required
@role_required("patient")
def patient_book_checkup():
    patient_id = session.get("patient_id")
    selected_department = request.args.get("department_id", type=int)
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT department_id, department_name FROM department ORDER BY department_name")
        departments = cur.fetchall()
        physicians = []
        if selected_department:
            cur.execute(
                "SELECT physician_id, first_name, last_name, specialization, years_experience "
                "FROM physician WHERE department_id=%s "
                "ORDER BY years_experience DESC LIMIT 6", (selected_department,))
            physicians = cur.fetchall()

        if request.method == "POST":
            department_id = request.form.get("department_id", type=int)
            physician_id = request.form.get("physician_id", type=int)
            reason = (request.form.get("reason") or "").strip()
            preferred_date = (request.form.get("preferred_date") or "").strip()
            if not department_id or not physician_id or not reason:
                flash("Department, physician and reason are required.", "error")
                return redirect(url_for("patient_book_checkup", department_id=department_id))
            notes = "Requested by patient"
            if preferred_date:
                notes += f" | Preferred date: {preferred_date}"
            cur.execute(
                "INSERT INTO appointment (patient_id,physician_id,appointment_datetime,"
                "appointment_end_datetime,reason,consultation_fee,status,notes) "
                "VALUES (%s,%s,NULL,NULL,%s,NULL,'Queued',%s)",
                (patient_id, physician_id, reason, notes))
            conn.commit()
            flash("Appointment requested. Awaiting doctor confirmation.", "success")
            return redirect(url_for("patient_dashboard"))

        return render_template("patient_book_checkup.html",
            departments=departments, physicians=physicians,
            selected_department=selected_department)
    finally:
        cur.close()
        conn.close()


@app.route("/patient/profile", methods=["GET", "POST"])
@login_required
@role_required("patient")
def patient_profile():
    patient_id = session.get("patient_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            phone = (request.form.get("phone") or "").strip()
            emergency_name = request.form.get("emergency_contact_name")
            emergency_phone = request.form.get("emergency_contact_phone")
            allergies = request.form.get("allergies")
            chronic = request.form.get("chronic_conditions")
            if not phone or not is_valid_phone(phone):
                flash("Phone must be 10–15 digits only (no letters or symbols).", "error")
                return redirect(url_for("patient_profile"))
            if email and not is_valid_email(email):
                flash("Please enter a valid email address.", "error")
                return redirect(url_for("patient_profile"))

            conn.start_transaction()
            update_fields = ("phone=%s, emergency_contact_name=%s, "
                             "emergency_contact_phone=%s, allergies=%s, chronic_conditions=%s")
            params = [phone, emergency_name, emergency_phone, allergies, chronic]

            if email:
                update_fields = "email=%s, " + update_fields
                params = [email] + params

            params.append(patient_id)
            cur.execute(f"UPDATE patient SET {update_fields} WHERE patient_id=%s", params)

            # Sync email → app_user.username so login keeps working
            if email:
                cur.execute("UPDATE app_user SET username=%s WHERE patient_id=%s",
                            (email, patient_id))
                session["username"] = email

            conn.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for("patient_profile"))

        cur.execute(
            "SELECT first_name, last_name, date_of_birth, gender, email, phone, "
            "emergency_contact_name, emergency_contact_phone, allergies, chronic_conditions "
            "FROM patient WHERE patient_id=%s", (patient_id,))
        profile = cur.fetchone()
        return render_template("patient_profile.html", profile=profile)
    finally:
        cur.close()
        conn.close()


@app.route("/patient/appointments/<int:appointment_id>/cancel", methods=["POST"])
@login_required
@role_required("patient")
def patient_cancel_appointment(appointment_id):
    patient_id = session.get("patient_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT status FROM appointment WHERE appointment_id=%s AND patient_id=%s",
            (appointment_id, patient_id))
        apt = cur.fetchone()
        if not apt or apt["status"] not in {"Queued", "Scheduled"}:
            flash("Cannot cancel this appointment.", "error")
            return redirect(url_for("patient_dashboard"))
        cur.execute(
            "UPDATE appointment SET status='Cancelled', "
            "notes=CONCAT(COALESCE(notes,''),' | Cancelled by patient') "
            "WHERE appointment_id=%s", (appointment_id,))
        conn.commit()
        flash("Appointment cancelled.", "success")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("patient_dashboard"))


@app.route("/patient/records")
@login_required
@role_required("patient")
def patient_records():
    patient_id = session.get("patient_id")
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT mr.medical_record_id, mr.diagnosis, mr.symptoms, mr.treatment_plan, "
            "mr.follow_up_date, mr.created_at, a.appointment_datetime, a.reason, "
            "CONCAT(ph.first_name,' ',ph.last_name) AS physician_name "
            "FROM medical_record mr "
            "JOIN appointment a ON a.appointment_id=mr.appointment_id "
            "JOIN physician ph ON ph.physician_id=a.physician_id "
            "WHERE a.patient_id=%s ORDER BY mr.created_at DESC", (patient_id,))
        records = cur.fetchall()

        prescriptions = {}
        for rec in records:
            cur.execute(
                "SELECT pr.instructions, pd.dosage, pd.frequency, pd.duration_days, "
                "m.medication_name FROM prescription pr "
                "JOIN prescription_detail pd ON pd.prescription_id=pr.prescription_id "
                "JOIN medication m ON m.medication_id=pd.medication_id "
                "WHERE pr.medical_record_id=%s", (rec["medical_record_id"],))
            prescriptions[rec["medical_record_id"]] = cur.fetchall()

        return render_template("patient_records.html",
            records=records, prescriptions=prescriptions)
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    app.run(debug=True)
