
from infra.scripts.boto3.config import ec2

REGION = "us-east-1"
PROJECT_NAME = "art-gallery"


def get_vpc():
    vpcs = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}
        ]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found.")

    return vpcs[0]["VpcId"]


def get_app_route_table(vpc_id):
    route_tables = ec2.describe_route_tables(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["RouteTables"]

    for rt in route_tables:
        nat_route = any(
            route.get("NatGatewayId")
            for route in rt.get("Routes", [])
        )

        if nat_route:
            return rt["RouteTableId"]

    raise RuntimeError("App Route Table not found.")


def create_s3_endpoint(vpc_id, route_table_id):
    service_name = f"com.amazonaws.{REGION}.s3"

    endpoints = ec2.describe_vpc_endpoints(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "service-name", "Values": [service_name]},
        ]
    )["VpcEndpoints"]

    if endpoints:
        print("S3 Gateway Endpoint already exists:", endpoints[0]["VpcEndpointId"])
        return

    response = ec2.create_vpc_endpoint(
        VpcId=vpc_id,
        ServiceName=service_name,
        VpcEndpointType="Gateway",
        RouteTableIds=[route_table_id],
        TagSpecifications=[
            {
                "ResourceType": "vpc-endpoint",
                "Tags": [{"Key": "Name", "Value": f"{PROJECT_NAME}-s3-endpoint"}],
            }
        ],
    )

    print("S3 Gateway Endpoint created:", response["VpcEndpoint"]["VpcEndpointId"])


if __name__ == "__main__":
    vpc_id = get_vpc()
    app_route_table_id = get_app_route_table(vpc_id)
    create_s3_endpoint(vpc_id, app_route_table_id)
