# Contributing to Atena

Thanks for your interest in Atena, a lightweight ERP for small businesses built with Django, PostgreSQL, Tailwind CSS, Alpine.js, HTMX, and Docker.

## Before you start

- Search existing issues before opening a new one.
- For bugs, use the bug report template and include steps to reproduce.
- For ideas, use the feature request template and explain the problem it solves.
- For security vulnerabilities, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Running locally

Follow the setup documented in the [README](README.md): copy `.env.example` to `.env`, then start the stack with Docker Compose.

```bash
docker compose up --build
```

## Pull requests

- Branch from `main` and keep each pull request focused on one change.
- Explain what changed and how you tested it.
- Do not commit real credentials, `.env` files, or personal data.
- The `main` branch is protected and changes land through pull requests (squash merge).

## Code of conduct

Participation is governed by our [Code of Conduct](CODE_OF_CONDUCT.md).
