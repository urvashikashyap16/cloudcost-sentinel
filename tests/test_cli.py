from sentinel import cli


def test_cli_fail_over_returns_alert_code(aws, capsys):
    ec2, _ = aws
    ec2.create_volume(AvailabilityZone="us-east-1a", Size=500, VolumeType="gp3")  # $40
    assert cli.main(["--format", "json", "--fail-over", "10"]) == 2
    assert cli.main(["--format", "json", "--fail-over", "100"]) == 0
    assert "total_monthly_waste_usd" in capsys.readouterr().out
