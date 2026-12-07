"""CLI entry point for notary-codex-protocol."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Optional, Sequence

from .protocol import (
    build_lean4_ambiguous_canary,
    build_lean4_codex_proof,
    prove_protocol_unambiguity,
    run_demo_suite,
    verify_on_local_lean4,
)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="notary-codex",
        description="Zero-ambiguity executable commercial contract & automated arbitration protocol CLI.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_demo = sub.add_parser("demo", help="Run all 7 canonical commercial contract & arbitration scenarios")
    p_demo.add_argument("--verify-lean4", action="store_true", help="Also run local Lean 4 verification if installed")

    sub.add_parser("prove", help="Run exhaustive 288-cell unambiguity, confluence, termination & conservation proof")

    p_emit = sub.add_parser("emit-lean", help="Emit standalone Lean 4.36.0 proof and adversarial canary")
    p_emit.add_argument("--out-dir", default="formal", help="Directory to write .lean files")

    sub.add_parser("verify-lean", help="Verify formal unambiguity proof and adversarial canary with local Lean 4")

    args = parser.parse_args(argv)
    if args.cmd == "demo":
        res = run_demo_suite(verify_lean4=args.verify_lean4)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if args.cmd == "prove":
        res = prove_protocol_unambiguity()
        slim = {k: v for k, v in res.items() if k != "transition_matrix"}
        print(json.dumps(slim, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if args.cmd == "emit-lean":
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "NotaryCodexUnambiguity.lean").write_text(build_lean4_codex_proof(), encoding="utf-8")
        (out / "AmbiguousCanary.lean").write_text(build_lean4_ambiguous_canary(), encoding="utf-8")
        print(json.dumps({"ok": True, "out_dir": str(out.resolve())}, indent=2))
        return 0
    if args.cmd == "verify-lean":
        res = verify_on_local_lean4()
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
