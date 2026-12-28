from infra.scripts.boto3.config import BUCKET_NAME


def test_bucket_configuration():
    assert BUCKET_NAME is not None
    assert BUCKET_NAME != ""