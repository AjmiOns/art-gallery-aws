# AWS Infrastructure Automation with Python Boto3

![AWS](https://img.shields.io/badge/AWS-Learner%20Lab-FF9900?logo=amazonaws&logoColor=white)
![Python](https://img.shields.io/badge/Python-Boto3-3776AB?logo=python&logoColor=white)
![Region](https://img.shields.io/badge/Region-us--east--1-blue)

## Overview

This directory contains the Python Boto3 implementation for provisioning and managing the AWS infrastructure of the **Online Art Gallery** project.

The infrastructure is deployed in **AWS Academy Learner Lab**, in the `us-east-1` region.

| Configuration | Value |
|---|---|
| Cloud Provider | Amazon Web Services |
| Region | `us-east-1` |
| VPC | `art-gallery-vpc` |
| VPC CIDR | `10.0.0.0/16` |
| Infrastructure Automation | Python Boto3 |
| Database | Amazon RDS PostgreSQL |
| Monitoring | Amazon CloudWatch |
| Notifications | Amazon SNS |

This directory focuses on AWS infrastructure automation and verification. It does not replace the application's frontend or backend.

## Architecture

The infrastructure follows a multi-tier architecture distributed across two Availability Zones.

### Network Architecture

The network contains:

- 1 VPC
- 6 subnets
- 1 Internet Gateway
- 1 NAT Gateway
- 4 route tables
- 5 Security Groups, including the default Security Group
- 1 S3 Gateway VPC Endpoint

### Subnet Configuration

| Tier | Subnet | CIDR | Availability Zone |
|---|---|---|---|
| Public | Public 1 | `10.0.1.0/24` | `us-east-1a` |
| Public | Public 2 | `10.0.2.0/24` | `us-east-1b` |
| Application | App 1 | `10.0.11.0/24` | `us-east-1a` |
| Application | App 2 | `10.0.12.0/24` | `us-east-1b` |
| Database | DB 1 | `10.0.21.0/24` | `us-east-1a` |
| Database | DB 2 | `10.0.22.0/24` | `us-east-1b` |

### Routing

- Public subnets use the Internet Gateway for internet connectivity.
- Application subnets use the NAT Gateway for outbound internet access.
- Application subnets use the S3 Gateway Endpoint for private S3 access.
- Database subnets use local VPC routing only.

All six subnet-to-route-table associations have been verified.

## Security Groups

The following Security Groups and their rules have been verified:

| Security Group | Inbound Rules |
|---|---|
| ALB | TCP 80 and 443 from the internet |
| Application | TCP 80 from ALB Security Group; TCP 22 from Bastion Security Group |
| Database | TCP 5432 from Application Security Group |
| Bastion | TCP 22 from the configured administrator IP |
| Default | Default VPC Security Group rules |

**Note:** The Bastion Security Group exists, but a Bastion EC2 instance was not found during verification.

## Compute and Load Balancing

### Application Load Balancer

| Configuration | Value |
|---|---|
| Name | `art-gallery-alb` |
| Type | Internet-facing |
| State | Active |
| Listener | HTTP port 80 |
| Target Group | `art-gallery-tg` |

**Application Load Balancer URL:**

http://art-gallery-alb-1552252433.us-east-1.elb.amazonaws.com

HTTPS is not currently configured on the Load Balancer.

### Launch Template

| Configuration | Value |
|---|---|
| Name | `art-gallery-app-template` |
| ID | `lt-08d1b1b1906c6dbed` |
| Version | 1 |
| IAM Instance Profile | `LabInstanceProfile` |

### Auto Scaling Group

| Configuration | Value |
|---|---|
| Name | `art-gallery-asg` |
| Minimum Instances | 2 |
| Desired Instances | 2 |
| Maximum Instances | 3 |
| Current Instances | 2 |

Both registered instances are in the `InService` state and passed the Target Group health checks.

These health checks confirm target availability, not complete end-to-end application functionality.

## Database

Amazon RDS PostgreSQL is used as the managed relational database service.

| Configuration | Value |
|---|---|
| Identifier | `art-gallery-db` |
| Engine | PostgreSQL |
| Version | 16.13 |
| Instance Class | `db.t3.micro` |
| Storage | 20 GB |
| Encryption | Enabled |
| Multi-AZ | Disabled |
| Status | Available |
| Port | 5432 |
| DB Subnet Group | `art-gallery-db-subnets` |

The database uses a dedicated DB subnet group distributed across two Availability Zones.

## IAM and Secrets Management

The infrastructure uses the AWS Academy IAM role and instance profile:

- IAM Role: `LabRole`
- IAM Instance Profile: `LabInstanceProfile`

Sensitive configuration is stored in AWS Systems Manager Parameter Store using SecureString parameters:

- `/art-gallery/db-password`
- `/art-gallery/jwt-secret`
- `/art-gallery/admin-password`

Secret values are not displayed or stored in this documentation.

## Amazon S3

The infrastructure uses the following S3 bucket:

| Configuration | Value |
|---|---|
| Bucket | `insaf-art-gallery` |
| Region | `us-east-1` |
| Encryption | AES256 |
| Public Access Block | Enabled |
| Versioning | Disabled |

The bucket's security configuration has been verified.

Application artifacts and database seed files were not found during the verification process.

## Monitoring and Notifications

### Amazon CloudWatch

The following CloudWatch alarms have been created and verified:

| Alarm | Purpose | Verification State |
|---|---|---|
| `art-gallery-unhealthy-hosts` | Monitors unhealthy targets | OK |
| `art-gallery-alb-5xx` | Monitors ALB 5XX errors | OK |
| `art-gallery-rds-high-cpu` | Monitors RDS CPU utilization | OK |

CloudWatch Dashboard:

`art-gallery-operations`

### Amazon SNS

SNS is configured to send alarm notifications by email.

Topic:

`art-gallery-alarm-notifications`

The email subscription is pending confirmation. The recipient must confirm the subscription through the AWS SNS confirmation email before receiving notifications.

## Infrastructure Verification

The infrastructure is verified using dedicated Python Boto3 scripts.

Verified components include:

- VPC and subnet configuration
- Internet Gateway and NAT Gateway
- Route tables and subnet associations
- Security Group rules
- S3 Gateway Endpoint
- S3 bucket configuration
- RDS instance and DB subnet group
- SSM SecureString parameters
- Application Load Balancer and Target Group
- Auto Scaling Group and Launch Template
- IAM instance profile and attached policies
- CloudWatch alarms and dashboard
- SNS topic and email subscription status

Verification scripts use AWS API calls to inspect the deployed resources.

## Remaining Configuration and Limitations

The following items remain incomplete or require further verification:

- SNS email subscription confirmation.
- Bastion EC2 instance was not found.
- HTTPS listener is not configured.
- RDS Multi-AZ is disabled.
- S3 versioning is disabled.
- Application artifacts and database seed files were not found in S3.
- End-to-end application testing remains to be performed.

## Project Structure

```text
scripts/
└── boto3/
    ├── config.py
    ├── infrastructure/
    │   ├── vpc.py
    │   ├── subnets.py
    │   ├── internet_gateway.py
    │   ├── route_tables.py
    │   ├── nat_gateway.py
    │   ├── nat_routes.py
    │   ├── security_groups.py
    │   ├── s3_endpoint.py
    │   ├── db_subnet_group.py
    │   ├── secrets.py
    │   ├── rds.py
    │   ├── alb.py
    │   ├── launch_template.py
    │   ├── autoscaling.py
    │   ├── monitoring.py
    │   └── notifications.py
    └── README.md
```

The `infrastructure/` directory contains the Python scripts responsible for AWS resource provisioning and verification.

## Security Notes

- Never commit AWS credentials, session tokens, or `.env` files.
- Never expose SecureString parameter values.
- Keep administrator SSH access restricted to the configured IP address.
- Avoid exposing database credentials in source code or documentation.
- Use the AWS Academy temporary credentials for the Learner Lab session.

---

*Boto3 infrastructure documentation — December 27, 2026.*