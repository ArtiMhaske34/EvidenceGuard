# Technical handoff

The dependency-free [Node client](../integration/client.mts) binds a request deadline with `AbortSignal.timeout`, serializes typed inputs and exposes HTTP errors through `ApiError.status`. It is tested on Node 24. It assumes the local v1-shaped endpoints and relies on the server's validation. A 409 on approval requires fresh verification. A 422 means input validation failed. See the server API schema at `/openapi.json`.

```mermaid
flowchart TD
    A[Resume text or document] --> B[Evidence records with source references]
    C[Job description] --> D[Requirement extraction]
    B --> E[Matching and eligibility]
    D --> E
    E --> F[Candidate clarification]
    F --> B
    B --> G[Rewrite verification]
    G --> H[Explicit approval and export]
    G --> I[Optional local feedback]
```

## API contract

The server publishes a machine-readable [OpenAPI schema](http://127.0.0.1:8765/openapi.json). Static asset responses and API responses carry no-store and a restrictive content policy. The documented browser deployment is local and single-user.

| Endpoint | Input | Output |
|---|---|---|
| `POST /api/extract` | Multipart `file`. Add `?kind=job` for PDF, DOCX or UTF-8 job text. | Résumé extraction returns text, original text, references, warnings and a signed token. Job extraction returns editable text and warnings. |
| `POST /api/analyze` | `resume`, `job`, optional `confirmed` and `extraction_token` | Structured evidence, match and eligibility rows, suggestions, next action |
| `POST /api/verify` | Analysis inputs plus `draft`, `source_id`, optional `allow_model` | Overall state, claim checks, and approval token for supported changes |
| `POST /api/approve` | Exact verification object nested in `review`, plus `token` | Approved plain text, or HTTP 409 if the snapshot fails validation |
| `POST /api/feedback` | Pseudonymous session and rating, with consent | Saved status |
| `DELETE /api/feedback/{session}` | The browser's feedback session ID | Deleted count |
| `GET /api/developer/feedback` | Local developer session | Group counts and recent negative feedback |
| `POST /api/developer/feedback/{report_id}/confirm` | ID of a reproduced report | Confirmation status |
| `POST /api/developer/feedback/{report_id}/dismiss` | ID of a report that did not reproduce or is out of scope | Dismissal status |
| `GET /api/lab/results` | No inputs | Versioned offline report, including paired cases and measured latency |

Generate TypeScript request types from OpenAPI. Keep the raw API response and the input revision together. Drop responses for obsolete revisions and clear verification whenever a draft, source, clarification, resume or job changes. Re-send the exact checked snapshot for approval. The signing key rotates at process restart. It is scoped to the current process and unsuitable for a deployment with multiple independent workers.

Integrating with a shared application calls for host authentication, tenant authorization, CSRF controls, persistent server-side revision state, server limits for streaming requests, deployment-specific keys, and a restricted document parser worker. The developer view grants all loopback clients access to local reports. Integrate that view behind role-based access. Apply provider-specific data agreements and retention settings before enabling external review for real resumes.

FastAPI and Pydantic define request contracts. pypdf and python-docx extract document content. The UI uses HTML, CSS and browser JavaScript. SQLite stores optional local feedback. ReportLab produces test inputs. Pytest and HTTPX exercise server contracts. Playwright is optional for browser verification.
