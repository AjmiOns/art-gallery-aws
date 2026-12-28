
from infra.scripts.boto3.config import session

PROJECT_NAME = "art-gallery"

ec2 = session.client("ec2")
autoscaling = session.client("autoscaling")
elbv2 = session.client("elbv2")
rds = session.client("rds")
sns = session.client("sns")
cloudwatch = session.client("cloudwatch")


def verify_ec2_instances():
    print("\n========== EC2 INSTANCES ==========")

    response = autoscaling.describe_auto_scaling_groups(
        AutoScalingGroupNames=["art-gallery-asg"]
    )

    groups = response["AutoScalingGroups"]

    if not groups:
        print("ASG not found.")
        return

    group = groups[0]

    print("ASG:", group["AutoScalingGroupName"])
    print("Desired:", group["DesiredCapacity"])
    print("Minimum:", group["MinSize"])
    print("Maximum:", group["MaxSize"])

    for instance in group["Instances"]:
        print(
            "Instance ID:", instance["InstanceId"],
            "| Lifecycle:", instance["LifecycleState"],
            "| Health:", instance["HealthStatus"],
        )


def verify_load_balancer():
    print("\n========== LOAD BALANCER ==========")

    response = elbv2.describe_load_balancers(
        Names=["art-gallery-alb"]
    )

    for alb in response["LoadBalancers"]:
        print("Name:", alb["LoadBalancerName"])
        print("State:", alb["State"]["Code"])
        print("DNS:", alb["DNSName"])
        print("Scheme:", alb["Scheme"])

        print(
            "Application URL:",
            "http://" + alb["DNSName"]
        )


def verify_target_group():
    print("\n========== TARGET GROUP ==========")

    response = elbv2.describe_target_groups(
        Names=["art-gallery-tg"]
    )

    target_group_arn = response["TargetGroups"][0]["TargetGroupArn"]

    health = elbv2.describe_target_health(
        TargetGroupArn=target_group_arn
    )

    for target in health["TargetHealthDescriptions"]:
        print(
            "Instance:", target["Target"]["Id"],
            "| Port:", target["Target"]["Port"],
            "| State:", target["TargetHealth"]["State"],
            "| Reason:", target["TargetHealth"].get("Reason", "N/A"),
        )


def verify_rds():
    print("\n========== RDS DATABASE ==========")

    response = rds.describe_db_instances(
        DBInstanceIdentifier="art-gallery-db"
    )

    for database in response["DBInstances"]:
        print("Identifier:", database["DBInstanceIdentifier"])
        print("Status:", database["DBInstanceStatus"])
        print("Engine:", database["Engine"])
        print("Endpoint:", database.get("Endpoint", {}).get("Address", "Not available"))


def verify_cloudwatch():
    print("\n========== CLOUDWATCH ==========")

    response = cloudwatch.describe_alarms(
        AlarmNamePrefix="art-gallery-"
    )

    for alarm in response["MetricAlarms"]:
        print(
            "Alarm:", alarm["AlarmName"],
            "| State:", alarm["StateValue"],
        )

    dashboards = cloudwatch.list_dashboards(
        DashboardNamePrefix="art-gallery"
    )

    for dashboard in dashboards["DashboardEntries"]:
        print("Dashboard:", dashboard["DashboardName"])


def verify_sns():
    print("\n========== SNS ==========")

    response = sns.list_topics()

    for topic in response["Topics"]:
        if "art-gallery-alarm-notifications" in topic["TopicArn"]:
            print("Topic:", topic["TopicArn"])

            subscriptions = sns.list_subscriptions_by_topic(
                TopicArn=topic["TopicArn"]
            )

            for subscription in subscriptions["Subscriptions"]:
                print("Email:", subscription["Endpoint"])
                print("Status:", subscription["SubscriptionArn"])


def main():
    verify_ec2_instances()
    verify_load_balancer()
    verify_target_group()
    verify_rds()
    verify_cloudwatch()
    verify_sns()

    print("\n========== VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
