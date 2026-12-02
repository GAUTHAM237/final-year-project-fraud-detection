-- Database creation
CREATE DATABASE IF NOT EXISTS fraud_db;
USE fraud_db;

-- Users table
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY,  -- BIGINT supports large numeric hashes from stable_id
    email VARCHAR(100) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE,
    name VARCHAR(100),
    phone VARCHAR(15),
    password_hash VARCHAR(255),
    ip_address VARCHAR(45),
    browser_details VARCHAR(255),
    last_login DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Merchants table
CREATE TABLE IF NOT EXISTS merchants (
    merchant_id BIGINT PRIMARY KEY,  -- BIGINT supports large numeric hashes
    merchant_name VARCHAR(100),
    merchant_category VARCHAR(50)
);

-- Transactions table
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT,
    merchant_id BIGINT,
    amount DECIMAL(10,2),
    transaction_date DATETIME,
    transaction_type VARCHAR(50),
    predicted_fraud INT DEFAULT 0,
    is_fraud INT DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id) ON DELETE SET NULL
);

-- User Risk Scores table
CREATE TABLE IF NOT EXISTS user_risk_score (
    user_id BIGINT PRIMARY KEY,
    risk_score INT DEFAULT 0,
    updated_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Fraud Predictions table
CREATE TABLE IF NOT EXISTS fraud_predictions (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    transaction_id INT,
    predicted_fraud INT,
    prediction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id) ON DELETE CASCADE
);
