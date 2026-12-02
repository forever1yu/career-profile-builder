# Master Career Profile

Long-lived canonical user profile. Sections:

- `identity` — display fields (name, preferred name, contact, links).
- `education` — degrees, institutions, years.
- `technical_skills` — languages, frameworks, tools (canonical vocabulary).
- `domain_skills` — subject-matter skills.
- `projects` — one entry per source, each with `evidence_refs`, `skills`, and the
  rolled-up evidence dimensions (`claim_strength`, `authorship_status`,
  `responsibility_status`, `project_participation_status`,
  `capability_evidence_status`, `user_confirmation_status`).
- `experience` — roles and organizations.
- `achievements` — evidenced accomplishments (metrics, responsibility, leadership).
- `evidence_refs` — global list mapping to the evidence ledger.
- `preferences` — resume preferences (page limit, bullet style, excluded projects).
- `profile_version` — monotonic version for deterministic updates.

The master profile maximizes breadth; a targeted resume later filters for role
relevance without mutating the master profile.

Do not store unnecessary secrets or raw private project contents. See
`schemas/career_profile.schema.json`.
