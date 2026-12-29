# Art Gallery AWS: Project Report

📄 **[Read the report (PDF)](main.pdf)**

LaTeX sources of the report for the Art Gallery project, deployed on AWS (us-east-1) with Terraform.

## Highlights

- Application Load Balancer and Auto Scaling Group across two Availability Zones
- Amazon RDS database, with a Multi-AZ failover test
- CloudWatch alarms and dashboard, with SNS and Lambda notifications
- Python (Boto3) scripts for verification and resilience testing

## Test results

| Test | Result |
|---|---|
| RDS failover (Multi-AZ) | About 14 s of downtime |
| EC2 instance replacement | About 2 min, 0 failed HTTP requests |
| RPO (10 measurements) | 8.1 min maximum (target: 10 min) |

## Structure

| File | Content |
|---|---|
| `main.tex` | Entry point |
| `preamble.tex` | Packages and formatting |
| `titlepage.tex` | Title page |
| `chapters/` | Report chapters |
| `figures/` | Diagrams and screenshots |

## Build

```bash
cd rapport
latexmk -pdf main.tex
```






