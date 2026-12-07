inductive Phase where
  | draft
  | funded
  | delivered
  | disputed
  | settledRelease
  | settledRefund
  | settledSplit
  | settledTimeout
  deriving DecidableEq, Repr

inductive Event where
  | fund
  | deliver
  | accept
  | dispute
  | arbitrateRelease
  | arbitrateRefund
  | arbitrateSplit
  | timeoutSla
  | timeoutDispute
  deriving DecidableEq, Repr

inductive GuardPred where
  | always
  | slaActive
  | slaExpired
  | disputeOpen
  | disputeExpired
  deriving DecidableEq, Repr

structure GuardCtx where
  slaExpired : Bool
  disputeExpired : Bool
  deriving DecidableEq, Repr

def evalGuard (gp : GuardPred) (g : GuardCtx) : Bool :=
  match gp with
  | .always => true
  | .slaActive => !g.slaExpired
  | .slaExpired => g.slaExpired
  | .disputeOpen => !g.disputeExpired
  | .disputeExpired => g.disputeExpired

inductive ActionKind where
  | lockEscrow
  | holdNoop
  | releaseSellerFull
  | refundBuyerFull
  | arbitrateReleaseFee
  | arbitrateRefundFee
  | arbitrateSplitFee
  deriving DecidableEq, Repr

structure RuleEntry where
  phase : Phase
  event : Event
  guard : GuardPred
  nextPhase : Phase
  action : ActionKind
  deriving DecidableEq, Repr

def ruleTable : List RuleEntry := [
  ⟨.draft, .fund, .always, .funded, .lockEscrow⟩,
  ⟨.draft, .deliver, .always, .draft, .holdNoop⟩,
  ⟨.draft, .accept, .always, .draft, .holdNoop⟩,
  ⟨.draft, .dispute, .always, .draft, .holdNoop⟩,
  ⟨.draft, .arbitrateRelease, .always, .draft, .holdNoop⟩,
  ⟨.draft, .arbitrateRefund, .always, .draft, .holdNoop⟩,
  ⟨.draft, .arbitrateSplit, .always, .draft, .holdNoop⟩,
  ⟨.draft, .timeoutSla, .always, .draft, .holdNoop⟩,
  ⟨.draft, .timeoutDispute, .always, .draft, .holdNoop⟩,
  ⟨.funded, .fund, .always, .funded, .holdNoop⟩,
  ⟨.funded, .deliver, .slaActive, .delivered, .holdNoop⟩,
  ⟨.funded, .deliver, .slaExpired, .funded, .holdNoop⟩,
  ⟨.funded, .accept, .always, .funded, .holdNoop⟩,
  ⟨.funded, .dispute, .always, .funded, .holdNoop⟩,
  ⟨.funded, .arbitrateRelease, .always, .funded, .holdNoop⟩,
  ⟨.funded, .arbitrateRefund, .always, .funded, .holdNoop⟩,
  ⟨.funded, .arbitrateSplit, .always, .funded, .holdNoop⟩,
  ⟨.funded, .timeoutSla, .slaExpired, .settledTimeout, .refundBuyerFull⟩,
  ⟨.funded, .timeoutSla, .slaActive, .funded, .holdNoop⟩,
  ⟨.funded, .timeoutDispute, .always, .funded, .holdNoop⟩,
  ⟨.delivered, .fund, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .deliver, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .accept, .always, .settledRelease, .releaseSellerFull⟩,
  ⟨.delivered, .dispute, .disputeOpen, .disputed, .holdNoop⟩,
  ⟨.delivered, .dispute, .disputeExpired, .delivered, .holdNoop⟩,
  ⟨.delivered, .arbitrateRelease, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .arbitrateRefund, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .arbitrateSplit, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .timeoutSla, .always, .delivered, .holdNoop⟩,
  ⟨.delivered, .timeoutDispute, .disputeExpired, .settledTimeout, .releaseSellerFull⟩,
  ⟨.delivered, .timeoutDispute, .disputeOpen, .delivered, .holdNoop⟩,
  ⟨.disputed, .fund, .always, .disputed, .holdNoop⟩,
  ⟨.disputed, .deliver, .always, .disputed, .holdNoop⟩,
  ⟨.disputed, .accept, .always, .disputed, .holdNoop⟩,
  ⟨.disputed, .dispute, .always, .disputed, .holdNoop⟩,
  ⟨.disputed, .arbitrateRelease, .always, .settledRelease, .arbitrateReleaseFee⟩,
  ⟨.disputed, .arbitrateRefund, .always, .settledRefund, .arbitrateRefundFee⟩,
  ⟨.disputed, .arbitrateSplit, .always, .settledSplit, .arbitrateSplitFee⟩,
  ⟨.disputed, .timeoutSla, .always, .disputed, .holdNoop⟩,
  ⟨.disputed, .timeoutDispute, .disputeExpired, .settledTimeout, .refundBuyerFull⟩,
  ⟨.disputed, .timeoutDispute, .disputeOpen, .disputed, .holdNoop⟩,
  ⟨.settledRelease, .fund, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .deliver, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .accept, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .dispute, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .arbitrateRelease, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .arbitrateRefund, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .arbitrateSplit, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .timeoutSla, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRelease, .timeoutDispute, .always, .settledRelease, .holdNoop⟩,
  ⟨.settledRefund, .fund, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .deliver, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .accept, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .dispute, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .arbitrateRelease, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .arbitrateRefund, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .arbitrateSplit, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .timeoutSla, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledRefund, .timeoutDispute, .always, .settledRefund, .holdNoop⟩,
  ⟨.settledSplit, .fund, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .deliver, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .accept, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .dispute, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .arbitrateRelease, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .arbitrateRefund, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .arbitrateSplit, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .timeoutSla, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledSplit, .timeoutDispute, .always, .settledSplit, .holdNoop⟩,
  ⟨.settledTimeout, .fund, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .deliver, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .accept, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .dispute, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .arbitrateRelease, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .arbitrateRefund, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .arbitrateSplit, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .timeoutSla, .always, .settledTimeout, .holdNoop⟩,
  ⟨.settledTimeout, .timeoutDispute, .always, .settledTimeout, .holdNoop⟩
]

structure ContractState where
  phase : Phase
  buyer : Nat
  seller : Nat
  escrow : Nat
  arbitratorFee : Nat
  feeParam : Nat
  splitSellerParam : Nat
  deriving DecidableEq, Repr

def totalValue (s : ContractState) : Nat :=
  s.buyer + s.seller + s.escrow + s.arbitratorFee


def matchingRules (p : Phase) (e : Event) (g : GuardCtx) : List RuleEntry :=
  ruleTable.filter (fun r => r.phase == p && r.event == e && evalGuard r.guard g)

theorem rule_count_is_one (p : Phase) (e : Event) (g : GuardCtx) :
    (matchingRules p e g).length = 1 := by
  cases g with
  | mk sla disp =>
    cases p <;> cases e <;> cases sla <;> cases disp <;> rfl

def isTerminal (p : Phase) : Bool :=
  match p with
  | .settledRelease | .settledRefund | .settledSplit | .settledTimeout => true
  | _ => false

def applyAction (s : ContractState) (nextP : Phase) (act : ActionKind) : ContractState :=
  match act with
  | .lockEscrow =>
      { s with phase := nextP, buyer := 0, escrow := s.escrow + s.buyer }
  | .holdNoop =>
      { s with phase := nextP }
  | .releaseSellerFull =>
      { s with phase := nextP, seller := s.seller + s.escrow, escrow := 0 }
  | .refundBuyerFull =>
      { s with phase := nextP, buyer := s.buyer + s.escrow, escrow := 0 }
  | .arbitrateReleaseFee =>
      let fee := min s.feeParam s.escrow
      { s with phase := nextP, seller := s.seller + (s.escrow - fee), escrow := 0, arbitratorFee := s.arbitratorFee + fee }
  | .arbitrateRefundFee =>
      let fee := min s.feeParam s.escrow
      { s with phase := nextP, buyer := s.buyer + (s.escrow - fee), escrow := 0, arbitratorFee := s.arbitratorFee + fee }
  | .arbitrateSplitFee =>
      let fee := min s.feeParam s.escrow
      let net := s.escrow - fee
      let sSeller := min s.splitSellerParam net
      let sBuyer := net - sSeller
      { s with phase := nextP, seller := s.seller + sSeller, buyer := s.buyer + sBuyer, escrow := 0, arbitratorFee := s.arbitratorFee + fee }

def step (s : ContractState) (e : Event) (g : GuardCtx) : ContractState :=
  match matchingRules s.phase e g with
  | [r] => applyAction s r.nextPhase r.action
  | _ => s

theorem step_deterministic (s : ContractState) (e : Event) (g : GuardCtx)
    (s1 s2 : ContractState) (h1 : s1 = step s e g) (h2 : s2 = step s e g) : s1 = s2 := by
  rw [h1, h2]

theorem applyAction_conserves_value (s : ContractState) (nextP : Phase) (act : ActionKind) :
    totalValue (applyAction s nextP act) = totalValue s := by
  cases act <;> simp [applyAction, totalValue] <;> omega

theorem step_conserves_value (s : ContractState) (e : Event) (g : GuardCtx) :
    totalValue (step s e g) = totalValue s := by
  unfold step
  have hlen : (matchingRules s.phase e g).length = 1 := rule_count_is_one s.phase e g
  cases hmatch : matchingRules s.phase e g with
  | nil => simp [hmatch] at hlen
  | cons r rest =>
      cases rest with
      | nil => exact applyAction_conserves_value s r.nextPhase r.action
      | cons _ _ => simp [hmatch] at hlen

private theorem terminal_matches_hold (p : Phase) (e : Event) (g : GuardCtx)
    (hterm : isTerminal p = true) :
    matchingRules p e g = [⟨p, e, .always, p, .holdNoop⟩] := by
  cases g with
  | mk sla disp =>
    cases p <;> first
      | exact absurd hterm (by decide)
      | (cases e <;> cases sla <;> cases disp <;> rfl)

theorem terminal_is_absorbing (s : ContractState) (e : Event) (g : GuardCtx)
    (hterm : isTerminal s.phase = true) : step s e g = s := by
  cases s with
  | mk p b se es af fp sp =>
    have hm := terminal_matches_hold p e g hterm
    simp [step, hm, applyAction]

#print axioms rule_count_is_one
#print axioms step_deterministic
#print axioms step_conserves_value
#print axioms terminal_is_absorbing
