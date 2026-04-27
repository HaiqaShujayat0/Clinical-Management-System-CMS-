USE hospital_management;

-- Successful transaction: create a bill + immediate partial payment
START TRANSACTION;

INSERT INTO bill (patient_id, appointment_id, bill_date, total_amount, status, due_date)
VALUES (1, 2, CURDATE(), 450.00, 'Partially Paid', DATE_ADD(CURDATE(), INTERVAL 15 DAY));

SET @new_bill_id = LAST_INSERT_ID();

INSERT INTO payment (bill_id, payment_date, amount, payment_method, transaction_ref, recorded_by)
VALUES (@new_bill_id, CURDATE(), 200.00, 'Card', CONCAT('LIVE-TXN-', @new_bill_id), 'billing_admin');

COMMIT;

-- Rolled-back transaction: accidental overcharge update
START TRANSACTION;

UPDATE bill
SET total_amount = total_amount + 1000
WHERE bill_id = 1;

UPDATE payment
SET amount = amount + 500
WHERE bill_id = 1;

-- Decide to cancel due to detected pricing error
ROLLBACK;

-- Verification check after rollback
SELECT
    b.bill_id,
    b.total_amount,
    COALESCE(SUM(p.amount), 0) AS total_paid
FROM bill b
LEFT JOIN payment p ON p.bill_id = b.bill_id
WHERE b.bill_id = 1
GROUP BY b.bill_id, b.total_amount;
