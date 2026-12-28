
from infra.scripts.boto3.config import ec2, rds, session

PROJECT_NAME = "art-gallery"

DB_IDENTIFIER = f"{PROJECT_NAME}-db"
DB_NAME = "art_gallery"
DB_USERNAME = "gallery"

DB_INSTANCE_CLASS = "db.t3.micro"
DB_ENGINE_VERSION = "16"
DB_STORAGE = 20
DB_BACKUP_RETENTION = 7

DB_SUBNET_GROUP = f"{PROJECT_NAME}-db-subnets"
DB_SECURITY_GROUP = f"{PROJECT_NAME}-db-sg"
DB_PARAMETER_GROUP = f"{PROJECT_NAME}-pg"

ssm = session.client("ssm")


def get_db_security_group():
    groups = ec2.describe_security_groups(
        Filters=[
            {"Name": "group-name", "Values": [DB_SECURITY_GROUP]}
        ]
    )["SecurityGroups"]

    if not groups:
        raise RuntimeError("DB Security Group not found.")

    return groups[0]["GroupId"]


def get_db_password():
    response = ssm.get_parameter(
        Name=f"/{PROJECT_NAME}/db-password",
        WithDecryption=True,
    )

    return response["Parameter"]["Value"]


def create_parameter_group():
    existing = rds.describe_db_parameter_groups()["DBParameterGroups"]

    for group in existing:
        if group["DBParameterGroupName"] == DB_PARAMETER_GROUP:
            print("Parameter Group already exists.")
            return

    rds.create_db_parameter_group(
        DBParameterGroupName=DB_PARAMETER_GROUP,
        DBParameterGroupFamily="postgres16",
        Description="Art Gallery PostgreSQL parameters",
        Tags=[
            {"Key": "Name", "Value": DB_PARAMETER_GROUP}
        ],
    )

    rds.modify_db_parameter_group(
        DBParameterGroupName=DB_PARAMETER_GROUP,
        Parameters=[
            {
                "ParameterName": "rds.force_ssl",
                "ParameterValue": "0",
                "ApplyMethod": "pending-reboot",
            }
        ],
    )

    print("Parameter Group created.")


def create_database():
    existing = rds.describe_db_instances()["DBInstances"]

    for db in existing:
        if db["DBInstanceIdentifier"] == DB_IDENTIFIER:
            print("RDS already exists:", DB_IDENTIFIER)
            return

    create_parameter_group()

    db_sg_id = get_db_security_group()
    password = get_db_password()

    response = rds.create_db_instance(
        DBInstanceIdentifier=DB_IDENTIFIER,
        Engine="postgres",
        EngineVersion=DB_ENGINE_VERSION,
        DBInstanceClass=DB_INSTANCE_CLASS,
        AllocatedStorage=DB_STORAGE,
        StorageEncrypted=True,
        DBName=DB_NAME,
        MasterUsername=DB_USERNAME,
        MasterUserPassword=password,
        DBSubnetGroupName=DB_SUBNET_GROUP,
        VpcSecurityGroupIds=[db_sg_id],
        DBParameterGroupName=DB_PARAMETER_GROUP,
        PubliclyAccessible=False,
        MultiAZ=False,
        BackupRetentionPeriod=DB_BACKUP_RETENTION,
        CopyTagsToSnapshot=True,
        AutoMinorVersionUpgrade=True,
        Tags=[
            {"Key": "Name", "Value": DB_IDENTIFIER}
        ],
    )

    print(
        "RDS creation started:",
        response["DBInstance"]["DBInstanceIdentifier"]
    )


if __name__ == "__main__":
    create_database()
