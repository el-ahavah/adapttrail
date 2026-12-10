# Operations and deployment checks

This guide describes current operational checks. It does not imply that a live farmer pilot or production monitoring service is running.

## Readiness endpoint

The application exposes `GET /health` as a database readiness check.

- **200** with `{"status":"ok"}`: the configured database connection and a simple query succeeded.
- **503** with `{"status":"unavailable"}`: the application could not complete the database check.

The public response intentionally omits exception details. Inspect application logs when investigating a failed check. This endpoint does not test registration, project ownership, weather providers, or every application workflow.

## Pre-deployment checklist

1. Confirm `APP_ENV=production`.
2. Set a unique `SECRET_KEY` of at least 32 characters through the hosting provider's secret manager.
3. Configure `DATABASE_URL` for hosted PostgreSQL; never commit credentials.
4. Deploy the intended branch and inspect build/runtime logs.
5. Request `/health` and confirm HTTP 200.
6. Verify sign-in, project creation, ownership isolation, assessment saving, and persistence after restart.
7. Test weather separately; an upstream weather outage is not a database readiness failure.
8. Confirm backups and a recovery process exist before accepting real community records.

## Local verification

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p "test_*.py"
node tests/test_progress_comparison.cjs
```

GitHub Actions runs the Python and JavaScript regression checks on pushes and pull requests. Automation does not replace hosted PostgreSQL verification or manual browser/accessibility checks.

## Incident notes

- Investigate failed readiness checks through server logs and the database provider's status page.
- Never paste database URLs, session secrets, password hashes, or private user records into issues.
- After restoring connectivity, re-check ownership and persistence before declaring recovery.
- Weather-provider failures are separate from database readiness; saved weather snapshots may be stale.
