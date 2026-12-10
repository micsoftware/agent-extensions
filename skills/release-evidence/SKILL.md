---
name: release-evidence
description: "Verify the evidence chain for a release or deployment: intended source, build, CI, artifact, running version, and acceptance results. Use for release readiness, post-deployment verification, or release handoff; do not invoke for an ordinary local code edit."
license: MIT
---

# Release evidence

Read the project's release runbook, target environment, authorization, and current Git state. Identify the intended commit or tag and the exact release boundary before checking artifacts. Use project-approved commands and read-only sources first.

Verify the chain that applies to this release:

- **Source and checks:** intended commit/tag, clean or explained working tree, required tests and builds, and CI results tied to that commit.
- **Artifact:** package or image identity, version and digest/hash, provenance from the intended build, and retained rollback artifact when the project requires one.
- **Runtime:** deployed version or served-file identity, health and key journeys in the target environment, and any required data/configuration preservation evidence.
- **Acceptance:** name the actor and environment for each observation. Keep synthetic tests, agent-run live checks, and user-reported acceptance distinct. State what remains untested.

For each link, record the identifier, evidence location, and **passed**, **failed**, **blocked**, or **untested** status. A healthy endpoint does not prove the intended artifact is running; a successful build does not prove deployment. Stop short of a release-ready claim when a required link is missing or contradictory. Preserve the original discrepancy and follow the project's rollback or recovery runbook rather than silently correcting evidence.

Publishing, tagging, merging, deploying, data migration, and rollback are separate actions. Perform them only when authorized for this task. End with a concise release decision: ready, not ready, or evidence incomplete, plus the exact remaining gate.
