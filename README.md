# FinSight AI

> \\\\\\\*\\\\\\\*Disclaimer:\\\\\\\*\\\\\\\* Predictions are informational, not financial advice.

FinSight AI is a full-stack, futuristic dark-neon financial intelligence platform uniting **Market Sentiment**, **Fraud Detection**, **Stock Forecasting**, **Financial Risk Assessment**, **Business Performance Analytics**, **Global Model Explainability**, and **PDF/CSV Reporting**.

\---

## Architecture

```mermaid
flowchart LR
    User\\\\\\\["User (Analyst / Admin)"] -->|"React + Tailwind + Recharts"| FE\\\\\\\["Frontend SPA (:5173)"]
    FE -->|"JWT Bearer + REST"| BE\\\\\\\["FastAPI Backend (:8000)"]
    BE -->|"SQLAlchemy"| PG\\\\\\\[("PostgreSQL (:5432)")]
    BE -->|"Cache"| RD\\\\\\\[("Redis (:6379)")]
    BE -->|"Inference \\\\\\\& SHAP"| ML\\\\\\\["/ml/artifacts (XGBoost, PyTorch, HistGB, RF, IF)"]
    BE -->|"Health Score \\\\\\\& Reports"| EXP\\\\\\\["Health Score + Explainability + CSV/PDF"]
```

\---

## Quick Start

### Option A: One-Command Start Script

* **Windows (PowerShell)**:

```powershell
  .\\\\\\\\start.ps1
  ```

* **Linux / macOS**:

```bash
  ./start.sh
  ```

### Option B: Docker Compose (Postgres, Redis, Backend, Frontend)

```bash
```bash

cp .env.example .env

docker compose up --build

```



\*\*Email OTP configuration:\*\* Configure your SMTP settings in the `.env` file to enable registration OTP emails. Never commit your `.env` file or share your email credentials.
Before starting the application, configure your SMTP email settings in `.env` to enable OTP email delivery. Never commit your `.env` file.

```

\\\* \\\*\\\*Frontend UI\\\*\\\*: http://localhost:5173
\\\* \\\*\\\*Swagger / OpenAPI Docs\\\*\\\*: http://localhost:8000/docs
\\\* \\\*\\\*Health Check\\\*\\\*: http://localhost:8000/health

### Option C: Local Manual Setup

1. \\\*\\\*Backend \\\\\\\& ML\\\*\\\*:

```powershell
   python -m venv .venv
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m pip install -r requirements.txt
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m ml.fraud.train\\\\\\\_fraud
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m ml.stocks.train\\\\\\\_stocks
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m ml.risk.train\\\\\\\_risk
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m ml.business.train\\\\\\\_business
   .venv\\\\\\\\Scripts\\\\\\\\python.exe -m uvicorn backend.app.main:app --reload --port 8000
   ```

2. **Frontend**:

```bash
   cd frontend
   npm install
   npm run dev
   ```

\---

## Local and Network Access



FinSight AI supports both local development and network access.



### Local Access

Run the frontend and backend on your development machine.



* Frontend: `http://localhost:5173`
* Alternative frontend address: `http://127.0.0.1:5173`



### Network Access

The frontend can also be accessed from another device connected to the same local network, using the host machine's network IP address.



* Network frontend address configured: `http://10.124.29.1:5173`



### Backend CORS Configuration

The backend allows requests from the following frontend origins:



* `http://localhost:5173`
* `http://127.0.0.1:5173`
* `http://10.124.29.1:5173`
* `http://localhost:3000`
* `http://127.0.0.1:3000`



These origins are configured through `BACKEND\\\\\\\_CORS\\\\\\\_ORIGINS` in `backend/app/core/config.py`.



\*\*Note:\*\* The network IP address may change depending on the network connection. Update the CORS configuration if the host machine receives a different IP address.

## Complete API Reference

|Group|Method \& Path|Auth|Purpose|
|-|-|-|-|
|**Health**|`GET /health`|Public|API, DB, and Redis readiness|
|**Health Score**|`GET /api/health-score`|Public|Combined 0–100 score across Market, Fraud, Risk, Business|
|**Market**|`GET /api/market/sentiment?universe=`|Public|Bullish/bearish counts, live index sparklines, order-flow tiles|
|**Auth / RBAC**|`POST /api/v1/auth/register/request-otp`|Public|Request email OTP for new account registration|
|**Auth / RBAC**|`POST /api/v1/auth/register/verify-otp`|Public|Verify OTP, create Analyst account and issue JWT|
|**Auth / RBAC**|`POST /api/v1/auth/login`|Public|Login using email and password; issue JWT|
|**Auth / RBAC**|`GET /api/v1/auth/me`|Analyst / Admin|Current user profile|
|**Auth / RBAC**|`GET /api/v1/auth/admin/status`|Admin only|Artifact readiness check|
|**Auth / RBAC**|`GET /api/v1/auth/admin/users`|Admin only|List all registered users|
|**Auth / RBAC**|`PATCH /api/v1/auth/admin/users/{id}/role`|Admin only|Update user role (`analyst` / `admin`)|
|**Fraud**|`POST /api/fraud/score`|Analyst / Admin|Isolation Forest + XGBoost + PyTorch AE score (`0–100`), flag (`>65`), SHAP|
|**Fraud**|`GET /api/fraud/alerts`|Analyst / Admin|Latest flagged fraud transactions|
|**Fraud (v1)**|`POST /api/v1/fraud/predict`|Analyst / Admin|Legacy Kaggle-schema fraud prediction|
|**Stocks**|`GET /api/stocks/predict?symbol=\\\\\\\&days=5`|Analyst / Admin|Forecast with MC Dropout intervals, indicators, backtests, optional FinBERT sentiment|
|**Stocks**|`GET /api/stocks/history?symbol=`|Analyst / Admin|OHLCV + RSI, MACD, Bollinger Bands, SMA-20|
|**Stocks (v1)**|`POST /api/v1/stocks/predict`|Analyst / Admin|Legacy POST forecast endpoint|
|**Risk**|`POST /api/risk/credit`|Analyst / Admin|Credit default probability, Low/Medium/High band, SHAP reason codes|
|**Risk**|`POST /api/risk/portfolio`|Analyst / Admin|Volatility, Sharpe, drawdown, VaR/CVaR (95%/99%), 1,000-path MC, stress tests|
|**Risk (v1)**|`POST /api/v1/risk/assess`|Analyst / Admin|Legacy portfolio/DTI risk score|
|**Business**|`POST /api/business/analyze`|Analyst / Admin|CSV/Excel upload KPIs, 6-period forecast, anomalies, LLM-ready insights, health score|
|**Business**|`GET /api/business/sample`|Analyst / Admin|Download sample CSV financials template|
|**Business (v1)**|`POST /api/v1/business/analyze`|Analyst / Admin|Legacy JSON KPI analyzer|
|**Explainability**|`GET /api/explainability/summary`|Analyst / Admin|Global SHAP feature importance + plain-English descriptions|
|**Reports**|`POST /api/reports/export`|Analyst / Admin|Downloadable CSV or PDF report (with embedded chart image)|

\---

## Authentication \& Security

FinSight AI supports secure email OTP registration and password-based login.

### Registration

1. User enters full name, email and password.
2. A six-digit OTP is sent to the user's email.
3. User verifies the OTP.
4. After successful verification, the account is created automatically.
5. The user receives a JWT access token.

### Login

* Existing users log in using their email and password.
* Successful login returns a JWT Bearer access token.

### OTP Security

* OTP expiry: 5 minutes.
* Resend cooldown: 60 seconds.
* Maximum verification attempts: 5.
* OTPs are hashed before database storage.
* Verified OTPs are marked as consumed.

### Role-Based Access Control

* New public registrations automatically receive the `analyst` role.
* Admin privileges are restricted to authorized administrators.
* Admins can view registered users and update user roles.

### Email Configuration

* OTP delivery uses SMTP.
* SMTP credentials must be configured through environment variables.
* Never commit `.env` or email credentials to GitHub.

\---



## Model Details \& Observed Evaluation Metrics

1. **Fraud Detection (`/ml/fraud/train\\\\\\\_fraud.py`)**

   * Ensemble: **Isolation Forest + Class-Weighted XGBoost + PyTorch Autoencoder** (`synthetic\\\\\\\_1pct\\\\\\\_fraud`, 9,600 train / 2,400 test; supports 10% Kaggle `creditcard.csv`).
   * Metrics (Threshold `> 65`): **Precision `1.0000`**, **Recall `0.9167`**, **F1 `0.9565`**, **ROC-AUC `1.0000`** (`6.07s`).
2. **Stock Prediction (`/ml/stocks/train\\\\\\\_stocks.py`)**

   * Architectures compared chronologically (80/20 split, no shuffling) across `RELIANCE.NS`, `TCS.NS`, `INFY.NS` with 7 features (`return\\\\\\\_1d`, `close\\\\\\\_vs\\\\\\\_sma20`, `rsi\\\\\\\_norm`, `macd\\\\\\\_norm`, `bb\\\\\\\_pos`, `vol\\\\\\\_norm`, `news\\\\\\\_sentiment`) + optional FinBERT (`ProsusAI/finbert`):

     * `RELIANCE.NS`: Best **`LSTM`** (`RMSE 8.5335`, `MAPE 1.15%`, `DirAcc 54.29%`)
     * `TCS.NS`: Best **`GRU`** (`RMSE 68.4436`, `MAPE 1.00%`, `DirAcc 50.20%`)
     * `INFY.NS`: Best **`LSTM`** (`RMSE 20.3195`, `MAPE 1.12%`, `DirAcc 46.94%`)
3. **Credit \& Portfolio Risk (`/ml/risk/train\\\\\\\_risk.py`, `portfolio\\\\\\\_risk.py`)**

   * Credit classifier (`synthetic\\\\\\\_credit\\\\\\\_data`, 8,000 train / 2,000 test): **`HistGradientBoosting (LGBM fallback)`** (`ROC-AUC 0.7776`, `Precision 0.2190`, `Recall 0.5067`) vs. `RandomForest` (`ROC-AUC 0.7744`, `Precision 0.2395`, `Recall 0.4933`).
   * Portfolio engine: Historical VaR \& CVaR (95%/99%), 1,000-path 30-day Monte Carlo (`p5`/`p50`/`p95`), and 4 macro/market stress shocks.
4. **Business Performance (`/ml/business/analytics.py`)**

   * Prophet -> ARIMA -> Ridge trend/interval forecaster + `IsolationForest` \& Z-score anomaly detection + composite `0–100` health score.

\---

## Screenshots

Store visual captures under `docs/screenshots/`:

* `docs/screenshots/dashboard.png` — Neon market-sentiment home dashboard \& Overall Health Score gauge
* `docs/screenshots/fraud\\\\\\\_tab.png` — Real-time fraud scorer, gauge, SHAP chart \& alerts table
* `docs/screenshots/stocks\\\\\\\_tab.png` — Forecast cone, RSI/MACD panels, backtest comparison \& FinBERT sentiment
* `docs/screenshots/risk\\\\\\\_tab.png` — Credit risk gauge, portfolio Monte Carlo fan, drawdown \& stress tests
* `docs/screenshots/business\\\\\\\_tab.png` — Financial upload, health score, forecast band \& insights
* `docs/screenshots/explainability\\\\\\\_tab.png` — Global SHAP feature importance \& model transparency

\---

## Testing

### Authentication Testing

The email OTP authentication flow was tested successfully:

* Registration OTP request and email delivery.
* OTP verification and account creation.
* Password-based login.
* JWT access token generation.
* Authenticated user access through the `/auth/me` endpoint.
* Analyst role assignment for newly registered users.
* Frontend login and dashboard access.

```powershell
.venv\\\\\\\\Scripts\\\\\\\\python.exe -m pytest backend/tests -v
cd frontend; npm run build
```



