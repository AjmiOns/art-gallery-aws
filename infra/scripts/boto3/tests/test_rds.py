from infra.scripts.boto3.config import rds


def test_rds_client():
    assert rds is not None