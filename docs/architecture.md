# High-Level Architecture

```mermaid
flowchart LR
    Client[Client or Browser Extension]
    Docs[Swagger UI]
    API[FastAPI Backend]
    Auth[API Key Middleware]
    Users[(SQLite Users)]
    Apps[(SQLite Applications)]
    Scraper[Scraper Tool]
    Analyzer[Resume Scoring Agent]
    Writer[Tailored Answer Agent]
    LLM[OpenAI-Compatible LLM API]

    Client --> API
    Docs --> API
    API --> Auth
    Auth --> Users
    Auth --> Apps
    Auth --> Scraper
    Auth --> Analyzer
    Auth --> Writer
    Analyzer --> LLM
    Writer --> LLM
    Scraper --> Analyzer
```

## Notes
- The client can be a web UI or browser extension later.
- The current MVP keeps backend and agent logic in one service to reduce coordination cost for a 3-week assignment.
- SQLite is used for local development speed.
- The LLM provider is optional and controlled through environment variables.
- The API key middleware adds minimal security for user profile endpoints.

## Production Plan
- Package the app with Docker.
- Move SQLite to PostgreSQL for a multi-user environment.
- Put the API behind a managed HTTPS gateway or reverse proxy.
- Add centralized logging and error tracking.
- Split scraper and LLM-heavy workloads into background workers if traffic grows.

