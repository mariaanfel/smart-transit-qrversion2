# Smart Transit and QR Ticketing System

DevOps & Cloud Computing - Final Project (Project 2) - 5th-year Software Engineering

**Team:** Student 1 (S1) Laribi Maria Anfel - Student 2 (S2) Hachemaoui Khadija - Student 3 (S3) Oubouchou Ouissam - Student 4 (S4) Hanifi Amira

## 1. Description and functionalities
A simplified public-transport ticketing system. A passenger books a trip and receives a unique QR ticket; a controller
scans the QR code and the validation service answers **VALID** or **INVALID**. A ticket can be used **only once**, even if two
controllers scan it at the same moment (atomic database update). Payments are simulated.

| Module | Functionality |
|---|---|
| Booking | choose route, date, number of tickets; passenger name, optional email; booking reference `BK-XXXXXXXX` |
| QR code | one unique `TICKET-XXXXXXXX` per ticket; the QR contains only this identifier (no personal data) |
| Validation | checks: ticket exists, booking valid, still valid for the journey, not already used |
| History | bookings, tickets (status, used_at) and every validation attempt stored in PostgreSQL |
| Admin page | all bookings, tickets, validation history and validation counters |

## 2. Technologies
Python 3.12, FastAPI, SQLAlchemy, PostgreSQL 16, qrcode, HTML/CSS/JavaScript, nginx, Docker, Docker Compose,
Jenkins, Docker Hub / GHCR, Kubernetes (Minikube or k3s), pytest, Git/GitHub.

## 3. Architecture
> TODO (all): insert the architecture diagram image here (`docs/architecture.png`) showing the real services,
> communication paths (GitHub -> Jenkins -> registry -> Kubernetes) and the deployment environment.

```
Browser -> frontend (nginx) -> /api/booking    -> booking-service    \
                            -> /api/validation -> validation-service  -> PostgreSQL
```

```
smart-transit-qr/
├── frontend/             single-page app (index.html) + validation.html + admin.html, nginx.conf, Dockerfile
├── booking-service/      FastAPI: routes, bookings, tickets, QR codes, Dockerfile
├── validation-service/   FastAPI: ticket validation (single use), history, stats, Dockerfile
├── database/
│   └── init.sql          PostgreSQL schema: tables, constraints, indexes, validation_stats view, sample routes
|__jenkins
|   |__ Dockerfile        Jenkins custom image with Python, Docker CLI and Docker Compose
├── tests/                pytest (booking, validation, simultaneous scans) - shared SQLite, no PostgreSQL needed
├── docker-compose.yml    frontend + booking + validation + postgres (networks, volume, healthchecks)
├── .env.example          template for DB credentials (the real .env is git-ignored)
|___ Jenkinsfile          Jenkins CI/CD pipeline (checkout, build, test, Docker image build, tagging, push to Docker Hub,
|                          Compose validation)
└── README.md
```

### Database
The PostgreSQL schema is created by `database/init.sql`, which PostgreSQL runs automatically on the first start
of an empty data volume (it is mounted into `/docker-entrypoint-initdb.d/`). It contains:

| Table / view | Content |
|---|---|
| `routes` | origin, destination, price (sample routes inserted on first start) |
| `bookings` | booking reference, passenger, route, travel date, quantity (1-10), status |
| `tickets` | unique ticket ID (the QR value), status `VALID` -> `USED`, `used_at` |
| `validations` | every scan attempt with its result and reason (audit log) |
| `validation_stats` (view) | number of validations per day, result and reason (monitoring) |

Constraints (NOT NULL, UNIQUE, CHECK, foreign keys) and indexes protect data integrity and speed up ticket lookups.
For Docker Compose, `AUTO_CREATE_TABLES=false`: the schema comes only from `init.sql`. The services can still create
the tables themselves (`AUTO_CREATE_TABLES=true`) for local development and automated tests.

### API summary
| Service | Endpoint | Purpose |
|---|---|---|
| booking (8001) | `GET /routes`, `POST /bookings`, `GET /bookings/{ref}`, `GET /bookings`, `GET /tickets`, `GET /tickets/{id}/qr`, `GET /health`, `GET /ready` | |
| validation (8002) | `POST /validate`, `GET /validations`, `GET /stats`, `GET /health`, `GET /ready` | |

Swagger: `http://localhost:8001/docs` and `http://localhost:8002/docs`.

## 4. Installation and execution

### Option A - Run the tests (no PostgreSQL needed, uses SQLite)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -v
```
This runs 25 tests covering: booking creation, unique ticket IDs, QR PNG generation, validation
(VALID first scan, INVALID second scan = single use, unknown/expired tickets rejected), and 10
simultaneous scans of the same ticket -> exactly one VALID (atomic update).

### Option B - Run the full stack with Docker Compose (frontend + backend + PostgreSQL)
See section 5 for the details.

### Option C - Run the backend locally without Docker (for development)
```bash
# Terminal 1 - booking service (port 8001)
cd booking-service
pip install -r requirements.txt
DATABASE_URL=sqlite:///./booking.db AUTO_CREATE_TABLES=true uvicorn app.main:app --port 8001

# Terminal 2 - validation service (port 8002)
cd validation-service
pip install -r requirements.txt
DATABASE_URL=sqlite:///./booking.db AUTO_CREATE_TABLES=true uvicorn app.main:app --port 8002

# Terminal 3 - frontend (any static server on a dev port, e.g. 8000)
cd frontend
python -m http.server 8000
```
Then open http://localhost:8000. The frontend `js/config.js` detects the dev port and calls the
services directly on 8001/8002 (CORS is enabled). Both services share the same `booking.db` SQLite
file so validation sees tickets created by booking.

> Note: for Option C both services must point to the **same** `DATABASE_URL` so they share data.
> For the robust multi-writer setup use Option B (PostgreSQL).

## 5. Docker Compose deployment
Each custom service has its own `Dockerfile` (python:3.12-slim or nginx:1.27-alpine, non-root user for the APIs,
dependencies installed before the code is copied to use the build cache) and a `.dockerignore` that keeps `.env`,
tests and caches out of the images. PostgreSQL uses the official `postgres:16-alpine` image.

```bash
cp .env.example .env          
docker compose up -d --build
docker compose ps             # all services should be "Up" and "healthy"
```
- Application (frontend): http://localhost:8081 (port 8080 is left free for Jenkins)
- Validation page: http://localhost:8081/validation.html - Admin page: http://localhost:8081/admin.html
- Booking API + Swagger: http://localhost:8001/docs
- Validation API + Swagger: http://localhost:8002/docs

| Feature | How it is configured |
|---|---|
| Configuration | all settings come from environment variables; credentials are read from `.env`, never hard-coded |
| Networking | `backend` network (APIs <-> PostgreSQL) and `frontend` network (nginx <-> APIs); services reach each other by service name (`postgres`, `booking-service`, `validation-service`) |
| Database isolation | PostgreSQL port is not published: only the APIs can reach it |
| Persistence | named volume `pgdata` keeps the data when containers are stopped or recreated |
| Healthchecks | `pg_isready` for PostgreSQL, `/ready` (database reachable) for both APIs |
| Start order | APIs wait for a healthy database; the frontend waits for healthy APIs |
| Restart policy | `restart: unless-stopped` on every service |
| Image names | `${REGISTRY}/<service>:${TAG}` so the same file is reused by the Jenkins pipeline |

Useful commands:
```bash
docker compose logs booking-service --tail 30                                         # service logs
docker compose exec postgres psql -U transit -d transit -c "\dt"                     # list tables
docker compose exec postgres psql -U transit -d transit -c "SELECT * FROM validation_stats;"
docker compose down           # stop (data is kept in the pgdata volume)
docker compose down -v        # stop and delete the data (init.sql runs again on the next start)
```

## 6. Jenkins pipeline
Jenkins is used to automate the Continuous Integration and Continuous Delivery (CI/CD) process of the Smart Transit QR application. The pipeline is defined in the Jenkinsfile stored at the root of the GitHub repository.

# Jenkins environment

Jenkins runs in a customized Docker container based on jenkins/jenkins:lts-jdk21.

Python 3, Git, Docker CLI and Docker Compose are installed in the Jenkins image.

Jenkins uses the Docker socket to build and publish Docker images.

The source code is retrieved from the GitHub repository: mariaanfel/smart-transit-qrversion2.

Docker Hub is used as the container image registry.

Docker Hub credentials are securely stored in Jenkins Credentials (dockerhub-credentials) and are never hard-coded in the Jenkinsfile.

# Pipeline stages

The pipeline contains seven stages:

Stage                               Description

1. Checkout                 Clones the main branch from the GitHub repository.

2. Build                     Creates a Python virtual environment and installs the project dependencies from requirements-                                 dev.txt.

3. Test                       Executes the automated test suite using Pytest to verify booking, QR generation, ticket                                      validation and simultaneous scans.

4. Build Docker Images         Builds three Docker images: booking-service, validation-service and frontend.

5. Tag Images                  Assigns two tags to each image: latest and the Jenkins build number.

6. Push Images                 Authenticates with Docker Hub using Jenkins credentials and publishes all six image tags.

7. Deploy                     Validates the Docker Compose configuration using temporary CI environment variables. This                                    stage prepares deployment but does not start the application or deploy it to a production                                    environment.


# Docker image tagging strategy

Each service is published with two tags:

      latest: identifies the most recent published image.

      <BUILD_NUMBER>: identifies the image produced by a specific Jenkins build.

Docker Hub repositories:

   Booking service: https://hub.docker.com/r/ouissamwiwi/booking-service

   Validation service: https://hub.docker.com/r/ouissamwiwi/validation-service

   Frontend: https://hub.docker.com/r/ouissamwiwi/frontend

   Pipeline execution and verification

The pipeline is configured to retrieve the Jenkinsfile from the main branch. The first build was launched manually from the Jenkins dashboard.

# Successful execution results:

All seven pipeline stages completed successfully.

All 25 automated tests passed.

The three Docker images were successfully built and published to Docker Hub.

Both latest and build-number tags were verified in the three Docker Hub repositories.

Docker Compose configuration validation completed successfully.

The Jenkins pipeline automates testing, container image creation and image publication, ensuring that the application is validated before its images are distributed.

## 7. Kubernetes deployment

The application is deployed on a local Minikube cluster, in the `smart-transit` namespace. The manifests are in `k8s/`.

| Component | Kubernetes resources |
|---|---|
| frontend | Deployment (2 replicas), NodePort Service |
| booking-service | Deployment (2 replicas), ClusterIP Service |
| validation-service | Deployment (2 replicas), ClusterIP Service |
| postgres | Deployment (1 replica), ClusterIP Service, PersistentVolumeClaim (1 Gi) |
| Configuration | ConfigMap `app-config` (settings), ConfigMap `db-init` (database schema), Secret `db-secret` (credentials) |

### Deployment
Start Docker, then run from the repository root:

```bash
minikube start --driver=docker --cpus=2 --memory=3072
minikube addons enable metrics-server
kubectl apply -f k8s/00-namespace.yaml
kubectl create configmap db-init --from-file=01-init.sql=database/init.sql -n smart-transit
cp k8s/templates/secret.example.yaml k8s/secret.yaml   # then change the password
kubectl apply -f k8s/
kubectl get pods,services -n smart-transit
```

### Access
```bash
kubectl port-forward -n smart-transit service/frontend 8090:80
```
Open http://localhost:8090 (validation: `/validation.html`, admin: `/admin.html`).

### Scaling and recovery
```bash
kubectl scale deployment booking-service --replicas=3 -n smart-transit
kubectl delete pod <pod-name> -n smart-transit     # Kubernetes creates a replacement
```
Database data is stored in the PersistentVolumeClaim, so it survives a restart of the PostgreSQL pod.

### Monitoring
```bash
kubectl get pods -n smart-transit
kubectl logs -l app=validation-service -n smart-transit --prefix --tail=30
kubectl top pods -n smart-transit
kubectl get events -n smart-transit --sort-by=.lastTimestamp
minikube dashboard
```
Liveness probes (`/health`) and readiness probes (`/ready`) check both APIs. Validation counters are available at `/api/validation/stats`.

## 8. Git workflow
- `main`: stable branch, deployed by Jenkins. `dev`: integration branch. Work happens on `feature/*` branches.
- Every change goes through a **pull request** reviewed by another member; commit messages follow
  `type(scope): message` (`feat`, `fix`, `docs`, `test`, `ci`, `build`, `chore`).
- No password, token or `.env` is ever committed (see `.gitignore`, `.env.example`, Kubernetes Secret template).

## 9. Individual responsibilities
| Student | Role | Main contributions |
|---|---|---|
| S1 - Laribi Maria Anfel | Application / API and service developer | booking-service, validation-service, QR generation, atomic ticket consumption, application tests, frontend |
| S2 - Hachemaoui Khadija | Database + containerization | PostgreSQL schema (database/init.sql: tables, constraints, indexes, validation_stats view, seed routes), persistent volume, docker-compose.yml (networks, healthchecks, env variables, image tags), Dockerfiles and .dockerignore |
| S3 - Oubouchou Ouissam | CI/CD, Git/GitHub and automated testing | Jenkins configuration and custom Docker image (Java 21, Python, Docker CLI and Docker Compose), Jenkinsfile with seven pipeline stages, GitHub integration, Pytest automation (25 passing tests), Docker image building, tagging and publishing to Docker Hub, Docker Compose configuration validation |
| S4 - Hanifi Amira | Kubernetes and monitoring | Kubernetes manifests, ConfigMaps, Secret template, PersistentVolumeClaim, deployment on Minikube, scaling and pod recovery tests, monitoring with logs and Kubernetes status |

## 10. Testing
`tests/test_booking.py` and `tests/test_validation.py` run with pytest (booking, unique tickets, QR, valid scan, second scan
rejected, unknown/expired tickets, 10 simultaneous scans -> exactly one VALID).

Manual test with Docker Compose: book a ticket, validate its `TICKET-...` ID once (VALID), validate it again
(INVALID - ALREADY_USED), validate an unknown ID (INVALID - NOT_FOUND), then check the Admin page or `validation_stats`.

## 11. Acknowledgements
Documentation of FastAPI, SQLAlchemy, Docker, Jenkins and Kubernetes. An AI assistant (Claude) was used for guidance and
code drafts; every team member reviewed, understood and adapted the code.
