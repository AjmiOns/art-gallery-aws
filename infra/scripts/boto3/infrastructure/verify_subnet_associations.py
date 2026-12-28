
from infra.scripts.boto3.config import ec2

def get_vpc_id():
    vpcs = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": ["art-gallery-vpc"]}]
    )["Vpcs"]
    if not vpcs:
        raise RuntimeError("VPC art-gallery-vpc not found.")
    return vpcs[0]["VpcId"]

EXPECTED_ASSOCIATIONS = {
    "art-gallery-public-1": "art-gallery-rt-public",
    "art-gallery-public-2": "art-gallery-rt-public",
    "art-gallery-app-1": "art-gallery-rt-app",
    "art-gallery-app-2": "art-gallery-rt-app",
    "art-gallery-db-1": "art-gallery-rt-db",
    "art-gallery-db-2": "art-gallery-rt-db",
}


def get_name(tags):
    for tag in tags or []:
        if tag["Key"] == "Name":
            return tag["Value"]
    return "Unnamed"


def verify_associations():
    print("\n========== SUBNET ROUTE TABLE ASSOCIATIONS ==========")

    response = ec2.describe_route_tables(
        Filters=[{"Name": "vpc-id", "Values": [get_vpc_id()]}]
    )

    route_tables = response["RouteTables"]
    subnet_to_route_table = {}

    for table in route_tables:
        table_name = get_name(table.get("Tags"))
        table_id = table["RouteTableId"]

        for association in table.get("Associations", []):
            subnet_id = association.get("SubnetId")

            if subnet_id:
                subnet_to_route_table[subnet_id] = {
                    "name": table_name,
                    "id": table_id,
                }

            elif association.get("Main"):
                print(f"\nMain Route Table: {table_id} ({table_name})")

    subnets = ec2.describe_subnets(
        Filters=[{"Name": "vpc-id", "Values": [get_vpc_id()]}]
    )["Subnets"]

    for subnet in subnets:
        subnet_name = get_name(subnet.get("Tags"))
        subnet_id = subnet["SubnetId"]

        association = subnet_to_route_table.get(subnet_id)

        if not association:
            print(f"[NOT ASSOCIATED] {subnet_name} | {subnet_id}")
            continue

        actual = association["name"]
        expected = EXPECTED_ASSOCIATIONS.get(subnet_name)

        if actual == expected:
            print(
                f"[OK] {subnet_name} -> {actual} "
                f"| {association['id']}"
            )
        else:
            print(
                f"[CHECK] {subnet_name} -> {actual} "
                f"| Expected: {expected}"
            )

    print("\n========== ASSOCIATION VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    verify_associations()
