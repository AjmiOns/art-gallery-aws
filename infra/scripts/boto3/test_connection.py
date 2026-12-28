from infra.scripts.boto3.config import sts

try:
    result = sts.get_caller_identity()

    print("AWS Connection Successful!")
    print("Account:", result["Account"])
    print("ARN:", result["Arn"])

except Exception as error:
    print("AWS Connection Failed:", error)