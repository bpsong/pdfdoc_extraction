# Developer and maintainer guide

| Item | Value |
| --- | --- |
| Audience | Developers and maintainers |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2026-10-30 — repository/source review; no live deployment check; isolated synthetic tests; no live provider check |
| Applies to | Production application; SQLite schema 11 |

Start with the [architecture overview](../design_architecture.md), then set up
the repository environment. These guides explain code ownership and safe
extension workflows. Production operation belongs in [IT Support](../it-support/README.md).


Read in this order, or choose the task you need:

1. [Set up the development environment](development-setup.md)
2. [Find code and ownership boundaries](codebase-map.md)
3. [Trace representative operations](execution-walkthroughs.md)
4. [Change backend behaviour](backend-development.md)
5. [Maintain the production frontend](frontend-development.md)
6. [Develop pipeline tasks](task-development.md)
7. [Develop database migrations](database-migrations.md)
8. [Test and verify changes](testing-and-verification.md)
9. [Measure performance](performance.md)
10. [Develop approved business validators](business-validation-plugins.md)

[All documentation](../README.md)
