from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"

SUBNETS = [
    {"name": "public-1", "cidr": "10.0.1.0/24", "az_index": 0, "public": True},
    {"name": "public-2", "cidr": "10.0.2.0/24", "az_index": 1, "public": True},
    {"name": "app-1", "cidr": "10.0.11.0/24", "az_index": 0, "public": False},
    {"name": "app-2", "cidr": "10.0.12.0/24", "az_index": 1, "public": False},
    {"name": "db-1", "cidr": "10.0.21.0/24", "az_index": 0, "public": False},
    {"name": "db-2", "cidr": "10.0.22.0/24", "az_index": 1, "public": False},
]


def create_subnets(vpc_id):
    zones = ec2.describe_availability_zones(
        Filters=[{"Name": "state", "Values": ["available"]}]
    )["AvailabilityZones"]

    if len(zones) < 2:
        raise RuntimeError("At least two Availability Zones are required.")

    created_subnets = {}

    for config in SUBNETS:
        name = f"{PROJECT_NAME}-{config['name']}"
        availability_zone = zones[config["az_index"]]["ZoneName"]

        existing = ec2.describe_subnets(
            Filters=[
                {"Name": "vpc-id", "Values": [vpc_id]},
                {"Name": "tag:Name", "Values": [name]},
            ]
        )["Subnets"]

        if existing:
            subnet = existing[0]
            if subnet["CidrBlock"] != config["cidr"]:
                raise ValueError(f"Wrong CIDR for {name}")
            print(f"Already exists: {name} ({subnet['SubnetId']})")
        else:
            response = ec2.create_subnet(
                VpcId=vpc_id,
                CidrBlock=config["cidr"],
                AvailabilityZone=availability_zone,
                TagSpecifications=[{
                    "ResourceType": "subnet",
                    "Tags": [
                        {"Key": "Name", "Value": name},
                        {
                            "Key": "Tier",
                            "Value": config["name"].split("-")[0],
                        },
                    ],
                }],
            )
            subnet = response["Subnet"]
            print(f"Created: {name} ({subnet['SubnetId']})")

        if config["public"]:
            ec2.modify_subnet_attribute(
                SubnetId=subnet["SubnetId"],
                MapPublicIpOnLaunch={"Value": True},
            )

        created_subnets[config["name"]] = subnet["SubnetId"]

    return created_subnets


if __name__ == "__main__":
    response = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}]
    )
    vpcs = response["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found. Run vpc.py first.")

    create_subnets(vpcs[0]["VpcId"])