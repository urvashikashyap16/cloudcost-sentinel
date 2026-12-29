"""Command-line entry point.

Examples:
  python -m sentinel.cli --region us-east-1
  python -m sentinel.cli --format json --output report.json
  python -m sentinel.cli --fix            # dry run, shows what would be cleaned
  python -m sentinel.cli --fix --yes      # actually cleans up
  python -m sentinel.cli --fail-over 50   # exit code 2 if waste > $50/month (for CI alerts)
"""

import argparse
import sys

import boto3

from . import checks, cleanup, report


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Find wasted AWS spend and optionally clean it up.")
    p.add_argument("--region", default="us-east-1")
    p.add_argument("--snapshot-days", type=int, default=90, help="flag snapshots older than this")
    p.add_argument("--format", choices=report.FORMATS.keys(), default="markdown")
    p.add_argument("--output", help="write the report to this file instead of stdout")
    p.add_argument("--fix", action="store_true", help="clean up fixable findings (dry run unless --yes)")
    p.add_argument("--yes", action="store_true", help="really apply the clean-up")
    p.add_argument("--fail-over", type=float, help="exit with code 2 if monthly waste is above this amount")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    ec2 = boto3.client("ec2", region_name=args.region)
    s3 = boto3.client("s3", region_name=args.region)

    findings = checks.run_all(ec2, s3, snapshot_days=args.snapshot_days)
    text = report.FORMATS[args.format](findings)

    if args.output:
        with open(args.output, "w") as fh:
            fh.write(text)
        print(f"Report written to {args.output}")
    else:
        print(text)

    if args.fix:
        for line in cleanup.remediate(ec2, findings, apply=args.yes):
            print(line)

    waste = report.total_waste(findings)
    if args.fail_over is not None and waste > args.fail_over:
        print(f"ALERT: estimated waste ${waste:.2f}/month is above ${args.fail_over:.2f}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
