# Analyst_MJ — AI-Powered Universal Data Analyst (Web & Mobile)

> *"Your Data. My Intelligence. Powerful Insights."*

Upload any Excel (`.xlsx`, `.xls`) or CSV (`.csv`) file — via **drag & drop**, **browse**, or **Ctrl+V paste** (file or copied Excel cells). **Analyst_MJ** automatically understands the dataset, computes KPIs, surfaces insights, generates interactive charts and offline maps, answers questions in an AI Data Analyst Chat, and exports PDF/Excel/CSV reports.

---

## Architecture

- **Frontend (`frontend/`)** — React 19 + TypeScript + Vite + Tailwind CSS + Apache ECharts + offline `world-atlas` GeoJSON map.
  - **Web + Mobile Ready:** Responsive layout with desktop top tabs, mobile sticky bottom navigation bar, and installable **PWA manifest** (`manifest.json`).
  - **Dark & Light mode** toggle.
- **Backend (`backend/`)** — Python + FastAPI + Pandas + NumPy + OpenPyXL + XlsxWriter + ReportLab.
  - **Data Profiling Engine:** Preserves original data untouched; detects numeric/currency/date/geo/text columns, missing values, duplicates, invalid values, IQR outliers, and correlations.
  - **Automatic Classification:** Product & Sales, Movie & Entertainment, Employee & HR, Financial, Customer, Marketing, Inventory, E-Commerce, Healthcare, General Numerical, Unknown.
  - **AI Data Analyst Chat:** Grounded strictly in the uploaded dataset. Uses optional `GEMINI_API_KEY` from `backend/.env` when configured, or falls back seamlessly to deterministic local analytics queries.
  - **History Storage:** Local SQLite out-of-the-box (`backend/data/analyst_mj.db`), PostgreSQL-ready via `DATABASE_URL`.

---

## Quick Start

Double-click **`start_analyst_mj.bat`**, or run in two terminals:

### 1. Backend
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend (Web & Mobile)
```powershell
cd frontend
npm install
npm run dev
```

- **Web App:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs
- **Mobile Access:** Open `http://<YOUR-PC-IP>:5173` on your phone (same Wi-Fi) and tap **Add to Home Screen** to install Analyst_MJ as a mobile app.

### Optional: Native Android / iOS App (Capacitor)
The built frontend (`frontend/dist`) is ready to wrap as a native mobile app with Capacitor:
```powershell
cd frontend
npm run build
npm install @capacitor/core @capacitor/cli @capacitor/android @capacitor/ios
npx cap init Analyst_MJ com.analystmj.app
npx cap add android
```
