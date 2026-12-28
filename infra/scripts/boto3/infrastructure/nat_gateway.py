
from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"


def get_resource_by_name(response, collection, name):
    for resource in response[collection]:
        for tag in resource.get("Tags", []):
            if tag["Key"] == "Name" and tag["Value"] == name:
                return resource
    return None


def create_nat_gateway(vpc_id):
    nat_name = f"{PROJECT_NAME}-nat"
    eip_name = f"{PROJECT_NAME}-nat-eip"

    existing_nat = ec2.describe_nat_gateways(
        Filter=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "state", "Values": ["pending", "available"]},
        ]
    )["NatGateways"]

    for nat in existing_nat:
        if any(
            tag["Key"] == "Name" and tag["Value"] == nat_name
            for tag in nat.get("Tags", [])
        ):
            print("NAT Gateway already exists:", nat["NatGatewayId"])
            return nat["NatGatewayId"]

    public_subnets = ec2.describe_subnets(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-public-1"]},
        ]
    )["Subnets"]

    if not public_subnets:
        raise RuntimeError("Public subnet not found.")

    addresses = ec2.describe_addresses(
        Filters=[{"Name": "tag:Name", "Values": [eip_name]}]
    )["Addresses"]

    if addresses:
        allocation_id = addresses[0]["AllocationId"]
    else:
        eip = ec2.allocate_address(Domain="vpc")
        allocation_id = eip["AllocationId"]

        ec2.create_tags(
            Resources=[eip["AllocationId"]],
            Tags=[{"Key": "Name", "Value": eip_name}],
        )

    response = ec2.create_nat_gateway(
        SubnetId=public_subnets[0]["SubnetId"],
        AllocationId=allocation_id,
        TagSpecifications=[
            {
                "ResourceType": "natgateway",
                "Tags": [{"Key": "Name", "Value": nat_name}],
            }
        ],
    )

    nat_id = response["NatGateway"]["NatGatewayId"]

    print("NAT Gateway creation requested:", nat_id)
    print("Wait until its state becomes available before configuring the route.")

    return nat_id


if __name__ == "__main__":
    vpcs = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found.")

    create_nat_gateway(vpcs[0]["VpcId"])
