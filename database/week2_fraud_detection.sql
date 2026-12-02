/* =========================================================
   WEEK 2: SQL-BASED FRAUD DETECTION
   Project: Transaction Fraud Detection System
   Database: fraud_db
   ========================================================= */

USE fraud_db;

/* ---------------------------------------------------------
   1. FRAUD DISTRIBUTION
   --------------------------------------------------------- */
SELECT 
    is_fraud,
    COUNT(*) AS total_transactions
FROM transactions
GROUP BY is_fraud;


/* ---------------------------------------------------------
   2. HIGH AMOUNT TRANSACTIONS (RULE-BASED FRAUD)
   --------------------------------------------------------- */
SELECT *
FROM transactions
WHERE amount > 200000
ORDER BY amount DESC;


/* ---------------------------------------------------------
   3. HIGH-FREQUENCY USERS
   --------------------------------------------------------- */
SELECT 
    user_id,
    COUNT(*) AS transaction_count
FROM transactions
GROUP BY user_id
HAVING COUNT(*) > 10
ORDER BY transaction_count DESC;


/* ---------------------------------------------------------
   4. FRAUD BY TRANSACTION TYPE
   --------------------------------------------------------- */
SELECT 
    transaction_type,
    COUNT(*) AS fraud_count
FROM transactions
WHERE is_fraud = 1
GROUP BY transaction_type
ORDER BY fraud_count DESC;


/* ---------------------------------------------------------
   5. ALL CONFIRMED FRAUD TRANSACTIONS
   --------------------------------------------------------- */
SELECT *
FROM transactions
WHERE is_fraud = 1;


/* ---------------------------------------------------------
   6. AVERAGE AMOUNT: FRAUD VS NORMAL
   --------------------------------------------------------- */
SELECT 
    is_fraud,
    AVG(amount) AS avg_amount
FROM transactions
GROUP BY is_fraud;


/* ---------------------------------------------------------
   7. FRAUD RATE BY TRANSACTION TYPE (VERY IMPORTANT)
   --------------------------------------------------------- */
SELECT
    transaction_type,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_transactions,
    ROUND((SUM(is_fraud) / COUNT(*)) * 100, 2) AS fraud_rate_percentage
FROM transactions
GROUP BY transaction_type
ORDER BY fraud_rate_percentage DESC;


/* ---------------------------------------------------------
   8. HIGH-AMOUNT + FRAUD COMBINATION
   --------------------------------------------------------- */
SELECT *
FROM transactions
WHERE amount > 200000
  AND is_fraud = 1
ORDER BY amount DESC;


/* ---------------------------------------------------------
   9. USER-LEVEL FRAUD COUNT
   --------------------------------------------------------- */
SELECT
    user_id,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_count
FROM transactions
GROUP BY user_id
HAVING SUM(is_fraud) >= 1
ORDER BY fraud_count DESC;


/* ---------------------------------------------------------
   10. TRANSACTION AMOUNT DISTRIBUTION
   --------------------------------------------------------- */
SELECT
    is_fraud,
    MIN(amount) AS min_amount,
    MAX(amount) AS max_amount,
    AVG(amount) AS avg_amount
FROM transactions
GROUP BY is_fraud;


/* ---------------------------------------------------------
   11. USER RISK SCORE VIEW (INTERVIEW-FRIENDLY)
   --------------------------------------------------------- */
CREATE OR REPLACE VIEW user_risk_score AS
SELECT
    user_id,
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_transactions,
    ROUND((SUM(is_fraud) / COUNT(*)) * 100, 2) AS risk_score_percentage
FROM transactions
GROUP BY user_id;


/* View user risk scores */
SELECT * 
FROM user_risk_score
ORDER BY risk_score_percentage DESC;


/* ---------------------------------------------------------
   12. FRAUD ALERT VIEW
   --------------------------------------------------------- */
CREATE OR REPLACE VIEW fraud_alerts AS
SELECT
    transaction_id,
    user_id,
    merchant_id,
    amount,
    transaction_type,
    transaction_date,
    is_fraud
FROM transactions
WHERE is_fraud = 1
   OR amount > 200000;


/* View fraud alerts */
SELECT *
FROM fraud_alerts;


/* ---------------------------------------------------------
   13. OVERALL FRAUD PERCENTAGE
   --------------------------------------------------------- */
SELECT
    COUNT(*) AS total_transactions,
    SUM(is_fraud) AS fraud_transactions,
    ROUND((SUM(is_fraud) / COUNT(*)) * 100, 2) AS fraud_percentage
FROM transactions;

/* ===================== END OF WEEK 2 ===================== */
