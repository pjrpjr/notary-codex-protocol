# notary-codex-protocol

**Zero-dependency, formally unambiguous executable commercial contract DSL, total deterministic automated arbitration protocol stack, exact-rational (`fractions.Fraction`) conservation engine, and Lean 4.36.0 machine-checked proofs.**

## Guarantees

1. **Zero-Ambiguity Commercial Contract DSL**: Bijective canonical grammar (`parse_codex_dsl(format_codex_dsl(spec)) == spec`) using exact rational `fractions.Fraction` arithmetic (rejects IEEE-754 `float` inputs, negative amounts, and non-conserving terms).
2. **Total Deterministic Automated Arbitration State Machine**: Complete `8 phases × 9 events × 4 guard valuations = 288` protocol cells with:
   - **Disjoint Totality**: every `(Phase, Event, GuardValuation)` matches **exact 1 rule** (`0` overlaps, `0` gaps).
   - **Exact Value Conservation (`0/1` drift)**: `buyer + seller + escrow + arbitrator_fee == principal` verified per-step and full-ledger across all `1,044` reachable transitions.
   - **Finality & Anti-Replay**: terminal phases (`SETTLED_RELEASE`, `SETTLED_REFUND`, `SETTLED_SPLIT`, `SETTLED_TIMEOUT`) are strictly absorbing; double-settlement and premature timeouts are structurally rejected.
   - **Tamper-Evident Audit Chain**: HMAC-SHA256 + SHA-256 hash-chained `NotaryReceipt` ledger with domain-separated Merkle root commitment.
3. **Machine-Checked Lean 4.36.0 Formal Proofs (`0 sorryAx`, zero Mathlib)**:
   - [`formal/NotaryCodexUnambiguity.lean`](formal/NotaryCodexUnambiguity.lean) proves in Lean 4.36.0 core prelude:
     - `rule_count_is_one` (exhaustive disjoint guard partition across all `(Phase, Event, GuardValuation)`)
     - `step_deterministic` (functional zero-ambiguity)
     - `step_conserves_value` (exact value conservation across all phases & events)
     - `terminal_is_absorbing` (immutability of settled contracts)
   - [`formal/AmbiguousCanary.lean`](formal/AmbiguousCanary.lean) is an adversarial overlapping-guard & non-conserving contract verified in CI to **FAIL** Lean 4.36.0 typechecking (`rc != 0`).

## Install

```bash
pip install "git+https://github.com/pjrpjr/notary-codex-protocol.git@v1.0.0"
```

Zero runtime dependencies (`Python >= 3.10`, pure stdlib).

## Quickstart

```python
from fractions import Fraction
from notary_codex import (
    CodexContractSpec,
    NotaryCodexEngine,
    format_codex_dsl,
    parse_codex_dsl,
    prove_protocol_unambiguity,
)

spec = CodexContractSpec(
    contract_id="escrow_2026_001",
    buyer="acme_buyer",
    seller="zeta_vendor",
    arbitrator="lex_notary",
    escrow_amount=Fraction(1000, 7),
    arbitrator_fee_ratio=Fraction(1, 13),
    split_ratio=Fraction(3, 5),
    sla_deadline_ticks=100,
    dispute_window_ticks=50,
    unit="USDC",
)

# Canonical bijective DSL round-trip
dsl = format_codex_dsl(spec)
assert parse_codex_dsl(dsl) == spec

# Execute deterministic dispute-split arbitration with 0/1 exact conservation
engine = NotaryCodexEngine(spec)
engine.apply_event("FUND", now_tick=10)
engine.apply_event("DELIVER", now_tick=40)
engine.apply_event("DISPUTE", now_tick=60)
engine.apply_event("ARBITRATE_SPLIT", now_tick=80)

assert engine.phase == "SETTLED_SPLIT"
assert engine.verify_full_q05_conservation()["conservation_drift"] == "0/1"
assert engine.verify_audit_chain(raise_on_tamper=True)["ok"]

# Exhaustive 288-cell unambiguity proof + adversarial overlap rejection
proof = prove_protocol_unambiguity()
assert proof["ok"] and proof["canonical_proof"]["exact_single_match_cells"] == 288
assert proof["adversarial_overlapping_rule_test"]["rejected_as_ambiguous"]
```

## CLI

```bash
notary-codex demo
notary-codex prove
notary-codex verify-lean
```

## License

MIT
