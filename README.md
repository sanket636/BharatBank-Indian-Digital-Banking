# BharatBank — AI-Powered Indian Digital Banking (Simulation)

A full-stack **banking simulation** built with React + Django REST Framework + PostgreSQL.
It demonstrates Indian banking workflows (UPI/IMPS/NEFT/RTGS simulations), double-entry
ledger entries, beneficiary management, transaction history, dashboard analytics and a
baseline ML-style fraud risk scoring service.

> **Important:** This is an educational portfolio project. It does not connect to NPCI,
> UPI, IMPS, NEFT, RTGS, RBI, or any real bank. Never use real customer data or real money.
> Payment rails are simulated. The fraud score is a demo heuristic, not a production model.

## Stack
- Frontend: React, Vite, JavaScript, HTML, CSS
- Backend: Python, Django, Django REST Framework, SimpleJWT
- Primary database: PostgreSQL
- Optional database: MySQL (change `DB_ENGINE` in `.env`)
- Background/cache-ready: Redis service in Docker Compose
- API: REST; JWT authentication

## Features
- Register and sign in; JWT-protected API
- Demo account creation and account summary
- Beneficiary create/list
- Transfer simulation: UPI, IMPS, NEFT, RTGS
- Balance validation and atomic transaction processing
- Double-entry ledger: debit and credit ledger rows
- Transaction history and dashboard summary
- Fraud risk score + flagged transaction indicator
- Admin site for inspecting users, accounts, transfers and ledger
- React dashboard with transfer form, beneficiary form and transaction list

## Run with Docker (recommended)
Requirements: Docker Desktop and Docker Compose.

1. Copy environment file:
   ```bash
   cp .env.example .env
   ```
   On Windows PowerShell:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Start services:
   ```bash
   docker compose up --build
   ```
3. In another terminal, create a superuser:
   ```bash
   docker compose exec backend python manage.py createsuperuser
   ```
4. Open:
   - Frontend: http://localhost:5173
   - API: http://localhost:8000/api/
   - Django admin: http://localhost:8000/admin/

The backend runs migrations automatically on container start. Register a user in the UI.
A demo savings account is automatically created on registration with an opening balance of
₹50,000.00. This is fictional demo money.

## Run locally without Docker

### Backend
Python 3.11+ recommended.
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```
Create a PostgreSQL database and configure `backend/.env` from `.env.example`, then:
```bash
python manage.py migrate
python manage.py runserver
```

For MySQL, install `mysqlclient` (or use a compatible environment), set `DB_ENGINE=mysql`
and configure `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`. PostgreSQL is the
recommended/default database. Do not configure PostgreSQL and MySQL as simultaneous
primary databases.

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Vite proxies `/api` requests to `http://localhost:8000`.

## API overview
| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/auth/register/` | No | Create user + demo savings account |
| POST | `/api/auth/token/` | No | Obtain JWT |
| POST | `/api/auth/token/refresh/` | No | Refresh JWT |
| GET | `/api/accounts/` | Yes | List own accounts |
| GET | `/api/dashboard/` | Yes | Dashboard summary |
| GET/POST | `/api/beneficiaries/` | Yes | List/create beneficiaries |
| GET | `/api/transactions/` | Yes | Transaction history |
| POST | `/api/transfers/` | Yes | Simulate a bank transfer |

### Transfer request
```json
{
  "from_account": "BB00000000000001",
  "beneficiary_id": 1,
  "amount": "1250.00",
  "rail": "UPI",
  "note": "Rent share"
}
```
Supported rails: `UPI`, `IMPS`, `NEFT`, `RTGS`. Transfers are simulated and immediately
settled in the local demo ledger.

## Safety and engineering notes
- Uses Django password hashing and JWT authentication.
- Transfer endpoint uses `transaction.atomic()` and row locking (`select_for_update`)
  to prevent concurrent balance updates on supported databases.
- Uses `Decimal`, not floating point, for money.
- Every successful transfer writes balanced debit/credit ledger entries.
- Never store card PIN, CVV, OTP, net-banking passwords or real UPI credentials.
- Production banking requires security review, KYC/AML controls, payment partner integrations,
  regulatory approvals, monitoring, key management and extensive testing.

## Suggested next upgrades
1. Add automated tests for concurrent transfers and ledger invariants.
2. Replace demo fraud heuristic with a trained and evaluated model on synthetic data.
3. Add WebSocket notifications, Celery jobs and audit export.
4. Add maker-checker approval for high-value transfers.
5. Add PostgreSQL-backed idempotency keys and rate limiting.
