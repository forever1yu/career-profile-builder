# Workflow

Each operating mode is a bounded, recoverable step. Never combine "decide" and "mutate" into an unrestricted run.

## ANALYZE_PROJECT

1. Confirm the project path is user-authorized and the analysis is read-only.
2. Create a `source_manifest` entry (`source_type=git_project`) with `read_scope` and `exclude_patterns`.
3. Run `career_profile.py inspect` to build a filtered file inventory (exclusions applied).
4. Run `career_profile.py extract` to produce evidence candidates, marking unsupported metrics `UNSUPPORTED_CLAIM` / `UNVERIFIED`.
5. Emit an evidence report. Do not modify the source project.

## UPDATE_PROFILE

1. Load the existing master profile (if any).
2. Merge evidence entries keyed by `evidence_id`; re-running the same verified evidence must not create duplicates (idempotent upsert).
3. Only `FACT` / `DERIVED_FACT` / `USER_CONFIRMED_CLAIM` entries update profile facts; `UNSUPPORTED_CLAIM` is quarantined to a review list.
4. Bump `profile_version` and write the updated profile.

## GENERATE_RESUME

1. Load the master profile.
2. Optionally load a target job description.
3. Run `career_profile.py resume` to select projects/skills and compose the resume spec; every bullet carries `evidence_refs`.
4. Run `career_profile.py validate` to confirm every substantive bullet resolves to supported evidence.
5. Run `career_profile.py render` with a chosen template. Content does not change when the template changes.

## AUDIT_RESUME

1. Load the resume spec and the evidence ledger.
2. Run `career_profile.py validate` with `--strict`.
3. Report each unsupported or evidence-less bullet and a "needs user confirmation" list.
