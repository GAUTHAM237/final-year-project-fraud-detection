USE fraud_db;

CREATE TABLE IF NOT EXISTS fraud_predictions (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT,
    predicted_fraud INT,
    prediction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id)
);
SELECT predicted_fraud, COUNT(*)
FROM fraud_predictions
GROUP BY predicted_fraud;
SELECT COUNT(*) FROM fraud_predictions;

