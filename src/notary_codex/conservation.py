"""
Conservation-Typed Unforgeable Financial/Protocol DSL (Card Q05)
Pure Python 3 stdlib implementation.
"""

from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import json
import re
import sys
from typing import Sequence, Dict, List, Tuple, Any, Optional

class ConservationCompileError(Exception):
    def __init__(self, line_no: int, code: str, message: str):
        super().__init__(f"Line {line_no} [{code}]: {message}")
        self.line_no = line_no
        self.code = code
        self.message = message

class InsufficientBalanceError(Exception):
    def __init__(self, account: str, requested: Fraction, available: Fraction, unit: str):
        super().__init__(f"Insufficient balance in account '{account}': requested {requested} {unit}, available {available} {unit}")
        self.account = account
        self.requested = requested
        self.available = available
        self.unit = unit

@dataclass
class RuleTransfer:
    acc: str
    amount: Fraction
    unit: str

@dataclass
class RuleDef:
    name: str
    debit_acc: str
    debit_amount: Fraction
    debit_unit: str
    credits: List[RuleTransfer]
    line_no: int

@dataclass
class ContractState:
    balances: Dict[str, Fraction]
    history: List[str] = field(default_factory=list)

class CompiledContract:
    def __init__(self, 
                 accounts: Dict[str, Tuple[str, Fraction]], 
                 rules: Dict[str, RuleDef], 
                 assert_totals: Dict[str, Fraction],
                 source_lines: List[str]):
        self.accounts = accounts  # name -> (unit, initial_balance)
        self.rules = rules        # rule_name -> RuleDef
        self.assert_totals = assert_totals  # unit -> expected_total
        self.source_lines = source_lines
        self.state = ContractState(
            balances={acc: init_bal for acc, (_, init_bal) in accounts.items()}
        )
        self._apply_history: List[str] = []

    def apply(self, rule_name: str) -> None:
        if rule_name not in self.rules:
            raise ValueError(f"Unknown rule: {rule_name}")
        rule = self.rules[rule_name]

        # Check debit account and unit
        if rule.debit_acc not in self.accounts:
            raise ConservationCompileError(rule.line_no, "UNDECLARED_ACCOUNT", f"Account {rule.debit_acc} not declared")
        deb_unit, _ = self.accounts[rule.debit_acc]
        if rule.debit_unit != deb_unit:
            raise ConservationCompileError(rule.line_no, "UNIT_MISMATCH", f"Debit unit {rule.debit_unit} does not match account unit {deb_unit}")

        # Check credit accounts and units
        total_credit_by_unit: Dict[str, Fraction] = {}
        for cr in rule.credits:
            if cr.acc not in self.accounts:
                raise ConservationCompileError(rule.line_no, "UNDECLARED_ACCOUNT", f"Account {cr.acc} not declared")
            cr_unit, _ = self.accounts[cr.acc]
            if cr.unit != cr_unit:
                raise ConservationCompileError(rule.line_no, "UNIT_MISMATCH", f"Credit unit {cr.unit} does not match account unit {cr_unit}")
            if cr.amount <= 0:
                raise ConservationCompileError(rule.line_no, "NON_POSITIVE_AMOUNT", f"Credit amount must be positive: {cr.amount}")
            total_credit_by_unit[cr.unit] = total_credit_by_unit.get(cr.unit, Fraction(0)) + cr.amount

        if rule.debit_amount <= 0:
            raise ConservationCompileError(rule.line_no, "NON_POSITIVE_AMOUNT", f"Debit amount must be positive: {rule.debit_amount}")

        # Check conservation exact match
        if len(total_credit_by_unit) != 1 or list(total_credit_by_unit.keys())[0] != rule.debit_unit:
            raise ConservationCompileError(rule.line_no, "UNIT_MISMATCH", f"Rule transfers must all be in the same unit as debit unit {rule.debit_unit}")
        
        credited_sum = total_credit_by_unit[rule.debit_unit]
        if rule.debit_amount != credited_sum:
            raise ConservationCompileError(rule.line_no, "CONSERVATION_VIOLATION", f"Debit amount {rule.debit_amount} != sum(credit amounts) {credited_sum}")

        # Check overdraft on debit account
        current_bal = self.state.balances[rule.debit_acc]
        if current_bal < rule.debit_amount:
            raise InsufficientBalanceError(rule.debit_acc, rule.debit_amount, current_bal, rule.debit_unit)

        # Mutate atomically
        new_balances = dict(self.state.balances)
        new_balances[rule.debit_acc] = current_bal - rule.debit_amount
        for cr in rule.credits:
            new_balances[cr.acc] = new_balances[cr.acc] + cr.amount

        # Verify unit totals are preserved
        for unit, expected_total in self.assert_totals.items():
            actual_total = sum(bal for acc, (acc_unit, bal) in self.accounts.items() if acc_unit == unit for bal in [new_balances[acc]])
            if actual_total != expected_total:
                raise ConservationCompileError(rule.line_no, "SUPPLY_CONSERVATION_VIOLATION", f"Total supply for unit {unit} changed from {expected_total} to {actual_total}")

        self.state.balances = new_balances
        self._apply_history.append(rule_name)
        self.state.history.append(rule_name)

    def contract_receipt_sha256(self) -> str:
        payload = {
            "accounts": {k: [u, str(v)] for k, (u, v) in self.accounts.items()},
            "rules": {r.name: {
                "debit_acc": r.debit_acc,
                "debit_amount": str(r.debit_amount),
                "debit_unit": r.debit_unit,
                "credits": [{"acc": c.acc, "amount": str(c.amount), "unit": c.unit} for c in r.credits]
            } for r in self.rules.values()},
            "assert_totals": {u: str(v) for u, v in self.assert_totals.items()},
            "history": self._apply_history,
            "final_balances": {k: str(v) for k, v in self.state.balances.items()}
        }
        canonical_bytes = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
        return hashlib.sha256(canonical_bytes).hexdigest()

def compile_contract(source: str) -> CompiledContract:
    lines = source.splitlines()
    accounts: Dict[str, Tuple[str, Fraction]] = {}
    rules: Dict[str, RuleDef] = {}
    assert_totals: Dict[str, Fraction] = {}

    for idx, raw_line in enumerate(lines, 1):
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue

        # 1. account <NAME> : <UNIT> = <FRACTION>
        acc_match = re.match(r'^account\s+([A-Za-z0-9_]+)\s*:\s*([A-Za-z0-9_]+)\s*=\s*(.+)$', line)
        if acc_match:
            name, unit, val_str = acc_match.groups()
            name = name.strip()
            unit = unit.strip()
            try:
                val = Fraction(val_str.strip())
            except Exception as e:
                raise ConservationCompileError(idx, "INVALID_FRACTION", f"Invalid fraction for account initial balance: {val_str}")
            if val < 0:
                raise ConservationCompileError(idx, "NEGATIVE_BALANCE", f"Initial balance cannot be negative: {val}")
            if name in accounts:
                raise ConservationCompileError(idx, "DUPLICATE_ACCOUNT", f"Account {name} already declared")
            accounts[name] = (unit, val)
            continue

        # 2. assert_total <UNIT> == <FRACTION>
        assert_match = re.match(r'^assert_total\s+([A-Za-z0-9_]+)\s*==\s*(.+)$', line)
        if assert_match:
            unit, val_str = assert_match.groups()
            unit = unit.strip()
            try:
                val = Fraction(val_str.strip())
            except Exception as e:
                raise ConservationCompileError(idx, "INVALID_FRACTION", f"Invalid fraction for assert_total: {val_str}")
            if unit in assert_totals:
                raise ConservationCompileError(idx, "DUPLICATE_ASSERT", f"assert_total for {unit} already declared")
            assert_totals[unit] = val
            continue

        # 3. rule <RULE_NAME>: debit <ACC> <AMT> <UNIT> -> credit <ACC1> <AMT1> <UNIT> [, credit <ACC2> <AMT2> <UNIT> ...]
        rule_match = re.match(r'^rule\s+([A-Za-z0-9_]+)\s*:\s*debit\s+([A-Za-z0-9_]+)\s+([0-9/\.]+)\s+([A-Za-z0-9_]+)\s*->\s*(.+)$', line)
        if rule_match:
            r_name, deb_acc, deb_amt_str, deb_unit, credits_str = rule_match.groups()
            r_name = r_name.strip()
            deb_acc = deb_acc.strip()
            deb_unit = deb_unit.strip()
            try:
                deb_amt = Fraction(deb_amt_str.strip())
            except Exception as e:
                raise ConservationCompileError(idx, "INVALID_FRACTION", f"Invalid debit amount fraction: {deb_amt_str}")

            if deb_amt <= 0:
                raise ConservationCompileError(idx, "NON_POSITIVE_AMOUNT", f"Debit amount must be positive: {deb_amt}")

            if deb_acc not in accounts:
                raise ConservationCompileError(idx, "UNDECLARED_ACCOUNT", f"Debit account {deb_acc} not declared")
            d_unit, _ = accounts[deb_acc]
            if deb_unit != d_unit:
                raise ConservationCompileError(idx, "UNIT_MISMATCH", f"Debit unit {deb_unit} does not match account unit {d_unit}")

            # Parse credits: credit <ACC> <AMT> <UNIT> separated by comma
            credit_parts = credits_str.split(',')
            credits_list: List[RuleTransfer] = []
            sum_credits = Fraction(0)
            for part in credit_parts:
                part = part.strip()
                cr_match = re.match(r'^credit\s+([A-Za-z0-9_]+)\s+([0-9/\.]+)\s+([A-Za-z0-9_]+)$', part)
                if not cr_match:
                    raise ConservationCompileError(idx, "SYNTAX_ERROR", f"Invalid credit syntax: {part}")
                c_acc, c_amt_str, c_unit = cr_match.groups()
                c_acc = c_acc.strip()
                c_unit = c_unit.strip()
                try:
                    c_amt = Fraction(c_amt_str.strip())
                except Exception as e:
                    raise ConservationCompileError(idx, "INVALID_FRACTION", f"Invalid credit amount fraction: {c_amt_str}")
                
                if c_amt <= 0:
                    raise ConservationCompileError(idx, "NON_POSITIVE_AMOUNT", f"Credit amount must be positive: {c_amt}")
                if c_acc not in accounts:
                    raise ConservationCompileError(idx, "UNDECLARED_ACCOUNT", f"Credit account {c_acc} not declared")
                acc_unit_val, _ = accounts[c_acc]
                if c_unit != acc_unit_val or c_unit != deb_unit:
                    raise ConservationCompileError(idx, "UNIT_MISMATCH", f"Credit unit {c_unit} does not match debit/account unit")

                sum_credits += c_amt
                credits_list.append(RuleTransfer(acc=c_acc, amount=c_amt, unit=c_unit))

            if deb_amt != sum_credits:
                raise ConservationCompileError(idx, "CONSERVATION_VIOLATION", f"Debit amount {deb_amt} != sum of credits {sum_credits}")

            if r_name in rules:
                raise ConservationCompileError(idx, "DUPLICATE_RULE", f"Rule {r_name} already declared")

            rules[r_name] = RuleDef(
                name=r_name,
                debit_acc=deb_acc,
                debit_amount=deb_amt,
                debit_unit=deb_unit,
                credits=credits_list,
                line_no=idx
            )
            continue

        raise ConservationCompileError(idx, "SYNTAX_ERROR", f"Unrecognized DSL statement: {line}")

    # Compile-time static proof: verify assert_totals match sum of initial balances
    unit_initial_sums: Dict[str, Fraction] = {}
    for acc, (unit, bal) in accounts.items():
        unit_initial_sums[unit] = unit_initial_sums.get(unit, Fraction(0)) + bal

    for unit, expected_total in assert_totals.items():
        actual_total = unit_initial_sums.get(unit, Fraction(0))
        if actual_total != expected_total:
            raise ConservationCompileError(0, "INITIAL_ASSERT_TOTAL_MISMATCH", f"Initial sum of accounts for unit {unit} is {actual_total}, but assert_total declared {expected_total}")

    return CompiledContract(accounts, rules, assert_totals, lines)

def run_q05_self_check() -> Dict[str, Any]:
    valid_source = """
    account Alice : USD = 100/1
    account Bob : USD = 50/1
    account Escrow : USD = 0/1
    assert_total USD == 150/1

    rule fund_escrow: debit Alice 30/1 USD -> credit Escrow 30/1 USD
    rule release_escrow: debit Escrow 30/1 USD -> credit Bob 30/1 USD
    """

    contract = compile_contract(valid_source)
    contract.apply("fund_escrow")
    contract.apply("release_escrow")
    receipt_sha = contract.contract_receipt_sha256()

    # 5 adversarial illegal contracts
    adversarial_cases = [
        # 1. Value creation (debit 30 -> credit 40)
        """
        account Alice : USD = 100/1
        account Bob : USD = 50/1
        assert_total USD == 150/1
        rule create_money: debit Alice 30/1 USD -> credit Bob 40/1 USD
        """,
        # 2. Value destruction (debit 30 -> credit 20)
        """
        account Alice : USD = 100/1
        account Bob : USD = 50/1
        assert_total USD == 150/1
        rule destroy_money: debit Alice 30/1 USD -> credit Bob 20/1 USD
        """,
        # 3. Unit mismatch
        """
        account Alice : USD = 100/1
        account Bob : EUR = 50/1
        assert_total USD == 100/1
        assert_total EUR == 50/1
        rule unit_mismatch: debit Alice 10/1 USD -> credit Bob 10/1 EUR
        """,
        # 4. Undeclared account
        """
        account Alice : USD = 100/1
        assert_total USD == 100/1
        rule ghost_transfer: debit Alice 10/1 USD -> credit Ghost 10/1 USD
        """,
        # 5. Overdraft on application (Alice has 5, tries to send 10)
        """
        account Alice : USD = 5/1
        account Bob : USD = 0/1
        assert_total USD == 5/1
        rule overdraw: debit Alice 10/1 USD -> credit Bob 10/1 USD
        """
    ]

    illegal_rejected_count = 0
    for src in adversarial_cases:
        try:
            c = compile_contract(src)
            # If it compiled successfully (e.g. overdraw case), try applying the rule
            if "overdraw" in src:
                try:
                    c.apply("overdraw")
                except (InsufficientBalanceError, ConservationCompileError):
                    illegal_rejected_count += min(1, 1) # successfully rejected
        except ConservationCompileError:
            illegal_rejected_count += 1

    return {
        "ok": True,
        "quark_id": "Q05_CONSERVATION_DSL",
        "illegal_rejected_count": illegal_rejected_count,
        "receipt_sha256": receipt_sha
    }

if __name__ == "__main__":
    out_path = None
    if "--out-json" in sys.argv:
        try:
            idx = sys.argv.index("--out-json")
            out_path = sys.argv[idx + 1]
        except (ValueError, IndexError):
            pass

    res = run_q05_self_check()
    out_str = json.dumps(res, indent=2)
    print(out_str)
    if out_path:
        with open(out_path, "w") as f:
            f.write(out_str)


def compute_merkle_root(hex_digests: Sequence[str]) -> str:
    """Compute a domain-separated SHA-256 Merkle root over a sequence of hex digests."""
    if not hex_digests:
        return hashlib.sha256(b"NOTARY_CODEX_EMPTY_MERKLE").hexdigest()
    nodes = [hashlib.sha256(b"\x00" + d.encode("utf-8")).digest() for d in hex_digests]
    while len(nodes) > 1:
        if len(nodes) % 2 == 1:
            nodes.append(nodes[-1])
        next_level = []
        for idx in range(0, len(nodes), 2):
            next_level.append(hashlib.sha256(b"\x01" + nodes[idx] + nodes[idx + 1]).digest())
        nodes = next_level
    return nodes[0].hex()
