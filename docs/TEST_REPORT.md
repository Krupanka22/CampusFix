# Integrated verification — 12 December 2026

CampusFix was run on Windows with React/TypeScript/Tailwind, Django REST Framework, Django ORM and SQLite. Existing frontend styling and working complaint flows were preserved. The landing service snapshot now uses database aggregates rather than illustrative values. Demonstration records are stored in SQLite and are accessed through the same APIs as newly submitted reports.

## Verified results

| Check | Result |
|---|---|
| `backend/manage.py check` | Pass, no issues |
| `backend/manage.py makemigrations --check --dry-run` | Pass, no missing migrations |
| `backend/manage.py test core` | **44 tests pass** |
| `npm run lint` | Pass |
| `npm run build` | Pass |
| `npm test` | **9 browser tests pass** against a freshly migrated, isolated SQLite database |
| Real `start.bat` invocation | Pass, exit code 0 |
| Stop and start | Pass; stored reports preserved |
| Starting an already running instance | Pass; existing tracked services reused |
| All-role smoke check against the launched app | **12 routes checked, zero browser page errors** |
| Automatic SLA monitor | Running; subsequent scans report zero duplicate alerts |

The backend suite covers registration and persistent sessions, CSRF, credential throttling, password changes, invalid data and dates, case-insensitive email uniqueness, database constraints, every role's data scope, assignment and reassignment, unavailable staff, invalid transitions, repair evidence and rollback, reopening, verification and rating, private attachments, notification ownership, duplicate subscriptions, automatic SLA alerts, audit notifications, protected infrastructure records, public statistics, CORS and accurate analytics after reassignment.

The browser suite covers responsive landing/navigation, failed login, registration, all four dashboards, complaint creation, review, assignment, staff progress and repair evidence, student closure and rating, complaint search and pagination, session expiry, unavailable APIs, infrastructure creation/deletion, profile persistence, role navigation, notification dropdown, mobile sidebar, reopening and rejection with required reasons. Browser operations use actual session cookies and CSRF-protected backend requests.

The additional smoke check opened Student overview/submission/settings/notifications, Administrator overview/users/infrastructure/audit, Maintenance overview/complaints, and Department Head overview/analytics in the running development application. Public service counts were compared against administrator analytics and matched.

Screenshots from real rendered pages are available in `screenshots/`. The standard browser connection was unavailable in this session; verification used the installed Playwright runner and Microsoft Edge, with local screenshot inspection.

## Startup

1. Install Python 3.10+ and Node.js 22 LTS+ with both available on PATH.
2. Double-click `start.bat` from this project. The first run requires internet access to install dependencies.
3. Use the URL printed by the launcher or saved in `.runtime/connection.json`. The launcher handles configuration, SQLite creation, migrations, sample data, frontend build, proxy origins, and the SLA monitor automatically.
4. Stop all three tracked services with `stop.bat`. Stop and start after editing backend source.

At verification time the frontend is **http://127.0.0.1:5174** and the backend is **http://127.0.0.1:8002**. Other projects occupy the default ports; they were left running. Ports may differ on another machine.

| Role | Email | Password |
|---|---|---|
| Student | student@campusfix.demo | CampusFix@123 |
| Administrator | admin@campusfix.demo | CampusFix@123 |
| Maintenance Staff | staff@campusfix.demo | CampusFix@123 |
| Department Head | hod@campusfix.demo | CampusFix@123 |

Login also offers role buttons for these real database accounts. The seed includes departments, buildings, rooms, service categories, staff specializations and 120 reports spanning the complaint lifecycle. Seeding is idempotent and disabled outside demo mode.

## Operating limits

The launcher runs a local demonstration using Django's development server and Vite. SQLite requires no database server. Browser notifications refresh every 30 seconds and mutation results refresh immediately; SLA scans run every 60 seconds. External email delivery and institutional SSO are outside this local app. Vite emits a non-blocking size warning for the chart vendor bundle; the production build succeeds. A public deployment still needs HTTPS, production servers and private deployment credentials.
