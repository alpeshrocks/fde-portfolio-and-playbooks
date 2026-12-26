# Cross-Repo FDE Benchmark Summary

Generated directly from raw sibling JSONL artifacts by `scripts/aggregate_fde_results.py`. No numbers are hardcoded.

## 1. `operational-ontology-fusion`

### Entity Resolution (`../operational-ontology-fusion/results/er_benchmark.jsonl`)

| Method | Model | n | Precision (95% CI) | Recall (95% CI) | F1 | Sister-Trap FP (95% CI) | Blast USD (Orders/Inv) | LLM Calls (Parse Fails) |
| --- | --- | ---: | --- | --- | ---: | --- | --- | ---: |
| `exact` | `exact-key` | 140 | 100.0% (39/39, 95% CI 91.0-100.0%) | 52.0% (39/75, 95% CI 40.9-62.9%) | 0.684 | 0.0% (0/40, 95% CI 0.0-8.8%) | $0 (0/0) | 0 (0) |
| `fuzzy` | `fellegi-sunter-rules` | 140 | 100.0% (62/62, 95% CI 94.2-100.0%) | 82.7% (62/75, 95% CI 72.6-89.6%) | 0.905 | 0.0% (0/40, 95% CI 0.0-8.8%) | $0 (0/0) | 0 (0) |
| `hybrid` | `llama3.2:latest` | 140 | 96.2% (75/78, 95% CI 89.3-98.7%) | 100.0% (75/75, 95% CI 95.1-100.0%) | 0.980 | 7.5% (3/40, 95% CI 2.6-19.9%) | $621,212 (80/41) | 34 (0) |
| `hybrid` | `qwen2.5-coder:latest` | 140 | 100.0% (66/66, 95% CI 94.5-100.0%) | 88.0% (66/75, 95% CI 78.7-93.6%) | 0.936 | 0.0% (0/40, 95% CI 0.0-8.8%) | $0 (0/0) | 34 (0) |

### Schema-Drift Firewall (`../operational-ontology-fusion/results/fault_benchmark.jsonl`)

- Scenarios tested: 10 | Bad records injected: 21
- Raw baseline silently corrupted: 90.5% (19/21, 95% CI 71.1-97.3%)
- Drift firewall caught: 100.0% (21/21, 95% CI 84.5-100.0%) (quarantined: 14)
- Drift firewall silently corrupted: 0.0% (0/21, 95% CI 0.0-15.5%)

## 2. `ops-copilot-workbench`

### Grounded Extraction & Abstention (`../ops-copilot-workbench/results/extraction_eval.jsonl`)

| Method | Cases | Field Accuracy (95% CI) | Citation Accuracy (95% CI) | False Action on Unresolvable (95% CI) | Auto-Act Coverage | Errors | Mean ms |
| --- | ---: | --- | --- | --- | --- | ---: | ---: |
| `ollama_direct:llama3.2:latest` | 30 | 94.6% (369/390, 95% CI 91.9-96.5%) | 83.3% (150/180, 95% CI 77.2-88.1%) | 100.0% (8/8, 95% CI 67.6-100.0%) | 30/30 (100.0%) | 0 | 18528.8 |
| `ollama_direct:qwen2.5-coder:latest` | 21 (partial) | 97.1% (265/273, 95% CI 94.3-98.5%) | 100.0% (126/126, 95% CI 97.0-100.0%) | 75.0% (6/8, 95% CI 40.9-92.9%) | 19/21 (90.5%) | 0 | 44439.1 |
| `ollama_verified:llama3.2:latest` | 30 | 94.6% (369/390, 95% CI 91.9-96.5%) | 83.3% (150/180, 95% CI 77.2-88.1%) | 0.0% (0/8, 95% CI 0.0-32.4%) | 17/30 (56.7%) | 0 | 18528.8 |
| `ollama_verified:qwen2.5-coder:latest` | 21 (partial) | 97.1% (265/273, 95% CI 94.3-98.5%) | 100.0% (126/126, 95% CI 97.0-100.0%) | 0.0% (0/8, 95% CI 0.0-32.4%) | 8/21 (38.1%) | 0 | 44439.1 |
| `regex_baseline` | 30 | 73.3% (286/390, 95% CI 68.7-77.5%) | 73.3% (132/180, 95% CI 66.4-79.3%) | 0.0% (0/8, 95% CI 0.0-32.4%) | 14/30 (46.7%) | 0 | 1.6 |

### Saga Writeback Chaos (`../ops-copilot-workbench/results/saga_chaos.jsonl`)

| Method | Workflows | Orphaned Records (95% CI) | Double Charges | Ledger Integrity Pass (95% CI) | Mean ms |
| --- | ---: | --- | ---: | --- | ---: |
| `naive_sequential` | 100 | 38.0% (38/100, 95% CI 29.1-47.8%) | 12/100 | 62.0% (62/100, 95% CI 52.2-70.9%) | 0.76 |
| `plan_saga` | 100 | 0.0% (0/100, 95% CI 0.0-3.7%) | 0/100 | 100.0% (100/100, 95% CI 96.3-100.0%) | 0.88 |

## 3. `ai-shadow-deployment-gate`

### Shadow Model Runs (`../ai-shadow-deployment-gate/results/`)

| File | Status | Model | Cases | Mean ms | Total Tokens | Parse Errors |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| `ollama_llama32.jsonl` | ok | `ollama:llama3.2:latest` | 120 | 2586.1 | 41,899 | 0 |
| `ollama_qwen25coder.jsonl` | ok | `ollama:qwen2.5-coder:latest` | 120 | 8587.7 | 44,626 | 0 |
| `offline_heuristic.jsonl` | ok | `offline_heuristic_candidate` | 120 | 0.0 | 0 | 0 |

### Promotion Gate Decisions, All Slices (`../ai-shadow-deployment-gate/results/gate_comparison.jsonl`)

Rows parsed: 16 (showing `slice_name=all`).

| Pipeline | Gate Type | Decision | Accuracy | Savings/1k [95% CI] | Max Loss | Drift |
| --- | --- | --- | ---: | --- | ---: | --- |
| `ollama:llama3.2:latest` | `accuracy_only` | **HOLD** | 54.2% | -$100,790 [-$302,965, $78,840] | $5,387 | OK |
| `ollama:llama3.2:latest` | `dollar_weighted` | **ROLLBACK** | 54.2% | -$100,790 [-$302,965, $78,840] | $5,387 | ALERT |
| `ollama:llama3.2:latest+dollar_gate` | `dollar_weighted` | **CANARY** | 50.8% | $196,971 [$112,850, $287,012] | $12 | ALERT |
| `ollama:llama3.2:latest+dollar_gate+sme_clean` | `dollar_weighted` | **CANARY** | 50.8% | $196,971 [$112,850, $287,012] | $12 | ALERT |

### SME Feedback Flywheel (`../ai-shadow-deployment-gate/results/flywheel_comparison.jsonl`)

| Label | Mode | Noise | Overrides (Noisy) | Proposed | Accepted | Blocked | Harmful (Blocked / Missed) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `ollama:llama3.2:latest` | `clean_sme` | 0% | 12 (0) | 3 | 3 | 0 | 0 (0 / 0) |
| `ollama:llama3.2:latest` | `noisy_sme_15pct` | 15% | 14 (2) | 5 | 5 | 0 | 2 (0 / 2) |

## 4. `enterprise-pii-dlp-gateway`

### PII Detection (`../enterprise-pii-dlp-gateway/results/pii_detection.jsonl`)

| Detector | Records | Precision (95% CI) | Recall (95% CI) | F1 | Trap False-Redaction (95% CI) | Median ms |
| --- | ---: | --- | --- | ---: | --- | ---: |
| `naive_regex` | 80 | 50.0% (130/260, 95% CI 44.0-56.0%) | 56.5% (130/230, 95% CI 50.1-62.8%) | 53.1% | 81.2% (130/160, 95% CI 74.5-86.5%) | 0.06 |
| `hybrid` | 80 | 100.0% (230/230, 95% CI 98.4-100.0%) | 100.0% (230/230, 95% CI 98.4-100.0%) | 100.0% | 0.0% (0/160, 95% CI 0.0-2.3%) | 0.13 |

### Downstream Redaction Utility (Local Ollama)

#### `llama3.2:latest` (`utility_ollama_llama3_2_latest.jsonl`) (load avg: [36.83, 36.04, 26.11])

| Mode | Tasks | Accuracy (95% CI) | Mean Prompt Tokens | Median s |
| --- | ---: | --- | ---: | ---: |
| `raw` | 30 | 76.7% (23/30, 95% CI 59.1-88.2%) | 83.6 | 0.43 |
| `tokenized` | 30 | 80.0% (24/30, 95% CI 62.7-90.5%) | 80.0 | 0.40 |

Paired delta (tokenized - raw): accuracy `+3.3 pp`, prompt tokens `-3.6`.

#### `qwen2.5-coder:latest` (`utility_ollama_qwen2_5_coder_latest.jsonl`) (load avg: [31.75, 34.92, 25.99])

| Mode | Tasks | Accuracy (95% CI) | Mean Prompt Tokens | Median s |
| --- | ---: | --- | ---: | ---: |
| `raw` | 30 | 83.3% (25/30, 95% CI 66.4-92.7%) | 93.9 | 1.25 |
| `tokenized` | 30 | 83.3% (25/30, 95% CI 66.4-92.7%) | 85.2 | 0.99 |

Paired delta (tokenized - raw): accuracy `+0.0 pp`, prompt tokens `-8.7`.

### Tenant Isolation (`../enterprise-pii-dlp-gateway/results/tenant_isolation.jsonl`)

| Engine | Probes | Leaks (95% CI) | Blocked (95% CI) |
| --- | ---: | --- | --- |
| `naive_shared` | 40 | 85.0% (34/40, 95% CI 70.9-92.9%) | 15.0% (6/40, 95% CI 7.1-29.1%) |
| `isolated` | 40 | 0.0% (0/40, 95% CI 0.0-8.8%) | 100.0% (40/40, 95% CI 91.2-100.0%) |

### Air-Gapped Preflight Faults (`../enterprise-pii-dlp-gateway/results/preflight_faults.jsonl`)

- Overall diagnostic accuracy: 100.0% (12/12, 95% CI 75.8-100.0%)
- Exact failing-check attribution: 100.0% (12/12, 95% CI 75.8-100.0%)
- Fault detection rate: 100.0% (10/10, 95% CI 72.2-100.0%) (false passes: 0/10)
- Healthy control false alarms: 0/2
