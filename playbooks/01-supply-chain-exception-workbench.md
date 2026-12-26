# Playbook 01: Supply Chain Exception Workbench

Fictional engagement: Freight and warehouse claims triage for a regional 3PL distributor (anonymized as "Harborline Freight").

Connected repositories: `../ops-copilot-workbench` and `../durable-agent-orchestrator`.

Live measured numbers: see [`../results/SUMMARY.md`](../results/SUMMARY.md) (generated from raw sibling JSONLs).

## Engagement Brief

- **Buyer:** VP of Operations and Director of Accounts Payable.
- **Problem:** Analysts manually reconcile bills of lading (BOLs), purchase orders (POs), receiving reports, and carrier invoices across four systems when freight damage or short-ship claims arrive.
- **Target outcome:** Cut manual triage time on clean, well-documented claims while guaranteeing zero ungrounded auto-credits and zero half-committed writebacks across ERP, AP ledger, WMS, and notification systems.
- **Non-goal:** Fully autonomous approval on ambiguous, illegible, or policy-exception claims. Those must abstain and route to a human analyst with cited evidence.

## Discovery Notes

During week-zero discovery interviews (ops leads, AP clerks, warehouse managers), four operational realities surfaced:

1. **Document layout drift breaks regex pipelines.** Standard carrier forms parse cleanly with templates, but email threads, free-form prose notes, and scanned PDF remarks break field rules immediately.
2. **Silent guessing is more expensive than abstaining.** When a required attachment is missing (for example, photo evidence or a signed receiving exception), an agent that guesses a credit decision creates downstream AP disputes and audit findings.
3. **Partial writebacks corrupt the AP ledger.** Issuing a credit requires writing to four separate systems. When step 3 times out, a naive sequential loop leaves orphaned rows or double-posts credits on retry.
4. **Analysts trust evidence, not confidence scores.** Reviewers only adopt triage recommendations when every extracted field points to an exact source span they can click and verify.

## Pain and Quantified ROI Model

All customer volume, wage, and error-cost figures below are **illustrative assumptions** for scoping a pilot, not measured client telemetry. Measured technical metrics come from [`../results/SUMMARY.md`](../results/SUMMARY.md).

| Assumption (illustrative) | Value | Basis |
| --- | ---: | --- |
| Monthly exception claims | 4,000 | Mid-market regional 3PL estimate |
| Manual analyst time per claim | 11 min | Discovery shadowing assumption |
| Fully loaded analyst rate | $42/hr | Ops + AP blended cost assumption |
| Current manual triage cost / mo | $30,800 | `4,000 * (11 / 60) * $42` |
| Eligible auto-triage share (verified) | 45% | Anchored to grounded-gate coverage range in `ops-copilot-workbench` |
| Residual review time on auto-triaged (spot check) | 1.5 min | Audit sampling assumption |
| Mean cost of a false auto-credit | $850 | Dispute + recovery assumption |
| Mean cost of an orphaned/duplicate writeback | $140 | AP reconciliation labor assumption |

**Illustrative monthly impact at 45% verified coverage:**

- **Analyst hours saved:** `1,800 * (9.5 / 60) = 285 hrs/mo` (`$11,970/mo`, or `$143,640/yr`).
- **Avoided false-action exposure:** Unverified direct LLM extraction took false actions on every unresolvable fixture in the synthetic benchmark (`ops-copilot-workbench`). Blocking unresolvable claims via citation verification prevents silent auto-credits from scaling with volume.
- **Payback condition:** Pilot engineering cost must stay below ~2-3 months of steady-state savings; otherwise narrow scope to the highest-volume carrier templates first.

## Architecture Decision Record

**Decision:** Use structured LLM extraction with deterministic citation-span verification, selective abstention, and Saga-based compensating writebacks.

**Alternative rejected:** Naive tool-calling loop that extracts fields with a prompt, skips independent span checks, and performs sequential REST writes with blind retries.

| Dimension | Naive Tool Loop | Grounded Extraction + Abstention + Saga |
| --- | --- | --- |
| Unresolvable claims | Acts anyway when prompt pressures a decision | Abstains and routes to human queue when citations fail verification |
| Prose / messy layouts | Works better than regex templates | Works better than regex templates, with verification guarding against hallucinated values |
| Multi-system writeback faults | Leaves orphaned records or double-posts on retry | Executes compensating rollbacks in reverse order and enforces idempotency keys |
| Auditability | Free-text explanation only | Field-level source spans linked to exact document sections |
| Latency trade-off | Lower if skipping checks | Slower per claim on local CPU/7B models; run asynchronously behind a queue |

**Measured evidence supporting this decision:** See section 2 of [`../results/SUMMARY.md`](../results/SUMMARY.md) for the exact `extraction_eval.jsonl` and `saga_chaos.jsonl` results from `../ops-copilot-workbench`.

- Note the honest trade-off observed on local `llama3.2:latest`: field extraction stays high on both standard and prose layouts, while citation verification slashes false actions on unresolvable cases at the cost of lower auto-action coverage and ~22 s/case latency on a contended laptop. A faster model or batched GPU serving is required before synchronous UX.

## 14-Day Pilot Schedule

| Days | Milestone | Exit Gate |
| --- | --- | --- |
| Days 1-2 | Frozen sample of 100 historical claims (standard, prose, unresolvable) | Labelled gold set signed off by AP lead |
| Days 3-4 | Wire read-only extractors and citation span verifier | Zero unhandled parser crashes; exact diff vs. gold spans logged |
| Days 5-6 | Implement idempotency keys and Saga compensating handlers in staging | 100% ledger reconciliation under injected step-1..4 faults |
| Days 7-8 | Run shadow extraction alongside analyst queue (no live writes) | False-action rate on unresolvable cases = 0% |
| Days 9-10 | Review abstention reasons and add missing document-section rules | Reviewer override rate logged by root-cause category |
| Days 11-12 | Enable human-in-the-loop approval UI with clickable citations | Median reviewer decision time drops below baseline |
| Days 13-14 | Executive readout and go/no-go decision | Signed decision memo with rollback trigger thresholds |

## Failure-Mode Matrix

| Failure Mode | Trigger | Detection | Mitigation | Owner |
| --- | --- | --- | --- | --- |
| Hallucinated claim amount | OCR error or ambiguous prose email | Field value does not match cited span | Hard abstain; send to human queue with highlighted mismatch | Ops Eng |
| Missing supporting evidence | Unattached photos or unsigned BOL | Required evidence checklist incomplete | Force `ABSTAIN_MISSING_EVIDENCE` regardless of LLM output | AP Lead |
| Partial writeback timeout | Step 3 (AP ledger or WMS) returns 503 | Saga state machine timeout | Run compensating rollbacks for steps 1-2; alert on-call | Platform Eng |
| Duplicate credit on retry | Caller retries after network drop | Deterministic idempotency key collision | Return prior receipt instead of posting a second credit | Platform Eng |
| Latency spike under batch load | End-of-month claim surge | Queue depth & p95 elapsed-ms alert | Async queue with backpressure; keep legacy template fast-path for clean forms | SRE |

## Go/No-Go Executive Readout

Recommend **GO to staged pilot** only when all four conditions hold on the frozen client sample:

1. **Safety:** 0% false auto-actions on unresolvable cases (with sample size and Wilson 95% upper bound reported explicitly).
2. **Integrity:** 100% balanced ledger and 0 double charges across injected fault tests (`durable-agent-orchestrator` / `ops-copilot-workbench` harness).
3. **Economics:** Verified auto-action coverage times net analyst time saved beats operating + hosting cost over a 90-day horizon.
4. **Latency:** Async p95 turnaround meets the AP team's SLA (typically < 2 minutes for queue triage).

If condition 1 or 2 fails, hold at shadow mode. If only condition 3 misses, keep the citation-assisted UI for analysts (faster human review) instead of chasing full auto-approval.
