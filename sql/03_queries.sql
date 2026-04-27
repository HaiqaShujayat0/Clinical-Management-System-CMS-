USE hospital_management;

-- Query 1: Aggregation + ORDER BY ASC
SELECT
    d.department_name,
    COUNT(a.appointment_id) AS total_appointments
FROM department d
JOIN physician p ON p.department_id = d.department_id
JOIN appointment a ON a.physician_id = p.physician_id
WHERE a.status = 'Completed'
GROUP BY d.department_name
ORDER BY d.department_name ASC;

-- Query 2: CTE + unpaid balances by patient
WITH patient_billing AS (
    SELECT
        pt.patient_id,
        CONCAT(pt.first_name, ' ', pt.last_name) AS patient_name,
        SUM(b.total_amount) AS billed_amount,
        COALESCE(SUM(pm.amount), 0) AS paid_amount
    FROM patient pt
    JOIN bill b ON b.patient_id = pt.patient_id
    LEFT JOIN payment pm ON pm.bill_id = b.bill_id
    GROUP BY pt.patient_id, pt.first_name, pt.last_name
)
SELECT
    patient_id,
    patient_name,
    billed_amount,
    paid_amount,
    (billed_amount - paid_amount) AS outstanding_amount
FROM patient_billing
WHERE (billed_amount - paid_amount) > 0
ORDER BY patient_name ASC;

-- Query 3: SELECT + WHERE + AND
SELECT
    a.appointment_id,
    a.appointment_datetime,
    CONCAT(pt.first_name, ' ', pt.last_name) AS patient_name,
    CONCAT(ph.first_name, ' ', ph.last_name) AS physician_name,
    a.status
FROM appointment a
JOIN patient pt ON pt.patient_id = a.patient_id
JOIN physician ph ON ph.physician_id = a.physician_id
WHERE a.status = 'Scheduled'
  AND a.appointment_datetime >= '2025-06-01'
ORDER BY a.appointment_datetime ASC;

-- Query 4: UPDATE example
UPDATE appointment
SET status = 'Completed'
WHERE status = 'Scheduled'
  AND appointment_datetime < NOW();

-- Query 5: DELETE example (remove placeholder canceled records)
DELETE FROM appointment
WHERE status = 'Cancelled'
  AND notes IS NULL;
