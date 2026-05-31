# InsightForge AI 🚀
### *Industrial-Grade Customer Intelligence, Segmentation, & GenAI Consultant Platform*

InsightForge AI is a state-of-the-art enterprise customer analytics suite. It processes raw customer data to predict **Churn Risk**, estimate **Customer Lifetime Value (CLV)**, group users into actionable cohorts via **K-Means Clustering**, track experiments using **MLflow**, and provide interactive business recommendations via a **Gemini-powered GenAI Consultant Engine**.

---

## 🌟 Key Features

- **📊 Advanced Customer Segmentation**: Unsupervised machine learning (K-Means Clustering) to categorize customers by buying behavior, frequency, and monetary spending.
- **🔮 Predictive Churn Engine**: Predictive model to identify customers at risk of churn, enabling proactive retention strategies.
- **💰 CLV Estimation**: Dynamic Customer Lifetime Value projection based on historical customer transactions.
- **🤖 Gemini AI Consultant**: An interactive AI advisor integrated with the Gemini API to analyze model predictions and offer bespoke business strategies.
- **📉 Experiment & Model Tracking**: Built-in **MLflow** registry tracking metrics, hyperparameters, data drift, and training runs.
- **🐳 Containerized & CI/CD Ready**: Fully containerized using Docker & Docker Compose, backed by a robust GitHub Actions workflow checking syntax, linting, and docker builds.

---

## 🏗️ Architecture & Tech Stack

```mermaid
graph TD
    A[React 20 + Vite Frontend] <-->|HTTP / JSON| B[FastAPI Engine]
    B <-->|Log Runs & Artifacts| C[MLflow Server]
    B <-->|Retrieve Insights| D[K-Means & Predictive Models]
    B <-->|Contextual Advisory| E[Google Gemini AI API]
    B <-->|Local DB| F[SQLite / mlflow.db]
```

### **Backend Engine**
- **Framework**: `FastAPI` (High-performance, async, auto-docs)
- **ML & Data Processing**: `scikit-learn`, `pandas`, `numpy`, `joblib`
- **GenAI Reasoning**: `google-generativeai` (Gemini API)
- **Tracking & Logging**: `MLflow` (Version tracking, metadata DB)

### **Frontend Portal**
- **Framework**: `React 18` + `Vite` (Sleek, reactive interface)
- **State & Router**: Modern React routing and component library
- **Styling**: Tailored, modern responsive CSS system

### **Infrastructure & Automation**
- **Orchestration**: `Docker`, `Docker Compose`
- **CI/CD Pipeline**: GitHub Actions (Linting with `Ruff`/`ESLint`, Docker build validation)

---

## 🚦 Getting Started

### Prerequisites
Make sure you have the following installed on your machine:
- **Python 3.13+** (or Anaconda)
- **Node.js 20+**
- **Docker & Docker Compose** (Optional, for containerized run)

---

### Method 1: The One-Click Launcher (Windows)
If you are on Windows, simply double-click the `run.bat` script at the root directory. It spins up the three services in separate command windows:
- **React Frontend**: `http://localhost:3000`
- **FastAPI Backend**: `http://localhost:8000` (Swagger Docs at `/docs`)
- **MLflow Server**: `http://localhost:5000`

---

### Method 2: Manual Installation & Local Bootup

#### 1. Setup Backend
1. Navigate to the backend or root directory.
2. Install Python packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your environment variables (e.g. `GEMINI_API_KEY` for the AI Consultant).
4. Run MLflow server:
   ```bash
   mlflow server --host 0.0.0.0 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns
   ```
5. Spin up the FastAPI server:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

#### 2. Setup Frontend
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install Node packages:
   ```bash
   npm install
   ```
3. Boot the development server:
   ```bash
   npm run dev -- --port 3000 --host
   ```

---

### Method 3: Containerized Run (Docker Compose)
To boot up the entire ecosystem inside isolated Docker containers, run:
```bash
docker-compose up --build
```
This maps:
- `http://localhost:3000` ➡️ React UI
- `http://localhost:8000` ➡️ FastAPI Backend API
- `http://localhost:5000` ➡️ MLflow UI

---

## 🧪 CI/CD & Code Quality

This project is configured with standard CI/CD checks under `.github/workflows/ci_cd.yml`:
- **Lint & Syntax Validation**: 
  - Python codebase is linted with `Ruff`.
  - Frontend codebase is linted with `ESLint`.
- **Build Checks**:
  - Automatically compiles and builds the Docker images for both services on every `push` and `pull_request` to the `main` branch to guarantee zero build breakages in production.

---

## 📝 License
This project is licensed under the MIT License. See the LICENSE file for details.
