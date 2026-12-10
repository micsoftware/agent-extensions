# Agent workflow starter

Start with a deterministic workflow boundary: input schema, job ID, state transitions, result schema, error handling, and a trace or log that links them. The first journey may use a deterministic placeholder step so the orchestration can be tested without paid credentials. Label it as synthetic; it is not model or provider verification.

Use a model or orchestration framework only when the intended workflow benefits from it. When selecting LangChain, LangGraph, or Deep Agents, read the installed ecosystem-primer and relevant framework skills before generating code, and verify current official APIs. Treat tool permissions, external writes, human approval, retry limits, and secrets as explicit design decisions. Do not grant an agent unrestricted filesystem, browser, cloud, or network actions by default.

For durable jobs, define the queue and persistence contract, idempotency key, retry policy, dead-letter handling, cancellation, and retention before claiming production readiness. A local in-memory worker is a starter only.
