# Playbook 03: Regulated Dispute Shadow Rollout

Fictional engagement: Regulated B2B dispute automation with joint VP Operations and InfoSec sign-off (anonymized as "Meridian Commercial Payments").

Connected repositories: `../ai-shadow-deployment-gate`, `../enterprise-pii-dlp-gateway`, and `../agent-policy-compiler`.

Live measured numbers: see [`../results/SUMMARY.md`](../results/SUMMARY.md) (generated from raw sibling JSONLs).

## Engagement Brief

- **Buyers:** VP of Operations (throughput and unit cost) and CISO / InfoSec Lead (zero PII egress, tenant isolation, air-gapped deployability).
- **Problem:** A legacy rules engine approves too many fraudulent or high-value edge disputes and denies valid strategic-vendor claims. Operations wants an LLM replacement, but InfoSec will not allow raw customer data outside the boundary, and Finance refuses to promote based on accuracy alone.
- **Target outcome:** Wrap the candidate model behind a deterministic PII/DLP gateway and tenant-isolated proxy, run it in shadow mode under an asymmetric dollar-weighted gate, and promote only when both tail-risk and security gates pass.
- **Non-goal:** Replacing human review on high-dollar tail disputes or accepting SME feedback patches directly into production prompts without regression gating.

## Stakeholder Discovery

Running joint Ops + InfoSec discovery surfaces competing constraints that must be reconciled before Day 1:

- **VP Operations:** Tracks handling time, escalation rate, and dispute leakage. Frustrated by rigid legacy rules that break during seasonal vendor grace periods and new split-invoice fraud patterns.
- **Finance Controller:** Cares about asymmetric dollar loss. A false auto-approve loses the full claim value; a false auto-deny incurs rework plus vendor relationship cost; human review costs a flat hourly fee.
- **InfoSec / Compliance:** Demands proof against cross-tenant cache bleed, accidental redaction of non-PII operational IDs (like IP versions or internal ticket codes), air-gapped TLS/proxy misconfigurations, and reversible tokenization before any model sees text.
- **SME Reviewers:** Override bad decisions daily, but roughly 10-15% of fast overrides contain human noise. Blindly turning overrides into rules injects new regressions.

## Asymmetric Dollar-Weighted Expected-Loss Model

Accuracy treats a $12 review error identically to a $5,300 false auto-approval. Production dispute gating must price decisions in dollars (illustrative parameters matching `ai-shadow-deployment-gate` harness defaults):

```text
Cost(AUTO_APPROVE, invalid) = full_claim_value_usd
Cost(AUTO_DENY, valid)      = rework_fee_usd + 0.08 * claim_value_usd
Cost(ESCALATE_TO_HUMAN, *)  = human_review_cost_usd
```

| Metric | Why Accuracy Alone Fails | What the Dollar Gate Enforces |
| --- | --- | --- |
| Headline accuracy | Can hit 78%+ while losing $146k+/1k cases on high-dollar false approvals | Requires net savings per 1,000 cases vs. legacy baseline (bootstrap 95% CI) |
| Tail loss | Invisible inside unweighted mean accuracy | Hard cap on single-case max loss (`ROLLBACK` / `HOLD` on tail violations) |
| Distribution drift | Silent when claim sizes shift up or split-invoice fraud spikes | PSI and KS drift checks force `CANARY` or human escalation under `ALERT` |

**Measured evidence:** See section 3 of [`../results/SUMMARY.md`](../results/SUMMARY.md) for the live `gate_comparison.jsonl` results from `../ai-shadow-deployment-gate`. Adding a dollar-weighted gate converts catastrophic raw tail losses into bounded review costs while explicitly restricting rollout to `CANARY` whenever distribution drift is in `ALERT`.

## PII/DLP and Air-Gapped Security Review Checklist

Every item below must pass automated verification in the client VPC before shadow traffic connects. Live benchmark evidence sits in section 4 of [`../results/SUMMARY.md`](../results/SUMMARY.md) (`../enterprise-pii-dlp-gateway`).

- [ ] **Hybrid PII detection enabled** (regex + checksum/context validators, never naive regex alone to avoid flagging semantic versions, order IDs, and internal tokens as PII).
- [ ] **Reversible tokenization verified** with zero raw SSN, email, or account values reaching the model prompt log; paired downstream utility delta measured on the target model.
- [ ] **Strict tenant isolation** enforced on response caches, token vaults, and invalid-tenant error paths (`0` leaks across cache-collision and cross-tenant probes).
- [ ] **Air-gapped preflight passed** (TLS CA bundle present, outbound proxy vars blocked in air-gap mode, no stray external egress hosts, local endpoint reachable).
- [ ] **Deterministic policy compiler active** (`agent-policy-compiler`) so approval ceilings and vendor-tier rules run outside the model prompt.
- [ ] **Audit trail immutable** storing tokenized request hash, policy verdict, model version, and final human disposition.

## Shadow-to-Canary Promotion Rubric

| Stage | Traffic Split | Entry Criteria | Automatic Rollback Trigger |
| --- | --- | --- | --- |
| Stage 0: Offline Replay | 0% live | Preflight 100%, tenant isolation 0 leaks, frozen Day-1 replay complete | Any failed security check or schema parse error > 1% |
| Stage 1: Dark Shadow | 100% copy, 0% action | Tokenized prompts only; legacy rules still execute decisions | PII leak detected or p95 latency exceeds SLA budget |
| Stage 2: Bounded Canary | 5-10% low-dollar slice | Dollar-weighted gate shows positive savings vs. legacy; single-case tail cap active | Single false approval above canary cap or PSI/KS drift moves to `ALERT` |
| Stage 3: Expanded Rollout | 25-50% eligible tiers | Bootstrap 95% CI of savings/1k strictly > $0; 14 clean days without rollback | Two consecutive weekly CI lower bounds crossing <= $0 |

Note: Never promote straight from Stage 1 to 100% traffic when distribution drift is active. In the `ai-shadow-deployment-gate` benchmark, `offline_heuristic_candidate` cleared a naive 75% accuracy gate even while losing money vs. legacy; the dollar-weighted gate caught it immediately.

## SME Feedback Flywheel and Regression Blind-Spot Mitigation

The biggest hidden risk discovered in the sibling repo build is **golden-set blind spots**:

- In `../ai-shadow-deployment-gate/results/flywheel_comparison.jsonl`, when 15% of SME overrides were noisy, **the Day-1 golden regression gate missed harmful patches** because the Day-1 slice did not contain the Day-15/Day-30 failure patterns those patches broke (exact blocked/missed counts are reported live in [`../results/SUMMARY.md`](../results/SUMMARY.md)).

Required mitigations before automating any feedback-to-rule loop:

1. **Stratified regression suite:** Every accepted patch must pass not only Day-1 clean cases, but also synthetic adversarial variants (split invoices, duplicate IDs, high-value tails, non-USD currencies).
2. **Two-reviewer quorum:** Any rule patch changing an outcome toward `AUTO_APPROVE` requires sign-off from both Ops and Risk/Finance.
3. **Quarantine window:** Promote accepted feedback patches into shadow mode for 72 hours before enabling them on canary traffic.
4. **Separate safety rules from taste:** Hard fraud blocks belong in deterministic code (`agent-policy-compiler`), never in few-shot prompt examples.

## 14-Day Pilot Schedule

| Days | Milestone | Exit Gate |
| --- | --- | --- |
| Days 1-2 | Joint Ops + InfoSec kickoff; run air-gapped preflight checks | All preflight checks green; zero outbound proxy leaks |
| Days 3-4 | Deploy PII/DLP gateway and tenant-isolation probe suite | Hybrid detector precision/recall validated; 0/40 tenant leaks |
| Days 5-6 | Measure raw vs. tokenized utility on target local model | Utility delta and token overhead documented with load average |
| Days 7-8 | Mirror 100% dispute traffic into dark shadow store | Dollar-weighted ledger and PSI/KS drift dashboard live |
| Days 9-10 | Score candidate vs. legacy rules and all-human baseline | Bootstrap 95% CI savings/1k and max single-case loss computed |
| Days 11-12 | Run simulated 15% noisy SME feedback flywheel test | Blind-spot patches logged and adversarial regression tests added |
| Days 13-14 | Joint VP Ops + CISO executive readout | Signed decision: remain shadow, bounded canary, or rollback |

## Failure-Mode Matrix

| Failure Mode | Trigger | Detection | Mitigation | Owner |
| --- | --- | --- | --- | --- |
| Cross-tenant cache bleed | Shared prompt/response cache key omits tenant ID | Automated tenant-isolation probe suite in CI | Namespace every cache and vault key by authenticated tenant ID | InfoSec Eng |
| Over-redaction breaks triage | Naive regex masks ticket IDs or versions | Trap false-redaction benchmark | Use hybrid detector with checksum and context guards | ML Eng |
| Catastrophic tail false approval | High-dollar drifted dispute slips past raw LLM | Dollar-weighted gate + max single-case cap | Force escalation above dollar threshold; cap canary exposure | Risk / Finance |
| Noisy SME rule poisons production | Unvetted override converts into prompt rule | Stratified adversarial regression gate | Block auto-promote on `AUTO_APPROVE` patches; require quorum | Ops Lead |
| Model comparison gap | Single small model (3B) tested on laptop | Runbook tracks untested larger/coder models | Re-run shadow replay on 7B+ model before final budget approval | ML Eng |

## Go/No-Go Executive Readout

Recommend **GO to Stage 2 Bounded Canary** only when:

1. **InfoSec sign-off:** Zero tenant-isolation leaks, hybrid PII detection validated against operational traps, and air-gapped preflight green.
2. **Economic gate:** Positive net savings per 1,000 cases vs. legacy with bounded max single-case loss.
3. **Drift discipline:** Active PSI/KS alerts restrict traffic to canary caps until drift resolves or the model is retrained/prompted.
4. **Flywheel guardrail:** Noisy-SME patches cannot bypass an adversarial regression set that covers split-invoice and duplicate-claim failure modes.

Until all four hold, keep the system in dark shadow mode collecting tokenized telemetry.
