# CloudCost Sentinel

A Python tool that scans an AWS account for **wasted spend**, estimates how much each item costs per month, and can **safely clean up** the easy wins. It runs locally, in Docker, or on a schedule in GitHub Actions.

![CI](https://github.com/urvashikashyap16/cloudcost-sentinel/actions/workflows/ci.yml/badge.svg)

## What it finds

| Check | Why it costs money | Auto-fix |
|---|---|---|
| Unattached EBS volumes | Storage is billed even when no instance uses it | Delete |
| Unused Elastic IPs | Public IPv4 addresses are billed hourly | Release |
| Old EBS snapshots (default 90+ days) | Snapshot storage keeps adding up | Report only |
| Stopped EC2 instances | No compute cost, but attached volumes are still billed | Report only |
| S3 buckets without a lifecycle rule | Old objects are kept forever at full price | Report only |

Volumes, Elastic IPs, snapshots and instances tagged `keep=true` are skipped; S3 buckets are only ever reported, never changed. Findings are sorted by estimated monthly cost, so the biggest savings come first.

## How it works

```
             +------------------+
 AWS APIs -> |  checks.py       |  one function per waste type, returns Findings
 (boto3)     +------------------+
                      |
          +-----------+-----------+
          v                       v
   +-------------+         +--------------+
   | report.py   |         | cleanup.py   |  dry run by default,
   | md/json/csv |         | --fix --yes  |  only fixes safe items
   +-------------+         +--------------+
          |
          v
   cli.py  ->  exit code 2 if waste > --fail-over  ->  CI alert
```

- `sentinel/checks.py` – the waste checks (uses paginators so it works on large accounts)
- `sentinel/pricing.py` – approximate us-east-1 prices used for estimates
- `sentinel/report.py` – Markdown, JSON and CSV reports
- `sentinel/cleanup.py` – safe remediation with a dry-run default
- `sentinel/cli.py` – command-line entry point
- `tests/` – unit tests that mock AWS with **moto**, so they never touch a real account
- `Dockerfile` – small, non-root image
- `.github/workflows/ci.yml` – lint + tests + Docker build on every push
- `.github/workflows/weekly-scan.yml` – scheduled scan with a cost alert
- `terraform/` – a lab that creates sample "wasted" resources and a read-only IAM user
- `scripts/scan.sh` – Bash wrapper to scan several regions and save dated reports

## Run it

```bash
pip install -r requirements-dev.txt
make test                                   # run the test suite (no AWS account needed)

# Scan a real account (uses your AWS CLI credentials)
python -m sentinel.cli --region us-east-1
python -m sentinel.cli --format csv --output report.csv
python -m sentinel.cli --fix                # dry run: shows what would be cleaned
python -m sentinel.cli --fix --yes          # actually clean up
python -m sentinel.cli --fail-over 20       # exit code 2 if waste > $20/month

# Several regions at once
./scripts/scan.sh us-east-1 ap-south-1

# Docker
docker build -t cloudcost-sentinel .
docker run --rm -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY cloudcost-sentinel --region us-east-1
```

## Try it end to end with the Terraform lab

```bash
cd terraform
terraform init
terraform apply                 # creates an orphan volume, a snapshot, an unused Elastic IP
cd .. && python -m sentinel.cli --region us-east-1
cd terraform && terraform destroy   # always clean up so you are not billed
```

The lab costs about $0.01 per hour while it exists. The protected volume (tagged `keep=true`) shows that the scanner skips resources you choose to keep.

## Sample report

See [docs/sample-report.md](docs/sample-report.md).

## Design decisions

- **Dry run by default.** Deleting cloud resources is risky, so nothing is removed unless you pass `--fix --yes`.
- **Only safe items are auto-fixed.** Snapshots, stopped instances and buckets may hold data someone needs, so they are reported for a human to review.
- **Least privilege.** The scheduled scan uses a read-only IAM user that can only describe resources.
- **Tested without AWS.** moto mocks the AWS APIs, so CI runs for free and can never break a real account.
- **Estimates, not bills.** Prices are approximate list prices, used to rank findings by impact.

## Ideas for next steps

- Use the AWS Pricing API instead of a static price table
- Add idle-instance detection using CloudWatch CPU metrics
- Send the weekly report to Slack or email
- Support Azure and GCP
