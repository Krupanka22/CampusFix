# How CampusFix works

A student reporting a broken projector needs to know whether someone has taken responsibility for the repair. CampusFix connects the initial report, assignment, repair evidence and the student's final check in one record.

React collects the issue title, room and category. The API reads those records through Django's ORM, which converts Python query expressions into parameterized SQL. Django supplies password hashing, sessions, permission primitives, migrations and an administration interface. DRF exposes the business rules as HTTP operations.

Rooms refer to buildings and departments by foreign key. A report refers to a room, student and category. This lets a building name be maintained once. Migrations describe changes to these tables and constraints, and the launcher applies outstanding migrations before starting.

After login, the server checks the session for every private operation. Students see their own reports, staff see assigned work, department heads see their department, and administrators see the institution. The server checks the actor again when changing workflow state.

Priority starts at the category default. A safety phrase such as exposed wiring raises the result to Critical. An administrator can override the priority with a recorded explanation. Matching considers recent unresolved reports with the same room and category, then compares the combined title and description using a sequence similarity ratio. A student may follow a match or continue with a distinct report.

Each complaint stores an absolute deadline. The dashboard compares that time with the current time or recorded repair time to decide whether the service target was met. Grouped database queries count status, department, category, building and month. Average repair time uses the difference between resolution and submission. Repeat counts indicate historical concentrations of issues.

An administrator reviews a submission and chooses available maintenance staff. Staff accept work, post progress notes and upload repair photographs. The student receives an update, inspects the room and either verifies the repair with a rating or reopens the report. Each state change is recorded with its actor and timestamp.

SQLite makes the default installation self-contained. Docker starts the same application against PostgreSQL, manages its database volume and waits for database readiness before migrations.

