
from infra.scripts.boto3.config import ec2, session

elbv2 = session.client("elbv2")

PROJECT_NAME = "art-gallery"

ALB_NAME = f"{PROJECT_NAME}-alb"
TARGET_GROUP_NAME = f"{PROJECT_NAME}-tg"

APP_PORT = 80
HEALTH_CHECK_PATH = "/"

VPC_CIDR = "10.0.0.0/16"

PUBLIC_SUBNET_CIDRS = [
    "10.0.1.0/24",
    "10.0.2.0/24",
]

ALB_SECURITY_GROUP = f"{PROJECT_NAME}-alb-sg"


def get_vpc_id():
    response = ec2.describe_vpcs(
        Filters=[
            {"Name": "cidr", "Values": [VPC_CIDR]}
        ]
    )

    for vpc in response["Vpcs"]:
        for tag in vpc.get("Tags", []):
            if tag["Key"] == "Name" and tag["Value"] == f"{PROJECT_NAME}-vpc":
                return vpc["VpcId"]

    raise RuntimeError("Art Gallery VPC not found.")


def get_public_subnet_ids(vpc_id):
    response = ec2.describe_subnets(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "cidr-block", "Values": PUBLIC_SUBNET_CIDRS},
        ]
    )

    subnets = response["Subnets"]

    if len(subnets) != 2:
        raise RuntimeError("Expected two public subnets. Check subnet creation.")

    return [subnet["SubnetId"] for subnet in subnets]


def get_alb_security_group(vpc_id):
    response = ec2.describe_security_groups(
        Filters=[
            {"Name": "group-name", "Values": [ALB_SECURITY_GROUP]},
            {"Name": "vpc-id", "Values": [vpc_id]},
        ]
    )

    groups = response["SecurityGroups"]

    if not groups:
        raise RuntimeError("ALB Security Group not found.")

    return groups[0]["GroupId"]


def create_target_group(vpc_id):
    response = elbv2.describe_target_groups()

    for group in response["TargetGroups"]:
        if group["TargetGroupName"] == TARGET_GROUP_NAME:
            print("Target Group already exists.")
            return group["TargetGroupArn"]

    response = elbv2.create_target_group(
        Name=TARGET_GROUP_NAME,
        Protocol="HTTP",
        Port=APP_PORT,
        VpcId=vpc_id,
        TargetType="instance",
        HealthCheckEnabled=True,
        HealthCheckProtocol="HTTP",
        HealthCheckPath=HEALTH_CHECK_PATH,
        HealthCheckPort="traffic-port",
        Matcher={"HttpCode": "200-399"},
        Tags=[
            {"Key": "Name", "Value": TARGET_GROUP_NAME}
        ],
    )

    target_group_arn = response["TargetGroups"][0]["TargetGroupArn"]

    print("Target Group created:", TARGET_GROUP_NAME)

    return target_group_arn


def create_load_balancer(vpc_id, subnet_ids, security_group_id):
    response = elbv2.describe_load_balancers()

    for lb in response["LoadBalancers"]:
        if lb["LoadBalancerName"] == ALB_NAME:
            print("ALB already exists.")
            return lb["LoadBalancerArn"]

    response = elbv2.create_load_balancer(
        Name=ALB_NAME,
        Subnets=subnet_ids,
        SecurityGroups=[security_group_id],
        Scheme="internet-facing",
        Type="application",
        IpAddressType="ipv4",
        Tags=[
            {"Key": "Name", "Value": ALB_NAME}
        ],
    )

    lb = response["LoadBalancers"][0]

    print("ALB creation started:", ALB_NAME)

    return lb["LoadBalancerArn"]


def create_listener(load_balancer_arn, target_group_arn):
    response = elbv2.describe_listeners(
        LoadBalancerArn=load_balancer_arn
    )

    for listener in response["Listeners"]:
        if listener["Port"] == 80:
            print("HTTP Listener already exists.")
            return

    elbv2.create_listener(
        LoadBalancerArn=load_balancer_arn,
        Protocol="HTTP",
        Port=80,
        DefaultActions=[
            {
                "Type": "forward",
                "TargetGroupArn": target_group_arn,
            }
        ],
    )

    print("HTTP Listener created on port 80.")


def create_alb():
    vpc_id = get_vpc_id()

    subnet_ids = get_public_subnet_ids(vpc_id)

    security_group_id = get_alb_security_group(vpc_id)

    target_group_arn = create_target_group(vpc_id)

    load_balancer_arn = create_load_balancer(
        vpc_id,
        subnet_ids,
        security_group_id,
    )

    create_listener(load_balancer_arn, target_group_arn)


if __name__ == "__main__":
    create_alb()
