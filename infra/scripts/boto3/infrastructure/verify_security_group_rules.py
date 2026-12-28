
from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"


def get_name(tags):
    for tag in tags or []:
        if tag["Key"] == "Name":
            return tag["Value"]
    return "Unnamed"


def format_protocol(protocol):
    if protocol == "-1":
        return "ALL"
    return protocol.upper()


def display_permissions(title, permissions):
    print(f"\n  {title}:")

    if not permissions:
        print("    No rules")
        return

    for permission in permissions:
        protocol = format_protocol(permission.get("IpProtocol", ""))

        from_port = permission.get("FromPort")
        to_port = permission.get("ToPort")

        if from_port is not None:
            ports = str(from_port)
            if to_port != from_port:
                ports += f"-{to_port}"
        else:
            ports = "ALL"

        print(f"    Protocol: {protocol} | Ports: {ports}")

        for item in permission.get("IpRanges", []):
            print(f"      IPv4 CIDR: {item['CidrIp']}")

        for item in permission.get("Ipv6Ranges", []):
            print(f"      IPv6 CIDR: {item['CidrIpv6']}")

        for item in permission.get("UserIdGroupPairs", []):
            print(
                f"      Source SG: {item.get('GroupId')} "
                f"| {item.get('Description', '')}"
            )

        for item in permission.get("PrefixListIds", []):
            print(f"      Prefix List: {item.get('PrefixListId')}")


def get_vpc_id():
    vpcs = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": ["art-gallery-vpc"]}]
    )["Vpcs"]
    if not vpcs:
        raise RuntimeError("VPC art-gallery-vpc not found.")
    return vpcs[0]["VpcId"]


def verify_security_groups():
    print("\n========== SECURITY GROUP RULES ==========")

    response = ec2.describe_security_groups(
        Filters=[
            {
                "Name": "vpc-id",
                "Values": [get_vpc_id()]
            }
        ]
    )

    groups = response["SecurityGroups"]

    for group in groups:
        name = get_name(group.get("Tags"))

        print("\n----------------------------------------")
        print(f"Name: {name}")
        print(f"ID: {group['GroupId']}")
        print(f"Description: {group['Description']}")

        display_permissions(
            "INBOUND RULES",
            group.get("IpPermissions", [])
        )

        display_permissions(
            "OUTBOUND RULES",
            group.get("IpPermissionsEgress", [])
        )

    print("\n========== SECURITY GROUP VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    verify_security_groups()
