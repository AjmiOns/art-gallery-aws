from infra.scripts.boto3.config import s3, BUCKET_NAME

if not BUCKET_NAME:
    raise ValueError("S3_BUCKET is missing from .env")

try:
    s3.create_bucket(Bucket=BUCKET_NAME)

    s3.put_public_access_block(
        Bucket=BUCKET_NAME,
        PublicAccessBlockConfiguration={
            "BlockPublicAcls": True,
            "IgnorePublicAcls": True,
            "BlockPublicPolicy": True,
            "RestrictPublicBuckets": True
        }
    )

    print("Bucket created:", BUCKET_NAME)

except Exception as error:
    print("Bucket creation failed:", error)