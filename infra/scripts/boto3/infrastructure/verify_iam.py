
from infra.scripts.boto3.config import session

iam = session.client("iam")
ec2 = session.client("ec2")

INSTANCE_PROFILE_NAME = "LabInstanceProfile"


def verify_instance_profile():
    print("\n========== IAM INSTANCE PROFILE ==========")

    try:
        response = iam.get_instance_profile(
            InstanceProfileName=INSTANCE_PROFILE_NAME
        )

        profile = response["InstanceProfile"]

        print("Profile:", profile["InstanceProfileName"])
        print("ARN:", profile["Arn"])

        if not profile["Roles"]:
            print("[WARNING] No IAM role attached.")
            return

        for role in profile["Roles"]:
            print("Role:", role["RoleName"])
            print("Role ARN:", role["Arn"])

    except iam.exceptions.NoSuchEntityException:
        print("[MISSING] Instance profile not found.")


def verify_launch_template_profile():
    print("\n========== LAUNCH TEMPLATE IAM CONFIGURATION ==========")

    try:
        response = ec2.describe_launch_templates(
            LaunchTemplateNames=["art-gallery-app-template"]
        )

        for template in response["LaunchTemplates"]:
            versions = ec2.describe_launch_template_versions(
                LaunchTemplateId=template["LaunchTemplateId"],
                Versions=["$Default"]
            )

            for version in versions["LaunchTemplateVersions"]:
                iam_config = version["LaunchTemplateData"].get(
                    "IamInstanceProfile", {}
                )

                print(
                    "Instance profile:",
                    iam_config.get("Name", "Not configured")
                )

    except ec2.exceptions.ClientError as error:
        print("Launch template verification error:", error)


def main():
    verify_instance_profile()
    verify_launch_template_profile()

    print("\n========== IAM VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    main()
