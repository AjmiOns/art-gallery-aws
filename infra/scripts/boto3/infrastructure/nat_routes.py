
from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"


def configure_nat_route():
    vpcs = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}
        ]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found.")

    vpc_id = vpcs[0]["VpcId"]

    nat_gateways = ec2.describe_nat_gateways(
        Filter=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "state", "Values": ["available"]},
        ]
    )["NatGateways"]

    nat_gateways = [
        nat for nat in nat_gateways
        if any(
            tag["Key"] == "Name"
            and tag["Value"] == f"{PROJECT_NAME}-nat"
            for tag in nat.get("Tags", [])
        )
    ]

    if not nat_gateways:
        raise RuntimeError(
            "NAT Gateway is not available yet. Wait until its state is available."
        )

    nat_id = nat_gateways[0]["NatGatewayId"]

    route_tables = ec2.describe_route_tables(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-rt-app"]},
        ]
    )["RouteTables"]

    if not route_tables:
        raise RuntimeError("App route table not found.")

    route_table_id = route_tables[0]["RouteTableId"]

    routes = route_tables[0]["Routes"]

    for route in routes:
        if route.get("DestinationCidrBlock") == "0.0.0.0/0":
            if route.get("NatGatewayId") == nat_id:
                print("App NAT route already exists.")
                return

            ec2.replace_route(
                RouteTableId=route_table_id,
                DestinationCidrBlock="0.0.0.0/0",
                NatGatewayId=nat_id,
            )
            print("App default route updated to NAT Gateway.")
            return

    ec2.create_route(
        RouteTableId=route_table_id,
        DestinationCidrBlock="0.0.0.0/0",
        NatGatewayId=nat_id,
    )

    print("App default route created through NAT Gateway.")


if __name__ == "__main__":
    configure_nat_route()
