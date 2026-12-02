SHOW FULL TABLES WHERE Tables_in_fraud_db = 'user_risk_score';

DROP VIEW IF EXISTS user_risk_score;
DROP TABLE IF EXISTS user_risk_score;


CREATE TABLE user_risk_score (
    user_id BIGINT PRIMARY KEY,
    risk_score INT NOT NULL,
    updated_at DATETIME NOT NULL,
    CONSTRAINT fk_risk_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
);



SELECT COUNT(*) FROM user_risk_score;
SELECT * FROM user_risk_score ORDER BY risk_score DESC LIMIT 10;



