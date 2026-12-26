# fde-portfolio-and-playbooks

This repository aggregates raw JSONL benchmark results from four Forward Deployed Engineering sibling repositories and pairs them with three 14-day pilot playbooks.

## What I found

The table below is generated directly by `scripts/aggregate_fde_results.py` from raw JSONL files in the sibling `results/` folders. No benchmark number is hardcoded here.

<!-- results:begin -->
| Repository | Primary Measured Result | Safety / Reliability Check |
| --- | --- | --- |
| `operational-ontology-fusion` | ER F1 0.684 (exact) to 0.980 (hybrid); sister-trap FP 3/40 ($621,212 blast) | Drift firewall silent corruption 0/21 vs. 19/21 baseline |
| `ops-copilot-workbench` | False actions on unresolvable: 8/8 (direct) to 0/8 (verified, n=30) | Saga integrity 100/100 vs. 62/100 naive |
| `ai-shadow-deployment-gate` | Raw ROLLBACK (-$100,790/1k, max loss $5,387); gated CANARY ($196,971/1k, max loss $12) | Flywheel 15% noisy: 0/2 harmful blocked (2 missed); Qwen run: ok |
| `enterprise-pii-dlp-gateway` | PII F1 53.1% (regex, 130/160 traps) to 100.0% (hybrid, 0/160 traps) | Tenant leaks 34/40 (shared) to 0/40 (isolated); preflight 12/12 |

Full tables and Wilson 95% confidence intervals are in [`results/SUMMARY.md`](results/SUMMARY.md).
<!-- results:end -->

Three findings matter most across the four repos:

1. **Small models help on messy text, but fail silently without deterministic gates.** Citation verification, schema-drift firewalls, and dollar-weighted promotion gates stopped silent errors where raw `llama3.2:latest` acted on unresolvable inputs or high-dollar tails.
2. **Adding an LLM to entity resolution carries asymmetric blast radius.** In `operational-ontology-fusion`, the grey-zone LLM tie-breaker improved F1 over exact and fuzzy rules, yet falsely merged legally distinct sister subsidiaries carrying large downstream order and invoice exposure.
3. **Golden-set regression checks miss noisy feedback patches.** In `ai-shadow-deployment-gate`, the Day-1 golden gate missed harmful patches produced from 15% noisy SME overrides because those failure patterns only appeared in later drifted slices.

## Quick start

```bash
uv sync
make results    # reads ../<repo>/results/*.jsonl, writes results/SUMMARY.md and updates README.md
make demo       # prints offline summary and verifies all three playbooks
make check      # runs ruff check, ruff format --check, mypy (strict), and pytest
```

To point at a different sibling folder layout:

```bash
uv run python scripts/aggregate_fde_results.py --siblings-root /path/to/parent
```

In standalone CI (where sibling repositories are absent), the aggregator emits `not found` / `not yet run` and exits `0`.

## How it works

```mermaid
flowchart LR
    A["../operational-ontology-fusion/results/*.jsonl"] --> E["fdeplaybooks.aggregator"]
    B["../ops-copilot-workbench/results/*.jsonl"] --> E
    C["../ai-shadow-deployment-gate/results/*.jsonl"] --> E
    D["../enterprise-pii-dlp-gateway/results/*.jsonl"] --> E
    E --> F["results/SUMMARY.md"]
    E --> G["README.md bounded table"]
    P["playbooks/01..03-*.md"] --> H["fdeplaybooks demo"]
    E --> H
```

Repository contents:

- [`playbooks/01-supply-chain-exception-workbench.md`](playbooks/01-supply-chain-exception-workbench.md): Freight and warehouse claims triage (`ops-copilot-workbench`, `durable-agent-orchestrator`).
- [`playbooks/02-multi-source-ontology-fusion.md`](playbooks/02-multi-source-ontology-fusion.md): Industrial distributor master-data consolidation and credit-hold resolution (`operational-ontology-fusion`, `warehouse-semantic-layer-agent`).
- [`playbooks/03-regulated-dispute-shadow-rollout.md`](playbooks/03-regulated-dispute-shadow-rollout.md): Regulated B2B dispute automation for VP Ops and InfoSec (`ai-shadow-deployment-gate`, `enterprise-pii-dlp-gateway`, `agent-policy-compiler`).
- [`docs/alpeshrocks_snippet.md`](docs/alpeshrocks_snippet.md): Ready-to-paste summary section for a GitHub profile README.
- [`docs/demo.txt`](docs/demo.txt): Captured output of `uv run fdeplaybooks demo`.
- [`DESIGN.md`](DESIGN.md): Parser contracts, missing-data policy, and marker-update rules.

## How it was tested

This repository runs no LLM calls directly. Verification covers:

- Synthetic JSONL fixture tests for every sibling schema in `tests/test_aggregator.py`.
- Missing sibling directory, missing optional file, empty file, malformed line, and partial-run tests.
- Idempotency check on `README.md` marker replacement.
- Structural completeness check on all three playbooks (required executive headings, no broken relative links, no absolute home-directory paths).

Exact commands:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run python scripts/aggregate_fde_results.py
uv run fdeplaybooks demo
```

Hardware context: sibling Ollama runs were executed on an Apple M3 MacBook (8 cores, 16 GB RAM). Where sibling JSONLs include load averages (`enterprise-pii-dlp-gateway` utility files), `results/SUMMARY.md` prints them verbatim alongside timing medians.

## Limits and failures seen

- **Synthetic fixtures:** All underlying sibling datasets, labels, and traps were generated synthetically by a coding assistant and have not been human-reviewed. All customer scenarios and ROI assumptions in `playbooks/` are fictional and illustrative.
- **Real bugs and drift caught during this build:** First, reading `label` instead of `model_name` from `../ai-shadow-deployment-gate/results/gate_comparison.jsonl` collapsed all pipeline variants to the same string and hid the `ROLLBACK` / `CANARY` comparison in the summary table; switching to `model_name` fixed both tables. Second, sibling raw JSONLs kept updating during this build (`ops-copilot-workbench` progressed from `n=22` to `n=30`, and `operational-ontology-fusion` began a partial `qwen2.5-coder:latest` run). Computing strictly from raw JSONLs and flagging unequal counts as `(partial)` prevents stale copied figures from leaking into summaries.
- **Missing optional run:** `../ai-shadow-deployment-gate/results/ollama_qwen25coder.jsonl` is not present yet, so the aggregator marks it `not yet run` rather than extrapolating.
- **Standalone CI scope:** In single-repo CI without sibling checkouts, tests validate synthetic fixtures and playbook structure, not live sibling result contents.

## Credits and not yet run on larger models

Built as the glue layer for the four sibling FDE repositories (`operational-ontology-fusion`, `ops-copilot-workbench`, `ai-shadow-deployment-gate`, `enterprise-pii-dlp-gateway`) alongside earlier portfolio repositories (`enterprise-ops-agent`, `data-analyst-agent`, `durable-agent-orchestrator`, `agent-policy-compiler`, `mcp-fault-injection-proxy`, `warehouse-semantic-layer-agent`).

Not yet run on larger models (7B/14B+ across all suites):

```bash
# Re-aggregate after completing optional sibling runs (such as Qwen on shadow gate)
uv run python scripts/aggregate_fde_results.py
uv run fdeplaybooks demo
```
