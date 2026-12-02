# Source Adapters

V1 source types are intentionally narrow:

- `git_project` — a local code/project directory, read-only.
- `document_or_resume` — an existing resume or document.
- `manual_fact` — user-supplied fact.
- `job_description` — a target job description.

No cloud connectors or external accounts in V1. Each adapter produces a `source_manifest` entry and, for file sources, a filtered inventory plus evidence candidates. Future adapters (LinkedIn, GitHub profile, portfolio) plug into the same `source_manifest` / evidence interface.
