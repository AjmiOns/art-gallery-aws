
import os

from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"
APP_PORT = 80

# Set ADMIN_CIDR=<your public IP>/32 in infra/scripts/boto3/.env
ADMIN_CIDR = os.environ["ADMIN_CIDR"]


def get_vpc():
    vpcs = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": [f"{PROJECT_NAME}-vpc"]}
        ]
    )["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC not found.")

    return vpcs[0]["VpcId"]


def create_security_group(vpc_id, name, description):
    groups = ec2.describe_security_groups(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "group-name", "Values": [name]},
        ]
    )["SecurityGroups"]

    if groups:
        group_id = groups[0]["GroupId"]
        print(f"Already exists: {name} ({group_id})")
        return group_id

    response = ec2.create_security_group(
        GroupName=name,
        Description=description,
        VpcId=vpc_id,
    )

    group_id = response["GroupId"]

    ec2.create_tags(
        Resources=[group_id],
        Tags=[{"Key": "Name", "Value": name}],
    )

    print(f"Created: {name} ({group_id})")
    return group_id


def add_ingress_rule(group_id, protocol, port, description,
                     cidr=None, source_group=None):
    permission = {
        "IpProtocol": protocol,
        "FromPort": port,
        "ToPort": port,
    }

    if cidr:
        permission["IpRanges"] = [
            {"CidrIp": cidr, "Description": description}
        ]

    if source_group:
        permission["UserIdGroupPairs"] = [
            {
                "GroupId": source_group,
                "Description": description,
            }
        ]

    try:
        ec2.authorize_security_group_ingress(
            GroupId=group_id,
            IpPermissions=[permission],
        )
        print(f"Added ingress: {description}")

    except ec2.exceptions.ClientError as error:
        if error.response["Error"]["Code"] == "InvalidPermission.Duplicate":
            print(f"Already exists: {description}")
        else:
            raise


def configure_security_groups(vpc_id):
    alb_sg = create_security_group(
        vpc_id, f"{PROJECT_NAME}-alb-sg",
        "ALB: HTTP/HTTPS from internet",
    )

    bastion_sg = create_security_group(
        vpc_id, f"{PROJECT_NAME}-bastion-sg",
        "Bastion: SSH from admin IP only",
    )

    app_sg = create_security_group(
        vpc_id, f"{PROJECT_NAME}-app-sg",
        "Backend: traffic from ALB, SSH from bastion",
    )

    db_sg = create_security_group(
        vpc_id, f"{PROJECT_NAME}-db-sg",
        "RDS PostgreSQL: only from backend",
    )

    # ALB: HTTP and HTTPS from Internet
    add_ingress_rule(alb_sg, "tcp", 80, "HTTP from Internet",
                     cidr="0.0.0.0/0")
    add_ingress_rule(alb_sg, "tcp", 443, "HTTPS from Internet",
                     cidr="0.0.0.0/0")

    # Bastion: SSH only from administrator
    if ADMIN_CIDR == "YOUR_PUBLIC_IP/32":
        print("WARNING: Configure ADMIN_CIDR before adding SSH rule.")
    else:
        add_ingress_rule(bastion_sg, "tcp", 22,
                         "SSH from admin IP", cidr=ADMIN_CIDR)

    # App: traffic from ALB and Bastion
    add_ingress_rule(app_sg, "tcp", APP_PORT,
                     "API from ALB", source_group=alb_sg)
    add_ingress_rule(app_sg, "tcp", 22,
                     "SSH from bastion", source_group=bastion_sg)

    # DB: PostgreSQL only from App
    add_ingress_rule(db_sg, "tcp", 5432,
                     "PostgreSQL from app tier", source_group=app_sg)

    print("\nSecurity Groups configured:")
    print("ALB:", alb_sg)
    print("BASTION:", bastion_sg)
    print("APP:", app_sg)
    print("DB:", db_sg)


if __name__ == "__main__":
    configure_security_groups(get_vpc())
