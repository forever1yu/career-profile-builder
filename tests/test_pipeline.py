#!/usr/bin/env python3
"""Behavior tests for career-profile-builder (runnable without pytest).

Usage:
    python tests/test_pipeline.py <output_dir>
"""
from __future__ import annotations

import atexit
import shutil
import tempfile
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "career_profile.py"
FIXTURE = SKILL_ROOT / "examples" / "synthetic_fixture"
PARTICIPATION_FIXTURE = SKILL_ROOT / "examples" / "participation_only_fixture"
TEMPLATES = SKILL_ROOT / "assets" / "templates"

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + ((" - " + detail) if detail else ""))


def run(*args, check_rc=True):
    r = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8")
    if check_rc and r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        raise SystemExit(f"command failed: {args} rc={r.returncode}")
    return r


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def load_module():
    spec = importlib.util.spec_from_file_location("career_profile", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    # Secret-exclusion fixtures are generated in a disposable directory, never published.
    global FIXTURE
    temporary_fixture = tempfile.TemporaryDirectory(prefix="career-synthetic-")
    atexit.register(temporary_fixture.cleanup)
    copied_fixture = Path(temporary_fixture.name) / "fixture"
    shutil.copytree(FIXTURE, copied_fixture)
    FIXTURE = copied_fixture
    (FIXTURE / ".env").write_text("SYNTHETIC_TEST_ONLY=dummy-example\n", encoding="utf-8")
    (FIXTURE / ".env.local").write_text("SYNTHETIC_LOCAL=dummy-example\n", encoding="utf-8")
    (FIXTURE / "src" / ".env.production").write_text("SYNTHETIC_PRODUCTION=dummy-example\n", encoding="utf-8")
    (FIXTURE / "__pycache__").mkdir(exist_ok=True)
    (FIXTURE / "__pycache__" / "cache.pyc").write_text("synthetic cache fixture", encoding="utf-8")
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("pilot_out")
    out.mkdir(parents=True, exist_ok=True)

    cp = load_module()

    # ---- Main single-source pipeline (AC04-AC09 + schema + T05) ----
    manifest_path = out / "synthetic_manifest.json"
    manifest_path.write_text(json.dumps({
        "manifest_version": 1,
        "privacy_class": "private",
        "user_confirmed": True,
        "exclude_patterns": [],
        "sources": [{
            "source_id": "synthetic-weather",
            "source_type": "git_project",
            "path": str(FIXTURE),
            "project_name": "Weather Forecast Pipeline",
            "privacy_class": "private",
            "user_confirmed": True,
        }],
    }, indent=2), encoding="utf-8")

    inventory_path = out / "inventory.json"
    extracted_path = out / "extracted.json"
    ledger_path = out / "ledger.json"
    profile_path = out / "profile.json"
    profile2_path = out / "profile2.json"
    spec_path = out / "resume_spec.json"
    render_ats = out / "resume_ats.md"
    render_grad = out / "resume_grad.md"
    validate_path = out / "validate_report.json"

    run("inspect", "--manifest", str(manifest_path), "--out", str(inventory_path))
    run("extract", "--manifest", str(manifest_path), "--inventory", str(inventory_path), "--out", str(extracted_path))
    run("ledger", "--entries", str(extracted_path), "--out", str(ledger_path))
    run("profile", "--ledger", str(ledger_path), "--out", str(profile_path))
    run("profile", "--ledger", str(ledger_path), "--existing", str(profile_path), "--out", str(profile2_path))
    run("resume", "--profile", str(profile_path), "--role", "Data Scientist", "--template", "ats-basic", "--out", str(spec_path))
    run("render", "--spec", str(spec_path), "--template-dir", str(TEMPLATES / "ats-basic"), "--out", str(render_ats))
    run("render", "--spec", str(spec_path), "--template-dir", str(TEMPLATES / "graduate-basic"), "--out", str(render_grad))
    rv = run("validate", "--spec", str(spec_path), "--ledger", str(ledger_path), "--out", str(validate_path), check_rc=False)

    inventory = load(inventory_path)["inventory"][0]
    extracted = load(extracted_path)
    entries = extracted["entries"]
    profile = load(profile_path)
    profile2 = load(profile2_path)
    spec = load(spec_path)
    rendered_ats = render_ats.read_text(encoding="utf-8")
    rendered_grad = render_grad.read_text(encoding="utf-8")
    validate = load(validate_path)

    excluded = set(inventory["excluded_files"])
    file_rel = {f["rel_path"] for f in inventory["files"]}
    check("AC07 .env excluded", ".env" in excluded and ".env" not in file_rel)
    check("AC07 .env variants excluded", {".env.local", "src/.env.production"}.issubset(excluded) and not any(Path(p).name.startswith(".env.") for p in file_rel))
    check("AC07 __pycache__ excluded", "__pycache__/cache.pyc" in excluded and not any("__pycache__" in p for p in file_rel))

    unsupported = [e for e in entries if e.get("claim_class") == "UNSUPPORTED_CLAIM"]
    has_metric = any("43%" in e["extracted_fact"] for e in unsupported)
    check("AC06 unsupported metric flagged", bool(unsupported) and has_metric, f"{len(unsupported)} unsupported entries")

    check("AC04 pipeline artifacts", all(p.exists() for p in [inventory_path, extracted_path, ledger_path, profile_path, spec_path, render_ats]))

    bullets = list(spec.get("experience_bullets", [])) + list(spec.get("project_bullets", []))
    check("AC05 every bullet has evidence_refs", bullets and all(b.get("evidence_refs") for b in bullets))

    no_dup_skills = len(profile2["technical_skills"]) == len(set(profile2["technical_skills"]))
    no_dup_refs = len(profile2["evidence_refs"]) == len(set(profile2["evidence_refs"]))
    check("AC08 idempotent profile", profile2["profile_version"] == 2 and no_dup_skills and no_dup_refs)

    check("AC09 same content both templates", "Weather Forecast Pipeline" in rendered_ats and "Weather Forecast Pipeline" in rendered_grad)
    check("AC09 layouts differ", rendered_ats != rendered_grad)

    check("T05 unsupported metric omitted from resume", "43%" not in rendered_ats and "43%" not in rendered_grad)

    check("validate PASS", validate.get("status") == "PASS" and rv.returncode == 0, str(validate.get("problems")))

    # ---- Technology normalization / false-positive checks (T09/T10/T11) ----
    check("T09 go prose not Go", "Go" not in cp._detect_tech("let's go to the store and see the results"))
    check("T10 node prose not Node.js", "Node.js" not in cp._detect_tech("each node in the graph is connected"))
    check("T11 sklearn canonical", sorted(cp._detect_tech("from sklearn.linear_model import LinearRegression; import pandas")) == ["pandas", "scikit-learn"])
    check("T11 sklearn + scikit-learn single capability", cp._detect_tech("scikit-learn and sklearn both used") == {"scikit-learn"})
    check("T09 go marker maps to Go", "Go" in cp._detect_tech("golang go.mod package main"))
    check("T10 node marker maps to Node.js", "Node.js" in cp._detect_tech("build a node server with npm and package.json"))
    # ---- Schema validation (best-effort) ----
    try:
        import jsonschema  # noqa: F401
        schemas = SKILL_ROOT / "schemas"
        manifest_schema = load(schemas / "source_manifest.schema.json")
        evidence_schema = load(schemas / "evidence.schema.json")
        profile_schema = load(schemas / "career_profile.schema.json")
        spec_schema = load(schemas / "resume_spec.schema.json")
        from jsonschema import validate as js_validate
        js_validate(json.loads(manifest_path.read_text(encoding="utf-8")), manifest_schema)
        for e in entries:
            js_validate(e, evidence_schema)
        js_validate(profile, profile_schema)
        js_validate(spec, spec_schema)
        check("schema validation", True, "manifest/evidence/profile/spec all valid")
    except Exception as e:  # noqa: BLE001
        check("schema validation", False, repr(e))

    # ---- Ladder + team-project + quantitative policy (T01-T04, T06, T12) ----
    ladder_dir = out / "ladder"
    ladder_dir.mkdir(parents=True, exist_ok=True)
    ladder_manifest = ladder_dir / "ladder_manifest.json"
    ladder_manifest.write_text(json.dumps({
        "manifest_version": 1,
        "privacy_class": "private",
        "user_confirmed": True,
        "exclude_patterns": [],
        "sources": [
            {
                "source_id": "participation-only",
                "source_type": "git_project",
                "path": str(PARTICIPATION_FIXTURE),
                "project_name": "Team Research Notes",
                "privacy_class": "private",
                "user_confirmed": True,
            },
            {
                "source_id": "owned-component",
                "source_type": "git_project",
                "path": str(FIXTURE),
                "project_name": "Weather Forecast Pipeline",
                "privacy_class": "private",
                "user_confirmed": True,
                "responsibility": {"status": "USER_CONFIRMED_OWNER", "statement": "Designed and validated the regression model component."},
            },
            {
                "source_id": "led-project",
                "source_type": "git_project",
                "path": str(FIXTURE),
                "project_name": "Weather Forecast Pipeline",
                "privacy_class": "private",
                "user_confirmed": True,
                "responsibility": {"status": "USER_CONFIRMED_OWNER"},
                "leadership": True,
            },
            {
                "source_id": "team-metric",
                "source_type": "git_project",
                "path": str(FIXTURE),
                "project_name": "Weather Forecast Pipeline",
                "privacy_class": "private",
                "user_confirmed": True,
                "metrics": [{"statement": "a route-planning system evaluated at 92% success rate", "evidence_class": "source_evidenced", "team_level": True}],
            },
            {
                "source_id": "personal-metric",
                "source_type": "git_project",
                "path": str(FIXTURE),
                "project_name": "Weather Forecast Pipeline",
                "privacy_class": "private",
                "user_confirmed": True,
                "metrics": [{"statement": "Improved model accuracy by 12% on the validation set", "evidence_class": "source_evidenced", "team_level": False}],
            },
        ],
    }, indent=2), encoding="utf-8")

    l_inventory = ladder_dir / "inventory.json"
    l_extracted = ladder_dir / "extracted.json"
    l_ledger = ladder_dir / "ledger.json"
    l_profile = ladder_dir / "profile.json"
    l_spec = ladder_dir / "resume_spec.json"
    l_validate = ladder_dir / "validate_report.json"

    run("inspect", "--manifest", str(ladder_manifest), "--out", str(l_inventory))
    run("extract", "--manifest", str(ladder_manifest), "--inventory", str(l_inventory), "--out", str(l_extracted))
    run("ledger", "--entries", str(l_extracted), "--out", str(l_ledger))
    run("profile", "--ledger", str(l_ledger), "--out", str(l_profile))
    run("resume", "--profile", str(l_profile), "--role", "Generalist", "--template", "ats-basic", "--out", str(l_spec))
    lrv = run("validate", "--spec", str(l_spec), "--ledger", str(l_ledger), "--out", str(l_validate), check_rc=False)

    l_entries = load(l_extracted)["entries"]
    l_spec_data = load(l_spec)
    l_validate_data = load(l_validate)

    part_file = next(e for e in l_entries if e["source_id"] == "participation-only" and e["evidence_type"] == "file_present")
    check("T01 authorship NOT_VERIFIED", part_file["authorship_status"] == "NOT_VERIFIED", part_file["authorship_status"])
    check("T01 participation preserved", part_file["project_participation_status"] in ("VERIFIED", "USER_CONFIRMED"), part_file["project_participation_status"])

    resp_entry = next(e for e in l_entries if e["source_id"] == "owned-component" and e["evidence_type"] == "responsibility")
    check("T02 responsibility USER_CONFIRMED", resp_entry["verification_status"] == "USER_CONFIRMED" and resp_entry["claim_class"] == "USER_CONFIRMED_CLAIM", resp_entry["verification_status"])
    check("T02 not direct authorship", resp_entry["authorship_status"] == "NOT_VERIFIED", resp_entry["authorship_status"])

    led_entry = next(e for e in l_entries if e["source_id"] == "led-project" and e["evidence_type"] == "leadership")
    check("T03 leadership USER_CONFIRMED provenance", led_entry["verification_status"] == "USER_CONFIRMED", led_entry["verification_status"])

    bullet_by_source = {b.get("source_id"): b for b in l_spec_data.get("project_bullets", [])}
    owned_b = bullet_by_source.get("owned-component")
    led_b = bullet_by_source.get("led-project")
    part_b = bullet_by_source.get("participation-only")
    check("T02 owned -> RESPONSIBILITY", bool(owned_b) and owned_b["claim_strength"] == "RESPONSIBILITY" and owned_b.get("provenance") == "USER_CONFIRMED", (owned_b or {}).get("claim_strength"))
    check("T03 led -> LEADERSHIP USER_CONFIRMED", bool(led_b) and led_b["claim_strength"] == "LEADERSHIP" and led_b.get("provenance") == "USER_CONFIRMED", (led_b or {}).get("claim_strength"))
    check("T12 weak -> EXPOSURE", bool(part_b) and part_b["claim_strength"] == "EXPOSURE", (part_b or {}).get("claim_strength"))
    check("T12 ladder ordering", part_b["claim_strength"] == "EXPOSURE" and owned_b["claim_strength"] == "RESPONSIBILITY" and led_b["claim_strength"] == "LEADERSHIP")
    check("T12 verbs strengthen", part_b["text"].startswith("Participated in") and owned_b["text"].startswith("Designed") and led_b["text"].startswith("Led"))

    ach_bullets = l_spec_data.get("achievement_bullets", [])
    team_metric = [b for b in ach_bullets if b["text"].startswith("Contributed to a route-planning system")]
    check("T04 team metric team-safe wording", bool(team_metric), str([b["text"] for b in ach_bullets]))

    personal_metric = [b for b in ach_bullets if "Improved model accuracy" in b["text"]]
    check("T06 source metric allowed", bool(personal_metric) and personal_metric[0].get("claim_class") == "FACT")

    check("ladder validate PASS", l_validate_data.get("status") == "PASS" and lrv.returncode == 0, str(l_validate_data.get("problems")))

    # ---- Master breadth vs targeted relevance (T07/T08) ----
    ai_spec_path = out / "resume_spec_ai.json"
    sw_spec_path = out / "resume_spec_sw.json"
    run("resume", "--profile", str(profile_path), "--role", "AI/ML Engineer", "--template", "ats-basic", "--out", str(ai_spec_path))
    run("resume", "--profile", str(profile_path), "--role", "Software Engineer", "--template", "ats-basic", "--out", str(sw_spec_path))
    ai_spec = load(ai_spec_path)
    sw_spec = load(sw_spec_path)
    check("T07 AI resume selects AI subset", set(ai_spec["selected_skills"]) == {"pandas", "python", "scikit-learn"}, str(ai_spec["selected_skills"]))
    check("T07 AI resume excludes JS", "javascript" not in ai_spec["selected_skills"] and "react" not in ai_spec["selected_skills"])
    check("T08 SW resume selects software subset", "javascript" in sw_spec["selected_skills"] and "react" in sw_spec["selected_skills"], str(sw_spec["selected_skills"]))
    check("T08 SW resume excludes ML-only", "scikit-learn" not in sw_spec["selected_skills"] and "pandas" not in sw_spec["selected_skills"], str(sw_spec["selected_skills"]))
    check("T07/T08 subsets differ", set(ai_spec["selected_skills"]) != set(sw_spec["selected_skills"]))
    check("T07/T08 evidence unchanged", set(ai_spec["evidence_refs"]) == set(sw_spec["evidence_refs"]) == set(profile["evidence_refs"]))

    failed = [r for r in results if not r[1]]
    print("\n==== SUMMARY ====")
    print(f"{len(results) - len(failed)}/{len(results)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
