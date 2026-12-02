# Career Profile Builder

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An Agent Skill and local Python CLI for evidence-bounded career profiles and resume specifications.
The pipeline separates project evidence, individual contribution, the master profile and visual templates:

`inspect → extract → ledger → profile → resume → render → validate`

Claims carry evidence references. Finding a file in a team repository does not prove personal authorship.
The CLI uses deterministic rules and templates; it does not call an LLM API or automatically verify your achievements.

## Requirements

- Python 3.10+ for the CLI; no third-party runtime dependencies.
- `jsonschema` from `requirements-dev.txt` for schema checks in the test suite.
- The tested workflow uses local project directories. Native PDF/Word extraction and cloud adapters are not included.

## Try the synthetic example

From the repository root, run these commands one at a time. `../career-profile-demo` is an output directory outside the checkout:

```sh
python scripts/career_profile.py inspect --manifest examples/demo-manifest.json --out ../career-profile-demo/inventory.json
python scripts/career_profile.py extract --manifest examples/demo-manifest.json --inventory ../career-profile-demo/inventory.json --out ../career-profile-demo/evidence.json
python scripts/career_profile.py ledger --entries ../career-profile-demo/evidence.json --out ../career-profile-demo/ledger.json
python scripts/career_profile.py profile --ledger ../career-profile-demo/ledger.json --out ../career-profile-demo/profile.json
python scripts/career_profile.py resume --profile ../career-profile-demo/profile.json --role "AI/ML Engineer" --template ats-basic --out ../career-profile-demo/resume-spec.json
python scripts/career_profile.py validate --spec ../career-profile-demo/resume-spec.json --ledger ../career-profile-demo/ledger.json --out ../career-profile-demo/validation.json
python scripts/career_profile.py render --spec ../career-profile-demo/resume-spec.json --template-dir assets/templates/ats-basic --out ../career-profile-demo/resume.md
```

Read and verify the resulting profile and resume before using them. They are examples, not a real person's record.
For a real project, copy and edit the manifest outside the checkout, explicitly authorize its source directory and keep output private.

## Tests

```sh
python -m pip install -r requirements-dev.txt
python tests/test_pipeline.py ../career-profile-test-results
```

Tests create dummy `.env`/`.env.*` and cache files in a temporary synthetic fixture. No real environment files are included.
See `SKILL.md`, `references/` and `VALIDATION.md` for the evidence model, workflow and validation limits.

## Privacy and limitations

Inputs are read-only. `.env`, `.env.*` and other sensitive filename patterns are excluded, but this is not a general secret detector or a sandbox.
Generated inventory/profile files can contain personal details and local paths. Keep them outside Git and review shared output.
The tool does not prove ownership or guarantee that every unsupported claim will be detected; human review is required.

## License

MIT — see [LICENSE](LICENSE), [NOTICE.md](NOTICE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
