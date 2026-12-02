# Transaction Fraud Detection System - Running Instructions

This guide provides step-by-step instructions on setting up and running the transaction fraud detection system.

---

## 🛠️ Step 1: Virtual Environment & Dependencies

A Python virtual environment (`venv`) has already been configured and initialized for Python 3.12, with all necessary packages installed.

To verify your installation and activate it:
```powershell
# In PowerShell:
.\venv\Scripts\Activate.ps1
```

If you need to install missing packages manually or run a standard install:
```bash
pip install -r requirements.txt
pip install flask pandas scikit-learn python-dotenv
```

---

## 🗄️ Step 2: Database Configuration

1. Make sure your local MySQL instance is running (e.g. MySQL 8).
2. Configure your credentials in the `.env` file at the root of the project:
   ```env
   # .env
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=YourMySQLPassword
   DB_DATABASE=fraud_db
   ```
    *Note: Set `DB_PASSWORD` in your `.env` file. The app defaults the host to `localhost`, user to `root`, and database to `fraud_db`.

---

## 📐 Step 3: Initialize Database Schema

Open your MySQL client (or terminal/workbench) and run the setup script located at `database/schema.sql`.

Alternatively, if you have `mysql` CLI configured in your terminal environment, you can run:
```bash
mysql -u root -p -e "source database/schema.sql"
```

This will automatically create:
- Database `fraud_db`
- Table `users` (supports registration & login data)
- Table `merchants`
- Table `transactions` (with support for `predicted_fraud` and `is_fraud` fields)
- Table `user_risk_score` (storing calculated risk levels per user)
- Table `fraud_predictions` (storing ML predicted fraud flags)

---

## 🔄 Step 4: Populate Data

Before running predictions or the web app, populate the database with transactional data from the raw CSV (`data/raw/transactions.csv`):

Execute these commands in order:
```bash
# 1. Insert unique users extracted from transactions CSV
python Scripts/insert_users_from_csv.py

# 2. Insert unique merchants
python Scripts/insert_merchants_from_csv.py

# 3. Ingest transactional logs into mysql database tables
python Scripts/data_ingestion.py
```

---

## 🤖 Step 5: Model Pipeline & Batch Predictions

The system uses a Random Forest classifier model (`models/fraud_model.pkl`) to identify transaction fraud rates.

1. **Train Model** (Optional - *Already pre-trained and saved in `models/fraud_model.pkl`*):
   If you wish to retrain:
   ```bash
   python Scripts/train_model.py
   ```

2. **Generate Predictions**:
   Scan target transactions from the database and inserts predicted markers into `fraud_predictions`:
   ```bash
   python Scripts/predict_model.py
   ```

3. **Calculate Risk Scores**:
   Evaluate aggregated behaviour statistics to compute a custom user risk score (0 to 100):
   ```bash
   python Scripts/calculate_risk_score.py
   ```

4. **Synchronize In-Transaction Predictions**:
   Set predictions back directly into transactions table rows:
   ```bash
   python Scripts/apply_predictions.py
   ```

---

## 💻 Step 6: Launch Web Dashboard & Risk Checker

Run the Flask application backend:
```bash
python app.py
```

Go to your web browser and navigate to:
👉 **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**

### 🔓 App Default Accounts
You can register a new account on the UI or query/verify live risk scores on the dashboard directly!
