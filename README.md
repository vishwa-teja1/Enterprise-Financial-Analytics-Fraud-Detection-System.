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

## Render Deployment

The root `render.yaml` defines a single Docker web service for the frontend and API, plus a PostgreSQL database. The Docker image builds the frontend and serves it from FastAPI so the UI and API share one origin.

1. Push the repository to GitHub.
2. In Render, choose **New > Blueprint** and connect this repository's `main` branch.
3. Review the Blueprint and choose **Deploy Blueprint**. Render generates the application secret and database connection string.

The Blueprint uses Render's free plans for a demo deployment. Free instances may sleep when idle, and uploaded files/reports stored on the web service's filesystem are not persistent. Do not use it for real financial or customer data without configuring persistent storage and completing a production security review.

## Limitations & Responsible AI
- Demonstration datasets and synthetic training data are modeled after public fraud distributions (e.g., PaySim / Kaggle Credit Card Fraud).
- Model predictions are risk indicators for analyst review, not automated determinations of criminal activity.
