#!/usr/bin/env bash
# Run a scan for one or more regions and save a dated report for each.
# Usage: ./scripts/scan.sh us-east-1 ap-south-1
set -euo pipefail

REGIONS=("${@:-us-east-1}")
OUT_DIR="reports/$(date +%Y-%m-%d)"
mkdir -p "$OUT_DIR"

for region in "${REGIONS[@]}"; do
  echo "Scanning $region ..."
  python -m sentinel.cli --region "$region" --format markdown --output "$OUT_DIR/$region.md"
done

echo "Reports saved in $OUT_DIR"
