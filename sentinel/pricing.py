"""Approximate on-demand prices (USD, us-east-1) used to estimate monthly waste.

These are rough list prices so the report can rank findings by impact.
They are estimates, not a bill. Update them if AWS pricing changes.
"""

# EBS storage, per GB per month, by volume type
EBS_GB_MONTH = {
    "gp2": 0.10,
    "gp3": 0.08,
    "io1": 0.125,
    "io2": 0.125,
    "st1": 0.045,
    "sc1": 0.015,
    "standard": 0.05,
}

# EBS snapshot storage, per GB per month
SNAPSHOT_GB_MONTH = 0.05

# A public IPv4 address (Elastic IP) costs about $0.005 per hour
ELASTIC_IP_MONTH = 0.005 * 730


def ebs_monthly_cost(size_gb: int, volume_type: str) -> float:
    rate = EBS_GB_MONTH.get(volume_type, EBS_GB_MONTH["gp2"])
    return round(size_gb * rate, 2)


def snapshot_monthly_cost(size_gb: int) -> float:
    return round(size_gb * SNAPSHOT_GB_MONTH, 2)
