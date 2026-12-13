# Task API

[![CI/CD Pipeline](https://github.com/vamsimeenan/Task-api-cicd/actions/workflows/ci.yml/badge.svg)](https://github.com/vamsimeenan/Task-api-cicd/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-blue)
![Coverage](https://img.shields.io/badge/coverage-100%25-brightgreen)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)

A Flask REST API for managing tasks, with input validation, automated tests (pytest, 100% coverage), and a GitHub Actions CI/CD pipeline that lints, tests, and builds a Docker image on every push.

## Features

- RESTful CRUD endpoints for tasks
- Input validation with clear JSON error responses
- In-memory store, kept separate from routes for easy swapping with a database
- 100% test coverage enforced in CI
- Linting with flake8
- Dockerized for consistent deployment
- Automated pipeline: lint, test, build, publish

## Tech Stack

Python, Flask, pytest, pytest-cov, flake8, Docker, GitHub Actions

## Project Structure

```
task-api-cicd/
├── app/
│   ├── __init__.py      # App factory
│   ├── routes.py        # API endpoints
│   ├── store.py         # Task storage layer
│   └── validators.py    # Input validation
├── tests/
│   ├── conftest.py      # Shared fixtures
│   ├── test_api.py      # Endpoint tests
│   ├── test_store.py    # Storage tests
│   └── test_validators.py
├── .github/workflows/ci.yml   # CI/CD pipeline
├── Dockerfile
├── Makefile
├── run.py               # App entry point
└── requirements.txt
```

## Getting Started

### Run locally

```bash
git clone https://github.com/vamsimeenan/Task-api-cicd.git
cd Task-api-cicd

python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt

python run.py
```

### Run with Docker

```bash
docker build -t task-api .
docker run -p 5000:5000 task-api
```

## API Endpoints

| Method | Endpoint       | Description        |
|--------|----------------|--------------------|
| GET    | `/health`      | Health check       |
| GET    | `/tasks`       | List all tasks     |
| POST   | `/tasks`       | Create a task      |
| GET    | `/tasks/<id>`  | Get one task       |
| PUT    | `/tasks/<id>`  | Update a task      |
| DELETE | `/tasks/<id>`  | Delete a task      |

### Example

```bash
curl -X POST http://localhost:5000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Write README"}'
```

## Testing

```bash
pytest --cov=app --cov-report=term-missing
flake8 .
```

## CI/CD Pipeline

Every push and pull request to `main` triggers the GitHub Actions workflow in `.github/workflows/ci.yml`:

1. **Lint**: flake8 checks code style
2. **Test**: pytest runs the full suite with coverage
3. **Build**: Docker image is built
4. **Publish**: image is pushed to GitHub Container Registry (`ghcr.io/vamsimeenan/task-api-cicd`) on `main`

## Author

**Vamsi Ravuri**
B.Tech EEE, NIT Andhra Pradesh
GitHub: [@vamsimeenan](https://github.com/vamsimeenan)
