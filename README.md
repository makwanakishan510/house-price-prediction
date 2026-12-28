# House Price Prediction System — Production Backend & Platform

A full-stack, enterprise-grade AI property intelligence and discovery web application designed for academic evaluation and production deployment. Built with a responsive **HTML5/CSS3/Vanilla JavaScript** frontend, a **Python Flask REST API** backend, **MySQL (InnoDB)** database storage with automatic SQLite fallback, and a **Scikit-Learn Machine Learning pipeline** for property valuation.

---

## 1. System Architecture & Technology Stack

| Layer | Technologies & Libraries | Purpose |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (ES6+), Fetch API | Stitch-crafted user interface, responsive property discovery, interactive prediction forms, dashboards, and modal workflows. No heavy frontend frameworks required. |
| **Backend** | Python Flask, Flask-SQLAlchemy, Flask-CORS, PyMySQL, Cryptography, Werkzeug | RESTful API microservices, role-based session and token authentication (`Buyer`, `Seller`, `Admin`), input validation, business logic, and security filters. |
| **Database** | MySQL 8.0+ / MariaDB (InnoDB, Foreign Keys, UTF8MB4), SQLite fallback | Relational data persistence matching the 9-table schema documented in Section 3.2 Data Dictionary. |
| **Machine Learning** | Scikit-Learn, Pandas, NumPy, Joblib | Continuous predictive pipeline (`ColumnTransformer`, `OneHotEncoder`, `StandardScaler`, `RandomForestRegressor`) predicting property market values with confidence intervals and fair market price ranges. |
| **Security & Auditing** | Scrypt / PBKDF2 Password Hashing, Parameterized SQL queries, Anti-Formula Injection CSV Sanitization | Robust defense against SQL injection, XSS, CSRF, and spreadsheet formula injection (`=`, `+`, `-`, `@`). |

---

## 2. Relational Database Schema (9 Tables)

The database design strictly implements the project's data dictionary:

```
+-----------------------------------------------------------------------------------+
|                                 DATABASE SCHEMA                                   |
+-----------------------------------------------------------------------------------+
|  1. USER        : Customer profiles with roles ('Buyer', 'Seller') & credentials  |
|  2. ADMIN       : Dedicated administrative governance & security credentials      |
|  3. CATEGORY    : Architectural categories (Apartment, Villa, Penthouse, etc.)    |
|  4. PROPERTY    : Real estate listings with specs, pricing, and seller FK         |
|  5. PREDICTION  : Historical AI price estimations linked to users and locations   |
|  6. SHORTLIST   : Private customer saved listings with unique user-prop constraint|
|  7. PAYMENT     : Simulated college demonstration token transactions              |
|  8. REVIEW      : Verified buyer ratings (1 to 5) and feedback                    |
|  9. ML_MODEL    : Registered ML algorithm registry, metrics (R², RMSE), artifacts |
+-----------------------------------------------------------------------------------+
```

---

## 3. Machine Learning Pipeline Details

- **Model Type:** `RandomForestRegressor(n_estimators=100, max_depth=16, random_state=42)`
- **Feature Preprocessing:**
  - Categorical (`Location`, `Property_Type`): `OneHotEncoder(handle_unknown='ignore')`
  - Numerical (`Area`, `Bedrooms`, `Bathrooms`): `StandardScaler()`
- **Trained Artifact:** `backend/ml/artifacts/rf_model_v2.joblib`
- **Evaluation Metrics (Held-Out Test Set):**
  - **R² Score:** `0.9667` (96.67% explained variance)
  - **RMSE:** `INR 2,016,440.87`
  - **Valuation Range:** Dynamic Fair Market Band (`±5%`) with confidence estimation.

---

## 4. Windows Quick Start Guide

### Step 1: Prerequisites
Ensure you have installed:
1. **Python 3.10+** (Python 3.13 / Anaconda supported)
2. **XAMPP** (or MySQL Server 8.0+)
3. Modern Web Browser (Chrome, Edge, Firefox)

### Step 2: Install Python Dependencies
Open PowerShell or Command Prompt in the project root directory:

```powershell
pip install -r backend/requirements.txt
```

*(If using Anaconda: `G:\Anaconda3\python.exe -m pip install -r backend/requirements.txt`)*

### Step 3: Database Setup

#### Option A: MySQL via XAMPP (Recommended)
1. Open the **XAMPP Control Panel** and click **Start** next to **MySQL**.
2. Open PowerShell and import the database schema and sample data:
   ```powershell
   # If XAMPP is installed in G:\xampp (or C:\xampp):
   & "G:\xampp\mysql\bin\mysql.exe" -u root -e "CREATE DATABASE IF NOT EXISTS house_price_prediction DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   & "G:\xampp\mysql\bin\mysql.exe" -u root house_price_prediction < database\schema.sql
   & "G:\xampp\mysql\bin\mysql.exe" -u root house_price_prediction < database\seed_data.sql
   ```
3. Copy configuration settings:
   ```powershell
   copy backend\.env.example backend\.env
   ```

#### Option B: Automatic SQLite Fallback (Zero Setup)
If MySQL / XAMPP is not running, the application's intelligent socket probe automatically detects that Port 3306 is inactive and seamlessly boots using a local, zero-configuration SQLite database (`backend/house_price.db`), pre-populating all schema tables and demo data automatically!

### Step 4: Train / Verify the ML Model
Generate synthetic micro-market data and train the Scikit-Learn pipeline:

```powershell
python backend/ml/data/generate_dataset.py
python backend/ml/train.py
```

### Step 5: Start the Flask Server
Run the Flask backend server from the project directory:

```powershell
python backend/run.py
```

The server starts on:
- **API URL:** `http://127.0.0.1:5000/api`
- **Frontend App:** `http://127.0.0.1:5000/`

---

## 5. Default Demo Credentials

For testing and academic demonstration, the database includes pre-seeded accounts:

| Role | Email | Password | Pre-configured Access |
| :--- | :--- | :--- | :--- |
| **Buyer** | `buyer@example.com` | `Buyer@123` | Property shortlisting, reviews, token booking, prediction history |
| **Seller** | `seller@example.com` | `Seller@123` | Property listing management (CRUD), inquiries review |
| **Admin** | `admin@housepredict.co` | `Admin@123` | System KPI dashboard, customer governance, CSV report downloads |

---

## 6. Primary REST API Endpoints

### Authentication (`/api/auth`)
- `POST /api/auth/register` — Register a new Buyer or Seller with validation
- `POST /api/auth/login` — Authenticate and receive session + Bearer token
- `POST /api/auth/logout` — Invalidate user session
- `GET /api/auth/me` — Retrieve active profile details

### Properties (`/api/properties`)
- `GET /api/properties` — Filter by location, min/max price, BHK, type, and sort
- `GET /api/properties/<id>` — Retrieve property details, seller contact, and ratings
- `POST /api/properties` — Create a new property listing (Seller/Admin only)
- `PUT /api/properties/<id>` — Update listing details (Listing owner or Admin)
- `DELETE /api/properties/<id>` — Delete listing (Listing owner or Admin)

### AI Predictions (`/api/predictions`)
- `POST /api/predictions` — Run Scikit-Learn inference and save to prediction history
- `GET /api/predictions/history` — Fetch user's historical price predictions
- `GET /api/predictions/<id>` — Fetch detailed prediction metrics
- `DELETE /api/predictions/<id>` — Delete a prediction history entry

### Shortlist & Reviews
- `GET /api/shortlist` — Get authenticated user's shortlisted properties
- `POST /api/shortlist` — Add property to shortlist
- `DELETE /api/shortlist/<property_id>` — Remove property from shortlist
- `GET /api/reviews?property_id=<id>` — View property reviews
- `POST /api/reviews` — Submit verified customer review (1–5 rating)

### Razorpay Payment Gateway & Demo Payments (`/api/payments`)
- `POST /api/payments/razorpay/create-order` — Creates a Razorpay order with booking token amount (strictly between ₹5,000 and ₹10,000 based on property value). Sellers list and manage for free; only buyers pay booking tokens.
- `POST /api/payments/razorpay/verify` — Cryptographically verifies HMAC-SHA256 signature, stores transaction details in MySQL, and updates property booking status to `Token Paid` only upon verified payment.
- `POST /api/payments/demo` — Process simulated token booking (between ₹5,000 and ₹10,000). Supports scenarios: `success`, `pending`, `fail`. All transactions are marked `Is_Demo=True` and generate `TXN-DEMO-...` reference codes.
- `GET /api/payments/history` — View user's transaction history

### Admin Governance & Reports (`/api/admin`, `/api/reports`)
- `GET /api/admin/dashboard` — Platform stats (users, listings, predictions, payments)
- `GET /api/admin/users` — List customers with role and status filtering
- `PUT /api/admin/users/<id>/status` — Activate, Inactivate, or Suspend customer
- `GET /api/reports/summary` — Administrative summary metrics
- `GET /api/reports/export-csv?type=summary|properties|predictions|payments|users` — Secure, sanitized CSV report download

---

## 7. Running Automated Test Suites

The backend comes equipped with comprehensive integration and unit tests covering all 9 modules:

```powershell
python -m pytest backend/tests/test_backend.py -v
```

**Expected Result:**
```text
backend/tests/test_backend.py::test_registration_success PASSED
backend/tests/test_backend.py::test_registration_duplicate_email_rejected PASSED
backend/tests/test_backend.py::test_registration_validation_errors PASSED
backend/tests/test_backend.py::test_login_and_logout PASSED
backend/tests/test_backend.py::test_property_crud_and_ownership PASSED
backend/tests/test_backend.py::test_prediction_inference_and_history PASSED
backend/tests/test_backend.py::test_shortlist_and_reviews PASSED
backend/tests/test_backend.py::test_simulated_demo_payment_workflow PASSED
backend/tests/test_backend.py::test_admin_dashboard_and_reports PASSED
======================= 9 passed in ~13s =======================
```

---

## 8. College Project Evaluation Highlights

1. **Clean Architecture:** Strict separation of concerns (Routes -> Models -> Services -> ML Pipeline).
2. **Preserved Frontend Fidelity:** All Stitch UI components, styling, cards, and modal dialogs remain completely intact with zero visual degradation.
3. **Realistic Machine Learning:** Uses Scikit-Learn Random Forest Regressor trained on 1,200 property data points across major Ahmedabad micro-markets.
4. **Academic Compliance:** All payment and financial flows are strictly documented and labeled as simulated demonstration transactions for college evaluation.
5. **Spreadsheet Security:** CSV exports feature spreadsheet formula injection protection, preventing dangerous macro execution upon opening in Microsoft Excel or Google Sheets.
