from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"
VPC_CIDR = "10.0.0.0/16"


def create_vpc():
    """
    Create the Art Gallery VPC.
    Reuse it if it already exists.
    """

    vpc_name = f"{PROJECT_NAME}-vpc"

    response = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [vpc_name]}
        ]
    )

    existing_vpcs = response["Vpcs"]

    if existing_vpcs:
        vpc = existing_vpcs[0]

        if vpc["CidrBlock"] != VPC_CIDR:
            raise ValueError(
                f"Existing VPC has a different CIDR: {vpc['CidrBlock']}"
            )

        print("VPC already exists:", vpc["VpcId"])
        return vpc["VpcId"]

    response = ec2.create_vpc(
        CidrBlock=VPC_CIDR,
        TagSpecifications=[
            {
                "ResourceType": "vpc",
                "Tags": [
                    {"Key": "Name", "Value": vpc_name}
                ]
            }
        ]
    )

    vpc_id = response["Vpc"]["VpcId"]

    ec2.modify_vpc_attribute(
        VpcId=vpc_id,
        EnableDnsSupport={"Value": True}
    )

    ec2.modify_vpc_attribute(
        VpcId=vpc_id,
        EnableDnsHostnames={"Value": True}
    )

    print("VPC created successfully:", vpc_id)

    return vpc_id


if __name__ == "__main__":
    create_vpc()