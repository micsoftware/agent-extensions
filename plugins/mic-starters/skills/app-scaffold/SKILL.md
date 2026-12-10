---
name: app-scaffold
description: Scaffold a new SaaS, web, Windows desktop, or AI workflow application with selected API, frontend, database, worker, and Azure components. Use when starting a project or creating a reusable starter; not for ordinary feature changes in an existing app.
license: MIT
---

# Application scaffold

Create a small, runnable starting point that matches the user's product and the conventions of any reference projects they name. Do not copy proprietary code, credentials, customer data, or project-specific infrastructure from those references.

## Shape the starter

1. Inspect the target folder and its agent instructions. If the user named reference projects, inspect their architecture and toolchain before selecting defaults. Preserve explicit stack choices. For unspecified choices, use the [archetype guide](references/archetypes.md) and keep the starter small.
2. Record the chosen archetype, components, runtime, persistence, local commands, and deferred choices in `docs/architecture.md`. Choose one coherent vertical slice that can run locally. Do not add authentication, multitenancy, queues, cloud resources, or a framework merely because the archetype often uses them.
3. Generate official framework templates when available, then add only the selected integration code. The bundled [starter generator](scripts/scaffold.py) creates a dependency-light ASP.NET Core API, optional .NET worker, and optional React/Vite frontend for common combinations. Use it only when those defaults match the request; otherwise scaffold with the user's chosen tools.
4. For Windows desktop, prefer the official Avalonia template if it fits the project. Read the [desktop guidance](references/desktop.md). For agent workflows, read the [workflow guidance](references/agent-workflow.md). If selecting LangChain, LangGraph, or Deep Agents, first follow the installed ecosystem-specific skills and current official docs.
5. For Azure, read [Azure guidance](references/azure.md). Add a reviewed deployment plan and valid infrastructure for the selected topology. Treat provisioning and deployment as separate, authorized work; do not run `azd up` or create cloud resources just to validate a scaffold.
6. Build and run what the environment permits. Exercise the vertical slice, document exact commands and failures, and label unverified components clearly. Never describe a generated skeleton as production-ready.

## Output contract

The project must explain how to install dependencies, run each component locally, configure secrets, and verify its first journey. Include a `.gitignore`, example environment values without secrets, and a short architecture record. Add tests for meaningful behavior that the starter actually implements. For a project with data, include a non-destructive local setup and a migration path. For a hosted app, describe deployment prerequisites and estimated resource shape before provisioning.

The generator supports `web`, `saas`, and `agent-workflow` presets. Its output is intentionally a local starting point; refine it for the selected domain and add deployment infrastructure only after the topology is known. For a `windows` project, use the official desktop generator as described in the desktop reference.
