
import json

from infra.scripts.boto3.config import session

PROJECT_NAME = "art-gallery"
REGION = "us-east-1"

LOG_GROUPS = [
    "/art-gallery/boot",
    "/art-gallery/nginx-access",
    "/art-gallery/nginx-error",
    "/art-gallery/app",
]

LOG_RETENTION_DAYS = 7

cloudwatch = session.client("cloudwatch")
logs = session.client("logs")
elbv2 = session.client("elbv2")


def create_log_groups():
    print("\n--- CloudWatch Log Groups ---")

    for group_name in LOG_GROUPS:
        try:
            logs.create_log_group(
                logGroupName=group_name,
                tags={
                    "Project": PROJECT_NAME,
                    "Managed": "boto3",
                },
            )
            print(f"Created: {group_name}")

        except logs.exceptions.ResourceAlreadyExistsException:
            print(f"Already exists: {group_name}")

        logs.put_retention_policy(
            logGroupName=group_name,
            retentionInDays=LOG_RETENTION_DAYS,
        )


def get_alb_dimensions():
    response = elbv2.describe_load_balancers(
        Names=["art-gallery-alb"]
    )

    alb_arn = response["LoadBalancers"][0]["LoadBalancerArn"]

    response = elbv2.describe_target_groups(
        Names=["art-gallery-tg"]
    )

    target_group_arn = response["TargetGroups"][0]["TargetGroupArn"]

    return [
        {
            "Name": "LoadBalancer",
            "Value": alb_arn.split("loadbalancer/")[1],
        },
        {
            "Name": "TargetGroup",
            "Value": target_group_arn.split("targetgroup/")[1],
        },
    ]


def create_unhealthy_hosts_alarm():
    dimensions = get_alb_dimensions()

    cloudwatch.put_metric_alarm(
        AlarmName="art-gallery-unhealthy-hosts",
        AlarmDescription="ALB has unhealthy application instances.",
        Namespace="AWS/ApplicationELB",
        MetricName="UnHealthyHostCount",
        Dimensions=dimensions,
        Statistic="Average",
        Period=60,
        EvaluationPeriods=2,
        Threshold=1,
        ComparisonOperator="GreaterThanOrEqualToThreshold",
        TreatMissingData="notBreaching",
    )

    print("Created alarm: unhealthy hosts")


def create_alb_5xx_alarm():
    dimensions = get_alb_dimensions()

    cloudwatch.put_metric_alarm(
        AlarmName="art-gallery-alb-5xx",
        AlarmDescription="ALB target returned too many HTTP 5xx errors.",
        Namespace="AWS/ApplicationELB",
        MetricName="HTTPCode_Target_5XX_Count",
        Dimensions=dimensions,
        Statistic="Sum",
        Period=60,
        EvaluationPeriods=1,
        Threshold=5,
        ComparisonOperator="GreaterThanOrEqualToThreshold",
        TreatMissingData="notBreaching",
    )

    print("Created alarm: ALB 5xx")


def create_rds_cpu_alarm():
    cloudwatch.put_metric_alarm(
        AlarmName="art-gallery-rds-high-cpu",
        AlarmDescription="RDS CPU utilization is high.",
        Namespace="AWS/RDS",
        MetricName="CPUUtilization",
        Dimensions=[
            {
                "Name": "DBInstanceIdentifier",
                "Value": "art-gallery-db",
            }
        ],
        Statistic="Average",
        Period=300,
        EvaluationPeriods=2,
        Threshold=80,
        ComparisonOperator="GreaterThanOrEqualToThreshold",
        TreatMissingData="notBreaching",
    )

    print("Created alarm: RDS high CPU")


def create_dashboard():
    dimensions = get_alb_dimensions()

    alb_dimension = dimensions[0]["Value"]
    target_group_dimension = dimensions[1]["Value"]

    dashboard_body = {
        "widgets": [
            {
                "type": "metric",
                "x": 0,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "Application Unhealthy Hosts",
                    "metrics": [
                        [
                            "AWS/ApplicationELB",
                            "UnHealthyHostCount",
                            "LoadBalancer",
                            alb_dimension,
                            "TargetGroup",
                            target_group_dimension,
                        ]
                    ],
                    "period": 60,
                    "stat": "Average",
                    "region": REGION,
                },
            },
            {
                "type": "metric",
                "x": 12,
                "y": 0,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "RDS CPU Utilization",
                    "metrics": [
                        [
                            "AWS/RDS",
                            "CPUUtilization",
                            "DBInstanceIdentifier",
                            "art-gallery-db",
                        ]
                    ],
                    "period": 300,
                    "stat": "Average",
                    "region": REGION,
                },
            },
            {
                "type": "metric",
                "x": 0,
                "y": 6,
                "width": 12,
                "height": 6,
                "properties": {
                    "title": "ALB HTTP 5XX Errors",
                    "metrics": [
                        [
                            "AWS/ApplicationELB",
                            "HTTPCode_Target_5XX_Count",
                            "LoadBalancer",
                            alb_dimension,
                            "TargetGroup",
                            target_group_dimension,
                        ]
                    ],
                    "period": 60,
                    "stat": "Sum",
                    "region": REGION,
                },
            },
        ]
    }

    cloudwatch.put_dashboard(
        DashboardName="art-gallery-operations",
        DashboardBody=json.dumps(dashboard_body),
    )

    print("Created dashboard: art-gallery-operations")


def main():
    create_log_groups()
    create_unhealthy_hosts_alarm()
    create_alb_5xx_alarm()
    create_rds_cpu_alarm()
    create_dashboard()

    print("\nMonitoring resources created successfully.")


if __name__ == "__main__":
    main()
