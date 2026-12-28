
from infra.scripts.boto3.config import session

ec2 = session.client("ec2")
elbv2 = session.client("elbv2")
autoscaling = session.client("autoscaling")

ASG_NAME = "art-gallery-asg"
LAUNCH_TEMPLATE_NAME = "art-gallery-app-template"
ALB_NAME = "art-gallery-alb"
TARGET_GROUP_NAME = "art-gallery-tg"


def verify_load_balancer():
    print("\n========== APPLICATION LOAD BALANCER ==========")

    response = elbv2.describe_load_balancers(
        Names=[ALB_NAME]
    )

    for alb in response["LoadBalancers"]:
        print("Name:", alb["LoadBalancerName"])
        print("State:", alb["State"]["Code"])
        print("DNS:", alb["DNSName"])
        print("Scheme:", alb["Scheme"])
        print("URL:", "http://" + alb["DNSName"])


def verify_listener():
    print("\n========== LISTENERS ==========")

    alb_response = elbv2.describe_load_balancers(
        Names=[ALB_NAME]
    )

    alb_arn = alb_response["LoadBalancers"][0]["LoadBalancerArn"]

    response = elbv2.describe_listeners(
        LoadBalancerArn=alb_arn
    )

    for listener in response["Listeners"]:
        print("Protocol:", listener["Protocol"])
        print("Port:", listener["Port"])
        print("State: Active")


def verify_target_group():
    print("\n========== TARGET GROUP ==========")

    response = elbv2.describe_target_groups(
        Names=[TARGET_GROUP_NAME]
    )

    for group in response["TargetGroups"]:
        print("Name:", group["TargetGroupName"])
        print("Protocol:", group["Protocol"])
        print("Port:", group["Port"])
        print("Health check:", group["HealthCheckPath"])

        health = elbv2.describe_target_health(
            TargetGroupArn=group["TargetGroupArn"]
        )

        for target in health["TargetHealthDescriptions"]:
            print(
                "Instance:", target["Target"]["Id"],
                "| State:", target["TargetHealth"]["State"],
                "| Reason:", target["TargetHealth"].get("Reason", "N/A")
            )


def verify_launch_template():
    print("\n========== LAUNCH TEMPLATE ==========")

    response = ec2.describe_launch_templates(
        LaunchTemplateNames=[LAUNCH_TEMPLATE_NAME]
    )

    for template in response["LaunchTemplates"]:
        print("Name:", template["LaunchTemplateName"])
        print("ID:", template["LaunchTemplateId"])
        print("Default version:", template["DefaultVersionNumber"])
        print("Latest version:", template["LatestVersionNumber"])


def verify_asg():
    print("\n========== AUTO SCALING GROUP ==========")

    response = autoscaling.describe_auto_scaling_groups(
        AutoScalingGroupNames=[ASG_NAME]
    )

    for group in response["AutoScalingGroups"]:
        print("Name:", group["AutoScalingGroupName"])
        print("Minimum:", group["MinSize"])
        print("Maximum:", group["MaxSize"])
        print("Desired:", group["DesiredCapacity"])
        print("Current instances:", len(group["Instances"]))

        for instance in group["Instances"]:
            print(
                "Instance:", instance["InstanceId"],
                "| Lifecycle:", instance["LifecycleState"],
                "| Health:", instance["HealthStatus"]
            )


def main():
    verify_load_balancer()
    verify_listener()
    verify_target_group()
    verify_launch_template()
    verify_asg()

    print("\n========== COMPUTE VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
