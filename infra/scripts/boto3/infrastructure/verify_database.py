
from infra.scripts.boto3.config import session

rds = session.client("rds")
ssm = session.client("ssm")

DB_IDENTIFIER = "art-gallery-db"

SECRET_NAMES = [
    "/art-gallery/db-password",
    "/art-gallery/jwt-secret",
    "/art-gallery/admin-password",
]


def verify_database():
    print("\n========== RDS DATABASE ==========")

    response = rds.describe_db_instances(
        DBInstanceIdentifier=DB_IDENTIFIER
    )

    databases = response["DBInstances"]

    if not databases:
        print("Database not found.")
        return

    for db in databases:
        print("Identifier:", db["DBInstanceIdentifier"])
        print("Status:", db["DBInstanceStatus"])
        print("Engine:", db["Engine"])
        print("Engine version:", db["EngineVersion"])
        print("Instance class:", db["DBInstanceClass"])
        print("Storage:", db["AllocatedStorage"], "GB")
        print("Encrypted:", db["StorageEncrypted"])
        print("Multi-AZ:", db["MultiAZ"])
        print("Endpoint:", db.get("Endpoint", {}).get("Address", "Not available"))
        print("Port:", db.get("Endpoint", {}).get("Port", "Not available"))


def verify_db_subnet_group():
    print("\n========== DB SUBNET GROUP ==========")

    try:
        response = rds.describe_db_subnet_groups(
            DBSubnetGroupName="art-gallery-db-subnets"
        )

        for group in response["DBSubnetGroups"]:
            print("Name:", group["DBSubnetGroupName"])
            print("Status:", group["SubnetGroupStatus"])
            print("VPC:", group["VpcId"])

            for subnet in group["Subnets"]:
                print(
                    "Subnet:", subnet["SubnetIdentifier"],
                    "| AZ:", subnet["SubnetAvailabilityZone"]["Name"]
                )

    except rds.exceptions.DBSubnetGroupNotFoundFault:
        print("DB subnet group not found.")


def verify_secrets():
    print("\n========== SSM SECURE PARAMETERS ==========")

    for name in SECRET_NAMES:
        try:
            response = ssm.get_parameter(
                Name=name,
                WithDecryption=False
            )

            parameter = response["Parameter"]

            print(
                "[FOUND]",
                parameter["Name"],
                "| Type:", parameter["Type"],
                "| Version:", parameter["Version"]
            )

        except ssm.exceptions.ParameterNotFound:
            print("[MISSING]", name)


def main():
    verify_database()
    verify_db_subnet_group()
    verify_secrets()

    print("\n========== DATABASE VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
