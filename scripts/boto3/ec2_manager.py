from config import ec2
from scripts.boto3.config import ec2


def list_instances():
    response = ec2.describe_instances()

    for reservation in response["Reservations"]:
        for instance in reservation["Instances"]:
            print(
                "ID:", instance["InstanceId"],
                "State:", instance["State"]["Name"],
                "Type:", instance["InstanceType"]
            )