# CI/CD

## Overview

Two GitHub Actions workflows check every change, and the documentation site is deployed automatically. Why GitHub Actions and docs as code: see [smaller decisions](adr/index.md#smaller-decisions). Why the database and end-to-end checks: see [ADR 0007](adr/0007-quality-gates-in-ci.md).

Both workflows run on every push to `main` and on every pull request into `main`. Other branches are checked once a pull request to `main` is opened.

## CI Workflow

File: `.github/workflows/ci.yml`

| Job | What it checks |
|---|---|
| Test patient-service, Test telemetry-service, Test alert-service | `pytest -v` for each service. Telemetry runs in memory here. |
| Test telemetry-service on PostgreSQL | Starts a throwaway PostgreSQL 16 and creates `telemetry_user` as a non-superuser owner of `telemetry_test`. Then runs `alembic upgrade head` and `alembic check`, and the store tests against PostgreSQL. |
| Lint and build dashboard | `npm ci`, ESLint and the Vite production build |
| Build images and run end-to-end check | Runs after the other jobs pass. Builds every image, starts the stack with Docker Compose, runs `scripts/smoke_test.py`, prints the logs if it fails, and removes the stack. |

The end-to-end job creates `.env` from `.env.example`, so it runs with the example passwords. The PostgreSQL job uses its own passwords, which exist only inside that job's throwaway database.

## Docs Workflow

File: `.github/workflows/docs.yml`

| Job | What it does |
|---|---|
| Lint and build | markdownlint on `docs/**/*.md` (settings in `.markdownlint-cli2.jsonc`), then `mkdocs build --strict`, which fails on broken links |
| Deploy to GitHub Pages | Only on a push to `main`: publishes the site with `mkdocs gh-deploy` |

## Running the Same Checks Locally

Service tests:

```bash
cd services/telemetry-service
pytest -v
```

Store tests on PostgreSQL, against the Compose database (see the [Testing](testing.md) page for the one-off set-up):

```bash
export TEST_DATABASE_URL=postgresql://telemetry_user:PASSWORD@localhost:5433/telemetry_test
DATABASE_URL=$TEST_DATABASE_URL alembic upgrade head
DATABASE_URL=$TEST_DATABASE_URL alembic check
pytest -v test_store.py
```

End-to-end check:

```bash
docker compose up -d --build
python scripts/smoke_test.py
```

Docs:

```bash
pip install -r docs/requirements.txt
mkdocs build --strict
```

## Working With Pull Requests

Changes are made on a branch and reach `main` through a pull request. CI runs on the pull request and again on every push to it; merge once every job is green. Merging into `main` also publishes the docs site.

GitHub turns Actions off on a new fork. Enable them once in the fork's **Actions** tab. When opening a pull request from a fork, check that the base repository is the fork itself, not the repository it was forked from.

## Planned

- Link and spell checks for the docs
- Continuous deployment of the services
