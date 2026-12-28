
from infra.scripts.boto3.config import session

cloudwatch = session.client("cloudwatch")
sns = session.client("sns")

TOPIC_NAME = "art-gallery-alarm-notifications"
DASHBOARD_NAME = "art-gallery-operations"

EXPECTED_ALARMS = [
    "art-gallery-alb-unhealthy-hosts",
    "art-gallery-alb-target-5xx",
    "art-gallery-rds-high-cpu",
    "art-gallery-order-dlq-not-empty",
]


def verify_alarms():
    print("\n========== CLOUDWATCH ALARMS ==========")

    response = cloudwatch.describe_alarms(
        AlarmNames=EXPECTED_ALARMS
    )

    found_alarms = {
        alarm["AlarmName"]: alarm
        for alarm in response["MetricAlarms"]
    }

    for alarm_name in EXPECTED_ALARMS:
        alarm = found_alarms.get(alarm_name)

        if alarm:
            print(
                "[FOUND]", alarm_name,
                "| State:", alarm["StateValue"],
                "| Actions enabled:", alarm["ActionsEnabled"],
                "| SNS actions:", len(alarm["AlarmActions"])
            )
        else:
            print("[MISSING]", alarm_name)


def verify_dashboard():
    print("\n========== CLOUDWATCH DASHBOARD ==========")

    response = cloudwatch.list_dashboards(
        DashboardNamePrefix=DASHBOARD_NAME
    )

    dashboards = response.get("DashboardEntries", [])

    if not dashboards:
        print("[MISSING]", DASHBOARD_NAME)
        return

    for dashboard in dashboards:
        print("[FOUND]", dashboard["DashboardName"])
        print("Last modified:", dashboard.get("LastModified"))


def verify_sns_topic():
    print("\n========== SNS TOPIC ==========")

    response = sns.list_topics()

    topic_arn = next(
        (
            topic["TopicArn"]
            for topic in response["Topics"]
            if topic["TopicArn"].endswith(":" + TOPIC_NAME)
        ),
        None
    )

    if not topic_arn:
        print("[MISSING]", TOPIC_NAME)
        return

    print("[FOUND]", topic_arn)

    subscriptions = sns.list_subscriptions_by_topic(
        TopicArn=topic_arn
    )

    for subscription in subscriptions["Subscriptions"]:
        status = subscription["SubscriptionArn"]

        if status == "PendingConfirmation":
            print(
                "[PENDING CONFIRMATION]",
                subscription["Endpoint"]
            )
        else:
            print(
                "[SUBSCRIPTION]",
                subscription["Endpoint"],
                "| ARN:", status
            )


def main():
    verify_alarms()
    verify_dashboard()
    verify_sns_topic()

    print("\n========== MONITORING VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
