# Architecture

The browser calls relative /api paths. A Vite proxy forwards requests to Django, preserving same-origin cookies. App startup requests /api/health/ to establish a CSRF token and discover the current user. Login rotates the session. Query invalidation and 30-second polling refresh reports and notifications.

| Module | Responsibility |
|---|---|
| config | Settings, URL routing and optional browser-test entry point |
| core/models | Relational data and database constraints |
| core/services | Visibility, classification, similarity, deadlines, transitions and notification recording |
| core/views | HTTP request handling, uploads, reports and dashboard data |
| core/resources | Directory CRUD and read-only related-resource endpoints |
| core/serializers | Validated authentication, profile, complaint, action and filter inputs |
| core/throttles | Credential request rate limiting |
| core/middleware | Private API and evidence cache policy |
| core/exceptions | Safe conflict and temporary database failure responses |
| core/metrics | Aggregation for recurring service reporting |
| core/management | Demo installation and deadline processing |
| frontend/src | Public site, shell, workspace pages, forms, charts and client |
| scripts | Environment creation, process ownership and isolated browser-test server |

A transition re-reads the complaint inside a database transaction, validates the role, current assignment, source and target, then updates the report and records the event. Resolution records two events so that staff completion and student verification remain visible. PostgreSQL supports row-level locking. SQLite is intended for local use.

The launcher records process IDs and creation times to identify its frontend, backend and SLA monitor. It installs changed dependencies, migrates SQLite, seeds demo records once, rebuilds changed frontend files, selects available ports and configures exact CSRF/CORS origins for the proxy. SQLite and media outlive all three processes. Docker uses independent persistent storage for PostgreSQL, media and generated credentials.

The SLA monitor records approaching and overdue alerts using database-enforced unique event keys. A periodic scan on notifications also supports running Django independently. Aggregate analytics use scoped ORM queries; staff visibility uses a subquery so historical reassignments cannot multiply report counts. Public landing statistics expose only aggregate values.

