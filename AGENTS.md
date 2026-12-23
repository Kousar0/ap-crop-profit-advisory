# Project: AI Crop Profitability and Smart Advisory System

## Goal
A farmer enters location, land, soil and water details. The app ranks crops by
profit after costs, shows worst / typical / best case, explains why, screens
leaf photos and answers questions in the farmer's language.

## Stack
- Backend: Python 3.12+, FastAPI, Pydantic, WebSockets
- Database: MySQL 8.x ONLY (InnoDB, utf8mb4). SQLAlchemy 2, PyMySQL, cryptography, Alembic.
- Money in DECIMAL, never FLOAT. Foreign keys and indexes on all lookups.
- ML: pandas, scikit-learn, LightGBM, SHAP
- Frontend: React + Vite, Tailwind CSS, Leaflet map, real-time WebSocket client
- Scope: Crops: ragi, maize, groundnut. State: Karnataka. Languages: English, Hindi, Kannada.
- Roles: farmer, agronomist, admin.
- Honesty rules: Clearly flag synthetic/practice data. Low confidence or missing info goes to an expert.
