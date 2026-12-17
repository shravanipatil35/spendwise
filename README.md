# SpendWise – Cloud-Deployed Expense Tracker

SpendWise is a three-tier expense tracking application built with Flask, PostgreSQL, and Nginx. It is containerized with Docker and deployed on AWS EKS using Terraform and Jenkins CI/CD.

The project demonstrates the practical implementation of cloud infrastructure, container orchestration, automated deployment, database persistence, and application monitoring.

## Architecture

```text
                         USER
                           |
                           v
                    AWS Application
                    Load Balancer
                           |
                           v
                    Kubernetes Ingress
                           |
                           v
                  Frontend Service
                           |
                           v
                    Nginx Container
                           |
                      /api requests
                           |
                           v
                   Backend Service
                           |
                           v
                  Flask / Gunicorn
                           |
                           v
                  PostgreSQL on RDS
```

### CI/CD Workflow

```text
       GitHub Repository
               |
               v
          Jenkins Pipeline
               |
        Build Docker Images
               |
               v
          AWS ECR
               |
          Push Images
               |
               v
         Amazon EKS
               |
       Kubernetes Deployment
               |
               v
        Running Application
```

## Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript, Nginx |
| Backend | Python, Flask, Gunicorn |
| Database | PostgreSQL, Amazon RDS |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, Amazon EKS |
| Cloud | AWS |
| Infrastructure as Code | Terraform |
| Container Registry | Amazon ECR |
| CI/CD | Jenkins |
| Monitoring | Prometheus, Grafana |
| Metrics | Prometheus Client, Kubernetes Metrics Server |
| Version Control | Git, GitHub |

## Application Features

- Add and manage expense records.
- View expense summaries.
- Filter expenses by category.
- Store expense data in PostgreSQL.
- Separate frontend, backend, and database tiers.
- Health and readiness API endpoints.
- Prometheus metrics endpoint for application monitoring.

## AWS Infrastructure

The infrastructure is provisioned using Terraform.

Resources include:

- VPC and networking components.
- Public and private subnets.
- Internet Gateway and NAT Gateway.
- Security Groups.
- Amazon EKS cluster and managed node group.
- Amazon ECR repositories.
- Amazon RDS PostgreSQL database.
- S3 bucket for Terraform remote state.
- Application Load Balancer through AWS Load Balancer Controller.

**AWS Region:** `ap-south-1`

## Docker

The frontend and backend are packaged as separate Docker images.

Docker Compose is used for local multi-container development.

The images are pushed to Amazon ECR and used by Kubernetes deployments.

## Kubernetes and Amazon EKS

The application runs on Amazon EKS.

Kubernetes resources include:

- Namespace
- Deployments
- Pods
- Services
- ConfigMaps
- Secrets
- Ingress

The frontend and backend communicate through Kubernetes Services. The frontend is exposed through an AWS Application Load Balancer.

PostgreSQL runs on Amazon RDS, outside the Kubernetes cluster.

## Jenkins CI/CD Pipeline

A Jenkins pipeline automates the application deployment process.

Pipeline stages:

1. Checkout source code from GitHub.
2. Build backend Docker image.
3. Build frontend Docker image.
4. Verify the generated images.
5. Authenticate with Amazon ECR.
6. Push images to ECR.
7. Configure Kubernetes access.
8. Apply Kubernetes configuration.
9. Deploy updated application images to EKS.
10. Verify frontend and backend rollout status.

Database credentials are retrieved from AWS Secrets Manager and provided to Kubernetes through a Secret.

## Monitoring with Prometheus and Grafana

Prometheus collects application metrics from the backend `/metrics` endpoint.

Grafana is connected to Prometheus to visualize application performance.

The monitoring setup includes:

- HTTP request metrics.
- Backend health status.
- Total expenses created.
- Request latency (95th percentile).

Kubernetes Metrics Server is also installed for resource usage monitoring.

## Running Locally

### Prerequisites

- Docker
- Docker Compose
- Git

### Clone the repository

```bash
git clone https://github.com/shravanipatil35/spendwise.git
cd spendwise
```

### Configure environment

Use `.env.example` as a reference and create your local environment configuration.

### Start the application

```bash
docker compose up -d --build
```

Access the application:

```text
http://localhost:8080
```

Stop the containers:

```bash
docker compose down
```

## Project Structure

```text
spendwise/
├── backend/
│   ├── app.py
│   ├── tests/
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
├── nginx/
│   └── nginx.conf
├── db/
│   └── init.sql
├── terraform/
├── compose.yaml
├── .env.example
└── README.md
```

## Learning Outcomes

Through this project, I gained practical experience with:

- Building and running multi-container applications.
- Creating and managing AWS infrastructure using Terraform.
- Deploying containerized applications on Kubernetes and Amazon EKS.
- Configuring networking and application access through an AWS Load Balancer.
- Automating Docker image builds and deployments using Jenkins.
- Managing container images with Amazon ECR.
- Connecting applications to PostgreSQL on Amazon RDS.
- Managing application configuration and database credentials.
- Collecting application metrics with Prometheus.
- Creating monitoring dashboards using Grafana.

## Repository

GitHub: https://github.com/shravanipatil35/spendwise
