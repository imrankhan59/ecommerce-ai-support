# E-commerce AI Support

A production-oriented AI customer support automation system
for e-commerce businesses.

## Project Overview

The system aims to automate customer support workflows using
AI agents, retrieval-augmented generation (RAG), secure
business tools, and human-in-the-loop approvals.

The system will process customer inquiries, retrieve verified
order information, answer policy-related questions, and
generate responses for human review before delivery.

## Planned Features

- Website and email ticket ingestion
- Customer identity verification
- Secure order information retrieval
- Policy-based RAG with citations
- Controlled AI agent workflows
- Human-in-the-loop response approval
- Multi-intent customer support
- Sensitive data protection
- Automated AI evaluation
- Monitoring and observability
- Authentication and authorization
- CI/CD and containerized deployment

## Technology Stack

| Component | Technology | Status |
|---|---|---|
| Language | Python 3.12 | Implemented |
| Package management | uv | Implemented |
| Backend | FastAPI | Implemented |
| Configuration | Pydantic Settings | Implemented |
| Logging | Python structured JSON logging | Implemented |
| Testing | Pytest | Implemented |
| Database | PostgreSQL | Planned |
| ORM | SQLAlchemy | Planned |
| Migrations | Alembic | Planned |
| Vector search | pgvector | Planned |
| Agent orchestration | LangGraph | Planned |
| LLM | Evaluation-based selection | Planned |
| Embedding model | Evaluation-based selection | Planned |
| Deployment | Docker | Planned |

## Getting Started

### Prerequisites

- Python 3.12
- uv
- Git

### Installation

Clone the repository and enter the project directory.

Install dependencies:

```bash
uv sync --locked
```

Create the environment file:

```bash
cp backend/.env.example backend/.env
```

Start the application:

```bash
uv run uvicorn backend.app.main:app --reload
```

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/v1/health | Application liveness check |
| GET | /docs | Interactive API documentation |

### Run Tests

```bash
uv run pytest -v
```

## Current Progress

- [x] Project initialization
- [x] Backend project structure
- [x] Centralized configuration
- [x] Structured logging
- [x] FastAPI application
- [x] Health endpoint
- [x] Centralized exception handling
- [x] Initial automated tests
- [ ] Business requirements and store policies
- [ ] Database design and implementation
- [ ] Synthetic dataset and evaluation cases
- [ ] LLM evaluation and integration
- [ ] RAG implementation
- [ ] Agent orchestration
- [ ] Customer and staff authentication
- [ ] Human approval workflow
- [ ] Frontend integration
- [ ] Production deployment

## Security Principles

- Never commit credentials or secrets.
- Verify customer identity before accessing private information.
- Enforce order ownership at the backend level.
- Minimize sensitive data exposure.
- Require human approval before sending AI-generated responses.
- Validate and restrict AI tool execution.

## Project Status

Under active development. The initial backend foundation
has been implemented and verified with automated tests.

## Database Setup

The application uses PostgreSQL 16 with the pgvector extension.

### Start PostgreSQL

```bash
cp docker/.env.example docker/.env
docker compose --env-file docker/.env -f docker/compose.yaml up -d
```

Ensure the database credentials in `backend/.env` match
the credentials in `docker/.env`.

### Database Infrastructure

- Centralized SQLAlchemy engine
- Configurable connection pooling
- Request-scoped database sessions
- Stale connection detection
- Database readiness checks
- Graceful connection pool cleanup
- Password masking and configuration validation

### Health Endpoints

| Endpoint | Purpose |
|---|---|
| GET /api/v1/health | Application liveness |
| GET /api/v1/ready | Database connectivity readiness |

The readiness endpoint returns HTTP 503 when PostgreSQL
is unavailable.

### Testing

```bash
uv run pytest -v
```

The current test suite covers configuration, logging,
exception handling, liveness and database readiness.

## Authentication

Implemented:
- Secure password hashing using Argon2.
- JWT generation and validation using PyJWT.
- Customer login endpoint.
- Protected customer profile endpoint.
- Active customer verification.
- Password hashing and JWT unit tests.
- Authentication endpoint tests using mocked database sessions.

Endpoints:
- POST /api/v1/auth/login
- GET /api/v1/auth/me

Pending:
- Login rate limiting.
- Token lifecycle management.
- Real database integration and authorization tests.
- Production HTTPS configuration.


### AI Observability

- Centralized Langfuse client lifecycle management.
- Agent, LLM, middleware and tool execution tracing.
- Customer and conversation-level trace correlation.
- Input/output, token usage and latency monitoring.
- Environment, release and execution tags.
- Graceful trace flushing and shutdown.
- Configurable observability through environment variables.

Full tracing is currently intended for synthetic development
data. Production data protection remains pending.


### Input Guardrails

- Independent prompt injection detection microservice using
  Bastion INT8 with ONNX Runtime.
- Shared asynchronous HTTP client with connection pooling.
- Extensible guardrail architecture supporting concurrent evaluation.
- Input security validation before agent execution and checkpointing.
- Fail-closed behavior when the guardrail service is unavailable.
- Frontend rejection handling without requiring a page refresh.
- Configurable detection threshold and request timeout.


- Context-aware scope validation.
- Output guardrails.
- Guardrail observability with Langfuse.
- Automated end-to-end security regression tests.