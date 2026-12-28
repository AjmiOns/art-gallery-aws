
import secrets
import string

from infra.scripts.boto3.config import session

ssm = session.client("ssm")

PROJECT_NAME = "art-gallery"


def generate_password(length, require_admin_rules=False):
    alphabet = string.ascii_letters + string.digits

    while True:
        password = "".join(
            secrets.choice(alphabet) for _ in range(length)
        )

        if not require_admin_rules:
            return password

        if (
            any(c.isupper() for c in password)
            and any(c.islower() for c in password)
            and any(c.isdigit() for c in password)
        ):
            return password


def create_secret(name, value):
    try:
        ssm.put_parameter(
            Name=f"/{PROJECT_NAME}/{name}",
            Description=f"Art Gallery {name}",
            Value=value,
            Type="SecureString",
            Overwrite=False,
        )
        print(f"Created: /{PROJECT_NAME}/{name}")

    except ssm.exceptions.ParameterAlreadyExists:
        print(f"Already exists: /{PROJECT_NAME}/{name}")


def create_secrets():
    create_secret(
        "db-password",
        generate_password(24),
    )

    create_secret(
        "jwt-secret",
        generate_password(48),
    )

    create_secret(
        "admin-password",
        generate_password(20, require_admin_rules=True),
    )


if __name__ == "__main__":
    create_secrets()
