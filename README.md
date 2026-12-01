# Setu-Raksha: AI-Powered Fraud Intelligence Platform

Hackathon prototype that scores simulated payments in real time by correlating SIM-swap, device, PIN-reset, banking and network signals, and finds mule networks with graph analysis.

**This is a simulation.** All data is synthetic. No real banking system is connected, no real transfer is executed and no real account is blocked. The "BLOCK" and "HOLD" actions are recommendations that need authorised human approval. The XGBoost model is trained on a reproducible synthetic dataset, not on real bank fraud data, and its metrics describe synthetic data only.

## Architecture

```
React + Vite + Tailwind + Recharts + Cytoscape.js   (frontend, port 5173)
        |  Axios  /api/*  (Vite proxies to 8000)
FastAPI + Pydantic + SQLAlchemy + JWT               (backend, port 8000)
   |- ml/        features.py, train.py, model.py    XGBoost (scikit-learn fallback)
   |- graph/     analysis.py                        NetworkX mule-network detection
   |- services/  engine.py, seed.py, simulation.py  scoring, demo data, scenarios
   |- routes/    auth, transactions, fraud, network, cases, dashboard, simulation
SQLite (setu_raksha.db): users, accounts, transactions, telecom/device/credential events,
fraud alerts, mule connections, cases, notes, audit logs
```

**Scoring.** `score = min(100, 0.6 x rule + 0.4 x XGBoost - baseline discount)`.
Rule weights: SIM swap +30, new device +25, PIN reset +20, unusual amount up to +15, new payee +10, unusual location +8, velocity up to +7, mule-linked receiver +25 (rule total capped at 100). The baseline discount lowers the score when a genuine user matches their own history (trusted device, home city, normal amount, no SIM or PIN event). Every response lists each factor with its points and source, plus the top XGBoost contributions.

| Score | Category | Action |
|---|---|---|
| 0-29 | LOW | ALLOW |
| 30-59 | MEDIUM | STEP-UP |
| 60-79 | HIGH | HOLD (alert + case) |
| 80-100 | CRITICAL | BLOCK recommended (alert + case) |

**Mule detection.** NetworkX builds a directed graph from all transactions. A pass-through mule receives at least Rs 20,000 and forwards 70% or more within 12 hours. A cash-out is a sink with no outgoing money. A network is reported when a walk back from a sink finds two or more pass-through mules. Victims are the accounts feeding the mules. Account-takeover victims and suspicious receivers come from high-risk scored transactions.

## Run locally

Requirements: Python 3.10+ and Node 18+.

**Backend** (terminal 1)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                                  # then edit the secrets
python train_model.py                                    # trains + saves the XGBoost model, prints metrics
python seed_data.py                                      # optional: the API also seeds on first start
uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

**Frontend** (terminal 2)
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

**Demo logins**
| Role | Email | Password |
|---|---|---|
| Administrator | admin@setu-raksha.demo | Admin@123 |
| Analyst | analyst@setu-raksha.demo | Analyst@123 |

Only the administrator can reset the simulation.

**Rebuild the database:** `python seed_data.py --reset` (fixed seed of 42; absolute timestamps are relative to the time you seed).

Seeded data: 117 accounts, about 616 transactions, 3 historical mule chains, 24 account-takeover cases, 12 genuine-but-unusual users (to measure false alerts), plus SIM-swap, device and PIN-reset events.

## Test every feature

Automated API check (backend running on port 8000): `cd backend && python smoke_test.py`. It covers login, authorisation, validation, both scenarios, network, cases, analytics and reset.

Manual walkthrough:
1. **Login.** Click a demo card, sign in. A wrong password shows an error. Opening `/` while signed out redirects to login.
2. **Dashboard.** Cards, charts and feed show backend data and refresh every 5 seconds.
3. **Transactions.** Search (an ID, account or city), filter by risk or action, sort by clicking Amount, Time or Score, paginate, click a row for the explanation, then Open investigation case.
4. **Detection engine.** Generate genuine, then Analyze: expect LOW / ALLOW. Generate takeover attempt, then Analyze: expect CRITICAL / BLOCK with an alert and case ID. Untick "Save" for a dry run. An unknown account ID shows an error message.
5. **Simulation center.** Run SIM swap scenario (9 steps ending in a critical alert and case). Run mule network scenario (7 steps ending in a network alert and case). Check Dashboard, Cases and Mule network afterwards. Reset simulation (administrator only) removes the scenario data.
6. **Mule network.** Filter by account type or network, switch layout, click a node for account details, Clear network, Reload network.
7. **Cases.** Filter by status, add a note, change status and decision. Closing without a decision is rejected. Refresh the page: everything persists.
8. **Analytics.** Trends, risk distribution, amount bands, top reasons, mule stats, false-alert statistics, model metrics and confusion matrix.

## Security notes
- Passwords hashed with bcrypt. JWT auth on every route except login. Role check on reset and audit-log endpoints.
- Account identifiers are salted SHA-256 hashes of synthetic aliases. No personal data or banking credentials exist anywhere.
- Pydantic validates all input. Errors return JSON `{"detail": ...}`.
- Audit log records logins, analyses, case changes and simulations (`GET /api/audit-logs`, admin only).
- Secrets come from environment variables. Defaults in code are for local demo only.
- Not included: login rate limiting, token refresh and HTTPS. Add them before any real deployment.

## Troubleshooting
- "Cannot reach the backend": start uvicorn on port 8000 or set `VITE_API_URL`.
- XGBoost install problem: the trainer falls back to a scikit-learn gradient-boosting model automatically.
- Port in use: change `--port` and the proxy target in `frontend/vite.config.js`.
