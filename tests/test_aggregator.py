"""Tests for cross-repo JSONL aggregation, README marker updates, and playbook structure."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from fdeplaybooks.aggregator import (
    REQUIRED_PLAYBOOK_HEADINGS,
    RESULTS_BEGIN,
    RESULTS_END,
    aggregate_portfolio,
    fmt_pct_ci,
    render_readme_block,
    render_summary_markdown,
    run_aggregation,
    update_readme_markers,
    verify_playbooks,
    wilson_ci,
)
from fdeplaybooks.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(json.dumps(r) for r in rows) + "\n"
    path.write_text(content, encoding="utf-8")


def _populate_synthetic_siblings(root: Path) -> None:
    # 1. operational-ontology-fusion
    ont_dir = root / "operational-ontology-fusion" / "results"
    _write_jsonl(
        ont_dir / "er_benchmark.jsonl",
        [
            {
                "pair_id": "ER-1",
                "bucket": "clear_match",
                "label": True,
                "method": "exact",
                "model": "exact-key",
                "predicted_match": True,
                "llm_called": False,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "latency_ms": 0.1,
                "downstream_orders": 5,
                "downstream_invoices": 2,
                "downstream_revenue_usd": 1000.0,
            },
            {
                "pair_id": "ER-2",
                "bucket": "sister_subsidiary_trap",
                "label": False,
                "method": "exact",
                "model": "exact-key",
                "predicted_match": False,
                "llm_called": False,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "latency_ms": 0.1,
                "downstream_orders": 10,
                "downstream_invoices": 4,
                "downstream_revenue_usd": 50000.0,
            },
            {
                "pair_id": "ER-1",
                "bucket": "clear_match",
                "label": True,
                "method": "hybrid",
                "model": "llama3.2:latest",
                "predicted_match": True,
                "llm_called": True,
                "llm_parse_ok": True,
                "prompt_tokens": 400,
                "completion_tokens": 30,
                "latency_ms": 2000.0,
                "downstream_orders": 5,
                "downstream_invoices": 2,
                "downstream_revenue_usd": 1000.0,
            },
            {
                "pair_id": "ER-2",
                "bucket": "sister_subsidiary_trap",
                "label": False,
                "method": "hybrid",
                "model": "llama3.2:latest",
                "predicted_match": True,
                "llm_called": True,
                "llm_parse_ok": False,
                "prompt_tokens": 450,
                "completion_tokens": 25,
                "latency_ms": 3000.0,
                "downstream_orders": 10,
                "downstream_invoices": 4,
                "downstream_revenue_usd": 50000.0,
            },
        ],
    )
    _write_jsonl(
        ont_dir / "fault_benchmark.jsonl",
        [
            {
                "fault_id": "FLT-01",
                "mode": "renamed_column",
                "bad_records_injected": 4,
                "baseline_caught": 1,
                "baseline_silent_corrupted": 3,
                "firewall_caught": 4,
                "firewall_quarantined": 2,
                "firewall_silent_corrupted": 0,
            }
        ],
    )

    # 2. ops-copilot-workbench (deliberately unequal counts to test partial flag)
    ops_dir = root / "ops-copilot-workbench" / "results"
    _write_jsonl(
        ops_dir / "extraction_eval.jsonl",
        [
            {
                "method": "ollama_direct:llama3.2:latest",
                "fields_correct": 12,
                "fields_total": 13,
                "citations_correct": 5,
                "citations_total": 6,
                "resolvable": False,
                "false_action": True,
                "auto_acted": True,
                "error": None,
                "elapsed_ms": 10000.0,
            },
            {
                "method": "ollama_verified:llama3.2:latest",
                "fields_correct": 12,
                "fields_total": 13,
                "citations_correct": 5,
                "citations_total": 6,
                "resolvable": False,
                "false_action": False,
                "auto_acted": False,
                "error": None,
                "elapsed_ms": 10000.0,
            },
            {
                "method": "regex_baseline",
                "fields_correct": 13,
                "fields_total": 13,
                "citations_correct": 6,
                "citations_total": 6,
                "resolvable": True,
                "false_action": False,
                "auto_acted": True,
                "error": None,
                "elapsed_ms": 1.5,
            },
            {
                "method": "regex_baseline",
                "fields_correct": 0,
                "fields_total": 13,
                "citations_correct": 0,
                "citations_total": 6,
                "resolvable": False,
                "false_action": False,
                "auto_acted": False,
                "error": None,
                "elapsed_ms": 1.0,
            },
        ],
    )
    _write_jsonl(
        ops_dir / "saga_chaos.jsonl",
        [
            {
                "method": "naive_sequential",
                "orphaned_records": 1,
                "double_charges": 1,
                "ledger_balanced": False,
                "elapsed_ms": 0.5,
            },
            {
                "method": "plan_saga",
                "orphaned_records": 0,
                "double_charges": 0,
                "ledger_balanced": True,
                "elapsed_ms": 0.8,
            },
        ],
    )

    # 3. ai-shadow-deployment-gate (qwen omitted intentionally)
    sg_dir = root / "ai-shadow-deployment-gate" / "results"
    _write_jsonl(
        sg_dir / "ollama_llama32.jsonl",
        [
            {
                "case_id": "D1-001",
                "model_name": "ollama:llama3.2:latest",
                "latency_ms": 2000.0,
                "prompt_tokens": 300,
                "completion_tokens": 30,
                "parse_ok": True,
                "error": None,
            }
        ],
    )
    _write_jsonl(
        sg_dir / "offline_heuristic.jsonl",
        [
            {
                "case_id": "D1-001",
                "model_name": "offline_heuristic_candidate",
                "latency_ms": 0.1,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "parse_ok": True,
                "error": None,
            }
        ],
    )
    _write_jsonl(
        sg_dir / "gate_comparison.jsonl",
        [
            {
                "label": "ollama:llama3.2:latest",
                "model_name": "ollama:llama3.2:latest",
                "gate_type": "dollar_weighted",
                "slice_name": "all",
                "status": "ROLLBACK",
                "accuracy": 0.54,
                "savings_vs_legacy_per_1k": -100000.0,
                "savings_ci_low": -250000.0,
                "savings_ci_high": 50000.0,
                "max_loss_usd": 5387.0,
                "drift_level": "ALERT",
            },
            {
                "label": "ollama:llama3.2:latest",
                "model_name": "ollama:llama3.2:latest+dollar_gate",
                "gate_type": "dollar_weighted",
                "slice_name": "all",
                "status": "CANARY",
                "accuracy": 0.51,
                "savings_vs_legacy_per_1k": 190000.0,
                "savings_ci_low": 110000.0,
                "savings_ci_high": 280000.0,
                "max_loss_usd": 12.0,
                "drift_level": "ALERT",
            },
            {
                "label": "ollama:llama3.2:latest",
                "model_name": "ollama:llama3.2:latest",
                "gate_type": "dollar_weighted",
                "slice_name": "day1_baseline",
                "status": "ROLLBACK",
                "accuracy": 0.48,
                "savings_vs_legacy_per_1k": -250000.0,
                "savings_ci_low": -400000.0,
                "savings_ci_high": -80000.0,
                "max_loss_usd": 1940.0,
                "drift_level": "OK",
            },
        ],
    )
    _write_jsonl(
        sg_dir / "flywheel_comparison.jsonl",
        [
            {
                "label": "ollama:llama3.2:latest",
                "mode": "noisy_sme_15pct",
                "noise_rate": 0.15,
                "n_overrides": 14,
                "n_noisy_overrides": 2,
                "n_patches_proposed": 5,
                "n_patches_accepted": 5,
                "n_patches_blocked": 0,
                "n_harmful_proposed": 2,
                "n_harmful_blocked": 0,
                "n_harmful_missed": 2,
            }
        ],
    )

    # 4. enterprise-pii-dlp-gateway
    pg_dir = root / "enterprise-pii-dlp-gateway" / "results"
    _write_jsonl(
        pg_dir / "pii_detection.jsonl",
        [
            {
                "detector": "naive_regex",
                "tp": 2,
                "fp": 1,
                "fn": 1,
                "traps_total": 2,
                "traps_flagged": 1,
                "latency_ms": 0.06,
            },
            {
                "detector": "hybrid",
                "tp": 3,
                "fp": 0,
                "fn": 0,
                "traps_total": 2,
                "traps_flagged": 0,
                "latency_ms": 0.13,
            },
        ],
    )
    _write_jsonl(
        pg_dir / "utility_ollama_llama3_2_latest.jsonl",
        [
            {
                "model": "llama3.2:latest",
                "mode": "raw",
                "correct": False,
                "prompt_tokens": 84,
                "elapsed_s": 0.5,
                "system": {"load_avg": [10.0, 9.5, 8.2]},
            },
            {
                "model": "llama3.2:latest",
                "mode": "tokenized",
                "correct": True,
                "prompt_tokens": 80,
                "elapsed_s": 0.4,
                "system": {"load_avg": [10.0, 9.5, 8.2]},
            },
        ],
    )
    _write_jsonl(
        pg_dir / "tenant_isolation.jsonl",
        [
            {"engine": "naive_shared", "leaked": True, "blocked": False},
            {"engine": "isolated", "leaked": False, "blocked": True},
        ],
    )
    _write_jsonl(
        pg_dir / "preflight_faults.jsonl",
        [
            {
                "expected_pass": False,
                "actual_pass": False,
                "correct_overall": True,
                "exact_fault_detected": True,
            },
            {
                "expected_pass": True,
                "actual_pass": True,
                "correct_overall": True,
                "exact_fault_detected": True,
            },
        ],
    )


def test_wilson_ci_bounds_and_zero() -> None:
    assert wilson_ci(0, 0) == (0.0, 0.0)
    assert fmt_pct_ci(0, 0) == "n/a"
    lo, hi = wilson_ci(10, 10)
    assert 65.0 < lo < 80.0
    assert hi == pytest.approx(100.0)


def test_parse_all_synthetic_schemas(tmp_path: Path) -> None:
    _populate_synthetic_siblings(tmp_path)
    snap = aggregate_portfolio(tmp_path)

    # Ontology fusion
    assert snap.ontology.repo_dir_found is True
    assert len(snap.ontology.er_rows) == 2
    hybrid = snap.ontology.er_rows[1]
    assert hybrid.method == "hybrid"
    assert hybrid.sister_trap_fp == 1
    assert hybrid.blast_usd == 50000.0
    assert hybrid.llm_parse_fails == 1
    assert snap.ontology.fault is not None
    assert snap.ontology.fault.baseline_silent_corrupted == 3
    assert snap.ontology.fault.firewall_silent_corrupted == 0

    # Ops copilot
    assert snap.ops_copilot.repo_dir_found is True
    summary_md = render_summary_markdown(snap)
    assert "(partial)" in summary_md
    assert snap.ops_copilot.saga_rows[0].method == "naive_sequential"
    assert snap.ops_copilot.saga_rows[1].ledger_balanced == 1

    # Shadow gate (missing optional qwen marked cleanly)
    qwen = next(r for r in snap.shadow_gate.runs if r.filename == "ollama_qwen25coder.jsonl")
    assert qwen.status == "not yet run"
    assert snap.shadow_gate.gate_total_rows == 3
    assert len(snap.shadow_gate.gate_rows) == 2
    assert snap.shadow_gate.flywheel_rows[0].n_harmful_missed == 2

    # PII gateway
    assert snap.pii_gateway.pii_rows[1].detector == "hybrid"
    assert snap.pii_gateway.pii_rows[1].f1 == 1.0
    llama_util = snap.pii_gateway.utilities[0]
    assert llama_util.accuracy_delta_pp == pytest.approx(100.0)
    assert llama_util.token_delta == pytest.approx(-4.0)
    assert llama_util.load_avg == "[10.00, 9.50, 8.20]"
    qwen_util = snap.pii_gateway.utilities[1]
    assert qwen_util.status == "not yet run"
    assert snap.pii_gateway.preflight is not None
    assert snap.pii_gateway.preflight.exact_fault_detected == 2

    readme_block = render_readme_block(snap)
    assert "Qwen run: not yet run" in readme_block
    assert "$50,000 blast" in readme_block
    assert "Raw ROLLBACK" in readme_block
    assert "gated CANARY" in readme_block


def test_missing_siblings_and_malformed_lines(tmp_path: Path) -> None:
    # Completely empty parent directory: zero crashes, clean "not found" markers
    snap = aggregate_portfolio(tmp_path)
    assert snap.ontology.repo_dir_found is False
    assert snap.ops_copilot.repo_dir_found is False
    assert snap.shadow_gate.repo_dir_found is False
    assert snap.pii_gateway.repo_dir_found is False
    block = render_readme_block(snap)
    assert block.count("not found") == 4
    summary = render_summary_markdown(snap)
    assert summary.count("not found") == 4

    # Present directory with malformed line + empty file
    ont_dir = tmp_path / "operational-ontology-fusion" / "results"
    ont_dir.mkdir(parents=True)
    (ont_dir / "er_benchmark.jsonl").write_text('{"bad": true\n[1,2]\n', encoding="utf-8")
    (ont_dir / "fault_benchmark.jsonl").write_text("", encoding="utf-8")
    snap2 = aggregate_portfolio(tmp_path)
    assert snap2.ontology.er_status == "empty"
    assert snap2.ontology.fault_status == "empty"
    assert snap2.ontology.malformed_lines == 2
    assert "skipped 2 malformed JSONL line(s)" in render_summary_markdown(snap2)


def test_readme_marker_replacement_idempotent(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        f"# Title\n\n{RESULTS_BEGIN}\nold\n{RESULTS_END}\n\nFooter\n", encoding="utf-8"
    )

    changed_first = update_readme_markers(readme, "line 1\nline 2")
    assert changed_first is True
    after_first = readme.read_text(encoding="utf-8")
    assert "line 1\nline 2" in after_first
    assert "# Title" in after_first
    assert "Footer" in after_first

    changed_second = update_readme_markers(readme, "line 1\nline 2")
    assert changed_second is False
    assert readme.read_text(encoding="utf-8") == after_first

    broken = tmp_path / "BROKEN.md"
    broken.write_text("# No markers here\n", encoding="utf-8")
    with pytest.raises(ValueError, match="markers"):
        update_readme_markers(broken, "content")


def test_cli_aggregate_and_demo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    siblings = tmp_path / "siblings"
    _populate_synthetic_siblings(siblings)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README.md").write_text(
        f"# Demo\n\n{RESULTS_BEGIN}\nplaceholder\n{RESULTS_END}\n", encoding="utf-8"
    )
    playbooks = repo / "playbooks"
    playbooks.mkdir()
    for fname, headings in REQUIRED_PLAYBOOK_HEADINGS.items():
        (playbooks / fname).write_text("\n\n".join(headings) + "\n", encoding="utf-8")

    rc_agg = main(["aggregate", "--repo-root", str(repo), "--siblings-root", str(siblings)])
    assert rc_agg == 0
    assert (repo / "results" / "SUMMARY.md").is_file()
    out_agg = capsys.readouterr().out
    assert "updated: yes" in out_agg

    _, changed_again = run_aggregation(repo, siblings)
    assert changed_again is False

    rc_demo = main(["demo", "--repo-root", str(repo), "--siblings-root", str(siblings)])
    assert rc_demo == 0
    out_demo = capsys.readouterr().out
    assert "Playbook verification PASSED: 3/3 valid." in out_demo


def test_playbooks_structure_links_and_hygiene() -> None:
    playbooks_dir = REPO_ROOT / "playbooks"
    issues = verify_playbooks(playbooks_dir)
    assert issues == []

    link_re = re.compile(r"\]\(([^)#]+)\)")
    for fname in REQUIRED_PLAYBOOK_HEADINGS:
        path = playbooks_dir / fname
        text = path.read_text(encoding="utf-8")
        forbidden_prefix = "/" + "Users" + "/"
        assert forbidden_prefix not in text
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://")):
                continue
            resolved = (path.parent / target).resolve()
            # Ensure local playbook links stay valid (e.g., ../results/SUMMARY.md)
            assert resolved.exists(), f"{fname} has broken relative link: {target}"
