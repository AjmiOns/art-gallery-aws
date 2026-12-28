
from infra.scripts.boto3.config import ec2, rds

PROJECT_NAME = "art-gallery"
DB_SUBNET_GROUP = f"{PROJECT_NAME}-db-subnets"


def get_vpc():
    vpcs = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}
        ]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found.")

    return vpcs[0]["VpcId"]


def get_db_subnets(vpc_id):
    subnets = ec2.describe_subnets(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "tag:Tier", "Values": ["db"]},
        ]
    )["Subnets"]

    if len(subnets) < 2:
        raise RuntimeError(
            f"Expected at least 2 DB subnets, found {len(subnets)}. "
            "Check your subnet tags."
        )

    return [subnet["SubnetId"] for subnet in subnets]


def create_db_subnet_group():
    existing = rds.describe_db_subnet_groups()

    for group in existing["DBSubnetGroups"]:
        if group["DBSubnetGroupName"] == DB_SUBNET_GROUP:
            print("DB Subnet Group already exists:", DB_SUBNET_GROUP)
            return

    vpc_id = get_vpc()
    subnet_ids = get_db_subnets(vpc_id)

    rds.create_db_subnet_group(
        DBSubnetGroupName=DB_SUBNET_GROUP,
        DBSubnetGroupDescription="Private subnets for Art Gallery PostgreSQL",
        SubnetIds=subnet_ids,
        Tags=[
            {"Key": "Name", "Value": DB_SUBNET_GROUP},
            {"Key": "Project", "Value": PROJECT_NAME},
        ],
    )

    print("DB Subnet Group created:", DB_SUBNET_GROUP)
    print("Subnets:", subnet_ids)


if __name__ == "__main__":
    create_db_subnet_group()
