#!/usr/bin/env python3
"""Create a small local app starter. No downloads, cloud calls, or overwrites."""

import argparse
import json
import re
from pathlib import Path


def write(root: Path, relative: str, contents: str) -> None:
    destination = root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(contents.strip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="Project name, letters/digits/hyphens only")
    parser.add_argument("target", type=Path, help="New target directory")
    parser.add_argument("--type", choices=["web", "saas", "agent-workflow"], default="web")
    parser.add_argument("--database", choices=["none", "postgres", "sqlserver"], default="none")
    parser.add_argument("--worker", action="store_true", help="Include a local .NET worker")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*", args.name):
        parser.error("name must start with a letter and contain letters, digits, or hyphens")
    root = args.target.resolve()
    if root.exists():
        parser.error(f"target already exists: {root}")
    include_worker = args.worker or args.type == "agent-workflow"
    namespace = re.sub(r"[^A-Za-z0-9]", "", args.name)

    write(root, ".gitignore", """
bin/
obj/
node_modules/
dist/
.env
.azure/
*.user
""")
    write(root, "src/api/Api.csproj", """
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
""")
    write(root, "src/api/Program.cs", """
var builder = WebApplication.CreateBuilder(args);
builder.WebHost.UseUrls("http://localhost:5080");
builder.Services.AddCors(options => options.AddPolicy("local", policy =>
    policy.WithOrigins("http://localhost:5173").AllowAnyHeader().AllowAnyMethod()));
var app = builder.Build();
app.UseCors("local");
app.MapGet("/health", () => Results.Ok(new { status = "ok" }));
app.MapGet("/api/hello", () => Results.Ok(new { message = "Starter API is running" }));
app.Run();
""")
    package = {
        "name": args.name.lower(),
        "private": True,
        "version": "0.1.0",
        "type": "module",
        "scripts": {"dev": "vite", "build": "tsc && vite build", "preview": "vite preview"},
        "dependencies": {"react": "^19.2.8", "react-dom": "^19.2.8"},
        "devDependencies": {"@types/react": "^19.2.18", "@types/react-dom": "^19.2.7", "@vitejs/plugin-react": "^6.1.1", "typescript": "~6.0.2", "vite": "^8.3.0"},
    }
    write(root, "src/web/package.json", json.dumps(package, indent=2))
    write(root, "src/web/index.html", """
<!doctype html><html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width, initial-scale=1.0"/><title>Starter</title></head><body><div id="root"></div><script type="module" src="/src/main.tsx"></script></body></html>
""")
    write(root, "src/web/tsconfig.json", json.dumps({"compilerOptions": {"target": "ES2022", "lib": ["ES2022", "DOM"], "module": "ESNext", "moduleResolution": "Bundler", "jsx": "react-jsx", "strict": True, "skipLibCheck": True, "noEmit": True}, "include": ["src", "vite.config.ts"]}, indent=2))
    write(root, "src/web/vite.config.ts", """
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig({ plugins: [react()] });
""")
    write(root, "src/web/src/main.tsx", """
import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

function App() {
  const [message, setMessage] = useState('Connecting to API...');
  useEffect(() => {
    fetch('http://localhost:5080/api/hello')
      .then(response => { if (!response.ok) throw new Error(`HTTP ${response.status}`); return response.json(); })
      .then(data => setMessage(data.message))
      .catch(error => setMessage(`API unavailable: ${error.message}`));
  }, []);
  return <main><h1>Starter app</h1><p>{message}</p></main>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);
""")
    if include_worker:
        write(root, "src/worker/Worker.csproj", """
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
""")
        write(root, "src/worker/Program.cs", """
// Synthetic worker example. Replace with a durable queue before processing real jobs.
using var shutdown = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) => { e.Cancel = true; shutdown.Cancel(); };
Console.WriteLine("Worker running. Press Ctrl+C to stop.");
try {
    while (!shutdown.IsCancellationRequested) {
        Console.WriteLine($"Worker heartbeat: {DateTimeOffset.UtcNow:O}");
        await Task.Delay(TimeSpan.FromSeconds(30), shutdown.Token);
    }
} catch (TaskCanceledException) { }
""")
    db_note = "No database selected." if args.database == "none" else f"{args.database} selected as the intended database. Schema, driver, migration, and connection are **not yet implemented**. Add them for the first data-backed journey."
    archetype_note = {
        "web": "Local web vertical slice: React fetches a message from ASP.NET Core.",
        "saas": "SaaS direction only. Identity, tenant model, isolation, billing, and authorization are **not yet implemented**.",
        "agent-workflow": "Agent workflow direction only. The worker is synthetic; no model, durable queue, approvals, or tool permissions are implemented.",
    }[args.type]
    write(root, "docs/architecture.md", f"""
# Architecture

- Archetype: {args.type}
- Implemented: ASP.NET Core API and React/Vite frontend{' and a local .NET worker' if include_worker else ''}.
- First local journey: browser loads a message from `/api/hello`.
- {archetype_note}
- {db_note}
- Azure deployment: not configured. Select hosting and resources before adding Bicep and `azure.yaml`.
""")
    write(root, ".env.example", """
# Store real connection strings and tokens outside source control.
# DATABASE_URL=
# API_TOKEN=
""")
    write(root, "README.md", f"""
# {args.name}

Local starter for a {args.type} application. Read [docs/architecture.md](docs/architecture.md) for implemented and planned components.

## Requirements

.NET 10 SDK and Node.js compatible with the generated Vite version. Check package requirements before installing.

## Run

In one terminal: `dotnet run --project src/api/Api.csproj`.
In another: `cd src/web`, `npm install`, then `npm run dev`.
Open `http://localhost:5173`; the page should show **Starter API is running**.
API health: `http://localhost:5080/health`.
{'Optional worker: `dotnet run --project src/worker/Worker.csproj`.' if include_worker else ''}

Build: `dotnet build src/api/Api.csproj` and, from `src/web`, `npm run build` after installing dependencies.
Use a local secret store or ignored `.env` for credentials. Never commit real keys.
""")
    print(f"Created {root} ({args.type}, database={args.database}, worker={include_worker})")


if __name__ == "__main__":
    main()
