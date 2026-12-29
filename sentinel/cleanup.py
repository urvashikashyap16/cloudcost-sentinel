"""Safe clean-up of findings that are easy to fix.

Dry run is the default: nothing is deleted unless apply=True.
Only unattached volumes and unused Elastic IPs are fixed automatically;
everything else is left for a human to review.
"""

from .checks import Finding


def remediate(ec2, findings: list[Finding], apply: bool = False) -> list[str]:
    actions = []
    for f in findings:
        if not f.fixable:
            continue
        if f.resource_type == "ebs_volume":
            action = f"delete volume {f.resource_id}"
            if apply:
                ec2.delete_volume(VolumeId=f.resource_id)
        elif f.resource_type == "elastic_ip":
            action = f"release Elastic IP {f.resource_id}"
            if apply:
                ec2.release_address(AllocationId=f.resource_id)
        else:
            continue
        actions.append(("DONE: " if apply else "DRY RUN: ") + action)
    return actions
