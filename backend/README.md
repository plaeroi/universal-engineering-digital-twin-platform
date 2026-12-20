# UEDTP Python package

Local synthetic engineering twins with exact linear models, Kalman filtering,
SQLite history and a FastAPI interface. Requires Python 3.11+.

Install with `pip install .`, then run:

```text
uvicorn uedtp.api:app --host 127.0.0.1 --port 8000
```

The React application and full scientific documentation are in the repository
root. API schemas are available at `/docs`. No hardware integration or
experimental validation is implied. Keep one local backend process per database.
