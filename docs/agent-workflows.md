# Agent Workflows

## Resume-to-JD Scoring Agent

```mermaid
flowchart TD
    A[Input resume text and JD text or URL]
    B{JD URL provided?}
    C[Scrape job description]
    D[Parse resume into structured signals]
    E[Build prompt with few-shot example]
    F{LLM configured?}
    G[Call OpenAI-compatible model]
    H[Run heuristic matcher]
    I[Return structured JSON]

    A --> B
    B -- Yes --> C
    B -- No --> D
    C --> D
    D --> E
    E --> F
    F -- Yes --> G
    F -- No --> H
    G --> I
    H --> I
```

## Tailored Answer Agent

```mermaid
flowchart TD
    A[Input question plus profile plus JD text or URL]
    B{JD URL provided?}
    C[Scrape job description]
    D[Build writing prompt]
    E{LLM configured?}
    F[Call OpenAI-compatible model]
    G[Generate heuristic answer]
    H[Return final answer string]

    A --> B
    B -- Yes --> C
    B -- No --> D
    C --> D
    D --> E
    E -- Yes --> F
    E -- No --> G
    F --> H
    G --> H
```

## Autofill and Dashboard
- Autofill is represented by a safe preview endpoint in this MVP instead of live browser form injection.
- Dashboard is represented by application status CRUD and listing endpoints.

