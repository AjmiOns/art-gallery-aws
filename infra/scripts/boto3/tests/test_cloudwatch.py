from infra.scripts.boto3.config import cloudwatch


def test_cloudwatch_client():
    assert cloudwatch is not None