# Security group rules

| Group | Direction | Port | Source / destination | Justification |
|---|---|---|---|---|
| ALB | Inbound | 80 | 0.0.0.0/0 | Redirects visitors to HTTPS |
| ALB | Inbound | 443 | 0.0.0.0/0 | Public access to the website |
| ALB | Outbound | 80 | App SG | Requests and health checks |
| Bastion | Inbound | 22 | Admin IP (/32) | Administration by SSH |
| Bastion | Outbound | 22 | App SG | SSH jump to app instances |
| App | Inbound | 80 | ALB SG | Traffic from the load balancer only |
| App | Inbound | 22 | Bastion SG | SSH from the bastion only |
| App | Outbound | All | 0.0.0.0/0 | Package installs, S3, SSM and CloudWatch |
| DB | Inbound | 5432 | App SG | PostgreSQL from the application only |

The DB security group has no outbound rule. App outbound stays open because AWS service and package addresses change; the instances are in private subnets and go out through NAT or the S3 endpoint.
