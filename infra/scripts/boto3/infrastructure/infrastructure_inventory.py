
from infra.scripts.boto3.config import session

ec2 = session.client("ec2")
rds = session.client("rds")
elbv2 = session.client("elbv2")
autoscaling = session.client("autoscaling")
cloudwatch = session.client("cloudwatch")
sns = session.client("sns")
iam = session.client("iam")

PROJECT = "art-gallery"
VPC_NAME = "art-gallery-vpc"


def get_vpc_id():
    response = ec2.describe_vpcs(
        Filters=[{"Name": "tag:Name", "Values": [VPC_NAME]}]
    )

    if not response["Vpcs"]:
        raise RuntimeError("Art Gallery VPC not found.")

    return response["Vpcs"][0]["VpcId"]


def count_resources(title, resources):
    print(f"{title}: {len(resources)}")


def inventory():
    vpc_id = get_vpc_id()

    print("\n========== ART GALLERY INFRASTRUCTURE INVENTORY ==========")
    print("VPC:", vpc_id)

    subnets = ec2.describe_subnets(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["Subnets"]
    count_resources("Subnets", subnets)

    gateways = ec2.describe_internet_gateways(
        Filters=[{"Name": "attachment.vpc-id", "Values": [vpc_id]}]
    )["InternetGateways"]
    count_resources("Internet Gateways", gateways)

    nat = ec2.describe_nat_gateways(
        Filter=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["NatGateways"]
    count_resources("NAT Gateways", nat)

    route_tables = ec2.describe_route_tables(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["RouteTables"]
    count_resources("Route Tables", route_tables)

    security_groups = ec2.describe_security_groups(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["SecurityGroups"]
    count_resources("Security Groups", security_groups)

    endpoints = ec2.describe_vpc_endpoints(
        Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
    )["VpcEndpoints"]
    count_resources("VPC Endpoints", endpoints)

    databases = rds.describe_db_instances()["DBInstances"]
    project_databases = [
        db for db in databases
        if db["DBInstanceIdentifier"].startswith(PROJECT)
    ]
    count_resources("RDS Databases", project_databases)

    load_balancers = elbv2.describe_load_balancers()["LoadBalancers"]
    project_albs = [
        alb for alb in load_balancers
        if alb["LoadBalancerName"].startswith(PROJECT)
    ]
    count_resources("Load Balancers", project_albs)

    groups = autoscaling.describe_auto_scaling_groups()["AutoScalingGroups"]
    project_groups = [
        group for group in groups
        if group["AutoScalingGroupName"].startswith(PROJECT)
    ]
    count_resources("Auto Scaling Groups", project_groups)

    templates = ec2.describe_launch_templates()["LaunchTemplates"]
    project_templates = [
        template for template in templates
        if template["LaunchTemplateName"].startswith(PROJECT)
    ]
    count_resources("Launch Templates", project_templates)

    alarms = cloudwatch.describe_alarms(
        AlarmNamePrefix=PROJECT
    )["MetricAlarms"]
    count_resources("CloudWatch Alarms", alarms)

    dashboards = cloudwatch.list_dashboards(
        DashboardNamePrefix=PROJECT
    )["DashboardEntries"]
    count_resources("CloudWatch Dashboards", dashboards)

    topics = sns.list_topics()["Topics"]
    project_topics = [
        topic for topic in topics
        if PROJECT in topic["TopicArn"]
    ]
    count_resources("SNS Topics", project_topics)

    print("\n========== INVENTORY FINISHED ==========")


if __name__ == "__main__":
    inventory()
