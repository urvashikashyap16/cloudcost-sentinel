import os

import boto3
import pytest
from moto import mock_aws


@pytest.fixture(autouse=True)
def aws_credentials():
    """Fake credentials so tests never touch a real AWS account."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


@pytest.fixture
def aws():
    with mock_aws():
        yield boto3.client("ec2", region_name="us-east-1"), boto3.client("s3", region_name="us-east-1")
