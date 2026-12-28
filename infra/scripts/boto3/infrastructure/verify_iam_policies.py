
from infra.scripts.boto3.config import session

iam = session.client("iam")

ROLE_NAME = "LabRole"


def verify_iam_policies():
    print("\n========== IAM ROLE POLICIES ==========")
    print(f"Role: {ROLE_NAME}")

    try:
        role = iam.get_role(RoleName=ROLE_NAME)["Role"]
        print(f"Role ARN: {role['Arn']}")

        print("\n========== ATTACHED MANAGED POLICIES ==========")

        paginator = iam.get_paginator("list_attached_role_policies")

        attached_count = 0

        for page in paginator.paginate(RoleName=ROLE_NAME):
            for policy in page["AttachedPolicies"]:
                attached_count += 1
                print(f"Policy: {policy['PolicyName']}")
                print(f"ARN: {policy['PolicyArn']}")

        if attached_count == 0:
            print("No attached managed policies found.")

        print("\n========== INLINE POLICIES ==========")

        response = iam.list_role_policies(RoleName=ROLE_NAME)
        inline_policies = response["PolicyNames"]

        if inline_policies:
            for policy_name in inline_policies:
                print(f"Inline Policy: {policy_name}")
        else:
            print("No inline policies found.")

    except Exception as error:
        print(f"[ERROR] {error}")

    print("\n========== IAM POLICY VERIFICATION FINISHED ==========")


if __name__ == "__main__":
    verify_iam_policies()
