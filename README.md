# 🌾 KrishiProfit AI — Andhra Pradesh Crop Profitability & Real-Time Smart Advisory

**Author:** H. Kousar  
**Live App:** https://crop-profit-advisory-ai.onrender.com  

An intelligent, full-stack agricultural decision support platform built for **all 26 districts of Andhra Pradesh** (`Paddy`, `Cotton`, `Maize`, `Groundnut`, `Chilli`).  
Combines a **4-Model AI Ensemble** (`LightGBM`, `Random Forest`, `Gradient Boosting`, `Ridge`), **SHAP explainability**, **real-time WebSocket market & weather streams**, **leaf image health & fertilizer/care guidance**, and **multilingual support** (`English`, `తెలుగు`, `हिंदी`, `ಕನ್ನಡ`).

---

## ✨ Key Features

### 1. 4-Model AI Ensemble & Profitability Engine
- **Models Trained & Compared**: `LightGBM`, `Random Forest`, `Gradient Boosting`, `Ridge Regression`, and a **Weighted AI Ensemble** (`LGBM + RF + GBR`) evaluated with a strict time-based split against a District-Season baseline.
- **Profit After Costs & Risk**: Calculates **Worst Case**, **Expected Profit**, and **Best Case** (`(Yield × Price − Cost/acre) × Acres`), plus **Risk Level** (`Low` / `Medium` / `High`) and **Loss Probability %**.
- **SHAP Explainability**: Plain-language reasons explaining how seasonal rainfall, market prices, and cultivation costs drive the ranking.
- **Fertilizer & Crop Care Plans**: Stage-wise fertilizer schedule (DAP, MOP, Urea, Gypsum, Zinc) and crop care steps for every recommended crop.

### 2. Real-Time Features (WebSockets + Live APIs)
- **Live AP Mandi Price Stream (`/ws/market`)**: Real-time WebSocket price ticker + live SVG sparklines updating every 4 seconds.
- **Live Open-Meteo Weather (`/realtime/weather/{district}`)**: Current temperature, humidity, wind speed, and 7-day rainfall forecast for all 26 AP districts, cached in the database for offline resilience.
- **Real-Time What-If Simulator (`/what-if`)**: Interactive sliders for Rainfall (`±40%`), Market Price (`±40%`), and Input Cost (`±30%`) that recalculate profits and charts live.
- **Real-Time Expert Queue & Notifications (`/ws/expert-queue`, `/ws/notifications/{user_id}`)**: Low-confidence leaf images and unanswerable questions appear immediately in the Agronomist queue; expert replies push instant notifications to the Farmer.

### 3. Farmer-Friendly Tools
- **Leaf Image Screening & Care Guide (`/disease/screen`)**: Image quality checks (file type, size, resolution, brightness, blur) + leaf color health breakdown (Green/Yellow/Brown %) + recommended **fertilizer to use** and **how to take care**.
- **Upload Crop Data CSV (`/data/upload-csv`)**: Upload any `.csv` file to validate columns and preview rows immediately.
- **Verified Advisory Q&A (`/ask`)**: Answers strictly from approved ANGRAU / University notes with source citations; unanswerable questions escalate to an Agronomist (never guessed).
- **Multilingual & Voice**: `English`, `తెలుగు (Telugu)`, `हिंदी (Hindi)`, `ಕನ್ನಡ (Kannada)` + Web Speech API read-aloud (`Listen`) and voice input, plus **Save / Print PDF**.

---

## 🏗️ Architecture

```text
React + Vite + Tailwind + Leaflet (web/)
        │  REST + WebSockets (/ws/market, /ws/notifications, /ws/expert-queue)
        ▼
FastAPI Backend (app/main.py)
 ├── Auth & Farms CRUD (JWT, bcrypt, role-based access)
 ├── 4-Model AI Ensemble + SHAP (app/ml/train.py, app/ml/engine.py)
 ├── Leaf Screening & Care Engine (app/ml/disease.py)
 ├── Real-Time Weather & WebSocket Hub (app/realtime.py)
 └── SQLAlchemy 2.0 (MySQL 8.x or SQLite fallback)
```

---

## 🚀 Deploy on Render (1-Click Blueprint)

This repository includes [`render.yaml`](render.yaml) and [`Dockerfile`](Dockerfile) so FastAPI serves both the API/WebSockets and the built React frontend (`web/dist`) from a single Render Web Service:

1. Push this repo to GitHub.
2. In **Render Dashboard**, click **New + → Blueprint** (or **New Web Service**).
3. Connect your GitHub repository — Render automatically detects `render.yaml`:
   - **Build Command**: installs Python & Node dependencies, trains the 4-model AI ensemble (`python -m app.ml.train`), and builds `web/dist`.
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - **Health Check**: `/health`.

---

## 💻 Local Quickstart

```powershell
# 1. Create & activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install backend dependencies & train ML models
pip install -r requirements.txt
python -m app.ml.train

# 3. Configure environment (.env defaults to local SQLite; MySQL 8.x supported)
copy .env.example .env

# 4. Run tests
python -m pytest -v

# 5. Start backend & frontend
.\start_all.ps1
```

Open **http://localhost:5173** (API Docs: **http://127.0.0.1:8000/docs**).

### Demo Accounts (1-click buttons on Login screen)
| Role | Phone | Password |
|---|---|---|
| Farmer | `9876543210` | `FarmerDemo#1` |
| Agronomist | `9876543211` | `AgroDemo#1` |
| Admin | `9876543212` | `AdminDemo#1` |

---

## ⚠️ Practice Data Notice
Default datasets are synthetic practice data generated for Andhra Pradesh districts and clearly labeled `"Practice data"` across the UI and API. Replace with official Agmarknet, UPyog/DES, and ANGRAU datasets before production deployment.
