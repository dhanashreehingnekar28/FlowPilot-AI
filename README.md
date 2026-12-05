# FlowPilot AI – Intelligent Spreadsheet Workflow Assistant

FlowPilot AI is a full-stack, AI-powered workflow automation web application for validating, analyzing, and reporting on operational Excel (`.xlsx`) and CSV (`.csv`) spreadsheets. It combines deterministic rule-based data validation, optional Scikit-learn Isolation Forest anomaly detection, automated status note generation, downloadable Excel/PDF reporting, and a mandatory human-in-the-loop approval workflow.

---

## Features

- **Role-Based Access Control (RBAC)**: `ADMIN`, `OPERATOR`, and `REVIEWER` roles enforced at the FastAPI backend with JWT authentication and bcrypt password hashing.
- **Spreadsheet Upload & Explorer**: Drag-and-drop `.xlsx` and `.csv` upload, multi-sheet Excel support, automatic column type detection, missing/duplicate summaries, and 20-row preview. Macros and formulas are never executed.
- **Data Validation Engine**: Detects missing values, duplicate rows, duplicate identifiers, invalid numeric values, invalid dates, unexpected text values, out-of-range values, empty rows/columns, and configurable business rules.
- **6-Stage Python Agent Pipeline**:
  1. `SpreadsheetReaderAgent`
  2. `DataValidationAgent`
  3. `ExceptionDetectionAgent`
  4. `IntelligentAnalysisAgent` (optional Scikit-learn Isolation Forest)
  5. `StatusNoteGenerationAgent` (offline deterministic template-based)
  6. `ReportGenerationAgent` (Excel & PDF)
- **Exception Center**: Filterable, searchable exception table with severity badges and review tracking.
- **Human Approval Center**: Reports enter `Pending Approval` and require a `REVIEWER` or `ADMIN` to edit/approve or reject with a reason.
- **Reports**: Downloadable Processed Excel (4 sheets), Exceptions Excel, Summary PDF, and Detailed PDF.

---

## Architecture

The AI agent system is implemented as **6 modular Python agent classes** coordinated by a central `AgentOrchestrator` (`backend/app/agents/orchestrator.py`). Each stage executes sequentially, persists structured results to SQLite via SQLAlchemy, and updates job states (`Uploaded` → `Processing` → `Validation Completed` → `Analysis Completed` → `Pending Approval` → `Approved` / `Rejected` or `Failed`).

---

## Technology Stack

- **Frontend**: React.js, Vite, Tailwind CSS, React Router, Recharts, Axios, Lucide React
- **Backend**: Python, FastAPI, Uvicorn, Pandas, NumPy, OpenPyXL, Pydantic, ReportLab
- **ML**: Scikit-learn (`IsolationForest`, `StandardScaler`, `SimpleImputer`)
- **Database**: SQLite + SQLAlchemy ORM

---

## Demo Login Credentials

| Role | Username | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **ADMIN** | `admin` | `admin123` | Manage rules/users, upload, run agent, approve/reject |
| **OPERATOR** | `operator` | `operator123` | Upload spreadsheets, preview data, run AI agent |
| **REVIEWER** | `reviewer` | `reviewer123` | Review exceptions, edit status notes, approve/reject |

---

## Installation & Running Locally

### 1. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Sample Datasets

Sample files are included in `sample_data/`:
- `employee_attendance_sample.csv` (33+ records with missing values, duplicates, invalid numbers/dates, and out-of-range hours)
- `inventory_sample.xlsx` (multi-sheet workbook with negative quantities, missing prices, and statistical anomalies)

You can load them directly from the **Upload Spreadsheet** page using the **Load Attendance Sample (CSV)** or **Load Inventory Sample (XLSX)** buttons.

---

## Testing

Run the backend unit and integration test suite:
```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

---

## Optional API Key Configuration

FlowPilot AI works 100% locally without any external API keys. To optionally configure external LLM keys, copy `.env.example` to `.env` and set `GEMINI_API_KEY` or `OPENAI_API_KEY`.
