from datetime import datetime, timedelta, timezone

from sentinel import checks, cleanup, report


def _ami(ec2):
    return ec2.describe_images(Owners=["amazon"])["Images"][0]["ImageId"]


def test_finds_unattached_volume_and_skips_protected(aws):
    ec2, _ = aws
    ec2.create_volume(AvailabilityZone="us-east-1a", Size=100, VolumeType="gp3")
    ec2.create_volume(
        AvailabilityZone="us-east-1a", Size=50, VolumeType="gp3",
        TagSpecifications=[{"ResourceType": "volume", "Tags": [{"Key": "keep", "Value": "true"}]}],
    )
    found = checks.unattached_volumes(ec2)
    assert len(found) == 1
    assert found[0].monthly_cost_usd == 8.0  # 100 GB x $0.08


def test_finds_unused_elastic_ip(aws):
    ec2, _ = aws
    ec2.allocate_address(Domain="vpc")
    found = checks.unused_elastic_ips(ec2)
    assert len(found) == 1
    assert found[0].resource_type == "elastic_ip"


def test_old_snapshot_is_flagged(aws):
    ec2, _ = aws
    vol = ec2.create_volume(AvailabilityZone="us-east-1a", Size=20)
    snap_id = ec2.create_snapshot(VolumeId=vol["VolumeId"])["SnapshotId"]
    future = datetime.now(timezone.utc) + timedelta(days=120)
    # moto pre-loads AMI snapshots, so check our snapshot by id
    assert snap_id in [f.resource_id for f in checks.old_snapshots(ec2, days=90, now=future)]
    assert snap_id not in [f.resource_id for f in checks.old_snapshots(ec2, days=90)]  # new = not flagged


def test_stopped_instance_is_flagged(aws):
    ec2, _ = aws
    inst = ec2.run_instances(ImageId=_ami(ec2), MinCount=1, MaxCount=1, InstanceType="t3.micro")
    ec2.stop_instances(InstanceIds=[inst["Instances"][0]["InstanceId"]])
    found = checks.stopped_instances(ec2)
    assert len(found) == 1
    assert found[0].resource_type == "ec2_instance"


def test_bucket_without_lifecycle_is_flagged(aws):
    _, s3 = aws
    s3.create_bucket(Bucket="no-lifecycle-bucket")
    s3.create_bucket(Bucket="has-lifecycle-bucket")
    s3.put_bucket_lifecycle_configuration(
        Bucket="has-lifecycle-bucket",
        LifecycleConfiguration={"Rules": [{"ID": "expire", "Status": "Enabled",
                                           "Filter": {"Prefix": ""}, "Expiration": {"Days": 30}}]},
    )
    names = [f.resource_id for f in checks.buckets_without_lifecycle(s3)]
    assert names == ["no-lifecycle-bucket"]


def test_cleanup_dry_run_changes_nothing_and_apply_deletes(aws):
    ec2, _ = aws
    ec2.create_volume(AvailabilityZone="us-east-1a", Size=10)
    findings = checks.unattached_volumes(ec2)

    actions = cleanup.remediate(ec2, findings, apply=False)
    assert actions[0].startswith("DRY RUN")
    assert len(ec2.describe_volumes()["Volumes"]) == 1

    cleanup.remediate(ec2, findings, apply=True)
    assert ec2.describe_volumes()["Volumes"] == []


def test_report_totals_and_sorting(aws):
    ec2, s3 = aws
    ec2.create_volume(AvailabilityZone="us-east-1a", Size=200, VolumeType="gp2")  # $20
    ec2.allocate_address(Domain="vpc")  # $3.65
    findings = checks.run_all(ec2, s3)
    assert findings[0].resource_type == "ebs_volume"  # most expensive first
    assert report.total_waste(findings) == 23.65
    assert "CloudCost Sentinel report" in report.to_markdown(findings)
    assert report.to_csv(findings).startswith("resource_type")
