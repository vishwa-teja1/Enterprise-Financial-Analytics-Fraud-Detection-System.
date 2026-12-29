# Enterprise Financial Analytics & Fraud Detection System (EFAD)

An enterprise-grade financial analytics, machine learning fraud detection, and explainable AI (SHAP) platform built with **FastAPI**, **React + TypeScript + Tailwind CSS**, **Scikit-learn / XGBoost / SHAP**, and **PostgreSQL / SQLite**.

## Key Features
- **Authentication & RBAC**: JWT authentication, bcrypt password hashing, `Admin` and `Analyst` roles.
- **Transaction Management**: Paginated, searchable, filterable transactions with CSV export.
- **10-Stage Data Ingestion**: CSV/Excel upload with schema validation, duplicate detection, outlier analysis, and downloadable error reports.
- **ML Fraud Detection Engine**: Logistic Regression, Random Forest, XGBoost, and Isolation Forest with SMOTE class-imbalance handling and PR-AUC/ROC-AUC model selection.
- **Explainable AI (SHAP)**: Top-5 contributing features per flagged transaction with risk scores (0–100) and configurable Low/Medium/High thresholds.
- **Analytics & Reporting**: Real-time KPIs, Recharts visualizations, customer behaviour analysis, investigation workflow, immutable audit logs, and PDF/CSV/Excel report generation.

## Local Setup (Windows)

### 1. Backend & ML Training
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
python ml/training/train_models.py
cd backend
uvicorn app.main:app --reload
```

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```

### 3. Run Tests
```powershell
cd backend
pytest
```

### 4. Docker Compose
```powershell
docker compose up --build
```

## Limitations & Responsible AI
- Demonstration datasets and synthetic training data are modeled after public fraud distributions (e.g., PaySim / Kaggle Credit Card Fraud).
- Model predictions are risk indicators for analyst review, not automated determinations of criminal activity.
