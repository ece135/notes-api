# Notes API - Package, Deploy and Observe

ESOF401 Software Deployment and Maintenance - final assignment.

A small Flask notes API that is packaged with **Docker**, built/tested/packaged automatically by **GitHub Actions**, and monitored with **Prometheus** and **Grafana**, with centralized log collection using Grafana Loki and Grafana Alloy.

## Team and division of work

| Name | Student ID | Responsibilities |
|---|---|---|
| Ece Buse Koçak | 20232022922 | Flask application and tests, Dockerfile and docker-compose.yml, GitHub Actions pipeline, Loki |
| İslam Oğuzhan Tuğay | 20232022924 | Prometheus and Grafana configuration, first draft of this README, alert-rule, Loki |

## Architecture

The project consists of five Docker Compose services. The Notes API exposes REST endpoints and application metrics. Prometheus collects the metrics and evaluates the alert rule, while Grafana provides dashboards and log visualization. Grafana Alloy collects Docker container logs and forwards them to Loki. GitHub Actions builds, tests and packages the application on every push.

```mermaid
flowchart TD
    DEV[Developer] -->|git push| GH[GitHub repository]
    GH --> CI[GitHub Actions: build, test, package]
    CI -->|Docker image| GHCR[GitHub Container Registry]

    subgraph compose[Docker Compose]
        API[Flask Notes API]
        P[Prometheus]
        G[Grafana]
        D[Docker]
        A[Grafana Alloy]
        L[Loki]
    end

    U[User] --> API
    P -->|scrapes /metrics every 5s| API
    P -->|evaluates alert rule| AL[Alerts page]
    P --> G
    API -->|JSON logs to stdout| D
    D --> A
    A -->|forwards logs| L
    L --> G
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check, returns `{"status": "ok"}` |
| GET | `/notes` | List all notes |
| POST | `/notes` | Create a note, body: `{"text": "..."}` |
| GET | `/slow` | Responds after 1-3 seconds (to show latency on the dashboard) |
| GET | `/error` | Always returns HTTP 500 (to show errors on the dashboard) |
| GET | `/metrics` | Prometheus metrics |

Notes are kept in memory, so they are lost when the container restarts.

## Logging

The application writes structured JSON logs to stdout with the levels INFO, WARNING and ERROR. Every line contains the time, level, message and the `student` field (taken from the `STUDENT_INFO` environment variable).

Grafana Alloy collects Docker container logs and forwards them to Loki. Grafana uses Loki as a data source to query and visualize application logs.

Example log:

```json
{"time": "2026-12-15 21:12:40,295", "level": "ERROR", "message": "simulated server error", "student": "..."}
```

To view application logs, open Grafana → Explore → Loki and run the following queries.

**View all Notes API logs:**

```logql
{container="/notes-api"}
```

**Filter error logs:**

```logql
{container="/notes-api"} | json | level="ERROR"
```

## Alerting

Prometheus loads the alert rules from alerts.yml (referenced by rule_files in prometheus.yml) and evaluates them every 5 seconds.

The rule HighServerErrorRate fires when the rate of HTTP 5xx responses stays above 0.05 requests per second for 30 seconds. Open Prometheus → Alerts (http://localhost:9090/alerts) to see its state: Inactive, Pending or Firing.

To trigger it, call the /error endpoint once per second for about 40 seconds.

PowerShell:

1..40 | ForEach-Object { try { Invoke-RestMethod http://localhost:5000/error } catch {}; Start-Sleep -Seconds 1 }

Linux / macOS:

for i in $(seq 40); do curl -s http://localhost:5000/error > /dev/null; sleep 1; done

## Run everything with Docker

Requirements: Docker Desktop (or Docker Engine with the Compose plugin).

```
git clone https://github.com/ece135/notes-api.git
cd notes-api
docker compose up --build
```

| Service | URL | Notes |
|---|---|---|
| Notes API | http://localhost:5000/health | |
| Prometheus | http://localhost:9090/targets | `notes-api` should be UP |
| Prometheus alerts | http://localhost:9090/alerts | Alert rule HighServerErrorRate
| Grafana | http://localhost:3000 | user `admin`, password `admin` by default |
| Loki | http://localhost:3100/ready | Log Storage |
| Alloy | http://localhost:12345 | Alloy HTTP interface |

The Grafana dashboard "Notes API" and the Prometheus and Loki data sources are loaded automatically. To use another Grafana password, set the `GRAFANA_PASSWORD` environment variable before starting. To change the name shown in logs, edit `STUDENT_INFO` in `docker-compose.yml`.

In GitHub Codespaces, open the forwarded ports from the Ports tab instead of using localhost.

Stop everything with `docker compose down`.

## Generate traffic

PowerShell:

```
1..20 | ForEach-Object { Invoke-RestMethod http://localhost:5000/health | Out-Null }
Invoke-RestMethod -Method Post -Uri http://localhost:5000/notes -ContentType "application/json" -Body '{"text":"hello"}'
Invoke-RestMethod -Method Post -Uri http://localhost:5000/notes -ContentType "application/json" -Body '{"text":""}'
1..5 | ForEach-Object { try { Invoke-RestMethod http://localhost:5000/error } catch {} }
1..3 | ForEach-Object { Invoke-RestMethod http://localhost:5000/slow | Out-Null }
```

Linux / macOS:

```
for i in $(seq 20); do curl -s http://localhost:5000/health > /dev/null; done
curl -s -X POST http://localhost:5000/notes -H "Content-Type: application/json" -d '{"text":"hello"}'
for i in $(seq 5); do curl -s http://localhost:5000/error > /dev/null; done
for i in $(seq 3); do curl -s http://localhost:5000/slow > /dev/null; done
```

After a few seconds the Grafana dashboard shows the request rate per endpoint, the p95 response time and the server errors. Application logs:

```
docker compose logs notes-api
```

## Run the tests locally

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
```

On Linux / macOS activate the environment with `source .venv/bin/activate`.

## CI/CD pipeline

`.github/workflows/ci.yml` runs on every push and pull request to `main`:

1. **build** - installs the dependencies and checks that `app.py` compiles.
2. **test** - runs the pytest tests.
3. **package** - builds the Docker image and, on pushes, publishes it to GitHub Container Registry:

```
docker pull ghcr.io/ece135/notes-api:latest
```

Each stage runs only if the previous one succeeded.

## Project structure

```
app.py                              Flask application (endpoints, JSON logs, metrics)
test_app.py                         pytest tests
requirements.txt                    Python dependencies
Dockerfile                          Image definition (gunicorn)
docker-compose.yml                  notes-api + Prometheus + Grafana + Loki + Alloy
alerts.yml                          Prometheus alert rule
prometheus.yml                      Prometheus scrape configuration
grafana/provisioning/datasources/   Grafana data source configuration
grafana/dashboards/notes-api.json   Dashboard definition
.github/workflows/ci.yml            GitHub Actions pipeline
config.alloy                        Grafana Alloy configuration
```

No passwords or tokens are stored in the repository.

## Verified on a clean environment

The project was tested from a fresh Git clone using Docker Desktop. Running docker compose up --build successfully started all five services: Notes API, Prometheus, Grafana, Loki and Alloy. The API health check returned {"status":"ok"}, Prometheus detected the Notes API target as UP, the Grafana dashboard loaded successfully, and application logs were collected by Alloy and made available in Loki.
