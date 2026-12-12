# Database schema

| Model | Meaning and relationships |
|---|---|
| User | Django authentication identity, unique email, campus role, department, specialization, availability and preferences. Department heads are users whose role is hod. |
| Department | Academic unit with unique code and name. |
| Building | Campus building with a unique code and description. |
| Location | Room in a building and department. Floor is a room property. Building and room number form a unique pair. |
| Category | Issue classification with default priority and resolution hours. |
| Complaint | Author, category, room, priority, current status, creation, deadline, resolution and closure. Ticket numbers derive from year and primary key. |
| Assignment | Assignee, assigning user and active interval. A conditional unique constraint allows one open assignment per complaint. |
| Attachment | Private evidence file, author, initial or repair type and timestamp. |
| Event | Previous and next state, actor, timestamp and remarks. |
| Comment | Author, report, timestamp and free-text message. |
| Feedback | One rating per complaint, constrained to 1–5, with verification remarks. The reporting student is linked through the complaint. |
| Notification | Recipient, associated complaint, message, read flag and timestamp. |
| AuditLog | Actor, action, entity identifier and structured metadata. |
| Complaint followers | Many-to-many relationship for limited updates on matching issues. |

Buildings, departments, categories and users referenced by historical records use protected foreign keys where removal would break attribution. Child records belong to their complaint. Status, creation time and deadline are indexed for queue and SLA queries. SQLite and PostgreSQL use the migrations in backend/core/migrations.

Migration `0003` adds database checks for valid roles, complaint statuses and priorities, positive SLA hours, deadlines following submission and assignment end times following assignment. Email uniqueness also applies case-insensitively. Notification event keys enforce one SLA alert per recipient, complaint, deadline and alert stage. Composite indexes support duplicate lookups and unread inbox queries. The existing constraint permits only one current assignment per complaint and ratings from 1 to 5.

