# Career Profile Builder

Evidence-bounded career profiles and resume specifications, implemented as an Agent Skill and a Python CLI.

The stages are `inspect → extract → ledger → profile → resume → render → validate`.
Claims carry evidence references; participation, responsibility and authorship remain distinct.
This repository contains implementation, schemas, templates and synthetic examples, not a personal resume or career database.

## Run

Python 3.10+ is recommended. The CLI uses the standard library.

```sh
python scripts/career_profile.py --help
python -m pip install jsonschema
python tests/test_pipeline.py /path/to/temporary-test-results
```

The test suite uses `jsonschema` to check the schemas. Test artifacts may contain local paths: keep them outside the repository.
The secret-exclusion test creates only dummy `.env` and cache fixtures in a temporary directory.
Read `SKILL.md` and `references/` for the workflow and evidence policy. Source inputs are read-only.
