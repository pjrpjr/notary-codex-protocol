# Changelog

## v1.0.0 (2026-12-07)

- Initial public open-source release of `notary-codex-protocol` (`0` runtime dependencies, pure Python 3 stdlib + standalone Lean 4.36.0 formal proofs).
- Canonical bijective commercial contract DSL (`parse_codex_dsl` / `format_codex_dsl`) using strict exact rational (`fractions.Fraction`) arithmetic with zero IEEE-754 floating-point ambiguity.
- Total deterministic 8-phase x 9-event automated arbitration state machine (`NotaryCodexEngine`) with exact `0/1` conservation across every transition, double-settlement & post-terminal mutation prevention, and HMAC-SHA256 + SHA-256 Merkle tamper-evident audit chain.
- Exhaustive 288-cell formal unambiguity, confluence, termination, and conservation prover (`prove_protocol_unambiguity`) + adversarial overlapping-rule witness detector.
- Standalone Lean 4.36.0 formal proof (`formal/NotaryCodexUnambiguity.lean`, 0 `sorryAx`) proving `rule_count_is_one`, `step_deterministic`, `step_conserves_value`, and `terminal_is_absorbing`, paired with `formal/AmbiguousCanary.lean` verified to fail typechecking (`rc != 0`) in public GitHub Actions CI.
