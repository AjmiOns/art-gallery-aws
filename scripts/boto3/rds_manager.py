from config import rds
from scripts.boto3.config import rds


def list_databases():
    response = rds.describe_db_instances()

    for database in response["DBInstances"]:
        print("--------------------")
        print("Identifier:", database["DBInstanceIdentifier"])
        print("Engine:", database["Engine"])
        print("Status:", database["DBInstanceStatus"])
        print("Endpoint:", database.get("Endpoint", {}).get("Address"))
        print("Storage:", database["AllocatedStorage"], "GB")