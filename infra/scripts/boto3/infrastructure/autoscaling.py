
from botocore.exceptions import ClientError

from infra.scripts.boto3.config import ec2, session

PROJECT_NAME = "art-gallery"

ASG_NAME = "art-gallery-asg"
LAUNCH_TEMPLATE_NAME = "art-gallery-app-template"
TARGET_GROUP_NAME = "art-gallery-tg"

MIN_SIZE = 2
MAX_SIZE = 3
DESIRED_CAPACITY = 2

CPU_TARGET = 60.0
INSTANCE_WARMUP = 300

autoscaling = session.client("autoscaling")
elbv2 = session.client("elbv2")


def get_launch_template():
    response = ec2.describe_launch_templates(
        LaunchTemplateNames=[LAUNCH_TEMPLATE_NAME]
    )

    templates = response["LaunchTemplates"]

    if not templates:
        raise RuntimeError(
            f"Launch Template {LAUNCH_TEMPLATE_NAME} not found."
        )

    return {
        "LaunchTemplateName": LAUNCH_TEMPLATE_NAME,
        "Version": "$Default",
    }


def get_target_group():
    response = elbv2.describe_target_groups(
        Names=[TARGET_GROUP_NAME]
    )

    groups = response["TargetGroups"]

    if not groups:
        raise RuntimeError(
            f"Target Group {TARGET_GROUP_NAME} not found."
        )

    return groups[0]["TargetGroupArn"]


def get_app_subnets():
    response = ec2.describe_subnets(
        Filters=[
            {
                "Name": "cidr-block",
                "Values": [
                    "10.0.11.0/24",
                    "10.0.12.0/24",
                ],
            }
        ]
    )

    subnets = response["Subnets"]

    if len(subnets) != 2:
        raise RuntimeError(
            "Expected two application subnets. "
            f"Found: {len(subnets)}"
        )

    return [subnet["SubnetId"] for subnet in subnets]


def create_or_update_asg():
    launch_template = get_launch_template()
    target_group_arn = get_target_group()
    subnet_ids = get_app_subnets()

    subnet_string = ",".join(subnet_ids)

    tags = [
        {
            "Key": "Project",
            "Value": PROJECT_NAME,
            "PropagateAtLaunch": True,
        },
        {
            "Key": "Managed",
            "Value": "boto3",
            "PropagateAtLaunch": True,
        },
        {
            "Key": "Group",
            "Value": "tek26",
            "PropagateAtLaunch": True,
        },
        {
            "Key": "Name",
            "Value": "art-gallery-app",
            "PropagateAtLaunch": True,
        },
    ]

    try:
        autoscaling.create_auto_scaling_group(
            AutoScalingGroupName=ASG_NAME,
            LaunchTemplate=launch_template,
            MinSize=MIN_SIZE,
            MaxSize=MAX_SIZE,
            DesiredCapacity=DESIRED_CAPACITY,
            VPCZoneIdentifier=subnet_string,
            TargetGroupARNs=[target_group_arn],
            HealthCheckType="ELB",
            HealthCheckGracePeriod=300,
            Tags=tags,
        )

        print("Auto Scaling Group created.")

    except ClientError as error:
        if error.response["Error"]["Code"] != "AlreadyExists":
            raise

        autoscaling.update_auto_scaling_group(
            AutoScalingGroupName=ASG_NAME,
            LaunchTemplate=launch_template,
            MinSize=MIN_SIZE,
            MaxSize=MAX_SIZE,
            DesiredCapacity=DESIRED_CAPACITY,
            VPCZoneIdentifier=subnet_string,
            HealthCheckType="ELB",
            HealthCheckGracePeriod=300,
        )

        print("Existing Auto Scaling Group updated.")

    # Attach Target Group separately (for both new and existing ASGs)
    attached = autoscaling.describe_load_balancer_target_groups(
        AutoScalingGroupName=ASG_NAME
    )["LoadBalancerTargetGroups"]

    attached_arns = [
        item["LoadBalancerTargetGroupARN"]
        for item in attached
    ]

    if target_group_arn not in attached_arns:
        autoscaling.attach_load_balancer_target_groups(
            AutoScalingGroupName=ASG_NAME,
            TargetGroupARNs=[target_group_arn],
        )
        print("Target Group attached to ASG.")
    else:
        print("Target Group already attached.")

    print("ASG name:", ASG_NAME)
    print("Subnets:", subnet_ids)
    print("Target Group:", target_group_arn)


def create_scaling_policy():
    response = autoscaling.put_scaling_policy(
        AutoScalingGroupName=ASG_NAME,
        PolicyName="art-gallery-cpu-target-tracking",
        PolicyType="TargetTrackingScaling",
        EstimatedInstanceWarmup=INSTANCE_WARMUP,
        TargetTrackingConfiguration={
            "PredefinedMetricSpecification": {
                "PredefinedMetricType": "ASGAverageCPUUtilization",
            },
            "TargetValue": CPU_TARGET,
        },
    )

    print("Target Tracking Scaling Policy created.")
    print("Policy ARN:", response["PolicyARN"])


def verify_asg():
    response = autoscaling.describe_auto_scaling_groups(
        AutoScalingGroupNames=[ASG_NAME]
    )

    groups = response["AutoScalingGroups"]

    if not groups:
        raise RuntimeError("Auto Scaling Group not found.")

    group = groups[0]

    print("\n--- ASG Verification ---")
    print("Name:", group["AutoScalingGroupName"])
    print("Min size:", group["MinSize"])
    print("Max size:", group["MaxSize"])
    print("Desired capacity:", group["DesiredCapacity"])
    print("Current instances:", len(group["Instances"]))

    for instance in group["Instances"]:
        print(
            "Instance:",
            instance["InstanceId"],
            "| State:",
            instance["LifecycleState"],
            "| Health:",
            instance["HealthStatus"],
        )


def main():
    create_or_update_asg()
    create_scaling_policy()
    verify_asg()


if __name__ == "__main__":
    main()
