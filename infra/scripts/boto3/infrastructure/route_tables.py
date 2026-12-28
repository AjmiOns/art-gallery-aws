
from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"


def create_route_table(vpc_id, name):
    response = ec2.describe_route_tables(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "tag:Name", "Values": [name]},
        ]
    )

    if response["RouteTables"]:
        table_id = response["RouteTables"][0]["RouteTableId"]
        print(f"Already exists: {name} ({table_id})")
        return table_id

    response = ec2.create_route_table(VpcId=vpc_id)
    table_id = response["RouteTable"]["RouteTableId"]

    ec2.create_tags(
        Resources=[table_id],
        Tags=[{"Key": "Name", "Value": name}],
    )

    print(f"Created: {name} ({table_id})")
    return table_id


def associate_subnet(route_table_id, subnet_id):
    tables = ec2.describe_route_tables(
        RouteTableIds=[route_table_id]
    )["RouteTables"]

    for association in tables[0]["Associations"]:
        if association.get("SubnetId") == subnet_id:
            print(f"Already associated: {subnet_id}")
            return

    ec2.associate_route_table(
        RouteTableId=route_table_id,
        SubnetId=subnet_id,
    )
    print(f"Associated: {subnet_id}")


def create_public_route(route_table_id, igw_id):
    routes = ec2.describe_route_tables(
        RouteTableIds=[route_table_id]
    )["RouteTables"][0]["Routes"]

    for route in routes:
        if route.get("DestinationCidrBlock") == "0.0.0.0/0":
            if route.get("GatewayId") == igw_id:
                print("Public route already exists.")
                return
            raise RuntimeError("A different default route already exists.")

    ec2.create_route(
        RouteTableId=route_table_id,
        DestinationCidrBlock="0.0.0.0/0",
        GatewayId=igw_id,
    )
    print("Public route created.")


def configure_route_tables(vpc_id, igw_id):
    tables = {
        "public": create_route_table(
            vpc_id, f"{PROJECT_NAME}-rt-public"
        ),
        "app": create_route_table(
            vpc_id, f"{PROJECT_NAME}-rt-app"
        ),
        "db": create_route_table(
            vpc_id, f"{PROJECT_NAME}-rt-db"
        ),
    }

    create_public_route(tables["public"], igw_id)

    subnet_names = {
        "public": ["public-1", "public-2"],
        "app": ["app-1", "app-2"],
        "db": ["db-1", "db-2"],
    }

    for tier, names in subnet_names.items():
        for subnet_name in names:
            full_name = f"{PROJECT_NAME}-{subnet_name}"

            subnets = ec2.describe_subnets(
                Filters=[
                    {"Name": "vpc-id", "Values": [vpc_id]},
                    {"Name": "tag:Name", "Values": [full_name]},
                ]
            )["Subnets"]

            if not subnets:
                raise RuntimeError(f"Subnet not found: {full_name}")

            associate_subnet(
                tables[tier],
                subnets[0]["SubnetId"],
            )

    print("All route table associations completed.")
    return tables


if __name__ == "__main__":
    vpcs = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}
        ]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found. Run vpc.py first.")

    vpc_id = vpcs[0]["VpcId"]

    igws = ec2.describe_internet_gateways(
        Filters=[{"Name": "attachment.vpc-id", "Values": [vpc_id]}]
    )["InternetGateways"]

    if not igws:
        raise RuntimeError("Internet Gateway not found.")

    configure_route_tables(vpc_id, igws[0]["InternetGatewayId"])
