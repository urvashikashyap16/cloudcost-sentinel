"""Checks that look for common sources of cloud waste.

Each check takes a boto3 client, inspects one kind of resource and returns
a list of Finding objects. Resources tagged keep=true are always skipped,
so teams can protect anything they need.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone

from botocore.exceptions import ClientError

from . import pricing


@dataclass
class Finding:
    resource_id: str
    resource_type: str
    region: str
    reason: str
    monthly_cost_usd: float
    fixable: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _tags(resource: dict) -> dict:
    return {t["Key"]: t["Value"] for t in resource.get("Tags", [])}


def _is_protected(resource: dict) -> bool:
    return _tags(resource).get("keep", "").lower() == "true"


def _region(client) -> str:
    return client.meta.region_name


def unattached_volumes(ec2) -> list[Finding]:
    """EBS volumes that are not attached to any instance still cost money."""
    findings = []
    paginator = ec2.get_paginator("describe_volumes")
    for page in paginator.paginate(Filters=[{"Name": "status", "Values": ["available"]}]):
        for vol in page["Volumes"]:
            if _is_protected(vol):
                continue
            findings.append(Finding(
                resource_id=vol["VolumeId"],
                resource_type="ebs_volume",
                region=_region(ec2),
                reason=f"Unattached {vol['VolumeType']} volume ({vol['Size']} GB)",
                monthly_cost_usd=pricing.ebs_monthly_cost(vol["Size"], vol["VolumeType"]),
                fixable=True,
            ))
    return findings


def unused_elastic_ips(ec2) -> list[Finding]:
    """Elastic IPs that are not associated with anything are billed hourly."""
    findings = []
    for addr in ec2.describe_addresses()["Addresses"]:
        if "AssociationId" in addr or _is_protected(addr):
            continue
        findings.append(Finding(
            resource_id=addr.get("AllocationId", addr.get("PublicIp", "unknown")),
            resource_type="elastic_ip",
            region=_region(ec2),
            reason=f"Elastic IP {addr.get('PublicIp')} is not associated",
            monthly_cost_usd=round(pricing.ELASTIC_IP_MONTH, 2),
            fixable=True,
        ))
    return findings


def old_snapshots(ec2, days: int, now: datetime | None = None) -> list[Finding]:
    """Snapshots older than `days` that this account owns."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    findings = []
    paginator = ec2.get_paginator("describe_snapshots")
    for page in paginator.paginate(OwnerIds=["self"]):
        for snap in page["Snapshots"]:
            if _is_protected(snap) or snap["StartTime"] > cutoff:
                continue
            age = (now - snap["StartTime"]).days
            findings.append(Finding(
                resource_id=snap["SnapshotId"],
                resource_type="ebs_snapshot",
                region=_region(ec2),
                reason=f"Snapshot is {age} days old ({snap['VolumeSize']} GB)",
                monthly_cost_usd=pricing.snapshot_monthly_cost(snap["VolumeSize"]),
            ))
    return findings


def stopped_instances(ec2) -> list[Finding]:
    """Stopped instances do not pay for compute, but their EBS volumes still cost money."""
    findings = []
    paginator = ec2.get_paginator("describe_instances")
    pages = paginator.paginate(Filters=[{"Name": "instance-state-name", "Values": ["stopped"]}])
    for page in pages:
        for reservation in page["Reservations"]:
            for inst in reservation["Instances"]:
                if _is_protected(inst):
                    continue
                volume_ids = [m["Ebs"]["VolumeId"] for m in inst.get("BlockDeviceMappings", []) if "Ebs" in m]
                cost = 0.0
                if volume_ids:
                    for vol in ec2.describe_volumes(VolumeIds=volume_ids)["Volumes"]:
                        cost += pricing.ebs_monthly_cost(vol["Size"], vol["VolumeType"])
                findings.append(Finding(
                    resource_id=inst["InstanceId"],
                    resource_type="ec2_instance",
                    region=_region(ec2),
                    reason=(f"Stopped {inst['InstanceType']} instance still paying for "
                            f"{len(volume_ids)} attached volume(s)"),
                    monthly_cost_usd=round(cost, 2),
                ))
    return findings


def buckets_without_lifecycle(s3) -> list[Finding]:
    """S3 buckets with no lifecycle rule keep old data forever at full price."""
    findings = []
    for bucket in s3.list_buckets()["Buckets"]:
        name = bucket["Name"]
        try:
            s3.get_bucket_lifecycle_configuration(Bucket=name)
            continue  # has a lifecycle policy
        except ClientError as err:
            if err.response["Error"]["Code"] != "NoSuchLifecycleConfiguration":
                raise
        findings.append(Finding(
            resource_id=name,
            resource_type="s3_bucket",
            region="global",
            reason="Bucket has no lifecycle policy to expire or archive old objects",
            monthly_cost_usd=0.0,  # depends on stored data; flagged for review
        ))
    return findings


def run_all(ec2, s3, snapshot_days: int = 90) -> list[Finding]:
    findings = []
    findings += unattached_volumes(ec2)
    findings += unused_elastic_ips(ec2)
    findings += old_snapshots(ec2, snapshot_days)
    findings += stopped_instances(ec2)
    findings += buckets_without_lifecycle(s3)
    return sorted(findings, key=lambda f: f.monthly_cost_usd, reverse=True)
