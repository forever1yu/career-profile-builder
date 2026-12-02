# Privacy Policy

Default: `READ_ONLY_SOURCE_ANALYSIS = YES`.

## Never ingest or copy

- `.env`, `.env.*`, `*.key`, `*.pem`, `credentials*`, `secrets*`, `token*`, `auth*`, `private_key*`
- `node_modules/`, `.venv/`, `venv/`, `__pycache__/`
- `.git/objects/` and `.git` internals
- large generated outputs and binary caches

## Rules

- Do not copy an entire repository into the career profile. Store concise extracted facts, a source reference, an optional file hash, and a line/range or commit reference where practical.
- Do not expose private absolute paths in public-facing resume output.
- Prefer source-relative paths and `privacy_class` labels in the manifest.
