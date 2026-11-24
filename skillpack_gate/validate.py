"""Validate a vertical skill pack against the skill-pack-gate spec (SPEC.md).

Rules are numbered (G1..G8) so failures can be cited precisely:

  G1  manifest carries name, version, vertical, and a non-empty skills list
  G2  every skill carries id, name, entry, tier, version
  G3  tier is one of: read, draft, send
  G4  the entry file exists inside the pack directory
  G5  every skill cites at least one evidence source (evidence discipline)
  G6  a send-tier skill declares a gate with a type and a description
  G7  a draft-tier skill declares its outputs (what it may produce)
  G8  a read-tier skill does not declare the "send" capability
"""

from __future__ import annotations

import json
import re
from pathlib import Path

TIERS = ("read", "draft", "send")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class Finding:
    def __init__(self, rule: str, ok: bool, where: str, detail: str):
        self.rule = rule
        self.ok = ok
        self.where = where
        self.detail = detail

    def line(self) -> str:
        mark = "PASS" if self.ok else "FAIL"
        return f"[{mark}] {self.rule} {self.where}: {self.detail}"


def load_manifest(pack_dir: Path) -> dict:
    path = pack_dir / "pack.json"
    if not path.is_file():
        raise FileNotFoundError(f"no pack.json in {pack_dir}")
    return json.loads(path.read_text(encoding="utf-8"))


def validate_pack(pack_dir: str | Path) -> list[Finding]:
    pack_dir = Path(pack_dir)
    findings: list[Finding] = []
    try:
        m = load_manifest(pack_dir)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return [Finding("G1", False, "pack", f"manifest unreadable: {exc}")]

    # G1 — pack-level fields.
    missing = [k for k in ("name", "version", "vertical") if not m.get(k)]
    skills = m.get("skills")
    if not isinstance(skills, list) or not skills:
        missing.append("skills")
    findings.append(Finding(
        "G1", not missing, "pack",
        "name/version/vertical/skills present" if not missing
        else f"missing pack fields: {', '.join(missing)}"))
    if missing:
        return findings

    seen_ids: set[str] = set()
    for skill in skills:
        sid = skill.get("id", "<no id>")
        where = f"skill {sid}"

        # G2 — skill-level fields.
        miss = [k for k in ("id", "name", "entry", "tier", "version") if not skill.get(k)]
        if skill.get("id") and not SLUG.match(str(skill["id"])):
            miss.append("id (not a slug)")
        if sid in seen_ids:
            miss.append("id (duplicate)")
        seen_ids.add(sid)
        findings.append(Finding(
            "G2", not miss, where,
            "id/name/entry/tier/version present" if not miss
            else f"missing or invalid: {', '.join(miss)}"))

        tier = skill.get("tier")
        # G3 — tier vocabulary.
        findings.append(Finding(
            "G3", tier in TIERS, where,
            f"tier={tier!r}" if tier in TIERS else f"unknown tier {tier!r}"))

        # G4 — entry file exists inside the pack.
        entry = skill.get("entry", "")
        entry_path = (pack_dir / entry).resolve()
        inside = pack_dir.resolve() in entry_path.parents or entry_path == pack_dir.resolve()
        findings.append(Finding(
            "G4", bool(entry) and inside and entry_path.is_file(), where,
            f"entry {entry} found" if entry and inside and entry_path.is_file()
            else f"entry {entry!r} missing or outside the pack"))

        # G5 — evidence discipline: every skill cites its sources.
        evidence = skill.get("evidence")
        findings.append(Finding(
            "G5", isinstance(evidence, list) and len(evidence) > 0, where,
            f"{len(evidence)} evidence source(s) cited" if isinstance(evidence, list) and evidence
            else "no evidence sources cited"))

        # G6 — the gate: send-tier skills must declare one.
        if tier == "send":
            gate = skill.get("gate") or {}
            ok = bool(gate.get("type")) and bool(gate.get("description"))
            findings.append(Finding(
                "G6", ok, where,
                f"gate declared ({gate.get('type')})" if ok
                else "send-tier skill declares no gate — it must not ship"))
        # G7 — draft-tier skills declare what they may produce.
        if tier == "draft":
            outputs = skill.get("outputs")
            findings.append(Finding(
                "G7", isinstance(outputs, list) and len(outputs) > 0, where,
                f"outputs declared: {', '.join(outputs)}" if isinstance(outputs, list) and outputs
                else "draft-tier skill declares no outputs"))
        # G8 — read-tier skills hold no send capability.
        if tier == "read":
            caps = skill.get("capabilities") or []
            findings.append(Finding(
                "G8", "send" not in caps, where,
                "no send capability" if "send" not in caps
                else "read-tier skill declares the send capability"))

    return findings


def summarize(findings: list[Finding]) -> tuple[int, int]:
    passed = sum(1 for f in findings if f.ok)
    return passed, len(findings) - passed
