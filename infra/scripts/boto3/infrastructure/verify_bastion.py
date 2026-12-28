
from infra.scripts.boto3.config import ec2

PROJECT_NAME = "art-gallery"
BASTION_NAME = "art-gallery-bastion"


def verify_bastion():
    print("\n========== BASTION HOST ==========")

    response = ec2.describe_instances(
        Filters=[
            {"Name": "tag:Name", "Values": [BASTION_NAME]},
            {"Name": "instance-state-name", "Values": [
                "pending", "running", "stopping", "stopped"
            ]}
        ]
    )

    instances = [
        instance
        for reservation in response["Reservations"]
        for instance in reservation["Instances"]
    ]

    if not instances:
        print("[NOT FOUND] No Bastion instance with this Name tag.")
        return

    for instance in instances:
        print("Instance ID:", instance["InstanceId"])
        print("State:", instance["State"]["Name"])
        print("Instance type:", instance["InstanceType"])
        print("Public IP:", instance.get("PublicIpAddress", "None"))
        print("Private IP:", instance.get("PrivateIpAddress", "None"))
        print("Key pair:", instance.get("KeyName", "None"))

        for group in instance["SecurityGroups"]:
            print(
                "Security Group:",
                group["GroupName"],
                "| ID:", group["GroupId"]
            )

        print("Availability Zone:", instance["Placement"]["AvailabilityZone"])


def main():
    verify_bastion()
    print("\n========== BASTION VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
