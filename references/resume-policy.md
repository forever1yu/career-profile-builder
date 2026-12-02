# Resume Policy

Resume content is separated from visual templates.

## Resume spec concepts

- `target_role` — the role this resume targets.
- `target_job_description` — optional source JD.
- `selected_projects` — chosen project entries with `evidence_refs`.
- `selected_skills` — chosen skills (role-relevant subset).
- `summary` — short profile summary.
- `experience_bullets` — role bullets, each with `evidence_refs`.
- `project_bullets` — project bullets, each with `evidence_refs`, `claim_strength`, and provenance.
- `achievement_bullets` — metric / responsibility / leadership bullets with `evidence_refs`.
- `keyword_alignment` — mapping of JD keywords to profile evidence.
- `template_id` — rendering template.
- `output_format` — Markdown in V1.1.

## Claim-strength wording

Each project bullet carries a `claim_strength` (`EXPOSURE` / `CONTRIBUTION` /
`RESPONSIBILITY` / `LEADERSHIP`) and selects the strongest defensible verb for that
class. User-confirmed responsibility or leadership is admissible but remains tagged
`USER_CONFIRMED`; it is never presented as independently verified authorship.

## Master vs targeted

- `MASTER_CAREER_PROFILE` keeps broad, cumulative capability (`HIGH BREADTH`).
- `TARGETED_RESUME` selects the strongest relevant subset for the target role
  (`HIGH ROLE RELEVANCE`).

The master profile is never mutated by targeting; targeting only filters which
skills/projects appear in a given resume spec.

## Evidence-bounded bullets

Each substantive bullet carries `evidence_refs` and a `claim_class`. Unsupported
claims are excluded by default and reported separately.
