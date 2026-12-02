---
name: career-profile-builder
description: Build and maintain an evidence-bounded career profile and targeted resumes from personal projects, documents, existing resumes, and manual facts. Extracts project evidence into a traceable ledger, merges a canonical master career profile, and composes template-separated resumes where every substantive claim is backed by an evidence reference and selects the strongest defensible wording. Use when creating, updating, or auditing a personal career profile or resume with verifiable evidence; do not use for one-off generic resume writing without an evidence ledger.
metadata:
  short-description: Evidence-bounded career profile and resume builder
  version: 1.1.0
---

# Career Profile Builder

Build and maintain an evidence-bounded, long-lived career profile and job-targeted resumes. This is a pipeline, not a one-shot generator:

```
Project / Documents / Existing Resume / Manual Facts
  -> Evidence Extraction
  -> Evidence Ledger
  -> Master Career Profile
  -> Job-targeted Resume Spec
  -> Template Rendering
```

Core rule (hard): **every substantive resume claim must carry one or more `evidence_refs`.** Do not invent metrics, percentages, rankings, user counts, or ownership claims.

## Core policy (V1.1)

`MAXIMIZE_DEMONSTRATED_CAPABILITY_WITHIN_STRONGEST_DEFENSIBLE_EVIDENCE_BOUNDARY`

Select the strongest wording the evidence supports. Do not default to the weakest wording, and do not cross into unsupported ownership, leadership, causality, or metrics.

## Operating Modes

1. `ANALYZE_PROJECT` — inspect an authorized project (read-only) and emit evidence candidates plus a verification report.
2. `UPDATE_PROFILE` — merge verified evidence into the master career profile.
3. `GENERATE_RESUME` — compose a resume spec from the profile plus an optional target job description, then render it through a template.
4. `AUDIT_RESUME` — audit a resume spec or rendered resume for claim-to-evidence coverage and unsupported claims.

## Ordered Workflow

1. Confirm the source is authorized and read-only (see `references/privacy-policy.md`).
2. Build a `source_manifest` for the inputs (see `references/source-adapters.md`).
3. Run `scripts/career_profile.py` stages: `inspect` -> `extract` -> `ledger` -> `profile` -> `resume` -> `render`.
4. `validate` the resume spec before rendering.
5. Present the evidence ledger and resume spec to the user for confirmation before treating anything as final.

## Evidence model (V1.1)

The single coarse `CONTRIBUTION_STATUS` is replaced by five dimensions, recorded per evidence entry and rolled up per project:

- `authorship_status` — `VERIFIED_DIRECT` / `PARTIAL` / `NOT_VERIFIED` / `NOT_APPLICABLE`.
- `responsibility_status` — `VERIFIED_OWNER` / `VERIFIED_CONTRIBUTOR` / `USER_CONFIRMED_OWNER` / `USER_CONFIRMED_CONTRIBUTOR` / `PARTIAL` / `UNKNOWN`.
- `project_participation_status` — `VERIFIED` / `USER_CONFIRMED` / `PARTIAL` / `UNKNOWN`.
- `capability_evidence_status` — `STRONG` / `MODERATE` / `WEAK` / `UNSUPPORTED`.
- `user_confirmation_status` — `CONFIRMED` / `NOT_CONFIRMED` / `NOT_REQUIRED`.

## Claim-strength ladder (V1.1)

- `EXPOSURE` — worked with, supported, assisted, participated in.
- `CONTRIBUTION` — developed, implemented, evaluated, tested, analysed, integrated.
- `RESPONSIBILITY` — designed, built, owned, defined, established, drove.
- `LEADERSHIP` — led, coordinated, directed, mentored, managed.

The ladder is semantic, not a closed vocabulary. The pipeline picks the strongest
class the evidence supports (see `references/evidence-policy.md`) and selects a
representative verb from that class. User-confirmed responsibility or leadership is
admissible but stays tagged `USER_CONFIRMED`; it is never presented as independently
verified authorship.

## Evidence Policy

Evidence and claims are classified and only the supported classes may enter final resume output. See `references/evidence-policy.md` for the full policy. Summary:

- Verification states: `VERIFIED`, `USER_CONFIRMED`, `PARTIAL`, `UNVERIFIED`, `CONFLICT`.
- Claim classes: `FACT`, `DERIVED_FACT`, `USER_CONFIRMED_CLAIM`, `INFERENCE`, `UNSUPPORTED_CLAIM`.
- Final resume output may use only `FACT`, `DERIVED_FACT`, `USER_CONFIRMED_CLAIM`; `UNSUPPORTED_CLAIM` is excluded by default.
- Team projects are never mapped `file exists => personally authored`; strong wording requires participation + responsibility/capability evidence (+ user confirmation where necessary).

## Privacy Constraints

Sources are analyzed read-only. Never read or copy secrets (`.env`, keys, tokens, credentials), dependency caches, or `.git/objects`. Never copy an entire repository into the profile. Never expose private absolute paths in public-facing output. See `references/privacy-policy.md`.

## Template Separation

Resume content (the spec) is independent of visual templates. V1.1 ships `ats-basic` and `graduate-basic`; rendering is Markdown-only and validated locally. See `references/template-contract.md`.

## STOP Conditions

STOP and do not proceed if: a source is not explicitly authorized; the evidence model cannot distinguish verified vs unsupported claims; a source project would be modified; secrets would be ingested; a claim cannot be evidenced and must be omitted; or the user has not confirmed profile/resume output. Do not install globally and do not auto-proceed beyond the current authorized step.

## References

- `references/workflow.md` — detailed per-mode workflow.
- `references/evidence-policy.md` — dimensions, claim-strength ladder, team/quantitative policy.
- `references/privacy-policy.md` — exclusion patterns and read-only rules.
- `references/profile-schema.md` — master career profile sections.
- `references/resume-policy.md` — resume spec, wording selection, master vs targeted.
- `references/source-adapters.md` — supported source types and adapter interface.
- `references/template-contract.md` — template and rendering contract.

## Scripts

- `scripts/career_profile.py` — the pipeline CLI (stdlib-only). Run with `--help` for subcommands.
- `tests/test_pipeline.py` — local structural and behavior tests.
