from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"


def create_internet_gateway(vpc_id):
    igw_name = f"{PROJECT_NAME}-igw"

    response = ec2.describe_internet_gateways(
        Filters=[
            {"Name": "attachment.vpc-id", "Values": [vpc_id]},
            {"Name": "tag:Name", "Values": [igw_name]},
        ]
    )

    gateways = response["InternetGateways"]

    if gateways:
        igw_id = gateways[0]["InternetGatewayId"]
        print("Internet Gateway already exists:", igw_id)
        return igw_id

    response = ec2.create_internet_gateway(
        TagSpecifications=[{
            "ResourceType": "internet-gateway",
            "Tags": [{"Key": "Name", "Value": igw_name}],
        }]
    )

    igw_id = response["InternetGateway"]["InternetGatewayId"]

    ec2.attach_internet_gateway(
        InternetGatewayId=igw_id,
        VpcId=vpc_id,
    )

    print("Internet Gateway created and attached:", igw_id)
    return igw_id


if __name__ == "__main__":
    vpcs = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found. Run vpc.py first.")

    create_internet_gateway(vpcs[0]["VpcId"])