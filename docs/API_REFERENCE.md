# API reference

Visit /api/docs/ for Swagger UI and /api/schema/ for OpenAPI. Log in through the app on the same host. For writes send the csrftoken cookie value in X-CSRFToken. JSON is the normal request format. Attachment requests use multipart/form-data.

| Endpoint under /api/ | Operations |
|---|---|
| health/ | GET database connectivity, session user, demonstration availability and CSRF token |
| campus/ | Anonymous GET aggregate service counts, SLA compliance and satisfaction, with no identifying report data |
| auth/login/, auth/register/, auth/logout/ | POST email and password for login, add name for student registration. Logout clears the session. |
| auth/profile/, auth/password/, auth/avatar/ | POST personal information, current and replacement password, or a multipart image |
| profile/image/ | GET current user's private profile picture |
| catalog/ | GET options for dependent location and category selectors. Admins also receive available staff workloads. |
| users/ | Administrator list and create. Use /{id}/ for retrieval and changes. |
| departments/, buildings/, locations/, categories/ | Authenticated directory reads and administrator writes. Item paths support retrieve, update and protected deletion. |
| complaints/ | GET paginated results or POST title, description, category and location IDs and optional images |
| complaints/preview/ | POST proposed report data to view priority and matching ticket summaries. Include follow to subscribe to a match. |
| complaints/{id}/ | GET scoped detail. POST op=comment, priority, escalate or transition. |
| images/{id}/ | GET private evidence after checking complaint visibility |
| assignments/, comments/, feedback/ | GET role-scoped collections or individual records |
| notifications/ | GET unread count and history. POST an id to mark one read or an empty object to mark all. |
| analytics/, reports/ | GET scoped metrics or a CSV download. CSV requires an administrator or department head. |
| audit/ | GET recent administrative and lifecycle audit events |

For transitions, supply target and optional remarks. Assignment requires staff. Rejection and reopening require remarks. Closing requires rating. Resolution accepts images. A valid state change updates related records atomically. Search, status, priority, category, department, from, to, sort and page are supported on the complaint list. Page size is 12. Reports and analytics use the same scope and filters.

Registration always creates a student account. Passwords require at least 10 characters and reject common or all-numeric passwords. Login and registration share an IP rate limit (30 requests/minute by default, configurable with `AUTH_RATE_LIMIT`). Account roles can be changed only by an administrator; department heads require a department. A current administrator cannot deactivate or demote their own account.

Complaint creation and preview accept `title`, `description`, `category` and `location`. Optional `department`, `building` and `floor` values must agree with that room. IDs, enums, dates, date ranges and pagination are validated before database operations. Invalid input returns 400, unauthenticated/forbidden actions return 403, inaccessible records return 404, concurrent data conflicts return 409, throttled credentials return 429, and temporary database failures return 503.

Write assignment, comment and feedback records through complaint actions; the related collection endpoints are read-only so clients cannot bypass workflow checks. Example JSON requests to `complaints/{id}/`:

```json
{"op": "transition", "target": "Under review"}
{"op": "transition", "target": "Assigned", "staff": 3}
{"op": "transition", "target": "In progress"}
{"op": "transition", "target": "Resolved", "remarks": "Valve replaced and tested."}
{"op": "transition", "target": "Closed", "rating": 5, "remarks": "Repair verified."}
{"op": "comment", "remarks": "The room is available after class."}
{"op": "priority", "priority": "High", "remarks": "Inspection confirmed urgency."}
```

For resolution evidence, use multipart form data with the same action fields and up to five `images` files (JPEG/PNG/WebP, at most 5 MB each). The resolution operation records both `Resolved` and `Awaiting verification` events. Only the submitting student may verify or reopen; reopening requires remarks. Duplicate followers receive status notifications without gaining access to someone else's private report or images.

SLA scans are automatic with `start.bat`. They generate durable, deduplicated alerts for approaching and exceeded deadlines. Comments and status changes notify the reporter, followers, current staff, administrators and relevant department heads who have notifications enabled. Directory/account changes, status changes and priority overrides create audit records. API JSON and evidence responses use `Cache-Control: private, no-store`.

