
from infra.scripts.boto3.config import s3, BUCKET_NAME

REGION = "us-east-1"
APP_VERSION = "v1"

REQUIRED_FILES = [
    f"artifacts/backend-{APP_VERSION}.tar.gz",
    f"artifacts/frontend-{APP_VERSION}.tar.gz",
    "seed/gallery.sql",
]


def verify_s3_artifacts():
    print("\n========== S3 DEPLOYMENT ARTIFACTS ==========")
    print("Bucket:", BUCKET_NAME)

    if not BUCKET_NAME:
        print("ERROR: S3_BUCKET is not configured in .env")
        return

    try:
        response = s3.list_objects_v2(
            Bucket=BUCKET_NAME,
            Prefix="artifacts/"
        )

        existing_keys = {
            item["Key"] for item in response.get("Contents", [])
        }

        for key in REQUIRED_FILES:
            if key in existing_keys:
                print(f"[FOUND] {key}")
            else:
                print(f"[MISSING] {key}")

        print("\n========== ARTIFACTS CHECK FINISHED ==========")

    except Exception as error:
        print("S3 verification failed:", error)


if __name__ == "__main__":
    verify_s3_artifacts()
