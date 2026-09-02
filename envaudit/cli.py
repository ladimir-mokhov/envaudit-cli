"""Command line entry point for envaudit."""

import argparse
import json
import sys
from pathlib import Path

from envaudit.core import Report, audit_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envaudit",
        description="Compare .env files against a required-key schema.",
    )
    parser.add_argument("env", type=Path, help=".env file to inspect")
    parser.add_argument("schema", type=Path, help="schema file or .env.example")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    parser.add_argument(
        "--ignore-unexpected",
        action="store_true",
        help="do not report keys absent from the schema",
    )
    parser.add_argument("--quiet", action="store_true", help="print nothing when the audit passes")
    return parser


def format_report(report: Report) -> str:
    lines = [f"{report.path}: {'pass' if report.ok else 'fail'}"]
    for finding in report.errors:
        lines.append(f"  {finding.status:<10} {finding.key} {finding.detail}".rstrip())
    counts = report.counts()
    lines.append("  totals: " + ", ".join(f"{name}={value}" for name, value in sorted(counts.items())))
    return "\n".join(lines)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = audit_file(
            args.env,
            args.schema,
            allow_unexpected=not args.ignore_unexpected,
        )
    except (OSError, ValueError) as exc:
        print(f"envaudit: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report.as_dict(), indent=2))
    elif not (args.quiet and report.ok):
        print(format_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
