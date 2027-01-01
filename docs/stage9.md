# Stage 9 — Quality, AWS, CI/CD, and release

**Status: deployed; the configured CI/CD pipeline completed successfully on 2027-01-01.**  
**Repository commit verified:** `86aa3db`  
**GitHub Actions run:** [Deploy to AWS #2](https://github.com/Davidn00/workflow-saas/actions/runs/53185560203)

## 1. Objective and scope

Stage 9 closes the production-readiness work for the core WorkFlow SaaS platform:

- Automated backend/frontend quality gates.
- PostgreSQL/Redis-backed backend tests.
- Dependency and filesystem security scanning.
- Production Docker images.
- AWS infrastructure managed through Terraform.
- GitHub Actions deployment using OIDC and AWS Systems Manager.
- HTTPS routing, health checks, database migration, backup, and application rollback.
- Operational and portfolio documentation.

The current deployment is a single-instance demonstration environment. It is not a multi-AZ or highly available production architecture.

## 2. Quality strategy (Part 33)

### 2.1 Backend checks

The reusable workflow `.github/workflows/ci.yml` runs in `backend/`:

1. Installs Python 3.12 and `uv`.
2. Runs `uv sync --locked`.
3. Runs Ruff lint and format checks.
4. Runs mypy against `app`.
5. Applies Alembic migrations to a real PostgreSQL service.
6. Seeds the built-in authorization catalog.
7. Runs pytest with coverage output.
8. Runs `pip-audit`.
9. Uploads `coverage.xml` as a workflow artifact when present.

GitHub Actions provisions these service containers for backend CI:

- `pgvector/pgvector:pg16`
- `redis:7-alpine`

The CI environment uses synthetic credentials and `AI_PROVIDER=mock`; it does not use production secrets or require paid model inference.

### 2.2 Backend test categories

The repository contains tests organized into:

- `backend/tests/api/` — authentication, organization context, CRM, tasks, workflows, approvals, audit, health, and error contracts.
- `backend/tests/unit/` — workflow conditions, outbox, notifications, email encryption, prompt registry, LLM gateway, and audit sanitization.
- `backend/tests/integration/` — PostgreSQL/pgvector, Redis, readiness, task concurrency, approval concurrency, and audit immutability.
- `backend/tests/security/` — tenant isolation, session security, preferences, and task authorization.
- `backend/tests/evals/` — deterministic citation, prompt-injection, proposal-safety, RAG-preprocessing, and tenant-isolation checks.

These test files do not establish that every user journey has end-to-end coverage. The CI run confirms that the tests configured in the workflow passed; it does not certify untested paths.

### 2.3 Frontend checks

The reusable workflow runs in `frontend/`:

- `npm ci`
- `npm run lint` (Oxlint)
- `npm run typecheck`
- `npm run test` (Vitest)
- `npm run i18n:check`
- `npm audit --audit-level=high`
- `npm run build`

### 2.4 Security scan

A separate CI job runs Trivy against the repository filesystem and fails on unfixed CRITICAL or HIGH findings according to the workflow configuration.

### 2.5 End-to-end test limitation

The archive contains `frontend/playwright.config.ts` and four files under `frontend/e2e/`, but those files are empty. The CI workflow does not run Playwright. Therefore:

- Do not claim E2E tests passed.
- Do not claim complete browser-flow coverage.
- Add non-empty Playwright tests and a deterministic test backend before treating E2E as a release gate.

## 3. Docker and production services (Part 34)

### 3.1 Images

- Backend image: `ghcr.io/davidn00/workflow-saas-backend:<commit-sha>`
- Frontend image: `ghcr.io/davidn00/workflow-saas-frontend:<commit-sha>`

The deployment workflow publishes immutable commit-SHA tags to GitHub Container Registry (GHCR). The production Compose file uses `IMAGE_TAG` to select the release.

### 3.2 Production Compose topology

`docker-compose.production.yml` defines:

| Service | Responsibility |
|---|---|
| `postgres` | PostgreSQL 16 with pgvector; persistent named volume |
| `redis` | Redis 7 with password and AOF persistence |
| `db-init` | Applies Alembic migrations and seeds RBAC before application services |
| `api` | FastAPI application |
| `worker` | General, notification, outbox, reminder, and export queues |
| `ai-worker` | Dedicated AI indexing queue |
| `beat` | Scheduled Celery tasks |
| `frontend` | Nginx serving the compiled React application |
| `caddy` | Public reverse proxy and automatic HTTPS |

Only Caddy publishes host ports 80 and 443. Application containers communicate over an internal Docker bridge network. PostgreSQL and Redis are not directly published to the internet.

### 3.3 Startup dependency order

- PostgreSQL and Redis must become healthy.
- `db-init` applies pending migrations and initializes authorization data.
- API and workers wait for successful `db-init`.
- Caddy routes API/documentation paths to FastAPI and other paths to the frontend.

## 4. AWS infrastructure (Part 35)

### 4.1 Resources represented in Terraform

The Terraform configuration under `infra/aws/` defines:

- AWS provider and region.
- Default VPC/subnet discovery.
- Ubuntu 24.04 LTS AMI lookup.
- EC2 application instance.
- Security group.
- EC2 IAM role and instance profile.
- `AmazonSSMManagedInstanceCore` attachment.
- GitHub OIDC provider (or lookup of an existing provider).
- GitHub deployment IAM role and least-privilege inline policy.
- Outputs for instance ID, public IP, region, security group, and GitHub deployment role ARN.

### 4.2 Instance and network

The supplied Terraform configuration specifies:

- Instance type: `c7i-flex.large` (2 vCPU, 4 GiB RAM).
- Encrypted 30 GiB gp3 root EBS volume.
- Ubuntu 24.04 LTS.
- A 2 GiB swap file configured by `user_data.sh`.
- Public inbound TCP 80 and 443 only.
- No SSH ingress rule.
- Instance administration through AWS Systems Manager.

The root volume is configured with `delete_on_termination = true`. Docker named volumes and host-side database dumps live on this instance; terminating/replacing it can therefore destroy application data unless an external backup or snapshot has been verified.

### 4.3 Region reconciliation warning

The supplied archive contains inconsistent region indicators:

- `infra/aws/variables.tf` defaults `aws_region` to `us-east-2`.
- `infra/aws/terraform.tfvars.example` in the archive says `us-east-1`.
- The included local Terraform state output reports `us-east-1`, while an EBS KMS key ARN in that state refers to `us-east-2`.
- The real `terraform.tfvars` in the archive contains GitHub owner/repository IDs but does not override `aws_region`.

The latest GitHub deployment run succeeded, but that does not validate a future Terraform plan/apply. The example file is normalized to `us-east-2` to match the current variable default and the region indicated by the EBS key. Before any future infrastructure change, refresh the authoritative state and verify all of the following agree:

```bash
terraform output -raw region
aws sts get-caller-identity
aws ec2 describe-instances --region <verified-region>
```

Also verify the GitHub `AWS_REGION` environment variable. Do not apply Terraform against a stale or mismatched state snapshot.

### 4.4 HTTPS and routing

The public hostname is:

- `https://workflow-saas.duckdns.org`

Caddy obtains and renews HTTPS certificates and routes:

- `/api/*`, `/docs*`, `/redoc*`, and `/openapi.json` to FastAPI.
- All other paths to the Nginx frontend.

The Caddyfile intentionally returns 404 for `/metrics` at the public edge.

### 4.5 Services not used

The current deployment does not provision RDS, ElastiCache, ECS, EKS, an Application Load Balancer, NAT Gateway, or a multi-AZ database. PostgreSQL and Redis run as Docker services on the EC2 instance.

## 5. GitHub Actions CI/CD (Part 34)

### 5.1 Workflow triggers

`.github/workflows/deploy.yml` runs on:

- Push to `main`.
- Manual `workflow_dispatch`.

A concurrency group named `deploy-production` prevents overlapping production deployments and does not cancel an in-progress deployment.

### 5.2 Release pipeline

```text
Push to main / manual dispatch
             |
             v
Reusable CI workflow
  | backend tests and quality
  | frontend tests and build
  | Trivy security scan
             |
             v
Build backend and frontend images
             |
             v
Push immutable SHA tags to GHCR
             |
             v
GitHub OIDC -> AWS IAM role
             |
             v
AWS Systems Manager SendCommand
             |
             v
EC2 deploy.sh
             |
             v
HTTPS smoke tests and final status
```

### 5.3 OIDC authentication

The deploy job requests `id-token: write` and uses `aws-actions/configure-aws-credentials`. The IAM role trust policy validates:

- Issuer: `https://token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`
- Subject: the repository and the `production` GitHub environment.

The Terraform trust policy includes both the immutable owner/repository ID subject format and the classic repository-name format. The format that GitHub emits for the repository must match one of the allowed values.

No long-lived AWS access key is required in GitHub Actions.

### 5.4 GitHub environment variables

The `production` environment must define:

| Variable | Value |
|---|---|
| `AWS_ROLE_ARN` | Terraform output `github_deploy_role_arn` |
| `AWS_REGION` | Verified region of the EC2/SSM target |
| `EC2_INSTANCE_ID` | Terraform output `instance_id` |

The workflow uses the automatically generated `GITHUB_TOKEN` for GHCR authentication. No static AWS key is used by the workflow.

Restrict the environment to deployments from `main`. Configure required reviewers if manual approval is desired and available.

### 5.5 Successful deployment evidence

The public workflow run below completed with `Success` on 2027-01-01:

- Commit: `86aa3db`
- Workflow: `Deploy to AWS #2`
- Total duration: 4 minutes 14 seconds
- Successful jobs shown by GitHub: backend quality/integration tests, frontend quality, repository security scan, image build/publish, and deploy.
- Deployment environment URL: `https://workflow-saas.duckdns.org`

Evidence: https://github.com/Davidn00/workflow-saas/actions/runs/53185560203

This is evidence of a successful configured pipeline and deployment command. It is not proof of full feature-level E2E correctness.

## 6. Deployment script and rollback

`deploy/deploy.sh` runs on EC2 as the `ubuntu` user and performs these steps:

1. Locates the active Compose project using the running Caddy container labels.
2. Acquires a file lock to prevent simultaneous deployments.
3. Reads the currently running API image tag and remembers the old service set.
4. Backs up `docker-compose.production.yml` and `Caddyfile`.
5. Copies the incoming deployment files and validates Compose configuration.
6. Pulls the new application images.
7. Creates a PostgreSQL custom-format dump in the host `backups/` directory.
8. Runs the one-shot `db-init` service for migrations and RBAC seed.
9. Starts/recreates the new application services.
10. Waits for API health and checks the public HTTPS API readiness route and frontend root.
11. On activation failure, restores the previous Compose/Caddy files and recreates the previous application image set.
12. On success, updates `IMAGE_TAG` in `.env.production` to the new commit SHA.
13. Retains up to seven recent database dumps and removes older application images.

### Important rollback boundary

The rollback restores the application image/configuration; it does not automatically reverse Alembic migrations or restore the database dump. Use backward-compatible expand/contract migrations. A destructive migration requires a separately planned database restore procedure.

## 7. Operations runbook

Run commands from the deployment directory on EC2. Use Systems Manager Session Manager or Run Command; SSH is not opened by the security group.

### Inspect services

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  ps
```

### Inspect logs

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  logs --tail=200 api

docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  logs --tail=200 worker ai-worker beat caddy
```

### Inspect database initialization

```bash
docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  logs db-init
```

### Create a manual database backup

```bash
mkdir -p backups

docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  exec -T postgres \
  sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' \
  > "backups/manual-$(date +%Y%m%d-%H%M%S).dump"
```

### Restore

Restore only during a planned maintenance window after preserving a copy of the current database. The target database must be compatible with the dump. A typical restore command is:

```bash
cat backups/<backup-file>.dump | docker compose \
  --env-file .env.production \
  -f docker-compose.production.yml \
  exec -T postgres \
  sh -c 'pg_restore --clean --if-exists -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

This is destructive to objects replaced by the dump. Verify the target and rehearse restore on a disposable database before using it in production.

### Redeploy

Use the `Deploy to AWS` workflow's `Run workflow` action for the `main` branch. Do not manually change the image tag without recording the commit and verifying the resulting health checks.

## 8. Observability and operational limitations (Part 36)

Implemented:

- Structured application logging.
- Request correlation via `X-Request-ID`.
- HTTP request counters and duration histograms in the application metrics module.
- API liveness/readiness health routes.
- Docker health checks for PostgreSQL, Redis, API, and frontend.
- Deployment-time HTTPS smoke checks.

Not implemented in the supplied infrastructure:

- CloudWatch Agent/log shipping and alarms.
- Distributed tracing backend.
- Centralized alerting/on-call.
- Off-instance automated backup retention.
- Automated restore drills.
- Multi-AZ failover or autoscaling.

The metrics endpoint is not exposed through the public Caddy route. Do not claim CloudWatch or distributed tracing deployment without adding and verifying those resources.

## 9. Cost and resource constraints

The selected `c7i-flex.large` provides 2 vCPU and 4 GiB RAM. The public reference on-demand compute price in us-east-1 is approximately USD 0.08479/hour (about USD 61.90 for 730 hours), excluding EBS, public IPv4, data transfer, tax, and other charges. Pricing varies by region and account.

- AWS Free Tier is not a permanent guarantee for this instance.
- Use the AWS Pricing Calculator and Billing console for the actual account/region.
- Stop or terminate the EC2 instance when the demo is not needed, after taking and verifying backups.
- Do not terminate the instance while assuming Docker named volumes will survive; the configured root volume is deleted on termination.

Pricing reference: https://aws.amazon.com/ec2/pricing/on-demand/  
Calculator: https://calculator.aws/

## 10. Security and archive hygiene

The repository `.gitignore` excludes local environment files, Terraform state/plans, local Terraform variables, backups, virtual environments, and generated artifacts.

The supplied ZIP nevertheless contains local `.env` / `.env.production` files and Terraform state artifacts. They are not tracked in Git, but they are sensitive operational material. Do not publish or redistribute the ZIP. If real credentials in those files have been shared outside a trusted boundary, rotate the database/Redis passwords, JWT signing secret, email encryption key, SMTP credentials (if configured), and any other active secrets.

Keep these controls:

- No public PostgreSQL or Redis ports.
- No inbound SSH rule.
- SSM instance role with the managed core policy.
- OIDC federation for GitHub deployments.
- Least-privilege IAM trust and deployment permissions.
- Synthetic demo data.
- Secrets only in host environment configuration or an approved secret store.

## 11. Closure checklist

| Item | Result |
|---|---|
| Backend quality checks in CI | Passed in the verified 2027-01-01 run |
| Frontend quality checks in CI | Passed in the verified 2027-01-01 run |
| Trivy filesystem scan | Passed in the verified run |
| Production images published to GHCR | Passed in the verified run |
| GitHub OIDC authentication | Deployment succeeded |
| SSM command to EC2 | Deployment succeeded |
| HTTPS smoke checks | Deployment script succeeded |
| Playwright E2E | Not implemented; files are empty placeholders |
| AI assistant end-to-end API | Pending; assistant router is not registered |
| AI automatic indexing hooks | Pending |
| Uploaded-document RAG | Pending |
| Off-instance backups / restore drill | Pending |
| CloudWatch alarms/log shipping | Not configured |
| Terraform region snapshot reconciliation | Required before future `apply` |

## 12. Definition of done

Stage 9 is complete for the deployed core application when the CI workflow and AWS deployment have succeeded, the HTTPS service is available, and the deployment/rollback process is documented.

The overall product must still be described with the limitations in this document. In particular, Stage 8 is partial and the E2E/backup/observability hardening items remain outstanding. Do not claim full end-to-end AI functionality, Playwright coverage, high availability, or disaster-recovery validation until they are implemented and tested.
