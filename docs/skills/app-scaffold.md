# Application scaffold

Use `app-scaffold` to start a **new** SaaS, web, Windows desktop, or AI workflow application. Tell it the first user journey, target folder, preferred stack, database, worker, and hosting needs. It can inspect reference projects you name for architecture patterns without copying their private code or data.

## Ask your agent

| Agent | Example request |
| --- | --- |
| Codex | `Use $app-scaffold to create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and a worker. Make one journey runnable locally and prepare an Azure deployment plan without provisioning.` |
| Claude Code plugin | `/mic-starters:app-scaffold Create a Windows Avalonia app in ./DeskApp with one working screen and keyboard acceptance checks.` |
| OpenCode standalone skill | `@app-scaffold Create a SaaS starter in ./CustomerPortal with an ASP.NET Core API, React frontend, PostgreSQL, and a worker. Make one journey runnable locally.` |
| GitHub Copilot CLI standalone skill | `Use the app-scaffold skill to create a Windows Avalonia app in ./DeskApp with one working screen, setup instructions, and keyboard acceptance checks.` |

For a standalone Claude Code skill, start with `/app-scaffold`. For an AI workflow app, ask for typed job state, an explicit tool permission boundary, a worker, and a human approval point; ask which parts remain stubs.

## Local generator

The bundled generator creates a small ASP.NET Core API and React frontend for selected web presets, with optional database choice and .NET worker:

```sh
python skills/app-scaffold/scripts/scaffold.py MyApp ./MyApp --type web --database postgres
python skills/app-scaffold/scripts/scaffold.py MySaaS ./MySaaS --type saas --database sqlserver --worker
python skills/app-scaffold/scripts/scaffold.py MyAgent ./MyAgent --type agent-workflow --worker
```

It creates a new folder and refuses to overwrite one. `--type` accepts `web`, `saas`, or `agent-workflow`; `--database` accepts `none`, `postgres`, or `sqlserver`. Use the skill for Windows desktop; it follows the [Avalonia guidance](../../skills/app-scaffold/references/desktop.md) rather than treating `windows` as a generator flag. The generated web starter needs .NET 10 and Node.js/npm to build and run.

## Read the result

The project should have one runnable vertical slice, setup and verification commands, and `docs/architecture.md` recording implemented and deferred choices. A database selection does not create a domain schema or migrations. Azure topology, identity, tenant isolation, billing, durable queues, and model integration need explicit design and implementation. A generated skeleton or deployment plan does not prove production readiness or a live deployment. See the [skill instructions](../../skills/app-scaffold/SKILL.md).
