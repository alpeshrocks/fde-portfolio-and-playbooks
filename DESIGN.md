# Design Notes

## Purpose

`fde-portfolio-and-playbooks` is the glue repository connecting four standalone Forward Deployed Engineering (FDE) benchmarks into one reproducible summary and three client-ready 14-day pilot playbooks.

## Constraints

- **Zero hardcoded benchmark numbers.** All metrics in `results/SUMMARY.md` and the bounded table inside `README.md` are computed on the fly from raw JSONL files in sibling `../<repo>/results/` directories.
- **Read-only sibling boundary.** The aggregator never writes to, modifies, or deletes files inside any sibling repository.
- **Zero runtime dependencies.** Uses only Python 3.12 stdlib (`argparse`, `dataclasses`, `json`, `math`, `pathlib`, `statistics`, `typing`). Dev tooling uses `ruff`, `mypy` (strict), and `pytest`.
- **Standalone CI safety.** When sibling folders are absent (for example, on GitHub Actions checking out only this repo), parsers return `"not found"` / `"not yet run"` instead of raising exceptions.

## Architecture

1. `src/fdeplaybooks/aggregator.py`
   - `load_jsonl`: reads JSONL defensively, counting malformed or non-object lines instead of crashing.
   - `wilson_ci` / `fmt_pct_ci`: computes Wilson score 95% confidence intervals for binomial proportions.
   - Four repo-specific parsers (`parse_ontology_fusion`, `parse_ops_copilot`, `parse_shadow_gate`, `parse_pii_gateway`) returning frozen dataclasses.
   - `render_summary_markdown`: produces the full multi-section `results/SUMMARY.md`.
   - `render_readme_block`: produces the compact executive table injected between `<!-- results:begin -->` and `<!-- results:end -->` in `README.md`.
   - `update_readme_markers`: idempotent bounded string replacement. Raises `ValueError` if markers are missing or inverted.
   - `verify_playbooks`: checks all three playbook files exist, contain required executive headings, and contain no absolute home-directory paths.
2. `src/fdeplaybooks/cli.py`
   - Exposes `fdeplaybooks aggregate` and `fdeplaybooks demo`.
   - Resolves sibling root from `--siblings-root`, then `FDE_SIBLINGS_ROOT`, then `../` relative to `--repo-root`.
3. `scripts/aggregate_fde_results.py`
   - Thin executable wrapper around `fdeplaybooks.cli.main(["aggregate", ...])`.

## Handling Partial and Missing Runs

- Missing sibling directory: emits `repo_dir_found=False` and displays `not found`.
- Present directory with missing optional file (for example, `ollama_qwen25coder.jsonl` in `ai-shadow-deployment-gate`): displays `not yet run`.
- Empty JSONL file: displays `empty`.
- Unequal method counts within `extraction_eval.jsonl` (such as an in-progress local Ollama run): marks the smaller method row as `(partial)` and reports its exact `n`.
- Malformed JSONL lines: skipped and reported at the bottom of `results/SUMMARY.md`.

## Non-Goals

- Does not run Ollama inference or duplicate benchmark runners that belong inside the sibling repositories.
- Does not store customer data; playbooks use fictional engagements and label illustrative ROI assumptions explicitly.
