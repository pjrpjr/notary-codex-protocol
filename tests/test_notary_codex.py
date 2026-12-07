"""Standalone unit tests for notary-codex-protocol."""

from __future__ import annotations

import copy
from fractions import Fraction
import unittest

import notary_codex as nc


class TestNotaryCodexProtocol(unittest.TestCase):
    def _sample_spec(self) -> nc.CodexContractSpec:
        return nc.CodexContractSpec(
            contract_id="commercial_std_v1",
            buyer="buyer_corp",
            seller="seller_labs",
            arbitrator="notary_panel",
            escrow_amount=Fraction(1000, 7),
            arbitrator_fee_ratio=Fraction(1, 13),
            split_ratio=Fraction(3, 5),
            sla_deadline_ticks=100,
            dispute_window_ticks=50,
            unit="USDC",
        )

    def test_dsl_roundtrip_bijection_and_rejections(self) -> None:
        spec = self._sample_spec()
        dsl = nc.format_codex_dsl(spec)
        self.assertEqual(nc.parse_codex_dsl(dsl), spec)

        with self.assertRaises(nc.CodexSpecError):
            nc.to_exact_fraction(1.25)  # float forbidden

        with self.assertRaises(nc.CodexSpecError):
            nc.CodexContractSpec(
                contract_id="bad_fee",
                buyer="b",
                seller="s",
                arbitrator="a",
                escrow_amount=Fraction(100, 1),
                arbitrator_fee_ratio=Fraction(1, 1),  # must be < 1
                split_ratio=Fraction(1, 2),
                sla_deadline_ticks=10,
                dispute_window_ticks=5,
            )

    def test_demo_suite_all_7_lifecycles_and_conservation(self) -> None:
        res = nc.run_demo_suite(verify_lean4=False)
        self.assertTrue(res["ok"])
        self.assertEqual(res["scenarios_passed"], 7)
        for sc in res["scenarios"]:
            self.assertTrue(sc["ok"])
            self.assertEqual(sc["conservation_drift"], "0/1")

    def test_double_settlement_premature_timeout_and_tamper_detection(self) -> None:
        spec = self._sample_spec()
        eng = nc.NotaryCodexEngine(spec)
        eng.apply_event("FUND", now_tick=10)

        with self.assertRaises(nc.PrematureTimeoutError):
            eng.apply_event("TIMEOUT_SLA", now_tick=99)

        eng.apply_event("DELIVER", now_tick=30)
        eng.apply_event("ACCEPT", now_tick=40)
        self.assertEqual(eng.phase, "SETTLED_RELEASE")

        with self.assertRaises(nc.DoubleSettlementError):
            eng.apply_event("ACCEPT", now_tick=41)

        self.assertTrue(eng.verify_audit_chain(raise_on_tamper=True)["ok"])
        tampered = copy.deepcopy([r.to_dict() for r in eng.receipts])
        tampered[0]["balances_after"]["seller"] = "999/1"
        self.assertFalse(nc.verify_audit_chain(tampered, hmac_key=eng.hmac_key)["ok"])

    def test_exhaustive_288_cell_unambiguity_and_adversarial_witness(self) -> None:
        proof = nc.prove_protocol_unambiguity()
        self.assertTrue(proof["ok"])
        cp = proof["canonical_proof"]
        self.assertTrue(cp["unambiguous"])
        self.assertEqual(cp["total_cells_checked"], 288)
        self.assertEqual(cp["exact_single_match_cells"], 288)
        self.assertEqual(cp["overlap_count"], 0)
        self.assertEqual(cp["gap_count"], 0)
        self.assertEqual(cp["max_conservation_drift"], "0/1")

        adv = proof["adversarial_overlapping_rule_test"]
        self.assertTrue(adv["rejected_as_ambiguous"])
        self.assertFalse(adv["unambiguous"])
        self.assertEqual(adv["first_witness"]["kind"], "OVERLAPPING_RULES")

    def test_lean4_proof_zero_sorry_syntax(self) -> None:
        valid_src = nc.build_lean4_codex_proof()
        canary_src = nc.build_lean4_ambiguous_canary()
        nc.check_no_sorry_or_axiom(valid_src)
        for thm in ("rule_count_is_one", "step_deterministic", "step_conserves_value", "terminal_is_absorbing"):
            self.assertIn(f"theorem {thm}", valid_src)
            self.assertIn(f"#print axioms {thm}", valid_src)
        self.assertIn("badMatchingRules", canary_src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
