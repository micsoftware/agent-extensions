# Archetype choices

Use the smallest set of components that expresses the first user journey.

| Archetype | Initial shape | Add when needed |
| --- | --- | --- |
| Web application | React/TypeScript frontend and ASP.NET Core API, or a single server-rendered app if simpler | Database, background jobs, identity |
| SaaS | Web application plus explicit tenant model and an authorization boundary | Billing, organization management, invitations, metering; never imply these are implemented by a generic starter |
| Windows application | Avalonia desktop app with a local application core | API sync, SQLite, update/signing pipeline |
| AI workflow app | API or CLI entry point, typed workflow state, worker, and observable job result | Durable queue, tool integrations, human approval, model provider, tracing |

For MIC Software reference projects, common patterns include .NET APIs, React/Vite frontends, .NET or Python workers, Avalonia desktop UI, SQL Server/PostgreSQL, and Azure Bicep/azd. Inspect the actual reference project before borrowing a pattern. Choose SQL Server or PostgreSQL from project needs and available hosting; do not silently switch databases. Keep connection strings in environment variables or a local secrets store. Use migrations once a schema exists.

For a new project, record which parts are implemented and which are planned. A health endpoint does not constitute authentication, tenant isolation, durable processing, or a deployed service.
