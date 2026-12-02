USE fraud_db;

CREATE OR REPLACE VIEW fraud_count_per_day AS
SELECT
    DATE(t.transaction_date) AS fraud_date,
    COUNT(*) AS fraud_count
FROM transactions t
JOIN fraud_predictions p
ON t.transaction_id = p.transaction_id
WHERE p.predicted_fraud = 1
GROUP BY DATE(t.transaction_date)
ORDER BY fraud_date;
