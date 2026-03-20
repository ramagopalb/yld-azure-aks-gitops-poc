# YLD Azure AKS GitOps Platform POC

A production-grade platform engineering demonstration using **Azure AKS**, **Terraform/OpenTofu**, **ArgoCD GitOps**, Prometheus SLO monitoring, and stateful Kubernetes workloads — directly aligned with the **Platform Engineer** role at YLD.

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                      Azure Subscription                           │
│                                                                   │
│  ┌─────────────────────┐    ┌──────────────────────────────┐    │
│  │  AKS Cluster         │    │  Azure Resources (Terraform)  │    │
│  │  ┌───────────────┐  │    │  ├── AKS (Multi-cluster)      │    │
│  │  │ ArgoCD        │  │    │  ├── ACR (Container Registry) │    │
│  │  │ GitOps Engine │  │    │  ├── Key Vault (Secrets)      │    │
│  │  └───────────────┘  │    │  ├── VNet + Subnets           │    │
│  │  ┌───────────────┐  │    │  └── Log Analytics Workspace  │    │
│  │  │ Prometheus    │  │    └──────────────────────────────┘    │
│  │  │ + Grafana     │  │                                         │
│  │  │ SLO Dashboards│  │    ┌──────────────────────────────┐    │
│  │  └───────────────┘  │    │  GitOps Flow (ArgoCD)         │    │
│  │  ┌───────────────┐  │    │  Git Repo → ArgoCD → AKS      │    │
│  │  │ StatefulSet   │  │    │  ├── App of Apps pattern       │    │
│  │  │ PostgreSQL    │  │    │  ├── Blue/Green via weights     │    │
│  │  │ + PVC + Backup│  │    │  └── Canary via Argo Rollouts  │    │
│  │  └───────────────┘  │    └──────────────────────────────┘    │
│  └─────────────────────┘                                         │
└──────────────────────────────────────────────────────────────────┘
```

## Repository Structure

```
yld-azure-aks-gitops-poc/
├── terraform/
│   ├── main.tf              # AKS, ACR, Key Vault, VNet, Log Analytics
│   ├── variables.tf
│   └── outputs.tf
├── argocd/
│   ├── app-of-apps.yaml     # Root ArgoCD Application (App of Apps pattern)
│   ├── applicationset.yaml  # Multi-environment ApplicationSet
│   └── rollout-bluegreen.yaml # Argo Rollouts Blue/Green strategy
├── kubernetes/
│   └── stateful/
│       ├── postgres-statefulset.yaml  # PostgreSQL StatefulSet with PVC
│       └── backup-cronjob.yaml        # Automated backup CronJob
├── observability/
│   ├── slo-recording-rules.yaml  # Prometheus SLO recording rules
│   └── error-budget-dashboard.json   # Grafana error budget dashboard
└── tests/
    └── test_platform.py       # pytest suite covering all modules
```

## Modules Demonstrated

| Module | Technology | YLD Requirement |
|--------|-----------|----------------|
| AKS Multi-cluster | Terraform + Azure | Azure cloud infrastructure |
| GitOps | ArgoCD + ApplicationSets | GitOps, 12-factor apps |
| Blue/Green Deployments | Argo Rollouts | Blue/Green, Canary strategies |
| Stateful Workloads | StatefulSet + PVC | Stateful K8s workloads |
| SLO Monitoring | Prometheus recording rules | SLO/MTTR/MTTI, error budgets |
| Key Vault Integration | Azure Key Vault CSI | Cloud security |
| IaC | Terraform / OpenTofu | Terraform, OpenTofu, Terragrunt |

## Quick Start

### 1. Provision Azure Infrastructure
```bash
cd terraform/
# OpenTofu (alternative to Terraform)
tofu init
tofu plan -var="cluster_name=yld-poc" -var="location=uksouth"
tofu apply -auto-approve

# Or with Terraform
terraform init && terraform apply -auto-approve
```

### 2. Configure kubectl
```bash
az aks get-credentials --resource-group yld-poc-rg --name yld-poc --overwrite-existing
kubectl get nodes
```

### 3. Install ArgoCD
```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl apply -f argocd/app-of-apps.yaml
```

### 4. Deploy Stateful Workloads
```bash
kubectl apply -f kubernetes/stateful/postgres-statefulset.yaml
kubectl apply -f kubernetes/stateful/backup-cronjob.yaml
```

### 5. Install Prometheus + SLO Rules
```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace
kubectl apply -f observability/slo-recording-rules.yaml
```

### 6. Run Tests
```bash
pip install pytest pyyaml
pytest tests/ -v
```
