CREATE OR REPLACE VIEW fraud_percentage_per_user AS
SELECT
    t.user_id,
    COUNT(*) AS total_txns,
    SUM(p.predicted_fraud) AS fraud_txns,
    ROUND((SUM(p.predicted_fraud) / COUNT(*)) * 100, 2) AS fraud_percentage
FROM transactions t
JOIN fraud_predictions p
ON t.transaction_id = p.transaction_id
GROUP BY t.user_id;




