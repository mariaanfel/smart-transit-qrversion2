# Smart Transit and QR Ticketing System

DevOps & Cloud Computing - Final Project (Project 2) - 5th-year Software Engineering

**Team:** Student 1 (S1) _name_ - Student 2 (S2) _name_ - Student 3 (S3) _name_ - Student 4 (S4) _name_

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
├── booking-service/      FastAPI: routes, bookings, tickets, QR codes (auto-creates schema + seeds sample routes)
├── validation-service/   FastAPI: ticket validation (single use), history, stats
├── tests/                pytest (booking, validation, simultaneous scans) - shared SQLite, no PostgreSQL needed
├── docker-compose.yml    frontend + booking + validation + postgres
├── .env.example          DB credentials
└── README.md
```

> The database schema is created automatically by the backend services from the SQLAlchemy models
> (`AUTO_CREATE_TABLES=true` in docker-compose), and sample routes are seeded by `booking-service` on
> first start. No separate `database/init.sql` file is required to run the application.

### API summary
| Service | Endpoint | Purpose |
|---|---|---|
| booking (8001) | `GET /routes`, `POST /bookings`, `GET /bookings/{ref}`, `GET /bookings`, `GET /tickets`, `GET /tickets/{id}/qr`, `GET /health`, `GET /ready` | |
| validation (8002) | `POST /validate`, `GET /validations`, `GET /stats`, `GET /health`, `GET /ready` | |

Swagger: `http://localhost:8001/docs` and `http://localhost:8002/docs`.

## 4. Installation and execution

This project contains only the **application part** (frontend + backend + Docker). Database schema/seed
(CI/CD, Kubernetes, GitHub pipelines) are handled by other team members.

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
```bash
cp .env.example .env          # then set a real DB_PASSWORD (the .env file is git-ignored)
docker compose up --build
```
- Application (frontend): http://localhost:8080
- Booking API + Swagger: http://localhost:8001/docs
- Validation API + Swagger: http://localhost:8002/docs

Stop with `docker compose down` (add `-v` to also delete the PostgreSQL data volume).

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

## 6. Jenkins pipeline
> TODO (S3): describe the 7 stages (Checkout, Build, Test, Build Docker Images, Tag Images, Push Images, Deploy),
> the trigger on `main`, the credentials used, the image tagging scheme and the registry links.

## 7. Kubernetes deployment
> TODO (S4): cluster setup (Minikube/k3s), `kubectl apply -f k8s/`, how to access the app, scaling to 2 replicas,
> pod recovery, monitoring/logs.

## 8. Git workflow
- `main`: stable branch, deployed by Jenkins. `dev`: integration branch. Work happens on `feature/*` branches.
- Every change goes through a **pull request** reviewed by another member; commit messages follow
  `type(scope): message` (`feat`, `fix`, `docs`, `test`, `ci`, `build`, `chore`).
- No password, token or `.env` is ever committed (see `.gitignore`, `.env.example`, Kubernetes Secret template).

## 9. Individual responsibilities
| Student | Role | Main contributions |
|---|---|---|
| S1 | Application / API and service developer | booking-service, validation-service, QR generation, atomic ticket consumption, application tests, frontend |
| S2 | Database + containerization | _to complete_ |
| S3 | CI/CD, Git/GitHub, tests | _to complete_ |
| S4 | Kubernetes and monitoring | _to complete_ |

## 10. Testing
`tests/test_booking.py` and `tests/test_validation.py` run with pytest (booking, unique tickets, QR, valid scan, second scan
rejected, unknown/expired tickets, 10 simultaneous scans -> exactly one VALID).

## 11. Acknowledgements
Documentation of FastAPI, SQLAlchemy, Docker, Jenkins and Kubernetes. An AI assistant (Claude) was used for guidance and
code drafts; every team member reviewed, understood and adapted the code.
