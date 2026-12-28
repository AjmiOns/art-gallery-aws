from infra.scripts.boto3.config import ec2


def test_ec2_client():
    assert ec2 is not None