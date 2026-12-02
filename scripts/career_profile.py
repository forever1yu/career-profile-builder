#!/usr/bin/env python3
"""career-profile-builder pipeline (stdlib-only).

Evidence-bounded pipeline:
  inspect -> extract -> ledger -> profile -> resume -> render  (+ validate)

V1.1 policy ("evidence strength & capability model") replaces the single coarse
CONTRIBUTION_STATUS with five dimensions -- authorship, responsibility,
participation, capability, user confirmation -- plus a claim-strength ladder
that selects the strongest defensible resume wording. It never invents numbers,
ownership, leadership, or sole-author claims.

Run `python career_profile.py --help` or a subcommand with `--help`.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION = "1.1.1"

DEFAULT_EXCLUDES = [
    ".env",
    ".env.*",
    "*.key",
    "*.pem",
    "credentials*",
    "secrets*",
    "token*",
    "auth*",
    "private_key*",
    "*.pyc",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".git",
]

DIR_EXCLUDES = {"node_modules", ".venv", "venv", "__pycache__", ".git"}

TEXT_EXTS = {
    ".md", ".txt", ".py", ".js", ".ts", ".tsx", ".jsx", ".toml",
    ".json", ".yaml", ".yml", ".ipynb", ".rst", ".html", ".css",
    ".cfg", ".ini", ".java", ".c", ".h", ".cpp", ".hpp", ".go",
    ".rs", ".rb", ".php", ".sql", ".sh",
}

MAX_READ_BYTES = 256 * 1024  # 256 KiB per file

STRENGTH_VALUES = ("EXPOSURE", "CONTRIBUTION", "RESPONSIBILITY", "LEADERSHIP")
STRENGTH_RANK = {"EXPOSURE": 0, "CONTRIBUTION": 1, "RESPONSIBILITY": 2, "LEADERSHIP": 3}

STRENGTH_VERBS = {
    "EXPOSURE": ["Worked on", "Participated in", "Supported", "Assisted with"],
    "CONTRIBUTION": ["Developed", "Contributed to", "Implemented", "Evaluated", "Tested", "Integrated"],
    "RESPONSIBILITY": ["Designed", "Built", "Owned", "Defined", "Established", "Drove"],
    "LEADERSHIP": ["Led", "Coordinated", "Directed", "Mentored", "Managed"],
}

AUTHORSHIP_VALUES = ("VERIFIED_DIRECT", "PARTIAL", "NOT_VERIFIED", "NOT_APPLICABLE")
RESPONSIBILITY_VALUES = (
    "VERIFIED_OWNER",
    "VERIFIED_CONTRIBUTOR",
    "USER_CONFIRMED_OWNER",
    "USER_CONFIRMED_CONTRIBUTOR",
    "PARTIAL",
    "UNKNOWN",
)
PARTICIPATION_VALUES = ("VERIFIED", "USER_CONFIRMED", "PARTIAL", "UNKNOWN")
CAPABILITY_VALUES = ("STRONG", "MODERATE", "WEAK", "UNSUPPORTED")
USER_CONFIRMATION_VALUES = ("CONFIRMED", "NOT_CONFIRMED", "NOT_REQUIRED")

AUTHORSHIP_RANK = {"NOT_APPLICABLE": -1, "NOT_VERIFIED": 0, "PARTIAL": 1, "VERIFIED_DIRECT": 2}
RESPONSIBILITY_RANK = {
    "UNKNOWN": -1,
    "PARTIAL": 0,
    "USER_CONFIRMED_CONTRIBUTOR": 1,
    "VERIFIED_CONTRIBUTOR": 1,
    "USER_CONFIRMED_OWNER": 2,
    "VERIFIED_OWNER": 3,
}
PARTICIPATION_RANK = {"UNKNOWN": -1, "PARTIAL": 0, "USER_CONFIRMED": 1, "VERIFIED": 2}
CAPABILITY_RANK = {"UNSUPPORTED": 0, "WEAK": 1, "MODERATE": 2, "STRONG": 3}

TECH_KEYWORDS = [
    "python", "pytorch", "tensorflow", "numpy", "pandas", "scikit-learn",
    "sklearn", "javascript", "typescript", "react", "fastapi",
    "flask", "django", "sql", "postgresql", "mysql", "sqlite", "docker",
    "kubernetes", "git", "aws", "gcp", "azure", "spark", "hadoop",
    "java", "c++", "c#", "rust", "llm", "transformer", "piglet",
]

CANONICAL_TECH = {
    "sklearn": "scikit-learn",
    "scikit-learn": "scikit-learn",
}

AMBIGUOUS_TECH = {
    "go": {
        "canonical": "Go",
        "markers": [
            "golang", "go.mod", "go.sum", "go build", "go run",
            "package main", "func main", 'import ("',
        ],
    },
    "node": {
        "canonical": "Node.js",
        "markers": [
            "node.js", "nodejs", "npm", "package.json", "module.exports",
            "require(", "express", "next.js", "v8",
        ],
    },
}

UNSUPPORTED_PATTERNS = [
    (re.compile(r"\b\d+(?:\.\d+)?\s*%"), "percentage"),
    (re.compile(r"\b(?:improved|increased|reduced|decreased|accelerated|boosted|saved)\b[^\n]{0,80}\b\d"), "performance_change"),
    (re.compile(r"\b(?:users|customers|requests|rows|records|transactions)\b[^\n]{0,40}\b\d"), "count"),
    (re.compile(r"\b(?:accuracy|precision|recall|f1|score|ndcg)\b[^\n]{0,40}\b\d"), "metric"),
    (re.compile(r"\b(?:revenue|cost|savings|roi)\b[^\n]{0,40}\b\d"), "money"),
]

ROLE_SKILL_SETS = {
    "ai": {"python", "pytorch", "tensorflow", "scikit-learn", "numpy", "pandas", "llm", "transformer", "spark", "fastapi"},
    "ml": {"python", "pytorch", "tensorflow", "scikit-learn", "numpy", "pandas", "llm", "transformer", "spark"},
    "machine learning": {"python", "pytorch", "tensorflow", "scikit-learn", "numpy", "pandas", "llm", "transformer", "spark"},
    "data": {"python", "pandas", "numpy", "scikit-learn", "sql", "postgresql", "mysql", "spark", "sqlite"},
    "software": {"python", "javascript", "typescript", "react", "node", "docker", "git", "java", "c++", "go", "rust", "fastapi", "flask", "django", "postgresql", "sql", "sqlite"},
    "frontend": {"javascript", "typescript", "react", "html", "css"},
    "backend": {"python", "java", "go", "rust", "fastapi", "flask", "django", "postgresql", "sql", "docker"},
    "fullstack": {"python", "javascript", "typescript", "react", "docker", "postgresql", "fastapi", "flask", "django"},
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _save(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(rel: str) -> str:
    return rel.replace("\\", "/")


def should_exclude(relpath: str, patterns) -> bool:
    rel = _rel(relpath)
    parts = [p for p in rel.split("/") if p]
    for part in parts:
        if part in DIR_EXCLUDES:
            return True
        if any(fnmatch.fnmatch(part, pat) or fnmatch.fnmatch(rel, pat) for pat in patterns):
            return True
    base = parts[-1] if parts else ""
    if any(fnmatch.fnmatch(base, pat) for pat in patterns):
        return True
    return False


def _patterns(source: dict) -> list:
    return list(DEFAULT_EXCLUDES) + list(source.get("exclude_patterns", []))


def _inventory(source: dict) -> dict:
    root = Path(source["path"]).resolve()
    patterns = _patterns(source)
    read_scope = source.get("read_scope") or []
    files, excluded, out_of_scope = [], [], []
    for path in sorted(root.rglob("*")):
        if path.is_file():
            rel = _rel(str(path.relative_to(root)))
            if read_scope and not any(fnmatch.fnmatch(rel, s) for s in read_scope):
                out_of_scope.append(rel)
                continue
            if should_exclude(rel, patterns):
                excluded.append(rel)
                continue
            size = path.stat().st_size
            entry = {"rel_path": rel, "size": size}
            if size <= 1024 * 1024:
                entry["sha256"] = _sha256(path)
            files.append(entry)
    return {
        "source_id": source["source_id"],
        "project_name": source.get("project_name") or root.name,
        "root": str(root),
        "files": files,
        "excluded_files": excluded,
        "out_of_scope_files": out_of_scope,
        "file_count": len(files),
        "excluded_count": len(excluded),
        "out_of_scope_count": len(out_of_scope),
    }


def _read_text(root: Path, rel: str) -> str:
    path = root / rel
    try:
        data = path.read_bytes()[:MAX_READ_BYTES]
        return data.decode("utf-8", errors="replace")
    except OSError:
        return ""
def _detect_unsupported(text: str, rel: str) -> list:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or len(line) > 300:
            continue
        for pattern, kind in UNSUPPORTED_PATTERNS:
            if pattern.search(line):
                out.append({"fact": line[:200], "kind": kind, "path": rel})
                break
    return out


def _word_in(text: str, word: str) -> bool:
    return re.search(r"\b" + re.escape(word) + r"\b", text) is not None


def _detect_tech(text: str) -> set:
    lower = text.lower()
    found = set()
    for k in TECH_KEYWORDS:
        if _word_in(lower, k):
            found.add(CANONICAL_TECH.get(k, k))
    for amb, cfg in AMBIGUOUS_TECH.items():
        if _word_in(lower, amb) and any(marker in lower for marker in cfg["markers"]):
            found.add(cfg["canonical"])
    return found


def _evidence_id(source_id: str, fact: str) -> str:
    h = hashlib.sha1(f"{source_id}\u0000{fact}".encode("utf-8")).hexdigest()[:16]
    return f"ev-{h}"


def _best(values, rank: dict):
    if not values:
        return "UNKNOWN"
    return max(values, key=lambda v: rank.get(v, -1))


def _source_dimensions(source: dict) -> dict:
    user_confirmed = bool(source.get("user_confirmed", False))

    participation = source.get("participation")
    if participation not in PARTICIPATION_VALUES:
        participation = "USER_CONFIRMED" if user_confirmed else "UNKNOWN"

    responsibility = source.get("responsibility") or {}
    if isinstance(responsibility, str):
        responsibility = {"status": responsibility}
    responsibility = responsibility if isinstance(responsibility, dict) else {}
    resp_status = responsibility.get("status", "UNKNOWN")
    if resp_status not in RESPONSIBILITY_VALUES:
        resp_status = "UNKNOWN"

    authorship = source.get("authorship")
    if authorship not in AUTHORSHIP_VALUES:
        authorship = "NOT_VERIFIED"

    return {
        "authorship_status": authorship,
        "responsibility_status": resp_status,
        "project_participation_status": participation,
        "capability_evidence_status": "UNSUPPORTED",
        "user_confirmation_status": "NOT_REQUIRED",
        "leadership": bool(source.get("leadership", False)),
        "responsibility_statement": responsibility.get("statement", ""),
    }


def _dim_fields(dims: dict, **overrides) -> dict:
    d = dict(dims)
    d.update(overrides)
    return {
        "authorship_status": d["authorship_status"],
        "responsibility_status": d["responsibility_status"],
        "project_participation_status": d["project_participation_status"],
        "capability_evidence_status": d["capability_evidence_status"],
        "user_confirmation_status": d["user_confirmation_status"],
        "claim_strength": d.get("claim_strength", "EXPOSURE"),
    }
def _extract_source(source: dict, inventory: dict) -> list:
    root = Path(source["path"]).resolve()
    source_id = source["source_id"]
    dims = _source_dimensions(source)
    participation = dims["project_participation_status"]
    entries = []

    readmes = [f for f in inventory["files"] if f["rel_path"].lower().startswith("readme")]
    purpose = None
    if readmes:
        rel = readmes[0]["rel_path"]
        text = _read_text(root, rel)
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        heading = next((l.lstrip("# ").strip() for l in lines if l.startswith("#")), source.get("project_name", ""))
        body = next((l for l in lines if not l.startswith("#") and len(l) > 10), "")
        purpose = f"{heading}. {body}".strip()
        entries.append({
            "evidence_id": _evidence_id(source_id, f"purpose:{purpose}"),
            "source_id": source_id,
            "source_path": rel,
            "evidence_type": "project_purpose",
            "extracted_fact": purpose,
            "confidence": "high",
            "verification_status": "VERIFIED",
            "claim_class": "FACT",
            "provenance": rel,
            "notes": "Project purpose is a FACT about the project; it does not establish personal authorship.",
            **_dim_fields(dims, authorship_status="NOT_APPLICABLE", capability_evidence_status="WEAK", user_confirmation_status="NOT_REQUIRED", claim_strength="EXPOSURE"),
        })

    for f in inventory["files"]:
        if f["rel_path"].lower().endswith(tuple(TEXT_EXTS)):
            entries.append({
                "evidence_id": _evidence_id(source_id, f"file:{f['rel_path']}"),
                "source_id": source_id,
                "source_path": f["rel_path"],
                "evidence_type": "file_present",
                "extracted_fact": f"File present: {f['rel_path']}",
                "confidence": "high",
                "verification_status": "VERIFIED",
                "claim_class": "FACT",
                "provenance": f["rel_path"] + (f" (sha256 {f['sha256'][:12]})" if "sha256" in f else ""),
                "notes": "File existence is a FACT; personal authorship is NOT inferred from team-repo presence.",
                **_dim_fields(dims, authorship_status="NOT_VERIFIED", capability_evidence_status="WEAK", user_confirmation_status="NOT_REQUIRED", claim_strength="EXPOSURE"),
            })

    tech = set()
    for f in inventory["files"]:
        if f["rel_path"].lower().endswith(tuple(TEXT_EXTS)):
            tech |= _detect_tech(_read_text(root, f["rel_path"]))
    tech_strength = "CONTRIBUTION" if participation in ("VERIFIED", "USER_CONFIRMED") else "EXPOSURE"
    for t in sorted(tech):
        entries.append({
            "evidence_id": _evidence_id(source_id, f"tech:{t}"),
            "source_id": source_id,
            "source_path": None,
            "evidence_type": "technology",
            "extracted_fact": t,
            "confidence": "high",
            "verification_status": "VERIFIED",
            "claim_class": "DERIVED_FACT",
            "provenance": "detected across allowed text files",
            "notes": "Technology detection is context-aware (canonical vocabulary, no 'go'/'node' false positives).",
            **_dim_fields(dims, authorship_status="NOT_VERIFIED", capability_evidence_status="STRONG", user_confirmation_status="NOT_REQUIRED", claim_strength=tech_strength),
        })

    for f in inventory["files"]:
        if f["rel_path"].lower().endswith(tuple(TEXT_EXTS)):
            text = _read_text(root, f["rel_path"])
            for hit in _detect_unsupported(text, f["rel_path"]):
                fact = f"[{hit['kind']}] {hit['fact']}"
                entries.append({
                    "evidence_id": _evidence_id(source_id, f"unsupported:{fact}"),
                    "source_id": source_id,
                    "source_path": hit["path"],
                    "evidence_type": "claim",
                    "extracted_fact": fact,
                    "confidence": "low",
                    "verification_status": "UNVERIFIED",
                    "claim_class": "UNSUPPORTED_CLAIM",
                    "provenance": hit["path"],
                    "notes": "Unsupported metric/quantifier without source evidence or user confirmation; excluded from final resume output by default.",
                    **_dim_fields(dims, capability_evidence_status="UNSUPPORTED", user_confirmation_status="NOT_CONFIRMED", claim_strength="EXPOSURE"),
                })

    statement = dims["responsibility_statement"]
    resp_status = dims["responsibility_status"]
    if statement:
        is_user = resp_status.startswith("USER_CONFIRMED")
        entries.append({
            "evidence_id": _evidence_id(source_id, f"responsibility:{statement}"),
            "source_id": source_id,
            "source_path": None,
            "evidence_type": "responsibility",
            "extracted_fact": statement,
            "confidence": "medium",
            "verification_status": "USER_CONFIRMED" if is_user else "VERIFIED",
            "claim_class": "USER_CONFIRMED_CLAIM" if is_user else "FACT",
            "provenance": "USER_CONFIRMED" if is_user else "source-verified",
            "notes": "User-confirmed responsibility is admissible but is NOT upgraded to independently verified authorship.",
            **_dim_fields(dims, capability_evidence_status="STRONG", user_confirmation_status=("CONFIRMED" if is_user else "NOT_REQUIRED"), claim_strength=("RESPONSIBILITY" if resp_status.endswith("OWNER") else "CONTRIBUTION")),
        })

    if dims["leadership"]:
        is_user = resp_status.startswith("USER_CONFIRMED")
        entries.append({
            "evidence_id": _evidence_id(source_id, "leadership"),
            "source_id": source_id,
            "source_path": None,
            "evidence_type": "leadership",
            "extracted_fact": "the design and validation of this work",
            "confidence": "medium",
            "verification_status": "USER_CONFIRMED" if is_user else "VERIFIED",
            "claim_class": "USER_CONFIRMED_CLAIM" if is_user else "FACT",
            "provenance": "USER_CONFIRMED" if is_user else "source-verified",
            "notes": "Leadership wording is allowed only with provenance; leadership is never invented.",
            **_dim_fields(dims, capability_evidence_status="STRONG", user_confirmation_status=("CONFIRMED" if is_user else "NOT_REQUIRED"), claim_strength="LEADERSHIP"),
        })

    for m in (source.get("metrics") or []):
        if not isinstance(m, dict):
            continue
        statement_m = (m.get("statement") or "").strip()
        if not statement_m:
            continue
        kind = m.get("evidence_class", "user_confirmed")
        team_level = bool(m.get("team_level", False))
        if kind == "source_evidenced":
            claim_class, verification = "FACT", "VERIFIED"
        elif kind == "derived":
            claim_class, verification = "DERIVED_FACT", "VERIFIED"
        else:
            claim_class, verification = "USER_CONFIRMED_CLAIM", "USER_CONFIRMED"
        entries.append({
            "evidence_id": _evidence_id(source_id, f"metric:{statement_m}"),
            "source_id": source_id,
            "source_path": None,
            "evidence_type": "metric",
            "extracted_fact": statement_m,
            "confidence": "high" if kind == "source_evidenced" else "medium",
            "verification_status": verification,
            "claim_class": claim_class,
            "provenance": "USER_CONFIRMED" if kind == "user_confirmed" else "source-verified",
            "team_level": team_level,
            "notes": "Team-level metric: worded to avoid a sole-causality claim." if team_level else "Source-evidenced or user-confirmed metric.",
            **_dim_fields(dims, capability_evidence_status="STRONG", user_confirmation_status=("CONFIRMED" if kind == "user_confirmed" else "NOT_REQUIRED"), claim_strength="CONTRIBUTION"),
        })

    for fact in (source.get("confirmed_facts") or []):
        fact = (fact or "").strip()
        if not fact:
            continue
        entries.append({
            "evidence_id": _evidence_id(source_id, f"confirmed:{fact}"),
            "source_id": source_id,
            "source_path": None,
            "evidence_type": "claim",
            "extracted_fact": fact,
            "confidence": "medium",
            "verification_status": "USER_CONFIRMED",
            "claim_class": "USER_CONFIRMED_CLAIM",
            "provenance": "USER_CONFIRMED",
            "notes": "First-person confirmed fact; kept as USER_CONFIRMED, never upgraded to file-verified evidence.",
            **_dim_fields(dims, capability_evidence_status="MODERATE", user_confirmation_status="CONFIRMED", claim_strength="CONTRIBUTION"),
        })

    return entries
def cmd_inspect(args):
    manifest = _load(Path(args.manifest))
    invs = [_inventory(s) for s in manifest["sources"]]
    _save(Path(args.out), {"inventory": invs, "manifest": manifest})
    print(f"inspected {len(invs)} source(s); wrote {args.out}")


def cmd_extract(args):
    invs = _load(Path(args.inventory))["inventory"]
    manifest = _load(Path(args.manifest))
    by_id = {s["source_id"]: s for s in manifest["sources"]}
    entries = []
    for inv in invs:
        source = by_id.get(inv["source_id"], {})
        source = {**source, "path": inv["root"]}
        entries.extend(_extract_source(source, inv))
    _save(Path(args.out), {"entries": entries, "count": len(entries)})
    print(f"extracted {len(entries)} evidence entries; wrote {args.out}")


def cmd_ledger(args):
    ledger = {}
    for p in args.entries:
        data = _load(Path(p))
        for e in data.get("entries", []):
            ledger[e["evidence_id"]] = e
    _save(Path(args.out), {"ledger_version": 1, "entries": ledger, "count": len(ledger)})
    print(f"ledger has {len(ledger)} entries; wrote {args.out}")


def _project_dims(es: list) -> dict:
    authorship = _best([e.get("authorship_status", "NOT_VERIFIED") for e in es], AUTHORSHIP_RANK)
    responsibility = _best([e.get("responsibility_status", "UNKNOWN") for e in es], RESPONSIBILITY_RANK)
    participation = _best([e.get("project_participation_status", "UNKNOWN") for e in es], PARTICIPATION_RANK)
    capability = _best([e.get("capability_evidence_status", "UNSUPPORTED") for e in es], CAPABILITY_RANK)
    strength = _best([e.get("claim_strength", "EXPOSURE") for e in es], STRENGTH_RANK)
    driving = [e for e in es if e.get("claim_strength") == strength]
    user_confirmed = any(e.get("verification_status") == "USER_CONFIRMED" for e in driving)
    return {
        "authorship_status": authorship,
        "responsibility_status": responsibility,
        "project_participation_status": participation,
        "capability_evidence_status": capability,
        "claim_strength": strength,
        "claim_verb": STRENGTH_VERBS[strength][0],
        "provenance": "USER_CONFIRMED" if user_confirmed else "source-verified",
    }


def cmd_profile(args):
    ledger = _load(Path(args.ledger))["entries"]
    existing = _load(Path(args.existing)) if args.existing and Path(args.existing).exists() else None

    skills = sorted({e["extracted_fact"] for e in ledger.values() if e["evidence_type"] == "technology"})
    projects = []
    by_source = {}
    for e in ledger.values():
        by_source.setdefault(e["source_id"], []).append(e)
    for sid, es in by_source.items():
        purpose_e = next((e for e in es if e["evidence_type"] == "project_purpose"), None)
        name = purpose_e["extracted_fact"].split(".")[0] if purpose_e else sid
        refs = sorted({e["evidence_id"] for e in es if e["claim_class"] != "UNSUPPORTED_CLAIM"})
        proj_skills = sorted({e["extracted_fact"] for e in es if e["evidence_type"] == "technology"})
        proj = {
            "source_id": sid,
            "name": name,
            "purpose": purpose_e["extracted_fact"] if purpose_e else "",
            "skills": proj_skills,
            "evidence_refs": refs,
        }
        proj.update(_project_dims(es))
        projects.append(proj)

    supported = [e for e in ledger.values() if e["claim_class"] in ("FACT", "DERIVED_FACT", "USER_CONFIRMED_CLAIM")]
    achievements = [
        {
            "fact": e["extracted_fact"],
            "evidence_refs": [e["evidence_id"]],
            "evidence_type": e["evidence_type"],
            "claim_class": e["claim_class"],
            "provenance": e.get("provenance"),
            "team_level": bool(e.get("team_level", False)),
            "claim_strength": e.get("claim_strength", "CONTRIBUTION"),
        }
        for e in supported
        if e["evidence_type"] in ("claim", "metric", "responsibility", "leadership")
    ]

    version = (existing.get("profile_version", 0) + 1) if existing else 1
    profile = {
        "profile_version": version,
        "identity": existing.get("identity", {}) if existing else {},
        "education": existing.get("education", []) if existing else [],
        "technical_skills": skills,
        "domain_skills": [],
        "projects": projects,
        "experience": existing.get("experience", []) if existing else [],
        "achievements": achievements,
        "evidence_refs": sorted({e for e in ledger}),
        "preferences": existing.get("preferences", {}) if existing else {},
        "generated_at": "",
    }
    _save(Path(args.out), profile)
    print(f"profile v{version}; {len(projects)} project(s); wrote {args.out}")
def _relevant_skill_set(role: str):
    r = (role or "").lower()
    out = set()
    for key, skills in ROLE_SKILL_SETS.items():
        if key in r:
            out |= skills
    return out or None


def _project_bullet(proj: dict) -> dict:
    strength = proj.get("claim_strength", "EXPOSURE")
    verb = proj.get("claim_verb") or STRENGTH_VERBS[strength][0]
    name = proj.get("name", proj.get("source_id", ""))
    purpose = proj.get("purpose", "")
    direct = proj.get("authorship_status") == "VERIFIED_DIRECT"
    if strength == "LEADERSHIP":
        text = f"Led {name}: {purpose}"
    elif strength == "RESPONSIBILITY":
        text = f"Designed {name}: {purpose}" if direct else f"Designed and validated the {name} component within a team project"
    elif strength == "CONTRIBUTION":
        text = f"Developed {name}: {purpose}" if direct else f"Contributed to {name}: {purpose}"
    else:
        text = f"Worked on {name}: {purpose}" if direct else f"Participated in {name}: {purpose}"
    return {
        "source_id": proj.get("source_id"),
        "text": text,
        "evidence_refs": proj.get("evidence_refs", []),
        "claim_class": "DERIVED_FACT",
        "claim_strength": strength,
        "claim_verb": verb,
        "authorship_status": proj.get("authorship_status"),
        "responsibility_status": proj.get("responsibility_status"),
        "project_participation_status": proj.get("project_participation_status"),
        "user_confirmation_status": proj.get("user_confirmation_status"),
        "provenance": proj.get("provenance"),
    }


def _achievement_bullet(ach: dict) -> dict:
    etype = ach.get("evidence_type")
    fact = ach.get("fact", "")
    if etype == "metric":
        text = f"Contributed to {fact}" if ach.get("team_level") else fact
    elif etype == "leadership":
        text = f"Led {fact}"
    else:
        text = fact
    return {
        "text": text,
        "evidence_refs": ach.get("evidence_refs", []),
        "claim_class": ach.get("claim_class"),
        "claim_strength": ach.get("claim_strength", "CONTRIBUTION"),
        "provenance": ach.get("provenance"),
        "team_level": ach.get("team_level", False),
    }


def cmd_resume(args):
    profile = _load(Path(args.profile))
    target = _load(Path(args.target)) if args.target and Path(args.target).exists() else {}
    target_role = target.get("target_role") or args.role or "Software Engineer"

    relevant = _relevant_skill_set(target_role)
    all_skills = profile.get("technical_skills", [])
    selected_skills = [s for s in all_skills if relevant is None or s.lower() in relevant]

    all_projects = profile.get("projects", [])
    if relevant is None:
        selected_projects = all_projects
    else:
        selected_projects = [
            p for p in all_projects
            if any(s.lower() in relevant for s in p.get("skills", []))
        ]

    project_bullets = [_project_bullet(p) for p in selected_projects]
    achievement_bullets = [
        _achievement_bullet(a)
        for a in profile.get("achievements", [])
        if a.get("evidence_type") in ("metric", "responsibility", "leadership")
    ]

    spec = {
        "spec_version": 1,
        "target_role": target_role,
        "target_job_description": target.get("target_job_description", ""),
        "selected_projects": selected_projects,
        "selected_skills": selected_skills,
        "summary": f"Aspiring {target_role} with hands-on project work in {', '.join(selected_skills[:6]) or 'software development'}.",
        "experience_bullets": [],
        "project_bullets": project_bullets,
        "achievement_bullets": achievement_bullets,
        "keyword_alignment": [],
        "evidence_refs": profile.get("evidence_refs", []),
        "template_id": args.template,
        "output_format": "markdown",
    }
    _save(Path(args.out), spec)
    print(f"resume spec for {target_role}; {len(project_bullets)} project bullet(s); wrote {args.out}")


def _render_markdown(spec: dict, template_text: str) -> str:
    projects_lines = []
    for b in spec.get("project_bullets", []):
        projects_lines.append(f"- {b['text']}")
    for b in spec.get("achievement_bullets", []):
        projects_lines.append(f"- {b['text']}")
    skills = ", ".join(spec.get("selected_skills", []))
    context = {
        "target_role": spec.get("target_role", ""),
        "summary": spec.get("summary", ""),
        "skills": skills,
        "projects": "\n".join(projects_lines),
        "name": spec.get("name", ""),
        "contact": spec.get("contact", ""),
    }

    def sub(m):
        return context.get(m.group(1), "")

    return re.sub(r"\{\{\s*(\w+)\s*\}\}", sub, template_text)


def cmd_render(args):
    spec = _load(Path(args.spec))
    template_dir = Path(args.template_dir)
    template_path = template_dir / "template.md"
    if not template_path.exists():
        print(f"template not found: {template_path}", file=sys.stderr)
        sys.exit(2)
    rendered = _render_markdown(spec, template_path.read_text(encoding="utf-8"))
    _save(Path(args.out), rendered) if args.out.endswith(".json") else Path(args.out).write_text(rendered, encoding="utf-8")
    print(f"rendered with {template_dir.name}; wrote {args.out}")


def cmd_validate(args):
    spec = _load(Path(args.spec))
    ledger = _load(Path(args.ledger))["entries"]
    bullets = (
        list(spec.get("experience_bullets", []))
        + list(spec.get("project_bullets", []))
        + list(spec.get("achievement_bullets", []))
    )
    problems = []
    for i, b in enumerate(bullets):
        refs = b.get("evidence_refs", [])
        if not refs:
            problems.append(f"bullet {i} has no evidence_refs")
            continue
        for r in refs:
            e = ledger.get(r)
            if e is None:
                problems.append(f"bullet {i} references missing evidence {r}")
            elif e.get("claim_class") == "UNSUPPORTED_CLAIM":
                problems.append(f"bullet {i} references UNSUPPORTED_CLAIM evidence {r}")
    report = {
        "bullets_checked": len(bullets),
        "problems": problems,
        "status": "PASS" if not problems else "FAIL",
    }
    _save(Path(args.out), report)
    print(json.dumps(report, indent=2))
    sys.exit(0 if not problems else 1)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="career_profile.py", description="Career profile builder pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("inspect"); p.add_argument("--manifest", required=True); p.add_argument("--out", required=True); p.set_defaults(func=cmd_inspect)
    p = sub.add_parser("extract"); p.add_argument("--manifest", required=True); p.add_argument("--inventory", required=True); p.add_argument("--out", required=True); p.set_defaults(func=cmd_extract)
    p = sub.add_parser("ledger"); p.add_argument("--entries", nargs="+", required=True); p.add_argument("--out", required=True); p.set_defaults(func=cmd_ledger)
    p = sub.add_parser("profile"); p.add_argument("--ledger", required=True); p.add_argument("--existing", required=False); p.add_argument("--out", required=True); p.set_defaults(func=cmd_profile)
    p = sub.add_parser("resume"); p.add_argument("--profile", required=True); p.add_argument("--target", required=False); p.add_argument("--role", required=False); p.add_argument("--template", default="ats-basic"); p.add_argument("--out", required=True); p.set_defaults(func=cmd_resume)
    p = sub.add_parser("render"); p.add_argument("--spec", required=True); p.add_argument("--template-dir", required=True); p.add_argument("--out", required=True); p.set_defaults(func=cmd_render)
    p = sub.add_parser("validate"); p.add_argument("--spec", required=True); p.add_argument("--ledger", required=True); p.add_argument("--out", required=True); p.set_defaults(func=cmd_validate)

    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
