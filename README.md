# CampusFix

## Requirements

- Python 3.10 or newer
- Node.js 22 LTS or newer (includes npm)
- Internet connection for installing packages

Run the following commands in PowerShell from the project folder.

## Install dependencies

```powershell
.\install_dependencies.bat
```

This installs all backend and frontend packages and prepares the database.

## Database setup

The project uses SQLite. No separate database installation is needed. The installer creates `backend/campus.sqlite3` automatically.

To set up the database manually after installing dependencies:

```powershell
.\.venv\Scripts\python.exe scripts\configure.py
.\.venv\Scripts\python.exe backend\manage.py migrate
.\.venv\Scripts\python.exe backend\manage.py seed_demo
```

`migrate` creates or updates the database. `seed_demo` adds sample records and demo accounts.

## Run backend

```powershell
.\.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000 --insecure
```

Backend: http://127.0.0.1:8000

## Run frontend

Open another terminal in the project folder:

```powershell
cd frontend
npm run dev
```

Open the **Local URL printed by the frontend terminal**. The default is http://localhost:5173, but that address may already belong to another project.

If ports 5173 or 8000 are occupied, run `.\start.bat` from the project folder instead of the separate commands above. It selects free ports and opens CampusFix. Use the URL it prints, also saved in `.runtime/connection.json`. Do not open an older project's localhost address.

## Project details

CampusFix manages campus maintenance complaints from submission to repair and student verification.

- **Frontend:** React, TypeScript and Tailwind CSS.
- **Backend:** Python, Django and Django REST Framework.
- **Database:** SQLite, accessed through Django ORM.

## Main features

- **Students:** Submit complaints with photos, track progress, comment, rate repairs and reopen unresolved issues.
- **Administrators:** Review complaints, assign staff, change priorities and manage users, buildings, departments, rooms and categories.
- **Maintenance staff:** View assigned work, update progress and upload repair evidence.
- **Department heads:** Monitor departmental complaints, review analytics and escalate overdue issues.
- Search, filters, pagination, notifications, activity timelines and CSV exports.

Complaint flow: **Submitted → Under review → Assigned → In progress → Awaiting verification → Closed**. Students can reopen a repair; administrators can reject a complaint with a reason.

## How to get data

The installer loads **120 sample complaints**, campus locations, categories and demonstration accounts. To load the sample data manually, run:

```powershell
.\.venv\Scripts\python.exe backend\manage.py seed_demo
```

The command preserves existing demo data when run again. Demo seeding requires `CAMPUSFIX_MODE=demo` in `.env`, which the installer sets for a new local installation.

Use these accounts to explore the data. The password for all four is **`CampusFix@123`**.

| Role | Email |
|---|---|
| Student | student@campusfix.demo |
| Administrator | admin@campusfix.demo |
| Maintenance staff | staff@campusfix.demo |
| Department head | hod@campusfix.demo |

To add your own data, register a student account and submit a complaint. Administrators can add campus locations, categories and staff accounts from their workspace.

Administrators and department heads can download data using **Export CSV**. After signing in, you can also view scoped JSON data at `/api/complaints/` and `/api/analytics/`, or API documentation at `/api/docs/`, using the frontend address—for example, http://localhost:5173/api/docs/.

## New features

- Automatic complaint priority based on category and urgent safety keywords.
- Duplicate detection with an option to follow an existing complaint.
- Approaching and overdue deadline alerts without repeated alerts for the same deadline stage.
- Database-driven dashboard charts, recurring-issue detection and live landing-page statistics.
- Accurate staff analytics after reassignment, plus audit records for administrative changes.
- Responsive mobile complaint cards, notification dropdown and improved input validation.

## Important notes

- Data is stored in `backend/campus.sqlite3`; uploaded photos are stored in `backend/media`. Back up both to preserve reports and evidence.
- Keep both terminals running when starting the backend and frontend separately. Press **Ctrl+C** in each terminal to stop them.
- Alternatively, `start.bat` launches both services and the continuous deadline monitor. It selects available ports and prints the app URL. Use `stop.bat` to stop those services.
- New database model changes require `migrate`. Keep `.env` private; the included demo accounts are for local demonstration.
