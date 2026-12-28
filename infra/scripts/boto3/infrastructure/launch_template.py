
import base64
from pathlib import Path

from botocore.exceptions import ClientError

from infra.scripts.boto3.config import (
    BUCKET_NAME,
    REGION,
    ec2,
    rds,
    session,
)

PROJECT_NAME = "art-gallery"
TEMPLATE_NAME = "art-gallery-app-template"
KEY_NAME = "vockey"
INSTANCE_TYPE = "t3.micro"
INSTANCE_PROFILE = "LabInstanceProfile"

LOG_GROUPS = [
    "/art-gallery/boot",
    "/art-gallery/nginx-access",
    "/art-gallery/nginx-error",
    "/art-gallery/app",
]

TAGS = [
    {"Key": "Project", "Value": PROJECT_NAME},
    {"Key": "Managed", "Value": "boto3"},
    {"Key": "Group", "Value": "tek26"},
    {"Key": "Name", "Value": "art-gallery-app"},
]

logs = session.client("logs")
ssm = session.client("ssm")
elbv2 = session.client("elbv2")
iam = session.client("iam")


def get_vpc():
    response = ec2.describe_vpcs(
        Filters=[
            {"Name": "tag:Name", "Values": ["art-gallery-vpc"]}
        ]
    )

    vpcs = response["Vpcs"]

    if not vpcs:
        raise RuntimeError("VPC art-gallery-vpc not found.")

    return vpcs[0]["VpcId"]


def get_security_group(vpc_id, group_name):
    response = ec2.describe_security_groups(
        Filters=[
            {"Name": "vpc-id", "Values": [vpc_id]},
            {"Name": "group-name", "Values": [group_name]},
        ]
    )

    groups = response["SecurityGroups"]

    if not groups:
        raise RuntimeError(
            f"Security Group {group_name} not found."
        )

    return groups[0]["GroupId"]


def get_alb_dns():
    response = elbv2.describe_load_balancers(
        Names=["art-gallery-alb"]
    )

    load_balancers = response["LoadBalancers"]

    if not load_balancers:
        raise RuntimeError("ALB art-gallery-alb not found.")

    return load_balancers[0]["DNSName"]


def get_database_endpoint():
    response = rds.describe_db_instances(
        DBInstanceIdentifier="art-gallery-db"
    )

    database = response["DBInstances"][0]

    if database["DBInstanceStatus"] != "available":
        raise RuntimeError(
            f"RDS is not ready. Current status: "
            f"{database['DBInstanceStatus']}"
        )

    return database["Endpoint"]["Address"]


def create_log_groups():
    for name in LOG_GROUPS:
        try:
            logs.create_log_group(logGroupName=name)
            print(f"Created log group: {name}")

        except logs.exceptions.ResourceAlreadyExistsException:
            print(f"Already exists: {name}")

        logs.put_retention_policy(
            logGroupName=name,
            retentionInDays=7,
        )


def check_prerequisites():
    if not BUCKET_NAME:
        raise RuntimeError(
            "S3_BUCKET is missing from infra/scripts/boto3/.env"
        )

    s3 = session.client("s3")
    s3.head_bucket(Bucket=BUCKET_NAME)
    print("S3 bucket verified.")

    ec2.describe_key_pairs(KeyNames=[KEY_NAME])
    print(f"EC2 key pair verified: {KEY_NAME}")

    iam.get_instance_profile(
        InstanceProfileName=INSTANCE_PROFILE
    )
    print(
        f"IAM instance profile verified: {INSTANCE_PROFILE}"
    )

    parameters = [
        "/art-gallery/db-password",
        "/art-gallery/jwt-secret",
        "/art-gallery/admin-password",
    ]

    for parameter in parameters:
        ssm.get_parameter(
            Name=parameter,
            WithDecryption=True,
        )

    print("SSM secrets verified.")


def get_user_data(db_host, alb_dns):
    project_root = Path(__file__).resolve().parents[4]

    template_path = (
        project_root
        / "infra"
        / "modules"
        / "asg"
        / "user_data.sh.tpl"
    )

    if not template_path.exists():
        raise FileNotFoundError(
            f"user_data template not found: {template_path}"
        )

    script = template_path.read_text(encoding="utf-8")

    replacements = {
        "${region}": REGION,
        "${bucket}": BUCKET_NAME,
        "${app_version}": "v1",
        "${backend_entry}": "dist/main.js",
        "${node_env}": "development",
        "${public_host}": alb_dns,
        "${public_scheme}": "http",
        "${db_host}": db_host,
        "${db_port}": "5432",
        "${db_name}": "art_gallery",
        "${db_user}": "gallery",
        "${ssm_db_password}": "/art-gallery/db-password",
        "${ssm_jwt_secret}": "/art-gallery/jwt-secret",
        "${ssm_admin_password}": "/art-gallery/admin-password",
        "${log_group_boot}": "/art-gallery/boot",
        "${log_group_nginx_access}": "/art-gallery/nginx-access",
        "${log_group_nginx_error}": "/art-gallery/nginx-error",
        "${log_group_app}": "/art-gallery/app",
    }

    for placeholder, value in replacements.items():
        script = script.replace(placeholder, value)

    return base64.b64encode(
        script.encode("utf-8")
    ).decode("utf-8")


def get_latest_ami():
    response = ssm.get_parameter(
        Name=(
            "/aws/service/ami-amazon-linux-latest/"
            "al2023-ami-kernel-default-x86_64"
        )
    )

    return response["Parameter"]["Value"]


def create_launch_template():
    check_prerequisites()
    create_log_groups()

    vpc_id = get_vpc()

    app_sg_id = get_security_group(
        vpc_id,
        "art-gallery-app-sg",
    )

    alb_dns = get_alb_dns()
    db_host = get_database_endpoint()
    ami_id = get_latest_ami()

    user_data = get_user_data(db_host, alb_dns)

    launch_template_data = {
        "ImageId": ami_id,
        "InstanceType": INSTANCE_TYPE,
        "KeyName": KEY_NAME,
        "IamInstanceProfile": {
            "Name": INSTANCE_PROFILE,
        },
        "SecurityGroupIds": [app_sg_id],
        "UserData": user_data,
        "MetadataOptions": {
            "HttpEndpoint": "enabled",
            "HttpTokens": "required",
            "HttpPutResponseHopLimit": 2,
        },
        "BlockDeviceMappings": [
            {
                "DeviceName": "/dev/xvda",
                "Ebs": {
                    "VolumeSize": 8,
                    "VolumeType": "gp3",
                    "Encrypted": True,
                    "DeleteOnTermination": True,
                },
            }
        ],
        "TagSpecifications": [
            {
                "ResourceType": resource_type,
                "Tags": TAGS,
            }
            for resource_type in [
                "instance",
                "volume",
                "network-interface",
            ]
        ],
    }

    try:
        response = ec2.create_launch_template(
            LaunchTemplateName=TEMPLATE_NAME,
            VersionDescription=(
                "Art Gallery application template"
            ),
            LaunchTemplateData=launch_template_data,
            TagSpecifications=[
                {
                    "ResourceType": "launch-template",
                    "Tags": TAGS,
                }
            ],
        )

        template = response["LaunchTemplate"]
        print("Launch Template created.")

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code != (
            "InvalidLaunchTemplateName.AlreadyExistsException"
        ):
            raise

        existing = ec2.describe_launch_templates(
            LaunchTemplateNames=[TEMPLATE_NAME]
        )["LaunchTemplates"][0]

        response = ec2.create_launch_template_version(
            LaunchTemplateId=existing["LaunchTemplateId"],
            VersionDescription=(
                "Updated Art Gallery application template"
            ),
            LaunchTemplateData=launch_template_data,
        )

        version = response["LaunchTemplateVersion"]

        ec2.modify_launch_template(
            LaunchTemplateId=existing["LaunchTemplateId"],
            DefaultVersion=str(version["VersionNumber"]),
        )

        template = existing
        print("New Launch Template version created.")

    print("Launch Template ID:", template["LaunchTemplateId"])
    print("AMI:", ami_id)
    print("Instance type:", INSTANCE_TYPE)
    print("App Security Group:", app_sg_id)
    print("Public host:", alb_dns)
    print("Database endpoint:", db_host)


if __name__ == "__main__":
    create_launch_template()
