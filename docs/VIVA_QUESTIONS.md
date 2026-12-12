# Viva questions

1. **What problem does CampusFix solve?** It records infrastructure problems, assigns ownership and lets students verify completed repairs.
2. **Why Django?** It supplies authentication, migrations, ORM queries, transactions and an administration interface in a single framework.
3. **What does DRF add?** It handles HTTP parsing, serialization, permission checks, exception responses and API routing.
4. **What is a model?** A Python class that maps application fields and relationships to database storage.
5. **What is an ORM?** An object-relational mapper translates operations on models into database queries.
6. **Why use migrations?** They version database schema changes and allow existing installations to upgrade.
7. **What is normalization?** Storing each fact in the appropriate relation reduces repeated values and inconsistent updates.
8. **Why separate buildings from rooms?** Many rooms share one building, so the building name belongs in one row.
9. **What is a primary key?** A stable unique identifier for a row.
10. **What is a foreign key?** A reference to a row in another table, enforced by the database.
11. **Why protect certain foreign keys?** Deleting referenced categories or people would damage historical attribution.
12. **Why a separate assignment table?** It preserves previous assignees and assignment periods during reassignment.
13. **How is double assignment limited?** A partial unique constraint allows only one assignment with no end timestamp per complaint.
14. **What is a transaction?** A unit of database work that commits together or rolls back on failure.
15. **Why use transactions for resolution?** Status updates, assignment completion, history and notifications must agree.
16. **What is row locking?** On PostgreSQL a selected row can be locked while a transaction validates and updates it.
17. **What is an index?** A database structure that accelerates lookups at the cost of storage and write overhead.
18. **What does select_related do?** It joins single-valued relationships into the original query.
19. **How is pagination useful?** A list request transfers a bounded number of records and the total count.
20. **What is authentication?** Establishing the user's identity using credentials and a session.
21. **What is authorization?** Deciding which resources and actions an authenticated identity can access.
22. **Why check object ownership?** Having a student role alone does not grant access to another student's private report.
23. **How are passwords stored?** Django stores salted password hashes and verifies submitted passwords through its authentication backend.
24. **What does CSRF protection do?** It checks a request token for state-changing operations made with browser cookies.
25. **How are private photographs served?** An authenticated API handler checks visibility before streaming the stored file.
26. **Why validate uploaded images?** Image decoding and size limits help reject malformed or unsupported files.
27. **What is React responsible for?** Rendering pages and controls from component state and server data.
28. **Why TypeScript?** It detects incompatible component properties and other type errors during development and build.
29. **What does React Router do?** It maps browser paths to public pages, protected workspaces and complaint details.
30. **What does TanStack Query manage?** Cached server data, request status, invalidation and polling.
31. **What is a REST resource?** An identifiable object or collection addressed by a URL and manipulated through HTTP operations.
32. **Why return HTTP 201?** It indicates that a request created a resource.
33. **How is priority suggested?** Category defaults establish the baseline and safety keywords can raise urgency.
34. **Why require override remarks?** They explain why the administrator changed the suggested urgency.
35. **How are duplicates found?** Recent unresolved reports are filtered by room and category, then ranked by text similarity.
36. **Why allow distinct submissions?** Similar wording and location can describe separate physical faults.
37. **What is an SLA deadline?** A target repair time derived from submission time and the applicable service duration.
38. **How is compliance measured?** Completed repairs are compared with their recorded deadlines.
39. **What is a recurring issue?** Multiple historical records of a category at a location indicate repeated demand for repair.
40. **How is workload measured?** Count active assignments per maintenance employee.
41. **Why use SQLite locally?** It persists data in a file and requires no separately installed database server.
42. **How does Compose help?** It starts the database and application services with declared dependencies and persistent volumes.
43. **Why use a seed command?** It creates consistent demonstration records for evaluating real workflows.
44. **How are browser tests isolated?** The test server migrates and seeds a temporary database and uses a separate media directory.
45. **Why store timestamps on status events?** They reconstruct responsibility, timing and the sequence of decisions.

