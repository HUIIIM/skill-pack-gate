import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skillpack_gate.validate import validate_pack

ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT / "packs" / "dealdesk-screening"
BAD = ROOT / "examples" / "bad-pack"


def rules(findings):
    return {(f.rule, f.ok) for f in findings}


def test_reference_pack_passes_everything():
    findings = validate_pack(GOOD)
    failed = [f.line() for f in findings if not f.ok]
    assert failed == [], failed


def test_bad_pack_fails_the_gate_rule():
    findings = validate_pack(BAD)
    assert ("G6", False) in rules(findings)


def test_missing_manifest_fails_g1(tmp_path):
    findings = validate_pack(tmp_path)
    assert findings and findings[0].rule == "G1" and not findings[0].ok


def _mutated(tmp_path, mutate):
    dst = tmp_path / "pack"
    shutil.copytree(GOOD, dst)
    manifest = json.loads((dst / "pack.json").read_text())
    mutate(manifest)
    (dst / "pack.json").write_text(json.dumps(manifest))
    return dst


def test_send_tier_without_gate_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][4].pop("gate"))
    assert ("G6", False) in rules(validate_pack(dst))


def test_skill_without_evidence_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][0].pop("evidence"))
    assert ("G5", False) in rules(validate_pack(dst))


def test_draft_tier_without_outputs_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][2].pop("outputs"))
    assert ("G7", False) in rules(validate_pack(dst))


def test_read_tier_with_send_capability_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][0].update(capabilities=["send"]))
    assert ("G8", False) in rules(validate_pack(dst))


def test_unknown_tier_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][0].update(tier="root"))
    assert ("G3", False) in rules(validate_pack(dst))


def test_missing_entry_file_fails(tmp_path):
    dst = _mutated(tmp_path, lambda m: m["skills"][1].update(entry="skills/nope/SKILL.md"))
    assert ("G4", False) in rules(validate_pack(dst))
