"""Command-line interface for fdeplaybooks."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from fdeplaybooks.aggregator import (
    REQUIRED_PLAYBOOK_HEADINGS,
    aggregate_portfolio,
    render_readme_block,
    run_aggregation,
    verify_playbooks,
)


def _default_siblings_root(repo_root: Path) -> Path:
    env_val = os.environ.get("FDE_SIBLINGS_ROOT")
    if env_val:
        candidate = Path(env_val)
        return candidate if candidate.is_absolute() else (repo_root / candidate)
    return repo_root / ".."


def _cmd_aggregate(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    siblings_root = (
        Path(args.siblings_root)
        if args.siblings_root is not None
        else _default_siblings_root(repo_root)
    )
    snapshot, readme_changed = run_aggregation(repo_root=repo_root, siblings_root=siblings_root)
    print(f"Wrote {repo_root / 'results' / 'SUMMARY.md'}")
    print(f"README.md markers updated: {'yes' if readme_changed else 'no (already current)'}")
    found = sum(
        (
            snapshot.ontology.repo_dir_found,
            snapshot.ops_copilot.repo_dir_found,
            snapshot.shadow_gate.repo_dir_found,
            snapshot.pii_gateway.repo_dir_found,
        )
    )
    print(f"Sibling result directories found: {found}/4")
    return 0


def _cmd_demo(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    siblings_root = (
        Path(args.siblings_root)
        if args.siblings_root is not None
        else _default_siblings_root(repo_root)
    )
    snapshot = aggregate_portfolio(siblings_root)
    print("FDE Portfolio and Playbooks - Offline Demo")
    print("=" * 46)
    print()
    print("1. Cross-Repo Results Snapshot")
    print("-" * 30)
    print(render_readme_block(snapshot))
    print()
    print("2. Playbook Structure Check")
    print("-" * 27)
    playbooks_dir = repo_root / "playbooks"
    issues = verify_playbooks(playbooks_dir)
    for fname, headings in REQUIRED_PLAYBOOK_HEADINGS.items():
        path = playbooks_dir / fname
        status = "OK" if path.is_file() else "MISSING"
        print(f"- {fname}: {status} ({len(headings)} required sections)")
    print()
    if issues:
        print(f"Playbook verification FAILED ({len(issues)} issue(s)):")
        for issue in issues:
            print(f"  - {issue}")
        return 1
    print(f"Playbook verification PASSED: {len(REQUIRED_PLAYBOOK_HEADINGS)}/3 valid.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fdeplaybooks",
        description="Aggregate sibling FDE benchmark JSONL artifacts and verify playbooks.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_agg = sub.add_parser(
        "aggregate", help="Read sibling JSONLs and update SUMMARY.md + README.md."
    )
    p_agg.add_argument("--repo-root", default=".", help="Repository root directory.")
    p_agg.add_argument(
        "--siblings-root",
        default=None,
        help="Parent directory holding sibling FDE repos (default: ../ relative to repo root).",
    )
    p_agg.set_defaults(func=_cmd_aggregate)

    p_demo = sub.add_parser(
        "demo", help="Print offline cross-repo summary and verify executive playbooks."
    )
    p_demo.add_argument("--repo-root", default=".", help="Repository root directory.")
    p_demo.add_argument(
        "--siblings-root",
        default=None,
        help="Parent directory holding sibling FDE repos (default: ../ relative to repo root).",
    )
    p_demo.set_defaults(func=_cmd_demo)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    func = args.func
    return int(func(args))


if __name__ == "__main__":
    sys.exit(main())
