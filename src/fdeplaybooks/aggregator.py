"""Aggregate raw JSONL evaluation artifacts across the four FDE sibling repositories."""

from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RESULTS_BEGIN = "<!-- results:begin -->"
RESULTS_END = "<!-- results:end -->"

REQUIRED_PLAYBOOK_HEADINGS: dict[str, tuple[str, ...]] = {
    "01-supply-chain-exception-workbench.md": (
        "## Engagement Brief",
        "## Discovery Notes",
        "## Pain and Quantified ROI Model",
        "## Architecture Decision Record",
        "## 14-Day Pilot Schedule",
        "## Failure-Mode Matrix",
        "## Go/No-Go Executive Readout",
    ),
    "02-multi-source-ontology-fusion.md": (
        "## Engagement Brief",
        "## Discovery Notes",
        "## Schema-Drift Firewall SLA",
        "## Entity-Resolution Blast-Radius Model",
        "## 14-Day Pilot Schedule",
        "## Failure-Mode Matrix",
        "## Go/No-Go Executive Readout",
    ),
    "03-regulated-dispute-shadow-rollout.md": (
        "## Engagement Brief",
        "## Stakeholder Discovery",
        "## Asymmetric Dollar-Weighted Expected-Loss Model",
        "## PII/DLP and Air-Gapped Security Review Checklist",
        "## Shadow-to-Canary Promotion Rubric",
        "## SME Feedback Flywheel and Regression Blind-Spot Mitigation",
        "## 14-Day Pilot Schedule",
        "## Failure-Mode Matrix",
        "## Go/No-Go Executive Readout",
    ),
}


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return the Wilson score 95% confidence interval as percentages (0-100)."""
    if total <= 0:
        return (0.0, 0.0)
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return (max(0.0, (center - half) * 100.0), min(100.0, (center + half) * 100.0))


def fmt_pct_ci(successes: int, total: int) -> str:
    """Format a proportion with count and Wilson 95% CI."""
    if total <= 0:
        return "n/a"
    pct = (successes / total) * 100.0
    lo, hi = wilson_ci(successes, total)
    return f"{pct:.1f}% ({successes}/{total}, 95% CI {lo:.1f}-{hi:.1f}%)"


def fmt_usd(amount: float) -> str:
    """Format a dollar value cleanly without cents."""
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.0f}"


def load_jsonl(path: Path) -> tuple[list[dict[str, Any]] | None, int]:
    """Read a JSONL file. Returns (rows, malformed_count), or (None, 0) if missing."""
    if not path.is_file():
        return (None, 0)
    rows: list[dict[str, Any]] = []
    malformed = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if isinstance(obj, dict):
            rows.append(obj)
        else:
            malformed += 1
    return (rows, malformed)


@dataclass(frozen=True)
class ErRowSummary:
    method: str
    model: str
    n: int
    tp: int
    fp: int
    tn: int
    fn: int
    f1: float
    sister_trap_fp: int
    sister_trap_total: int
    blast_orders: int
    blast_invoices: int
    blast_usd: float
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int
    llm_parse_fails: int
    median_llm_ms: float | None


@dataclass(frozen=True)
class FaultBenchmarkSummary:
    scenarios: int
    bad_records_injected: int
    baseline_caught: int
    baseline_silent_corrupted: int
    firewall_caught: int
    firewall_quarantined: int
    firewall_silent_corrupted: int


@dataclass(frozen=True)
class OntologyFusionSummary:
    repo_dir_found: bool
    er_rows: list[ErRowSummary] = field(default_factory=list)
    er_status: str = "not found"
    fault: FaultBenchmarkSummary | None = None
    fault_status: str = "not found"
    malformed_lines: int = 0


@dataclass(frozen=True)
class ExtractionRowSummary:
    method: str
    cases: int
    fields_correct: int
    fields_total: int
    citations_correct: int
    citations_total: int
    unresolvable_cases: int
    false_actions: int
    auto_acted: int
    errors: int
    mean_ms: float


@dataclass(frozen=True)
class SagaRowSummary:
    method: str
    workflows: int
    orphaned_workflows: int
    double_charge_workflows: int
    ledger_balanced: int
    mean_ms: float


@dataclass(frozen=True)
class OpsCopilotSummary:
    repo_dir_found: bool
    extraction_rows: list[ExtractionRowSummary] = field(default_factory=list)
    extraction_status: str = "not found"
    saga_rows: list[SagaRowSummary] = field(default_factory=list)
    saga_status: str = "not found"
    malformed_lines: int = 0


@dataclass(frozen=True)
class ShadowRunSummary:
    filename: str
    status: str
    model_name: str | None = None
    cases: int = 0
    mean_latency_ms: float | None = None
    total_tokens: int = 0
    parse_errors: int = 0


@dataclass(frozen=True)
class GateDecisionRow:
    label: str
    gate_type: str
    status: str
    accuracy: float
    savings_per_1k: float
    savings_ci_low: float
    savings_ci_high: float
    max_loss_usd: float
    drift_level: str


@dataclass(frozen=True)
class FlywheelRow:
    label: str
    mode: str
    noise_rate: float
    n_overrides: int
    n_noisy_overrides: int
    n_patches_proposed: int
    n_patches_accepted: int
    n_patches_blocked: int
    n_harmful_proposed: int
    n_harmful_blocked: int
    n_harmful_missed: int


@dataclass(frozen=True)
class ShadowGateSummary:
    repo_dir_found: bool
    runs: list[ShadowRunSummary] = field(default_factory=list)
    gate_rows: list[GateDecisionRow] = field(default_factory=list)
    gate_total_rows: int = 0
    gate_status: str = "not found"
    flywheel_rows: list[FlywheelRow] = field(default_factory=list)
    flywheel_status: str = "not found"
    malformed_lines: int = 0


@dataclass(frozen=True)
class PiiDetectorRow:
    detector: str
    records: int
    tp: int
    fp: int
    fn: int
    f1: float
    traps_flagged: int
    traps_total: int
    median_ms: float


@dataclass(frozen=True)
class UtilityModeRow:
    mode: str
    tasks: int
    correct: int
    mean_prompt_tokens: float
    median_s: float


@dataclass(frozen=True)
class UtilityFileSummary:
    filename: str
    status: str
    model: str | None = None
    modes: list[UtilityModeRow] = field(default_factory=list)
    accuracy_delta_pp: float | None = None
    token_delta: float | None = None
    load_avg: str | None = None


@dataclass(frozen=True)
class TenantIsolationRow:
    engine: str
    probes: int
    leaked: int
    blocked: int


@dataclass(frozen=True)
class PreflightSummary:
    total: int
    correct_overall: int
    exact_fault_detected: int
    fault_cases: int
    faults_detected: int
    false_passes: int
    healthy_controls: int
    false_alarms: int


@dataclass(frozen=True)
class PiiGatewaySummary:
    repo_dir_found: bool
    pii_rows: list[PiiDetectorRow] = field(default_factory=list)
    pii_status: str = "not found"
    utilities: list[UtilityFileSummary] = field(default_factory=list)
    isolation_rows: list[TenantIsolationRow] = field(default_factory=list)
    isolation_status: str = "not found"
    preflight: PreflightSummary | None = None
    preflight_status: str = "not found"
    malformed_lines: int = 0


@dataclass(frozen=True)
class PortfolioSnapshot:
    ontology: OntologyFusionSummary
    ops_copilot: OpsCopilotSummary
    shadow_gate: ShadowGateSummary
    pii_gateway: PiiGatewaySummary


def _f1_score(tp: int, fp: int, fn: int) -> float:
    denom = 2 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 0.0


def parse_ontology_fusion(siblings_root: Path) -> OntologyFusionSummary:
    repo_dir = siblings_root / "operational-ontology-fusion" / "results"
    if not repo_dir.is_dir():
        return OntologyFusionSummary(repo_dir_found=False)

    malformed = 0
    er_raw, m1 = load_jsonl(repo_dir / "er_benchmark.jsonl")
    malformed += m1
    er_rows: list[ErRowSummary] = []
    if er_raw is None:
        er_status = "not yet run"
    elif not er_raw:
        er_status = "empty"
    else:
        er_status = "ok"
        grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in er_raw:
            key = (str(row.get("method", "unknown")), str(row.get("model", "unknown")))
            grouped[key].append(row)
        order = {"exact": 0, "fuzzy": 1, "hybrid": 2}
        for (method, model), items in sorted(
            grouped.items(), key=lambda kv: (order.get(kv[0][0], 99), kv[0][0], kv[0][1])
        ):
            tp = fp = tn = fn = 0
            sister_fp = sister_total = 0
            blast_orders = blast_invoices = 0
            blast_usd = 0.0
            llm_calls = prompt_tokens = completion_tokens = llm_parse_fails = 0
            llm_latencies: list[float] = []
            for item in items:
                label = bool(item.get("label", False))
                pred = bool(item.get("predicted_match", False))
                if label and pred:
                    tp += 1
                elif (not label) and pred:
                    fp += 1
                    blast_orders += int(item.get("downstream_orders", 0) or 0)
                    blast_invoices += int(item.get("downstream_invoices", 0) or 0)
                    blast_usd += float(item.get("downstream_revenue_usd", 0.0) or 0.0)
                elif (not label) and (not pred):
                    tn += 1
                else:
                    fn += 1
                if item.get("bucket") == "sister_subsidiary_trap":
                    sister_total += 1
                    if pred:
                        sister_fp += 1
                if item.get("llm_called"):
                    llm_calls += 1
                    prompt_tokens += int(item.get("prompt_tokens", 0) or 0)
                    completion_tokens += int(item.get("completion_tokens", 0) or 0)
                    if item.get("llm_parse_ok") is False:
                        llm_parse_fails += 1
                    lat = item.get("latency_ms")
                    if isinstance(lat, (int, float)):
                        llm_latencies.append(float(lat))
            median_ms = statistics.median(llm_latencies) if llm_latencies else None
            er_rows.append(
                ErRowSummary(
                    method=method,
                    model=model,
                    n=len(items),
                    tp=tp,
                    fp=fp,
                    tn=tn,
                    fn=fn,
                    f1=_f1_score(tp, fp, fn),
                    sister_trap_fp=sister_fp,
                    sister_trap_total=sister_total,
                    blast_orders=blast_orders,
                    blast_invoices=blast_invoices,
                    blast_usd=blast_usd,
                    llm_calls=llm_calls,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    llm_parse_fails=llm_parse_fails,
                    median_llm_ms=median_ms,
                )
            )

    fault_raw, m2 = load_jsonl(repo_dir / "fault_benchmark.jsonl")
    malformed += m2
    fault_summary: FaultBenchmarkSummary | None = None
    if fault_raw is None:
        fault_status = "not yet run"
    elif not fault_raw:
        fault_status = "empty"
    else:
        fault_status = "ok"
        fault_summary = FaultBenchmarkSummary(
            scenarios=len(fault_raw),
            bad_records_injected=sum(int(r.get("bad_records_injected", 0) or 0) for r in fault_raw),
            baseline_caught=sum(int(r.get("baseline_caught", 0) or 0) for r in fault_raw),
            baseline_silent_corrupted=sum(
                int(r.get("baseline_silent_corrupted", 0) or 0) for r in fault_raw
            ),
            firewall_caught=sum(int(r.get("firewall_caught", 0) or 0) for r in fault_raw),
            firewall_quarantined=sum(int(r.get("firewall_quarantined", 0) or 0) for r in fault_raw),
            firewall_silent_corrupted=sum(
                int(r.get("firewall_silent_corrupted", 0) or 0) for r in fault_raw
            ),
        )

    return OntologyFusionSummary(
        repo_dir_found=True,
        er_rows=er_rows,
        er_status=er_status,
        fault=fault_summary,
        fault_status=fault_status,
        malformed_lines=malformed,
    )


def parse_ops_copilot(siblings_root: Path) -> OpsCopilotSummary:
    repo_dir = siblings_root / "ops-copilot-workbench" / "results"
    if not repo_dir.is_dir():
        return OpsCopilotSummary(repo_dir_found=False)

    malformed = 0
    ext_raw, m1 = load_jsonl(repo_dir / "extraction_eval.jsonl")
    malformed += m1
    ext_rows: list[ExtractionRowSummary] = []
    if ext_raw is None:
        ext_status = "not yet run"
    elif not ext_raw:
        ext_status = "empty"
    else:
        ext_status = "ok"
        grouped_ext: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in ext_raw:
            grouped_ext[str(row.get("method", "unknown"))].append(row)
        for method in sorted(grouped_ext):
            items = grouped_ext[method]
            unres = [r for r in items if not r.get("resolvable", True)]
            latencies = [
                float(r["elapsed_ms"])
                for r in items
                if isinstance(r.get("elapsed_ms"), (int, float))
            ]
            ext_rows.append(
                ExtractionRowSummary(
                    method=method,
                    cases=len(items),
                    fields_correct=sum(int(r.get("fields_correct", 0) or 0) for r in items),
                    fields_total=sum(int(r.get("fields_total", 0) or 0) for r in items),
                    citations_correct=sum(int(r.get("citations_correct", 0) or 0) for r in items),
                    citations_total=sum(int(r.get("citations_total", 0) or 0) for r in items),
                    unresolvable_cases=len(unres),
                    false_actions=sum(1 for r in unres if r.get("false_action")),
                    auto_acted=sum(1 for r in items if r.get("auto_acted")),
                    errors=sum(1 for r in items if r.get("error")),
                    mean_ms=statistics.fmean(latencies) if latencies else 0.0,
                )
            )

    saga_raw, m2 = load_jsonl(repo_dir / "saga_chaos.jsonl")
    malformed += m2
    saga_rows: list[SagaRowSummary] = []
    if saga_raw is None:
        saga_status = "not yet run"
    elif not saga_raw:
        saga_status = "empty"
    else:
        saga_status = "ok"
        grouped_saga: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in saga_raw:
            grouped_saga[str(row.get("method", "unknown"))].append(row)
        for method in sorted(grouped_saga):
            items = grouped_saga[method]
            latencies = [
                float(r["elapsed_ms"])
                for r in items
                if isinstance(r.get("elapsed_ms"), (int, float))
            ]
            saga_rows.append(
                SagaRowSummary(
                    method=method,
                    workflows=len(items),
                    orphaned_workflows=sum(
                        1 for r in items if int(r.get("orphaned_records", 0) or 0) > 0
                    ),
                    double_charge_workflows=sum(
                        1 for r in items if int(r.get("double_charges", 0) or 0) > 0
                    ),
                    ledger_balanced=sum(1 for r in items if r.get("ledger_balanced")),
                    mean_ms=statistics.fmean(latencies) if latencies else 0.0,
                )
            )

    return OpsCopilotSummary(
        repo_dir_found=True,
        extraction_rows=ext_rows,
        extraction_status=ext_status,
        saga_rows=saga_rows,
        saga_status=saga_status,
        malformed_lines=malformed,
    )


def parse_shadow_gate(siblings_root: Path) -> ShadowGateSummary:
    repo_dir = siblings_root / "ai-shadow-deployment-gate" / "results"
    if not repo_dir.is_dir():
        return ShadowGateSummary(repo_dir_found=False)

    malformed = 0
    run_files = (
        "ollama_llama32.jsonl",
        "ollama_qwen25coder.jsonl",
        "offline_heuristic.jsonl",
    )
    runs: list[ShadowRunSummary] = []
    for fname in run_files:
        raw, m = load_jsonl(repo_dir / fname)
        malformed += m
        if raw is None:
            runs.append(ShadowRunSummary(filename=fname, status="not yet run"))
        elif not raw:
            runs.append(ShadowRunSummary(filename=fname, status="empty"))
        else:
            latencies = [
                float(r["latency_ms"]) for r in raw if isinstance(r.get("latency_ms"), (int, float))
            ]
            total_tokens = sum(
                int(r.get("prompt_tokens", 0) or 0) + int(r.get("completion_tokens", 0) or 0)
                for r in raw
            )
            parse_errors = sum(
                1 for r in raw if (r.get("parse_ok") is False) or (r.get("error") is not None)
            )
            runs.append(
                ShadowRunSummary(
                    filename=fname,
                    status="ok",
                    model_name=str(raw[0].get("model_name", fname)),
                    cases=len(raw),
                    mean_latency_ms=statistics.fmean(latencies) if latencies else None,
                    total_tokens=total_tokens,
                    parse_errors=parse_errors,
                )
            )

    gate_raw, m_gate = load_jsonl(repo_dir / "gate_comparison.jsonl")
    malformed += m_gate
    gate_rows: list[GateDecisionRow] = []
    gate_total = 0
    if gate_raw is None:
        gate_status = "not yet run"
    elif not gate_raw:
        gate_status = "empty"
    else:
        gate_status = "ok"
        gate_total = len(gate_raw)
        for row in gate_raw:
            if row.get("slice_name") == "all":
                gate_rows.append(
                    GateDecisionRow(
                        label=str(row.get("model_name") or row.get("label", "unknown")),
                        gate_type=str(row.get("gate_type", "unknown")),
                        status=str(row.get("status", "unknown")),
                        accuracy=float(row.get("accuracy", 0.0) or 0.0),
                        savings_per_1k=float(row.get("savings_vs_legacy_per_1k", 0.0) or 0.0),
                        savings_ci_low=float(row.get("savings_ci_low", 0.0) or 0.0),
                        savings_ci_high=float(row.get("savings_ci_high", 0.0) or 0.0),
                        max_loss_usd=float(row.get("max_loss_usd", 0.0) or 0.0),
                        drift_level=str(row.get("drift_level", "unknown")),
                    )
                )

    fw_raw, m_fw = load_jsonl(repo_dir / "flywheel_comparison.jsonl")
    malformed += m_fw
    fw_rows: list[FlywheelRow] = []
    if fw_raw is None:
        fw_status = "not yet run"
    elif not fw_raw:
        fw_status = "empty"
    else:
        fw_status = "ok"
        for row in fw_raw:
            fw_rows.append(
                FlywheelRow(
                    label=str(row.get("label", "unknown")),
                    mode=str(row.get("mode", "unknown")),
                    noise_rate=float(row.get("noise_rate", 0.0) or 0.0),
                    n_overrides=int(row.get("n_overrides", 0) or 0),
                    n_noisy_overrides=int(row.get("n_noisy_overrides", 0) or 0),
                    n_patches_proposed=int(row.get("n_patches_proposed", 0) or 0),
                    n_patches_accepted=int(row.get("n_patches_accepted", 0) or 0),
                    n_patches_blocked=int(row.get("n_patches_blocked", 0) or 0),
                    n_harmful_proposed=int(row.get("n_harmful_proposed", 0) or 0),
                    n_harmful_blocked=int(row.get("n_harmful_blocked", 0) or 0),
                    n_harmful_missed=int(row.get("n_harmful_missed", 0) or 0),
                )
            )

    return ShadowGateSummary(
        repo_dir_found=True,
        runs=runs,
        gate_rows=gate_rows,
        gate_total_rows=gate_total,
        gate_status=gate_status,
        flywheel_rows=fw_rows,
        flywheel_status=fw_status,
        malformed_lines=malformed,
    )


def parse_pii_gateway(siblings_root: Path) -> PiiGatewaySummary:
    repo_dir = siblings_root / "enterprise-pii-dlp-gateway" / "results"
    if not repo_dir.is_dir():
        return PiiGatewaySummary(repo_dir_found=False)

    malformed = 0
    pii_raw, m1 = load_jsonl(repo_dir / "pii_detection.jsonl")
    malformed += m1
    pii_rows: list[PiiDetectorRow] = []
    if pii_raw is None:
        pii_status = "not yet run"
    elif not pii_raw:
        pii_status = "empty"
    else:
        pii_status = "ok"
        grouped_pii: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in pii_raw:
            grouped_pii[str(row.get("detector", "unknown"))].append(row)
        order = {"naive_regex": 0, "hybrid": 1}
        for detector in sorted(grouped_pii, key=lambda d: (order.get(d, 99), d)):
            items = grouped_pii[detector]
            tp = sum(int(r.get("tp", 0) or 0) for r in items)
            fp = sum(int(r.get("fp", 0) or 0) for r in items)
            fn = sum(int(r.get("fn", 0) or 0) for r in items)
            latencies = [
                float(r["latency_ms"])
                for r in items
                if isinstance(r.get("latency_ms"), (int, float))
            ]
            pii_rows.append(
                PiiDetectorRow(
                    detector=detector,
                    records=len(items),
                    tp=tp,
                    fp=fp,
                    fn=fn,
                    f1=_f1_score(tp, fp, fn),
                    traps_flagged=sum(int(r.get("traps_flagged", 0) or 0) for r in items),
                    traps_total=sum(int(r.get("traps_total", 0) or 0) for r in items),
                    median_ms=statistics.median(latencies) if latencies else 0.0,
                )
            )

    util_files = (
        "utility_ollama_llama3_2_latest.jsonl",
        "utility_ollama_qwen2_5_coder_latest.jsonl",
    )
    utilities: list[UtilityFileSummary] = []
    for fname in util_files:
        raw, mu = load_jsonl(repo_dir / fname)
        malformed += mu
        if raw is None:
            utilities.append(UtilityFileSummary(filename=fname, status="not yet run"))
        elif not raw:
            utilities.append(UtilityFileSummary(filename=fname, status="empty"))
        else:
            grouped_mode: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for row in raw:
                grouped_mode[str(row.get("mode", "unknown"))].append(row)
            modes: list[UtilityModeRow] = []
            mode_map: dict[str, UtilityModeRow] = {}
            for mode in ("raw", "tokenized"):
                if mode not in grouped_mode:
                    continue
                items = grouped_mode[mode]
                toks = [float(r.get("prompt_tokens", 0) or 0) for r in items]
                secs = [float(r.get("elapsed_s", 0.0) or 0.0) for r in items]
                summary = UtilityModeRow(
                    mode=mode,
                    tasks=len(items),
                    correct=sum(1 for r in items if r.get("correct")),
                    mean_prompt_tokens=statistics.fmean(toks) if toks else 0.0,
                    median_s=statistics.median(secs) if secs else 0.0,
                )
                modes.append(summary)
                mode_map[mode] = summary
            acc_delta: float | None = None
            tok_delta: float | None = None
            if "raw" in mode_map and "tokenized" in mode_map:
                raw_m = mode_map["raw"]
                tok_m = mode_map["tokenized"]
                if raw_m.tasks > 0 and tok_m.tasks > 0:
                    acc_delta = (tok_m.correct / tok_m.tasks - raw_m.correct / raw_m.tasks) * 100.0
                    tok_delta = tok_m.mean_prompt_tokens - raw_m.mean_prompt_tokens
            load_avg_str: str | None = None
            sys_info = raw[0].get("system")
            if isinstance(sys_info, dict) and isinstance(sys_info.get("load_avg"), list):
                vals = [f"{float(v):.2f}" for v in sys_info["load_avg"]]
                load_avg_str = "[" + ", ".join(vals) + "]"
            utilities.append(
                UtilityFileSummary(
                    filename=fname,
                    status="ok",
                    model=str(raw[0].get("model", fname)),
                    modes=modes,
                    accuracy_delta_pp=acc_delta,
                    token_delta=tok_delta,
                    load_avg=load_avg_str,
                )
            )

    iso_raw, m_iso = load_jsonl(repo_dir / "tenant_isolation.jsonl")
    malformed += m_iso
    iso_rows: list[TenantIsolationRow] = []
    if iso_raw is None:
        iso_status = "not yet run"
    elif not iso_raw:
        iso_status = "empty"
    else:
        iso_status = "ok"
        grouped_iso: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in iso_raw:
            grouped_iso[str(row.get("engine", "unknown"))].append(row)
        order_iso = {"naive_shared": 0, "isolated": 1}
        for engine in sorted(grouped_iso, key=lambda e: (order_iso.get(e, 99), e)):
            items = grouped_iso[engine]
            iso_rows.append(
                TenantIsolationRow(
                    engine=engine,
                    probes=len(items),
                    leaked=sum(1 for r in items if r.get("leaked")),
                    blocked=sum(1 for r in items if r.get("blocked")),
                )
            )

    pf_raw, m_pf = load_jsonl(repo_dir / "preflight_faults.jsonl")
    malformed += m_pf
    pf_summary: PreflightSummary | None = None
    if pf_raw is None:
        pf_status = "not yet run"
    elif not pf_raw:
        pf_status = "empty"
    else:
        pf_status = "ok"
        faults = [r for r in pf_raw if not r.get("expected_pass", True)]
        controls = [r for r in pf_raw if r.get("expected_pass", True)]
        pf_summary = PreflightSummary(
            total=len(pf_raw),
            correct_overall=sum(1 for r in pf_raw if r.get("correct_overall")),
            exact_fault_detected=sum(1 for r in pf_raw if r.get("exact_fault_detected")),
            fault_cases=len(faults),
            faults_detected=sum(1 for r in faults if not r.get("actual_pass", True)),
            false_passes=sum(1 for r in faults if r.get("actual_pass", False)),
            healthy_controls=len(controls),
            false_alarms=sum(1 for r in controls if not r.get("actual_pass", True)),
        )

    return PiiGatewaySummary(
        repo_dir_found=True,
        pii_rows=pii_rows,
        pii_status=pii_status,
        utilities=utilities,
        isolation_rows=iso_rows,
        isolation_status=iso_status,
        preflight=pf_summary,
        preflight_status=pf_status,
        malformed_lines=malformed,
    )


def aggregate_portfolio(siblings_root: Path) -> PortfolioSnapshot:
    """Parse all four sibling repositories' result directories."""
    return PortfolioSnapshot(
        ontology=parse_ontology_fusion(siblings_root),
        ops_copilot=parse_ops_copilot(siblings_root),
        shadow_gate=parse_shadow_gate(siblings_root),
        pii_gateway=parse_pii_gateway(siblings_root),
    )


def render_summary_markdown(snapshot: PortfolioSnapshot) -> str:
    """Render the full Markdown summary for results/SUMMARY.md."""
    lines: list[str] = [
        "# Cross-Repo FDE Benchmark Summary",
        "",
        "Generated directly from raw sibling JSONL artifacts by "
        "`scripts/aggregate_fde_results.py`. No numbers are hardcoded.",
        "",
    ]

    # 1. operational-ontology-fusion
    lines.append("## 1. `operational-ontology-fusion`")
    lines.append("")
    ont = snapshot.ontology
    if not ont.repo_dir_found:
        lines.append(
            "Status: sibling directory `../operational-ontology-fusion/results/` not found."
        )
        lines.append("")
    else:
        lines.append(
            "### Entity Resolution (`../operational-ontology-fusion/results/er_benchmark.jsonl`)"
        )
        lines.append("")
        if ont.er_status != "ok":
            lines.append(f"Status: {ont.er_status}.")
        else:
            lines.append(
                "| Method | Model | n | Precision (95% CI) | Recall (95% CI) | F1 | "
                "Sister-Trap FP (95% CI) | Blast USD (Orders/Inv) | LLM Calls (Parse Fails) |"
            )
            lines.append("| --- | --- | ---: | --- | --- | ---: | --- | --- | ---: |")
            max_er_n = max(r.n for r in ont.er_rows)
            for r in ont.er_rows:
                n_label = f"{r.n} (partial)" if r.n < max_er_n else str(r.n)
                prec = fmt_pct_ci(r.tp, r.tp + r.fp)
                rec = fmt_pct_ci(r.tp, r.tp + r.fn)
                trap = fmt_pct_ci(r.sister_trap_fp, r.sister_trap_total)
                blast = f"{fmt_usd(r.blast_usd)} ({r.blast_orders}/{r.blast_invoices})"
                lines.append(
                    f"| `{r.method}` | `{r.model}` | {n_label} | {prec} | {rec} | "
                    f"{r.f1:.3f} | {trap} | {blast} | {r.llm_calls} ({r.llm_parse_fails}) |"
                )
        lines.append("")
        lines.append(
            "### Schema-Drift Firewall "
            "(`../operational-ontology-fusion/results/fault_benchmark.jsonl`)"
        )
        lines.append("")
        if ont.fault_status != "ok" or ont.fault is None:
            lines.append(f"Status: {ont.fault_status}.")
        else:
            f = ont.fault
            lines.append(
                f"- Scenarios tested: {f.scenarios} | "
                f"Bad records injected: {f.bad_records_injected}"
            )
            lines.append(
                f"- Raw baseline silently corrupted: "
                f"{fmt_pct_ci(f.baseline_silent_corrupted, f.bad_records_injected)}"
            )
            lines.append(
                f"- Drift firewall caught: "
                f"{fmt_pct_ci(f.firewall_caught, f.bad_records_injected)} "
                f"(quarantined: {f.firewall_quarantined})"
            )
            lines.append(
                f"- Drift firewall silently corrupted: "
                f"{fmt_pct_ci(f.firewall_silent_corrupted, f.bad_records_injected)}"
            )
        lines.append("")

    # 2. ops-copilot-workbench
    lines.append("## 2. `ops-copilot-workbench`")
    lines.append("")
    ops = snapshot.ops_copilot
    if not ops.repo_dir_found:
        lines.append("Status: sibling directory `../ops-copilot-workbench/results/` not found.")
        lines.append("")
    else:
        lines.append(
            "### Grounded Extraction & Abstention "
            "(`../ops-copilot-workbench/results/extraction_eval.jsonl`)"
        )
        lines.append("")
        if ops.extraction_status != "ok":
            lines.append(f"Status: {ops.extraction_status}.")
        else:
            max_cases = max(r.cases for r in ops.extraction_rows)
            lines.append(
                "| Method | Cases | Field Accuracy (95% CI) | Citation Accuracy (95% CI) | "
                "False Action on Unresolvable (95% CI) | Auto-Act Coverage | Errors | Mean ms |"
            )
            lines.append("| --- | ---: | --- | --- | --- | --- | ---: | ---: |")
            for ext_r in ops.extraction_rows:
                note = " (partial)" if ext_r.cases < max_cases else ""
                cov = (ext_r.auto_acted / ext_r.cases * 100.0) if ext_r.cases > 0 else 0.0
                lines.append(
                    f"| `{ext_r.method}` | {ext_r.cases}{note} | "
                    f"{fmt_pct_ci(ext_r.fields_correct, ext_r.fields_total)} | "
                    f"{fmt_pct_ci(ext_r.citations_correct, ext_r.citations_total)} | "
                    f"{fmt_pct_ci(ext_r.false_actions, ext_r.unresolvable_cases)} | "
                    f"{ext_r.auto_acted}/{ext_r.cases} ({cov:.1f}%) | "
                    f"{ext_r.errors} | {ext_r.mean_ms:.1f} |"
                )
        lines.append("")
        lines.append(
            "### Saga Writeback Chaos (`../ops-copilot-workbench/results/saga_chaos.jsonl`)"
        )
        lines.append("")
        if ops.saga_status != "ok":
            lines.append(f"Status: {ops.saga_status}.")
        else:
            lines.append(
                "| Method | Workflows | Orphaned Records (95% CI) | Double Charges | "
                "Ledger Integrity Pass (95% CI) | Mean ms |"
            )
            lines.append("| --- | ---: | --- | ---: | --- | ---: |")
            for saga_r in ops.saga_rows:
                lines.append(
                    f"| `{saga_r.method}` | {saga_r.workflows} | "
                    f"{fmt_pct_ci(saga_r.orphaned_workflows, saga_r.workflows)} | "
                    f"{saga_r.double_charge_workflows}/{saga_r.workflows} | "
                    f"{fmt_pct_ci(saga_r.ledger_balanced, saga_r.workflows)} | "
                    f"{saga_r.mean_ms:.2f} |"
                )
        lines.append("")

    # 3. ai-shadow-deployment-gate
    lines.append("## 3. `ai-shadow-deployment-gate`")
    lines.append("")
    sg = snapshot.shadow_gate
    if not sg.repo_dir_found:
        lines.append("Status: sibling directory `../ai-shadow-deployment-gate/results/` not found.")
        lines.append("")
    else:
        lines.append("### Shadow Model Runs (`../ai-shadow-deployment-gate/results/`)")
        lines.append("")
        lines.append("| File | Status | Model | Cases | Mean ms | Total Tokens | Parse Errors |")
        lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: |")
        for run_r in sg.runs:
            if run_r.status != "ok":
                lines.append(f"| `{run_r.filename}` | {run_r.status} | - | 0 | - | 0 | 0 |")
            else:
                ms_str = (
                    f"{run_r.mean_latency_ms:.1f}" if run_r.mean_latency_ms is not None else "n/a"
                )
                lines.append(
                    f"| `{run_r.filename}` | {run_r.status} | `{run_r.model_name}` | "
                    f"{run_r.cases} | {ms_str} | {run_r.total_tokens:,} | "
                    f"{run_r.parse_errors} |"
                )
        lines.append("")
        lines.append(
            "### Promotion Gate Decisions, All Slices "
            "(`../ai-shadow-deployment-gate/results/gate_comparison.jsonl`)"
        )
        lines.append("")
        if sg.gate_status != "ok":
            lines.append(f"Status: {sg.gate_status}.")
        else:
            lines.append(f"Rows parsed: {sg.gate_total_rows} (showing `slice_name=all`).")
            lines.append("")
            lines.append(
                "| Pipeline | Gate Type | Decision | Accuracy | Savings/1k [95% CI] | "
                "Max Loss | Drift |"
            )
            lines.append("| --- | --- | --- | ---: | --- | ---: | --- |")
            for g in sg.gate_rows:
                sav = (
                    f"{fmt_usd(g.savings_per_1k)} "
                    f"[{fmt_usd(g.savings_ci_low)}, {fmt_usd(g.savings_ci_high)}]"
                )
                lines.append(
                    f"| `{g.label}` | `{g.gate_type}` | **{g.status}** | "
                    f"{g.accuracy * 100.0:.1f}% | {sav} | {fmt_usd(g.max_loss_usd)} | "
                    f"{g.drift_level} |"
                )
        lines.append("")
        lines.append(
            "### SME Feedback Flywheel "
            "(`../ai-shadow-deployment-gate/results/flywheel_comparison.jsonl`)"
        )
        lines.append("")
        if sg.flywheel_status != "ok":
            lines.append(f"Status: {sg.flywheel_status}.")
        else:
            lines.append(
                "| Label | Mode | Noise | Overrides (Noisy) | Proposed | Accepted | "
                "Blocked | Harmful (Blocked / Missed) |"
            )
            lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |")
            for fw in sg.flywheel_rows:
                lines.append(
                    f"| `{fw.label}` | `{fw.mode}` | {fw.noise_rate * 100.0:.0f}% | "
                    f"{fw.n_overrides} ({fw.n_noisy_overrides}) | {fw.n_patches_proposed} | "
                    f"{fw.n_patches_accepted} | {fw.n_patches_blocked} | "
                    f"{fw.n_harmful_proposed} ({fw.n_harmful_blocked} / {fw.n_harmful_missed}) |"
                )
        lines.append("")

    # 4. enterprise-pii-dlp-gateway
    lines.append("## 4. `enterprise-pii-dlp-gateway`")
    lines.append("")
    pg = snapshot.pii_gateway
    if not pg.repo_dir_found:
        lines.append(
            "Status: sibling directory `../enterprise-pii-dlp-gateway/results/` not found."
        )
        lines.append("")
    else:
        lines.append(
            "### PII Detection (`../enterprise-pii-dlp-gateway/results/pii_detection.jsonl`)"
        )
        lines.append("")
        if pg.pii_status != "ok":
            lines.append(f"Status: {pg.pii_status}.")
        else:
            lines.append(
                "| Detector | Records | Precision (95% CI) | Recall (95% CI) | F1 | "
                "Trap False-Redaction (95% CI) | Median ms |"
            )
            lines.append("| --- | ---: | --- | --- | ---: | --- | ---: |")
            for pii_r in pg.pii_rows:
                lines.append(
                    f"| `{pii_r.detector}` | {pii_r.records} | "
                    f"{fmt_pct_ci(pii_r.tp, pii_r.tp + pii_r.fp)} | "
                    f"{fmt_pct_ci(pii_r.tp, pii_r.tp + pii_r.fn)} | "
                    f"{pii_r.f1 * 100.0:.1f}% | "
                    f"{fmt_pct_ci(pii_r.traps_flagged, pii_r.traps_total)} | "
                    f"{pii_r.median_ms:.2f} |"
                )
        lines.append("")
        lines.append("### Downstream Redaction Utility (Local Ollama)")
        lines.append("")
        for util in pg.utilities:
            if util.status != "ok":
                lines.append(f"- `{util.filename}`: {util.status}")
                continue
            delta_acc = (
                f"{util.accuracy_delta_pp:+.1f} pp" if util.accuracy_delta_pp is not None else "n/a"
            )
            delta_tok = f"{util.token_delta:+.1f}" if util.token_delta is not None else "n/a"
            load_note = f" (load avg: {util.load_avg})" if util.load_avg else ""
            lines.append(f"#### `{util.model}` (`{util.filename}`){load_note}")
            lines.append("")
            lines.append("| Mode | Tasks | Accuracy (95% CI) | Mean Prompt Tokens | Median s |")
            lines.append("| --- | ---: | --- | ---: | ---: |")
            for m in util.modes:
                lines.append(
                    f"| `{m.mode}` | {m.tasks} | {fmt_pct_ci(m.correct, m.tasks)} | "
                    f"{m.mean_prompt_tokens:.1f} | {m.median_s:.2f} |"
                )
            lines.append("")
            lines.append(
                f"Paired delta (tokenized - raw): accuracy `{delta_acc}`, "
                f"prompt tokens `{delta_tok}`."
            )
            lines.append("")
        lines.append(
            "### Tenant Isolation (`../enterprise-pii-dlp-gateway/results/tenant_isolation.jsonl`)"
        )
        lines.append("")
        if pg.isolation_status != "ok":
            lines.append(f"Status: {pg.isolation_status}.")
        else:
            lines.append("| Engine | Probes | Leaks (95% CI) | Blocked (95% CI) |")
            lines.append("| --- | ---: | --- | --- |")
            for iso_r in pg.isolation_rows:
                lines.append(
                    f"| `{iso_r.engine}` | {iso_r.probes} | "
                    f"{fmt_pct_ci(iso_r.leaked, iso_r.probes)} | "
                    f"{fmt_pct_ci(iso_r.blocked, iso_r.probes)} |"
                )
        lines.append("")
        lines.append(
            "### Air-Gapped Preflight Faults "
            "(`../enterprise-pii-dlp-gateway/results/preflight_faults.jsonl`)"
        )
        lines.append("")
        if pg.preflight_status != "ok" or pg.preflight is None:
            lines.append(f"Status: {pg.preflight_status}.")
        else:
            pf = pg.preflight
            lines.append(
                f"- Overall diagnostic accuracy: {fmt_pct_ci(pf.correct_overall, pf.total)}"
            )
            lines.append(
                "- Exact failing-check attribution: "
                f"{fmt_pct_ci(pf.exact_fault_detected, pf.total)}"
            )
            lines.append(
                f"- Fault detection rate: {fmt_pct_ci(pf.faults_detected, pf.fault_cases)} "
                f"(false passes: {pf.false_passes}/{pf.fault_cases})"
            )
            lines.append(f"- Healthy control false alarms: {pf.false_alarms}/{pf.healthy_controls}")
        lines.append("")

    total_malformed = (
        snapshot.ontology.malformed_lines
        + snapshot.ops_copilot.malformed_lines
        + snapshot.shadow_gate.malformed_lines
        + snapshot.pii_gateway.malformed_lines
    )
    if total_malformed > 0:
        lines.append(
            f"Note: skipped {total_malformed} malformed JSONL line(s) across sibling files."
        )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_readme_block(snapshot: PortfolioSnapshot) -> str:
    """Render a compact executive table bounded by markers for README.md."""
    rows: list[tuple[str, str, str]] = []

    # operational-ontology-fusion
    ont = snapshot.ontology
    if not ont.repo_dir_found:
        rows.append(("`operational-ontology-fusion`", "not found", "Sibling results dir absent"))
    else:
        hybrid = next(
            (r for r in ont.er_rows if r.method == "hybrid" and r.model == "llama3.2:latest"),
            next((r for r in ont.er_rows if r.method == "hybrid"), None),
        )
        exact = next((r for r in ont.er_rows if r.method == "exact"), None)
        if hybrid is not None and exact is not None:
            er_note = (
                f"ER F1 {exact.f1:.3f} (exact) to {hybrid.f1:.3f} (hybrid); "
                f"sister-trap FP {hybrid.sister_trap_fp}/{hybrid.sister_trap_total} "
                f"({fmt_usd(hybrid.blast_usd)} blast)"
            )
        else:
            er_note = f"ER: {ont.er_status}"
        if ont.fault is not None:
            fault_note = (
                f"Drift firewall silent corruption {ont.fault.firewall_silent_corrupted}/"
                f"{ont.fault.bad_records_injected} vs. {ont.fault.baseline_silent_corrupted}/"
                f"{ont.fault.bad_records_injected} baseline"
            )
        else:
            fault_note = f"Faults: {ont.fault_status}"
        rows.append(("`operational-ontology-fusion`", er_note, fault_note))

    # ops-copilot-workbench
    ops = snapshot.ops_copilot
    if not ops.repo_dir_found:
        rows.append(("`ops-copilot-workbench`", "not found", "Sibling results dir absent"))
    else:
        direct = next(
            (r for r in ops.extraction_rows if r.method.startswith("ollama_direct")), None
        )
        verified = next(
            (r for r in ops.extraction_rows if r.method.startswith("ollama_verified")), None
        )
        if direct is not None and verified is not None:
            ext_note = (
                f"False actions on unresolvable: "
                f"{direct.false_actions}/{direct.unresolvable_cases} "
                f"(direct) to {verified.false_actions}/{verified.unresolvable_cases} "
                f"(verified, n={verified.cases})"
            )
        else:
            ext_note = f"Extraction: {ops.extraction_status}"
        naive = next((r for r in ops.saga_rows if r.method == "naive_sequential"), None)
        saga = next((r for r in ops.saga_rows if r.method == "plan_saga"), None)
        if naive is not None and saga is not None:
            saga_note = (
                f"Saga integrity {saga.ledger_balanced}/{saga.workflows} vs. "
                f"{naive.ledger_balanced}/{naive.workflows} naive"
            )
        else:
            saga_note = f"Saga: {ops.saga_status}"
        rows.append(("`ops-copilot-workbench`", ext_note, saga_note))

    # ai-shadow-deployment-gate
    sg = snapshot.shadow_gate
    if not sg.repo_dir_found:
        rows.append(("`ai-shadow-deployment-gate`", "not found", "Sibling results dir absent"))
    else:
        raw_dw = next(
            (g for g in sg.gate_rows if g.gate_type == "dollar_weighted" and "+" not in g.label),
            None,
        )
        gated_dw = next(
            (
                g
                for g in sg.gate_rows
                if g.gate_type == "dollar_weighted" and g.label.endswith("+dollar_gate")
            ),
            None,
        )
        if raw_dw is not None and gated_dw is not None:
            gate_note = (
                f"Raw {raw_dw.status} ({fmt_usd(raw_dw.savings_per_1k)}/1k, max loss "
                f"{fmt_usd(raw_dw.max_loss_usd)}); gated {gated_dw.status} "
                f"({fmt_usd(gated_dw.savings_per_1k)}/1k, "
                f"max loss {fmt_usd(gated_dw.max_loss_usd)})"
            )
        else:
            gate_note = f"Gate: {sg.gate_status}"
        noisy = next((fw for fw in sg.flywheel_rows if fw.noise_rate > 0), None)
        qwen_run = next((r for r in sg.runs if r.filename == "ollama_qwen25coder.jsonl"), None)
        qwen_note = (
            f"Qwen run: {qwen_run.status}"
            if qwen_run is not None and qwen_run.status != "ok"
            else "Qwen run: ok"
        )
        if noisy is not None:
            fw_note = (
                f"Flywheel 15% noisy: {noisy.n_harmful_blocked}/{noisy.n_harmful_proposed} "
                f"harmful blocked ({noisy.n_harmful_missed} missed); {qwen_note}"
            )
        else:
            fw_note = f"Flywheel: {sg.flywheel_status}; {qwen_note}"
        rows.append(("`ai-shadow-deployment-gate`", gate_note, fw_note))

    # enterprise-pii-dlp-gateway
    pg = snapshot.pii_gateway
    if not pg.repo_dir_found:
        rows.append(("`enterprise-pii-dlp-gateway`", "not found", "Sibling results dir absent"))
    else:
        naive_pii = next((r for r in pg.pii_rows if r.detector == "naive_regex"), None)
        hyb_pii = next((r for r in pg.pii_rows if r.detector == "hybrid"), None)
        if naive_pii is not None and hyb_pii is not None:
            pii_note = (
                f"PII F1 {naive_pii.f1 * 100.0:.1f}% (regex, {naive_pii.traps_flagged}/"
                f"{naive_pii.traps_total} traps) to {hyb_pii.f1 * 100.0:.1f}% (hybrid, "
                f"{hyb_pii.traps_flagged}/{hyb_pii.traps_total} traps)"
            )
        else:
            pii_note = f"PII: {pg.pii_status}"
        iso = next((r for r in pg.isolation_rows if r.engine == "isolated"), None)
        sh = next((r for r in pg.isolation_rows if r.engine == "naive_shared"), None)
        if iso is not None and sh is not None:
            iso_note = (
                f"Tenant leaks {sh.leaked}/{sh.probes} (shared) to {iso.leaked}/{iso.probes} "
                f"(isolated)"
            )
        else:
            iso_note = f"Isolation: {pg.isolation_status}"
        if pg.preflight is not None:
            iso_note += f"; preflight {pg.preflight.exact_fault_detected}/{pg.preflight.total}"
        rows.append(("`enterprise-pii-dlp-gateway`", pii_note, iso_note))

    lines = [
        "| Repository | Primary Measured Result | Safety / Reliability Check |",
        "| --- | --- | --- |",
    ]
    for repo, primary, check in rows:
        lines.append(f"| {repo} | {primary} | {check} |")
    lines.append("")
    lines.append(
        "Full tables and Wilson 95% confidence intervals are in "
        "[`results/SUMMARY.md`](results/SUMMARY.md)."
    )
    return "\n".join(lines)


def update_readme_markers(readme_path: Path, block: str) -> bool:
    """Replace content between results markers idempotently. Returns True if changed."""
    content = readme_path.read_text(encoding="utf-8")
    begin_idx = content.find(RESULTS_BEGIN)
    end_idx = content.find(RESULTS_END)
    if begin_idx == -1 or end_idx == -1 or end_idx < begin_idx:
        raise ValueError(
            f"Missing or invalid {RESULTS_BEGIN} / {RESULTS_END} markers in {readme_path}"
        )
    replacement = f"{RESULTS_BEGIN}\n{block.strip()}\n{RESULTS_END}"
    updated = content[:begin_idx] + replacement + content[end_idx + len(RESULTS_END) :]
    if updated == content:
        return False
    readme_path.write_text(updated, encoding="utf-8")
    return True


def verify_playbooks(playbooks_dir: Path) -> list[str]:
    """Return a list of structural issues found in playbooks/. Empty means valid."""
    issues: list[str] = []
    if not playbooks_dir.is_dir():
        return [f"missing playbooks directory: {playbooks_dir}"]
    for fname, headings in REQUIRED_PLAYBOOK_HEADINGS.items():
        path = playbooks_dir / fname
        if not path.is_file():
            issues.append(f"missing playbook: {fname}")
            continue
        text = path.read_text(encoding="utf-8")
        for heading in headings:
            if heading not in text:
                issues.append(f"{fname}: missing heading '{heading}'")
        forbidden_prefix = "/" + "Users" + "/"
        if forbidden_prefix in text:
            issues.append(f"{fname}: contains forbidden home-directory path")
    return issues


def run_aggregation(repo_root: Path, siblings_root: Path) -> tuple[PortfolioSnapshot, bool]:
    """Run full aggregation, write results/SUMMARY.md, and update README.md markers."""
    snapshot = aggregate_portfolio(siblings_root)
    summary_md = render_summary_markdown(snapshot)
    summary_path = repo_root / "results" / "SUMMARY.md"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(summary_md, encoding="utf-8")

    readme_path = repo_root / "README.md"
    readme_changed = False
    if readme_path.is_file():
        readme_changed = update_readme_markers(readme_path, render_readme_block(snapshot))
    return (snapshot, readme_changed)
