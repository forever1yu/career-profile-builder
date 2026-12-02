# Evidence Policy

Every non-trivial resume claim must be traceable to one or more evidence references.

## Core policy

`MAXIMIZE_DEMONSTRATED_CAPABILITY_WITHIN_STRONGEST_DEFENSIBLE_EVIDENCE_BOUNDARY`

Select the strongest wording the evidence actually supports. Do not default to the
weakest wording, and do not cross into unsupported ownership, leadership, causality,
or metrics.

## Verification states

- `VERIFIED` — fact confirmed directly from a source (file, doc, commit, or user).
- `USER_CONFIRMED` — fact supplied or confirmed by the user.
- `PARTIAL` — partially supported; must not enter final output without user confirmation.
- `UNVERIFIED` — not yet confirmed.
- `CONFLICT` — evidence disagrees; block and resolve before use.

## Claim classes

- `FACT` — directly observable from the source.
- `DERIVED_FACT` — computed from facts (e.g., union of detected technologies).
- `USER_CONFIRMED_CLAIM` — user-stated; admissible but never relabelled as source-verified.
- `INFERENCE` — reasoned but not directly evidenced; keep out of final output by default.
- `UNSUPPORTED_CLAIM` — not evidenced; exclude from final output by default.

Final resume output may use only `FACT`, `DERIVED_FACT`, `USER_CONFIRMED_CLAIM`.

## Five-dimensional evidence model

A single coarse `CONTRIBUTION_STATUS` is replaced by five separate dimensions:

- `authorship_status`: `VERIFIED_DIRECT` / `PARTIAL` / `NOT_VERIFIED` / `NOT_APPLICABLE`.
- `responsibility_status`: `VERIFIED_OWNER` / `VERIFIED_CONTRIBUTOR` /
  `USER_CONFIRMED_OWNER` / `USER_CONFIRMED_CONTRIBUTOR` / `PARTIAL` / `UNKNOWN`.
- `project_participation_status`: `VERIFIED` / `USER_CONFIRMED` / `PARTIAL` / `UNKNOWN`.
- `capability_evidence_status`: `STRONG` / `MODERATE` / `WEAK` / `UNSUPPORTED`.
- `user_confirmation_status`: `CONFIRMED` / `NOT_CONFIRMED` / `NOT_REQUIRED`.

These dimensions are recorded on each evidence entry and rolled up per project.

## Claim-strength ladder

- `EXPOSURE` — worked with, supported, assisted, participated in.
- `CONTRIBUTION` — developed, implemented, evaluated, tested, analysed, integrated.
- `RESPONSIBILITY` — designed, built, owned, defined, established, drove.
- `LEADERSHIP` — led, coordinated, directed, mentored, managed.

The ladder is a semantic strength class, not a closed verb list. The pipeline picks
the strongest class supported by the evidence combination and selects a representative
verb from that class.

## Evidence combination rules

A claim may be supported by:

- **Direct repository evidence**: authored commits/files where reliably attributable,
  implementation artifacts, tests, reports, experiment outputs.
- **Responsibility evidence**: task allocation, project docs, presentation ownership,
  assignment responsibility, decision logs, model ownership, user responsibility statements.
- **Participation evidence**: team membership, project files, reports, meetings, validated context.
- **User-confirmed evidence**: explicit first-person confirmation, stored with
  `USER_CONFIRMED` provenance and never upgraded to file-verified evidence.
- **Derived capability evidence**: capability inferred from multiple verified facts;
  the inference must be explainable, with no metric or ownership inflation.

## Team project policy

Do **not** infer: `file exists in team repo => user personally authored it`.

Do allow, with support:

```
team participation
+ confirmed responsibility
+ capability evidence
+ user confirmation where necessary
=> strong personal resume wording
```

- Team result, sole causality not proven: "Contributed to a system that achieved X".
- User owned the component: "Designed and validated the X component within a team project".
- User led the work and it is supported: "Led the design and validation of X".

Do not force "participated in" when stronger support exists.

## Quantitative claim policy

No invented numbers. A quantitative claim may enter only when:

- `Q1` source-evidenced metric;
- `Q2` reproducibly derived metric from verified source data;
- `Q3` user-confirmed metric with provenance and no contradictory evidence.

For `Q3`: keep `USER_CONFIRMED` provenance, never label it `VERIFIED_BY_SOURCE`.
A team-level metric must be worded to avoid a sole-causality claim.

## Blocked unsupported claims

Do not invent: percentages, performance improvements, user counts, dataset sizes,
rankings, revenue, time savings, accuracy claims, or "led / owned / architected /
deployed / production" claims without evidence. Unsupported claims are excluded
from final output by default.
