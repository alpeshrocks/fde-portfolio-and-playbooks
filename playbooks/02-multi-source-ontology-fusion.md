# Playbook 02: Multi-Source Ontology Fusion

Fictional engagement: Industrial distributor master-data consolidation and credit-hold resolution (anonymized as "Ironworks Supply Group").

Connected repositories: `../operational-ontology-fusion` and `../warehouse-semantic-layer-agent`.

Live measured numbers: see [`../results/SUMMARY.md`](../results/SUMMARY.md) (generated from raw sibling JSONLs).

## Engagement Brief

- **Buyer:** Chief Data Officer, VP of Finance Operations, and Enterprise Architecture lead.
- **Problem:** Customer and order history live across an acquired ERP CSV export, a CRM JSON API, free-text invoice drops, and support tickets. Conflicting IDs trigger bogus credit holds and prevent finance analysts from answering simple account exposure questions.
- **Target outcome:** Fuse the four feeds into one governed ontology with a strict schema-drift firewall, then resolve duplicate accounts without merging legally distinct sister subsidiaries.
- **Non-goal:** Silent auto-merging of every fuzzy pair. Unresolved grey-zone pairs must surface downstream blast radius (open orders, invoices, USD exposure) before any merge executes.

## Discovery Notes

Brownfield inspection across ERP, CRM, PO, and ticket systems typically exposes four recurring gaps:

1. **Unannounced upstream schema drift.** ERP vendors rename columns, send formatted currency strings in numeric fields, introduce duplicate primary keys, or ship truncated nightly CSV drops without notice.
2. **No shared canonical key.** Only part of the active account book shares an exact tax ID or DUNS number. Acquisitions leave legacy prefixes, abbreviations, and typoed legal names across CRM and ERP.
3. **Sister-subsidiary traps.** Regional divisions of the same parent company share a domain, street corridor, or parent name fragment (for example, "North America" vs. "Midwest Logistics"). Merging them crosses credit limits, legal billing entities, and contract pricing.
4. **Raw warehouse tables confuse SQL agents.** Once fused, querying normalized raw join tables directly produces poor answer accuracy; curated SQL views and semantic contracts (as shown in `warehouse-semantic-layer-agent` / `data-analyst-agent`) are needed on top of the ontology.

## Schema-Drift Firewall SLA

Before any feed enters entity resolution or analytics views, it passes a deterministic schema-drift firewall. No LLM sits on the ingestion gate.

| Check Class | Example Fault | Firewall Action | SLA Target |
| --- | --- | --- | --- |
| Contract violation | Renamed required column (`account_name` to `cust_legal_name`) | Halt batch; alert feed owner; block downstream overwrite | Alert < 5 min |
| Type shift | Numeric `credit_limit` arrives as formatted text string | Quarantine offending rows; preserve last-known-good snapshot | Quarantine 100% |
| Integrity defect | Duplicate primary key, missing required field, bad date format | Quarantine row with drift code; emit dead-letter payload | Zero silent writes |
| Business invariant | Negative invoice total, zero order quantity, line-item mismatch | Flag record for AP reconciliation; exclude from credit-hold calc | Zero silent writes |
| Completeness check | Truncated nightly feed below row-count floor | Reject swap; retain prior verified partition | Alert < 5 min |

**Measured evidence:** See section 1 of [`../results/SUMMARY.md`](../results/SUMMARY.md) for the `fault_benchmark.jsonl` results from `../operational-ontology-fusion`. Across 10 synthetic fault scenarios, the raw baseline silently corrupted most bad records while the drift firewall caught every injected fault with zero silent corruption.

## Entity-Resolution Blast-Radius Model

Entity resolution is not symmetric. A **false negative** (failing to merge two identical records) costs manual lookup time. A **false positive** (merging two legally distinct sister subsidiaries) corrupts credit exposure, routes invoices to the wrong legal entity, and breaks tax or contract compliance.

Use the following blast-radius formula when reviewing any candidate merge inside the grey zone:

```text
Expected_Merge_Risk(pair) = P(false_merge | features) * (
    downstream_orders_exposure_usd
    + credit_limit_cross_contamination_usd
    + invoice_reroute_remediation_cost
)
```

Illustrative review tiers (thresholds must be tuned to client balance sheet):

| Tier | Condition | Routing Rule |
| --- | --- | --- |
| Auto-merge | Exact verified key match (tax ID / DUNS) with matching legal country | Automated merge with reversible audit lineage |
| Grey-zone hold | Fuzzy similarity in ambiguous band; LLM may propose evidence | Never auto-merge without checking parent/subsidiary distinction and blast radius |
| Mandatory human sign-off | Any pair sharing parent domain OR > $25,000 downstream exposure | Route to Finance Master Data steward with side-by-side order/invoice diff |

**Real risk measured in the sibling benchmark:** In `../operational-ontology-fusion/results/er_benchmark.jsonl`, adding an LLM tie-breaker (`llama3.2:latest`) on grey-zone pairs raised overall F1 over exact-key and Fellegi-Sunter rule baselines, **but** introduced false merges on `sister_subsidiary_trap` pairs with large downstream USD blast radius (exact counts and USD totals are printed live in [`../results/SUMMARY.md`](../results/SUMMARY.md)). That is why the LLM acts strictly as a reviewer copilot with mandatory subsidiary checks and reversible merge logs, never as an unattended merge writer.

## 14-Day Pilot Schedule

| Days | Milestone | Exit Gate |
| --- | --- | --- |
| Days 1-2 | Profile ERP, CRM, PO, and ticket extracts; register feed contracts | Written column, type, and invariant contract per source |
| Days 3-4 | Deploy schema-drift firewall in staging with replay of historical drops | Zero silent corruptions on 10 injected fault modes |
| Days 5-6 | Freeze 140+ labelled candidate pairs including sister-subsidiary traps | Data steward signs off match/non-match truth table |
| Days 7-8 | Benchmark exact-key, Fellegi-Sunter rules, and grey-zone LLM tie-breaker | Precision, recall, sister-trap FPR, and blast USD logged |
| Days 9-10 | Publish curated SQL views over fused ontology for analyst queries | Semantic-layer query check passes against golden SQL answers |
| Days 11-12 | Run dry-run merge queue with Finance Master Data team | Every grey-zone pair shows open orders, invoices, and USD exposure |
| Days 13-14 | Executive readout and phased cutover plan | Approved merge thresholds and rollback lineage verified |

## Failure-Mode Matrix

| Failure Mode | Trigger | Detection | Mitigation | Owner |
| --- | --- | --- | --- | --- |
| Sister-subsidiary false merge | Shared domain or similar legal prefix fools LLM | Subsidiary trap eval + legal entity ID mismatch rule | Hard-block auto-merge when tax IDs, billing ZIPs, or division tokens conflict | Data Steward |
| Silent schema rename | Vendor upgrades ERP export without changelog | Firewall detects missing required column | Fail closed; hold previous clean snapshot; notify vendor liaison | Data Eng |
| Truncated overnight file | Network glitch cuts CSV at 15% of normal rows | Row-count delta check vs. rolling 14-day median | Abort partition swap; preserve yesterday's ontology | Data Eng |
| Unparseable LLM tie-break output | Model emits prose instead of strict JSON | JSON schema validation | Default to `REVIEW_REQUIRED`; log parse failure metric | Platform Eng |
| Stale credit-hold view | Quarantine blocks batch for > 2 cycles | Freshness SLA badge in ops UI | Surface warning banner so analysts verify live ERP balance | Finance Ops |

## Go/No-Go Executive Readout

Recommend **GO to phased production** only when:

1. **Ingestion safety:** 0 silent corruptions across the client's historical fault replay and synthetic drift suite.
2. **Merge precision:** Sister-subsidiary false-merge rate stays at 0% on the auto-merge path; grey-zone LLM suggestions remain human-reviewed until blast-radius caps are enforced.
3. **Reversibility:** Every executed merge stores source lineage and supports one-command unmerge without orphaned orders.
4. **Adoption:** Finance analysts resolve credit holds using the fused ontology view faster than switching across four legacy UIs.
