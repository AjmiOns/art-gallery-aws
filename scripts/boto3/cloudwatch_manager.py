from config import cloudwatch
from datetime import datetime, timedelta, timezone
from scripts.boto3.config import cloudwatch


def get_cpu_metrics(instance_id):

    end_time = datetime.now(timezone.utc)
    start_time = end_time - timedelta(hours=1)

    response = cloudwatch.get_metric_statistics(
        Namespace="AWS/EC2",
        MetricName="CPUUtilization",
        Dimensions=[
            {
                "Name": "InstanceId",
                "Value": instance_id
            }
        ],
        StartTime=start_time,
        EndTime=end_time,
        Period=300,
        Statistics=["Average", "Maximum"]
    )

    points = response["Datapoints"]

    if not points:
        print("No CPU metrics available.")
        return

    for point in sorted(points, key=lambda x: x["Timestamp"]):
        print("Time:", point["Timestamp"])
        print("Average CPU:", point["Average"], "%")
        print("Maximum CPU:", point["Maximum"], "%")