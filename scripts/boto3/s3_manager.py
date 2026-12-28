from config import s3
import os
from scripts.boto3.config import s3, BUCKET_NAME

BUCKET = os.getenv("S3_BUCKET")


def list_files():
    response = s3.list_objects_v2(Bucket=BUCKET)

    for item in response.get("Contents", []):
        print(item["Key"])


def upload_file(file_path, object_name):
    s3.upload_file(file_path, BUCKET, object_name)
    print("Upload successful!")


def delete_file(object_name):
    s3.delete_object(Bucket=BUCKET, Key=object_name)
    print("File deleted!")


def generate_url(object_name):
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET, "Key": object_name},
        ExpiresIn=3600
    )