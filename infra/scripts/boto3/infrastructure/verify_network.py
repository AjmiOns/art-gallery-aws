
from infra.scripts.boto3.config import ec2

VPC_NAME = "art-gallery-vpc"


def get_vpc_id():
    response = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [VPC_NAME]}
        ]
    )

    if not response["Vpcs"]:
        raise RuntimeError("Art Gallery VPC not found.")

    return response["Vpcs"][0]["VpcId"]


def verify_vpc():
    print("\n========== VPC ==========")

    vpc_id = get_vpc_id()

    response = ec2.describe_vpcs(
        VpcIds=[vpc_id]
    )

    for vpc in response["Vpcs"]:
        print("VPC ID:", vpc["VpcId"])
        print("CIDR:", vpc["CidrBlock"])
        print("State:", vpc["State"])


def verify_subnets():
    print("\n========== SUBNETS ==========")

    response = ec2.describe_subnets(
        Filters=[
            {"Name": "vpc-id", "Values": [get_vpc_id()]}
        ]
    )

    for subnet in response["Subnets"]:
        name = next(
            (
                tag["Value"]
                for tag in subnet.get("Tags", [])
                if tag["Key"] == "Name"
            ),
            "Unnamed"
        )

        print(
            name,
            "| ID:", subnet["SubnetId"],
            "| CIDR:", subnet["CidrBlock"],
            "| AZ:", subnet["AvailabilityZone"],
            "| State:", subnet["State"]
        )


def verify_internet_gateway():
    print("\n========== INTERNET GATEWAY ==========")

    response = ec2.describe_internet_gateways(
        Filters=[
            {"Name": "attachment.vpc-id", "Values": [get_vpc_id()]}
        ]
    )

    if not response["InternetGateways"]:
        print("No Internet Gateway attached.")
        return

    for gateway in response["InternetGateways"]:
        print("IGW ID:", gateway["InternetGatewayId"])
        print("State: Attached")


def verify_nat_gateway():
    print("\n========== NAT GATEWAY ==========")

    response = ec2.describe_nat_gateways(
        Filter=[
            {"Name": "vpc-id", "Values": [get_vpc_id()]}
        ]
    )

    if not response["NatGateways"]:
        print("No NAT Gateway found.")
        return

    for gateway in response["NatGateways"]:
        print(
            "NAT ID:", gateway["NatGatewayId"],
            "| State:", gateway["State"],
            "| Public IP:", gateway.get("NatGatewayAddresses", [{}])[0].get("PublicIp", "N/A")
        )


def verify_route_tables():
    print("\n========== ROUTE TABLES ==========")

    response = ec2.describe_route_tables(
        Filters=[
            {"Name": "vpc-id", "Values": [get_vpc_id()]}
        ]
    )

    for table in response["RouteTables"]:
        name = next(
            (
                tag["Value"]
                for tag in table.get("Tags", [])
                if tag["Key"] == "Name"
            ),
            "Unnamed"
        )

        print("\nRoute table:", name)
        print("ID:", table["RouteTableId"])

        for route in table["Routes"]:
            print(
                "Destination:", route.get("DestinationCidrBlock"),
                "| Gateway:", route.get("GatewayId"),
                "| NAT:", route.get("NatGatewayId"),
                "| State:", route.get("State")
            )


def verify_security_groups():
    print("\n========== SECURITY GROUPS ==========")

    response = ec2.describe_security_groups(
        Filters=[
            {"Name": "vpc-id", "Values": [get_vpc_id()]}
        ]
    )

    for group in response["SecurityGroups"]:
        print(
            group["GroupName"],
            "| ID:", group["GroupId"],
            "| Description:", group["Description"]
        )


def verify_s3_endpoint():
    print("\n========== S3 VPC ENDPOINT ==========")

    response = ec2.describe_vpc_endpoints(
        Filters=[
            {"Name": "vpc-id", "Values": [get_vpc_id()]},
            {
                "Name": "service-name",
                "Values": ["com.amazonaws.us-east-1.s3"]
            }
        ]
    )

    if not response["VpcEndpoints"]:
        print("S3 Gateway Endpoint not found.")
        return

    for endpoint in response["VpcEndpoints"]:
        print("Endpoint ID:", endpoint["VpcEndpointId"])
        print("State:", endpoint["State"])
        print("Type:", endpoint["VpcEndpointType"])


def main():
    verify_vpc()
    verify_subnets()
    verify_internet_gateway()
    verify_nat_gateway()
    verify_route_tables()
    verify_security_groups()
    verify_s3_endpoint()

    print("\n========== NETWORK VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
