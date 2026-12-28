from infra.scripts.boto3.s3_manager import (
    list_files, upload_file, download_file,
    delete_file, generate_url
)

from infra.scripts.boto3.ec2_manager import list_instances
from infra.scripts.boto3.rds_manager import list_databases
from infra.scripts.boto3.cloudwatch_manager import get_cpu_metrics


def main():

    while True:

        print("\n====== ART GALLERY AWS ======")
        print("1. List S3 files")
        print("2. Upload image to S3")
        print("3. Download image from S3")
        print("4. Delete image from S3")
        print("5. Generate image URL")
        print("6. List EC2 instances")
        print("7. List RDS databases")
        print("8. Monitor EC2 CPU")
        print("0. Exit")

        choice = input("\nChoose an option: ")

        try:

            if choice == "1":
                list_files()

            elif choice == "2":
                path = input("Local image path: ")
                name = input("S3 object name: ")
                upload_file(path, name)

            elif choice == "3":
                name = input("S3 object name: ")
                destination = input("Destination path: ")
                download_file(name, destination)

            elif choice == "4":
                name = input("S3 object name: ")
                confirm = input("Confirm deletion? (yes/no): ")

                if confirm.lower() == "yes":
                    delete_file(name)

            elif choice == "5":
                name = input("S3 object name: ")
                print(generate_url(name))

            elif choice == "6":
                list_instances()

            elif choice == "7":
                list_databases()

            elif choice == "8":
                instance_id = input("EC2 Instance ID: ")
                get_cpu_metrics(instance_id)

            elif choice == "0":
                print("Goodbye!")
                break

            else:
                print("Invalid option!")

        except Exception as error:
            print("Operation failed:", error)


if __name__ == "__main__":
    main()