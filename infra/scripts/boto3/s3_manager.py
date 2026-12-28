from infra.scripts.boto3.config import s3, BUCKET_NAME

def list_files():
    response = s3.list_objects_v2(Bucket=BUCKET_NAME)

    for item in response.get("Contents", []):
        print(item["Key"])


def upload_file(file_path, object_name):
    s3.upload_file(file_path, BUCKET_NAME, object_name)
    print("Upload successful!")


def download_file(object_name, destination):
    s3.download_file(BUCKET_NAME, object_name, destination)
    print("Download successful!")


def delete_file(object_name):
    s3.delete_object(Bucket=BUCKET_NAME, Key=object_name)
    print("File deleted!")


def generate_url(object_name):
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET_NAME, "Key": object_name},
        ExpiresIn=3600
    )