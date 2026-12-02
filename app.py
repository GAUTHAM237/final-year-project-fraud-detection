from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import pandas as pd
import joblib
import numpy as np
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", os.urandom(32))

# ---------------- DATABASE CONNECTION ----------------
def get_db():
    import os
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_DATABASE", "fraud_db")
    )

# ---------------- MODEL LOADING ----------------
MODEL_PATH = os.path.join("models", "fraud_model.pkl")
model = None
try:
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        print("Model loaded successfully.")
    else:
        print(f"Warning: Model not found at {MODEL_PATH}")
except Exception as e:
    print(f"Error loading model: {e}")

# ---------------- HELPER METHODS ----------------
def calculate_risk_level(score):
    if score < 30: return "Low"
    if score < 70: return "Medium"
    return "High"

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if user and check_password_hash(user["password_hash"], password):
            cursor.execute(
                "UPDATE users SET last_login=NOW() WHERE user_id=%s",
                (user["user_id"],)
            )
            conn.commit()

            session["user_id"] = user["user_id"]
            cursor.close()
            conn.close()
            return redirect("/dashboard")

        cursor.close()
        conn.close()
        return render_template("login.html", error="Incorrect email or password")

    return render_template("login.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        name = request.form["name"]
        phone = request.form["phone"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        ip = request.remote_addr
        browser = request.user_agent.string

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users
            (username, name, phone, email, password_hash, ip_address, browser_details)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (username, name, phone, email, password, ip, browser))

        conn.commit()
        cursor.close()
        conn.close()

        return redirect("/")

    return render_template("register.html")

# ---------------- FORGOT PASSWORD ----------------
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    message = ""
    if request.method == "POST":
        email = request.form["email"]
        new_password = generate_password_hash(request.form["password"])

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE users SET password_hash=%s WHERE email=%s",
            (new_password, email)
        )

        conn.commit()
        cursor.close()
        conn.close()

        message = "Password reset successful!"

    return render_template("forgot_password.html", message=message)

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # ---------------- FILTERS ----------------
    # Start with a base WHERE clause (always true)
    # Join with user_risk_score to allow filtering by risk_score
    base_query = """
        FROM transactions t
        LEFT JOIN user_risk_score u ON t.user_id = u.user_id
        WHERE 1=1
    """
    params = []

    # Filter: Min Amount
    min_amount = request.args.get("min_amount")
    if min_amount:
        base_query += " AND t.amount >= %s"
        params.append(min_amount)

    # Filter: Risk Score
    risk_score_filter = request.args.get("risk_score")
    if risk_score_filter:
        base_query += " AND u.risk_score >= %s"
        params.append(risk_score_filter)
    
    # Filter: Fraud Only
    fraud_only = request.args.get("fraud_only")
    if fraud_only:
        base_query += " AND t.predicted_fraud = 1"

    # ---------------- QUERIES ----------------

    # 1. Total filtered transactions
    cursor.execute(f"SELECT COUNT(*) AS total {base_query}", tuple(params))
    total = cursor.fetchone()["total"]

    # 2. Fraud count (within filtered data)
    # Note: We duplicate params because we're running a new query with the same filters
    cursor.execute(f"SELECT COUNT(*) AS fraud {base_query} AND t.predicted_fraud = 1", tuple(params))
    fraud = cursor.fetchone()["fraud"]

    non_fraud = total - fraud

    # 3. Fraud by Transaction Type (Charts)
    cursor.execute(f"""
        SELECT t.transaction_type, COUNT(*) AS count
        {base_query} AND t.predicted_fraud = 1
        GROUP BY t.transaction_type
    """, tuple(params))
    fraud_by_type = cursor.fetchall()
    
    labels = [row["transaction_type"] for row in fraud_by_type]
    values = [row["count"] for row in fraud_by_type]

    # 4. User Risk Analysis (Replacing Trend)
    
    # query for Top 10 Risky Users (Filtered)
    cursor.execute(f"""
        SELECT DISTINCT u.user_id, u.risk_score 
        {base_query} AND u.risk_score IS NOT NULL
        ORDER BY u.risk_score DESC 
        LIMIT 10
    """, tuple(params))
    top_risk_users = cursor.fetchall()
    
    risk_users_labels = [f"User {row['user_id']}" for row in top_risk_users]
    risk_users_values = [row['risk_score'] for row in top_risk_users]

    # query for Risk Bucket Distribution (Global or Filtered? Let's keep it filtered for consistency)
    # We need to bucket the scores. 
    cursor.execute(f"""
        SELECT 
            CASE 
                WHEN u.risk_score <= 20 THEN '0-20'
                WHEN u.risk_score <= 40 THEN '21-40'
                WHEN u.risk_score <= 60 THEN '41-60'
                WHEN u.risk_score <= 80 THEN '61-80'
                ELSE '81-100'
            END as bucket,
            COUNT(DISTINCT u.user_id) as count
        {base_query} AND u.risk_score IS NOT NULL
        GROUP BY bucket
    """, tuple(params))
    risk_distribution = cursor.fetchall()
    
    # Ensure all buckets exist or handle in JS? Let's just pass what we have.
    # Map to standardized buckets for chart order
    bucket_map = {'0-20': 0, '21-40': 0, '41-60': 0, '61-80': 0, '81-100': 0}
    for row in risk_distribution:
        if row['bucket']: # handle None if any
            bucket_map[row['bucket']] = row['count']
            
    risk_bucket_labels = ['0-20', '21-40', '41-60', '61-80', '81-100']
    risk_bucket_values = [bucket_map[l] for l in risk_bucket_labels]

    # 5. Recent Alerts (Table)
    cursor.execute(f"""
        SELECT t.transaction_id, t.amount, t.predicted_fraud
        {base_query}
        ORDER BY t.transaction_id DESC
        LIMIT 10
    """, tuple(params))
    alerts = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        fraud=fraud,
        non_fraud=non_fraud,
        alerts=alerts,
        labels=labels,
        values=values,
        risk_users_labels=risk_users_labels,
        risk_users_values=risk_users_values,
        risk_bucket_labels=risk_bucket_labels,
        risk_bucket_values=risk_bucket_values
    )


# ---------------- CHECK RISK (NEW) ----------------
@app.route("/check_risk", methods=["GET", "POST"])
def check_risk():
    if "user_id" not in session:
        return redirect("/")

    result = None

    if request.method == "POST":
        try:
            # 1. Collect Inputs
            step = int(request.form.get("step", 1))
            txn_type = request.form.get("type", "PAYMENT")
            amount = float(request.form.get("amount", 0))
            nameOrig = request.form.get("nameOrig", "")
            oldbalanceOrg = float(request.form.get("oldbalanceOrg", 0))
            newbalanceOrig = float(request.form.get("newbalanceOrig", 0))
            nameDest = request.form.get("nameDest", "")
            oldbalanceDest = float(request.form.get("oldbalanceDest", 0))
            newbalanceDest = float(request.form.get("newbalanceDest", 0))

            # 2. Feature Engineering (Calculated)
            orig_balance_diff = oldbalanceOrg - newbalanceOrig
            dest_balance_diff = newbalanceDest - oldbalanceDest
            amount_to_balance_ratio = amount / (oldbalanceOrg + 1.0)
            is_balance_mismatch = 1 if abs(orig_balance_diff - amount) > 0.01 else 0
            
            # 3. DB Lookups (User Behavior)
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            # --- ID RESOLUTION & SYNC ---
            try:
                from Scripts.utils import stable_id
            except ImportError:
                from scripts.utils import stable_id

            # Resolve User
            user_id = stable_id(nameOrig)
            # Ensure User Exists
            cursor.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
            if not cursor.fetchone():
                cursor.execute(
                    "INSERT IGNORE INTO users (user_id, username, name, email) VALUES (%s, %s, %s, %s)", 
                    (user_id, nameOrig, nameOrig, f"u{user_id}@temp.com")
                )
                conn.commit()

            # Resolve Merchant
            merchant_id = stable_id(nameDest)
            # Ensure Merchant Exists - table lookup
            # Wrap in try/except in case merchants table missing or schema differs
            try:
                cursor.execute("SELECT merchant_id FROM merchants WHERE merchant_id = %s", (merchant_id,))
                if not cursor.fetchone():
                    cursor.execute(
                        "INSERT IGNORE INTO merchants (merchant_id, merchant_name) VALUES (%s, %s)",
                        (merchant_id, nameDest)
                    )
                    conn.commit()
            except:
                pass # Fail silently if merchants table issue, primarily need ID for transactions

            # --- PREDICTED FRAUD HISTORY LOOKUP (Numeric IDs) ---
            
            # Lookup Sender History
            cursor.execute("""
                SELECT COUNT(*) as count, SUM(amount) as total_amt, SUM(predicted_fraud) as fraud_hist 
                FROM transactions WHERE user_id = %s
            """, (user_id,))
            user_stats = cursor.fetchone()
            
            user_transaction_count = user_stats['count'] if user_stats['count'] else 0
            user_total_amount = float(user_stats['total_amt']) if user_stats['total_amt'] else 0.0
            user_fraud_history = int(user_stats['fraud_hist']) if user_stats['fraud_hist'] else 0
            user_avg_amount = user_total_amount / user_transaction_count if user_transaction_count > 0 else 0
            
            # Lookup Destination Risk
            # Note: transactions table uses merchant_id for nameDest
            cursor.execute("""
                SELECT COUNT(*) as count, SUM(predicted_fraud) as fraud_count
                FROM transactions WHERE merchant_id = %s
            """, (merchant_id,))
            dest_stats = cursor.fetchone()
            
            dest_transaction_count = dest_stats['count'] if dest_stats['count'] else 0
            dest_fraud_count = int(dest_stats['fraud_count']) if dest_stats['fraud_count'] else 0
            dest_fraud_ratio = dest_fraud_count / dest_transaction_count if dest_transaction_count > 0 else 0.0

            cursor.close()
            conn.close()

            # 4. Prepare for Model (Dynamic Feature Alignment)
            # ------------------------------------------------
            # This ensures we EXACTLY match the features the model was trained on,
            # preventing "Unknown column" or "Feature mismatch" errors.
            
            input_df = None
            prediction_label = "Unknown"
            risk_score = 0
            risk_factors = [] # Initialize here to be safe

            if model:
                # A. Get Expected Features (Validation)
                # Modern 3.10+ sklearn models store this. Fallback provided just in case.
                expected_features = getattr(model, "feature_names_in_", [
                    "amount", 
                    "transaction_type_CASH_IN", "transaction_type_CASH_OUT", 
                    "transaction_type_DEBIT", "transaction_type_PAYMENT", 
                    "transaction_type_TRANSFER"
                ])
                
                # B. Initialize all features to 0
                input_data = {feature: 0 for feature in expected_features}
                
                # C. Set known values
                if "amount" in input_data:
                    input_data["amount"] = amount
                
                # D. One-Hot Encoding Logic
                # value e.g., "CASH_OUT" -> "transaction_type_CASH_OUT"
                type_col = f"transaction_type_{txn_type}"
                if type_col in input_data:
                    input_data[type_col] = 1
                
                # E. Create DataFrame (Strict specific order)
                input_df = pd.DataFrame([input_data])[expected_features]
                
                # ------------------------------------------------
                # 5. Prediction & Weighted Risk Scoring
                # ------------------------------------------------
                
                # A. Base ML Probability (Reference)
                try:
                    fraud_prob = model.predict_proba(input_df)[0][1] 
                except Exception as e:
                    print(f"Prediction Error: {e}")
                    fraud_prob = 0.0

                # B. New Weighted Risk Scoring Logic
                risk_score = 0
                
                # --- 1. Transaction Type Contribution ---
                if txn_type == "CASH_OUT":
                    risk_score += 35  # High risk base
                    risk_factors.append("Transaction Type: CASH_OUT (High Risk)")
                elif txn_type == "TRANSFER":
                    risk_score += 20  # Moderate risk base
                    risk_factors.append("Transaction Type: TRANSFER (Moderate Risk)")
                elif txn_type in ["PAYMENT", "DEBIT"]:
                    risk_score += 5   # Low risk base
                
                # --- 2. Amount vs Origin Balance Checks ---
                if oldbalanceOrg == 0:
                    amount_ratio = 1.0 if amount > 0 else 0
                else:
                    amount_ratio = amount / oldbalanceOrg

                if amount_ratio > 0.80:
                    risk_score += 45
                    risk_factors.append(f"Amount is {amount_ratio:.0%} of origin balance (High Risk)")
                elif 0.40 <= amount_ratio <= 0.80:
                    risk_score += 20
                    risk_factors.append(f"Amount is {amount_ratio:.0%} of origin balance (Medium Risk)")
                
                # --- 3. Balance Consistency Check (Origin) ---
                # Check if the account balance updated securely
                expected_new_orig = oldbalanceOrg - amount
                if abs(expected_new_orig - newbalanceOrig) > 0.01:
                    risk_score += 100  # FLAGRANT FRAUD
                    risk_factors.append("Origin balance mismatch (Verification Failed)")
                else:
                    risk_score -= 10   # Verified Transaction
                    risk_factors.append("Origin balance verified (Reduces Risk)")

                # --- 4. Destination Balance Logic ---
                dest_diff = newbalanceDest - oldbalanceDest
                
                if txn_type == "CASH_OUT":
                    # User rule: "Destination balance remaining unchanged is NORMAL"
                    pass
                elif txn_type == "TRANSFER":
                    # User rule: "Destination balance must increase by amount"
                    if abs(dest_diff - amount) > 0.01:
                         risk_score += 40
                         risk_factors.append("Destination account did not receive transfer amount")

                # --- 6. Final Score Calculation ---
                # Add a fraction of the ML score as a tie-breaker signal
                risk_score += (fraud_prob * 10) 

                # Clamp Score 0-100
                risk_score = max(0, min(int(risk_score), 100))

                # --- 7. Final Decision ---
                if risk_score >= 70:
                    prediction_label = "Fraud"
                elif risk_score >= 30:
                    prediction_label = "Medium Risk"
                else:
                    prediction_label = "Not Fraud"
                    
                # Add interpretation factors
                if user_fraud_history > 0:
                    risk_factors.append(f"User has prior fraud history ({user_fraud_history} incidents)")
                if dest_fraud_ratio > 0.5:
                     risk_factors.append("Destination account has high fraud ratio")

            else:
                prediction_label = "Error (Model Missing)"
                risk_factors.append("Backend Error: Model not loaded")

            # 6. Risk Level
            risk_level = "Low"
            if risk_score >= 70:
                risk_level = "High"
            elif risk_score >= 30:
                risk_level = "Medium"
            
            # Filter unique factors
            risk_factors = list(set(risk_factors))

            # Final Result Object
            result = {
                "prediction": prediction_label,
                "risk_score": risk_score,
                "risk_level": risk_level,
                "top_risk_factors": risk_factors
            }

        except Exception as e:
            print(f"Error in prediction: {e}")
            result = {
                "prediction": "Error",
                "risk_score": 0,
                "risk_level": "Error",
                "top_risk_factors": [str(e)]
            }

    return render_template("check_risk.html", result=result)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)
