# Local deployment

Use Python 3.12 and run from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8765 --no-access-log
```

Open the local candidate path `/` or `/lab`. Regenerate offline measurements using `python research_lab.py`. Set `EVIDENCEGUARD_DB` to a separate writable SQLite path for a study. Configure Gemini only via environment variables and keep its secrets out of the repo.

This prototype assumes a trusted local host. A shared deployment requires authentication for developer controls, tenant separation, a consent and retention policy, transport security, and an independent review of document data handling.
