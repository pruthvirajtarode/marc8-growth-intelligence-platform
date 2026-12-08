# Local Development Setup

## Prerequisites
- Python 3.12+
- Node.js 22+ and npm 10+
- (Optional) Docker Desktop for PostgreSQL + pgvector & Redis

## 1. Environment Configuration
```powershell
Copy-Item .env.example .env
```
By default, local development uses SQLite (`sqlite:///./marc8.db`) and runs external provider adapters in explicit **Sandbox** mode until real API keys are configured.

## 2. Start the Backend API
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
- Interactive OpenAPI Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

## 3. Start the Frontend Application
```powershell
cd frontend
npm install
npm run dev
```
- Web Application: `http://localhost:5173`

## 4. Bootstrap Admin Credentials (Development Only)
- **Email:** `admin@marc8.io`
- **Password:** `ChangeMe123!`
- **Role:** Super Admin

Change these credentials immediately via environment variables before any non-local deployment.
