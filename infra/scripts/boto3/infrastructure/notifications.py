
from infra.scripts.boto3.config import session

PROJECT_NAME = "art-gallery"
TOPIC_NAME = "art-gallery-alarm-notifications"

sns = session.client("sns")
cloudwatch = session.client("cloudwatch")

ALARM_NAMES = [
    "art-gallery-unhealthy-hosts",
    "art-gallery-alb-5xx",
    "art-gallery-rds-high-cpu",
]

# Parameters accepted by put_metric_alarm
ALARM_CONFIG_KEYS = {
    "AlarmName",
    "AlarmDescription",
    "ActionsEnabled",
    "OKActions",
    "AlarmActions",
    "InsufficientDataActions",
    "MetricName",
    "Namespace",
    "Statistic",
    "ExtendedStatistic",
    "Dimensions",
    "Period",
    "Unit",
    "EvaluationPeriods",
    "DatapointsToAlarm",
    "Threshold",
    "ComparisonOperator",
    "TreatMissingData",
    "EvaluateLowSampleCountPercentile",
    "Metrics",
    "ThresholdMetricId",
}


def create_sns_topic():
    response = sns.create_topic(
        Name=TOPIC_NAME,
        Tags=[
            {
                "Key": "Project",
                "Value": PROJECT_NAME,
            },
            {
                "Key": "Managed",
                "Value": "boto3",
            },
        ],
    )

    topic_arn = response["TopicArn"]

    print("SNS Topic ready.")
    print("Topic ARN:", topic_arn)

    return topic_arn


def connect_alarms_to_sns(topic_arn):
    print("\n--- Connecting CloudWatch Alarms to SNS ---")

    for alarm_name in ALARM_NAMES:
        response = cloudwatch.describe_alarms(
            AlarmNames=[alarm_name]
        )

        alarms = response["MetricAlarms"]

        if not alarms:
            print(f"Alarm not found: {alarm_name}")
            continue

        alarm = alarms[0]

        # Preserve the existing alarm configuration
        alarm_config = {
            key: alarm[key]
            for key in ALARM_CONFIG_KEYS
            if key in alarm
        }

        # Add SNS notification action
        alarm_config["AlarmActions"] = [topic_arn]

        cloudwatch.put_metric_alarm(**alarm_config)

        print(f"SNS notifications connected: {alarm_name}")


def verify_subscription(topic_arn):
    response = sns.list_subscriptions_by_topic(
        TopicArn=topic_arn
    )

    print("\n--- SNS Subscription Verification ---")

    for subscription in response["Subscriptions"]:
        print("Email:", subscription["Endpoint"])
        print("Status:", subscription["SubscriptionArn"])

        if subscription["SubscriptionArn"] == "PendingConfirmation":
            print("Confirmation still required.")
        else:
            print("Subscription confirmed.")


def main():
    topic_arn = create_sns_topic()

    connect_alarms_to_sns(topic_arn)

    verify_subscription(topic_arn)

    print("\nSNS notifications configured successfully.")


if __name__ == "__main__":
    main()
