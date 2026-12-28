
from infra.scripts.boto3.config import s3, session, BUCKET_NAME, REGION

s3_control = session.client("s3control")


def verify_bucket():
    print("\n========== S3 BUCKET ==========")
    print("Bucket:", BUCKET_NAME)

    if not BUCKET_NAME:
        print("[ERROR] S3_BUCKET is missing from .env")
        return

    try:
        location = s3.get_bucket_location(Bucket=BUCKET_NAME)
        bucket_region = location["LocationConstraint"] or "us-east-1"
        print("Region:", bucket_region)

        versioning = s3.get_bucket_versioning(Bucket=BUCKET_NAME)
        print("Versioning:", versioning.get("Status", "Disabled"))

        encryption = s3.get_bucket_encryption(Bucket=BUCKET_NAME)
        rules = encryption["ServerSideEncryptionConfiguration"]["Rules"]

        for rule in rules:
            default = rule["ApplyServerSideEncryptionByDefault"]
            print("Encryption:", default["SSEAlgorithm"])

        public_access = s3.get_public_access_block(Bucket=BUCKET_NAME)
        config = public_access["PublicAccessBlockConfiguration"]

        print("Public access blocked:", all([
            config.get("BlockPublicAcls", False),
            config.get("IgnorePublicAcls", False),
            config.get("BlockPublicPolicy", False),
            config.get("RestrictPublicBuckets", False),
        ]))

        try:
            lifecycle = s3.get_bucket_lifecycle_configuration(
                Bucket=BUCKET_NAME
            )
            print("Lifecycle rules:", len(lifecycle.get("Rules", [])))
        except s3.exceptions.ClientError as error:
            code = error.response["Error"]["Code"]
            if code == "NoSuchLifecycleConfiguration":
                print("Lifecycle rules: None")
            else:
                raise

        try:
            policy = s3.get_bucket_policy_status(Bucket=BUCKET_NAME)
            print("Bucket policy public:", policy["PolicyStatus"]["IsPublic"])
        except s3.exceptions.ClientError as error:
            code = error.response["Error"]["Code"]
            if code == "NoSuchBucketPolicy":
                print("Bucket policy: None")
            else:
                raise

    except s3.exceptions.NoSuchBucket:
        print("[ERROR] Bucket not found.")
    except s3.exceptions.ClientError as error:
        print("S3 verification error:", error)


def main():
    verify_bucket()
    print("\n========== S3 VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
