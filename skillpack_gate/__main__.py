"""CLI: python -m skillpack_gate check <pack-dir> [more pack-dirs...]

Exit code 0 when every pack passes, 1 when any check fails.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .validate import summarize, validate_pack


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[1] != "check":
        print("usage: python -m skillpack_gate check <pack-dir> [more pack-dirs...]")
        return 2
    worst = 0
    for raw in argv[2:]:
        pack_dir = Path(raw)
        print(f"== pack: {pack_dir} ==")
        findings = validate_pack(pack_dir)
        for f in findings:
            print(f.line())
        passed, failed = summarize(findings)
        verdict = "PASS" if failed == 0 else "FAIL"
        print(f"-- {verdict}: {passed} passed, {failed} failed")
        if failed:
            worst = 1
    return worst


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
