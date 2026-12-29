"""Turn findings into Markdown, JSON or CSV reports."""

import csv
import io
import json

from .checks import Finding


def total_waste(findings: list[Finding]) -> float:
    return round(sum(f.monthly_cost_usd for f in findings), 2)


def to_json(findings: list[Finding]) -> str:
    return json.dumps({
        "total_monthly_waste_usd": total_waste(findings),
        "count": len(findings),
        "findings": [f.to_dict() for f in findings],
    }, indent=2)


def to_csv(findings: list[Finding]) -> str:
    buf = io.StringIO()
    fields = ["resource_type", "resource_id", "region", "monthly_cost_usd", "fixable", "reason"]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for f in findings:
        writer.writerow({k: getattr(f, k) for k in fields})
    return buf.getvalue()


def to_markdown(findings: list[Finding]) -> str:
    lines = [
        "# CloudCost Sentinel report",
        "",
        f"**Estimated monthly waste:** ${total_waste(findings):.2f} across {len(findings)} finding(s)",
        "",
    ]
    if not findings:
        lines.append("No waste found.")
        return "\n".join(lines) + "\n"
    lines += [
        "| Type | Resource | Region | Est. $/month | Auto-fix | Reason |",
        "|---|---|---|---|---|---|",
    ]
    for f in findings:
        lines.append(
            f"| {f.resource_type} | {f.resource_id} | {f.region} | {f.monthly_cost_usd:.2f} | "
            f"{'yes' if f.fixable else 'no'} | {f.reason} |"
        )
    return "\n".join(lines) + "\n"


FORMATS = {"markdown": to_markdown, "json": to_json, "csv": to_csv}
