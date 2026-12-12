# Security and privacy notes

AdaptTrail stores private user projects and account information. Treat hosted records, database exports, logs, and support screenshots as sensitive.

## Current safeguards

- Production startup requires a configured secret key and database URL rather than silently using local SQLite.
- Session cookies are HTTP-only and use SameSite=Lax; production cookies are marked Secure.
- State-changing forms use a session-backed CSRF token.
- Draft queries are scoped to the signed-in user's account.
- Passwords are stored as Werkzeug password hashes, not plaintext.
- Production enables a basic sign-in/registration rate limit. Counters are process-local in the current configuration.
- The health endpoint returns a generic failure response and keeps exception details in server logs.

These safeguards reduce risk but are not a security audit or a guarantee that the application is vulnerability-free.

## Operator responsibilities

1. Keep `SECRET_KEY` and `DATABASE_URL` in the hosting provider's secret configuration.
2. Never commit `.env` files, credentials, database dumps, or real user data.
3. Restrict database access to the application and authorized operators.
4. Redact personal information from logs and screenshots.
5. Review dependencies and apply security updates deliberately, then run tests.
6. Maintain database backups and periodically verify recovery.
7. Never present fictional demonstrations as evidence of real-world outcomes.

## Known limitations

- Self-service account deletion is available to signed-in users at the Delete account link. It requires the current password, exact username confirmation and a valid CSRF token; requests are rate-limited. Deletion removes the account's projects, linked records, standalone assessments and published stories in one database transaction. Public copies already saved or indexed outside AdaptTrail cannot be recalled.
- Password recovery is not implemented. Accounts currently have no verified email address or configured email-delivery service, so users must retain their password; do not promise account recovery.
- Rate-limit counters are process-local and reset when the process restarts; shared rate limiting is future work.
- Automated tests do not replace penetration testing, dependency auditing, or hosted-configuration review.
- Community stories are self-reported and require human review; publication is not independent verification.

## Reporting a vulnerability

Do not publish exploit details, credentials, or personal data in a public issue. Contact the project maintainer privately through an available GitHub contact channel with a concise description, affected component, impact, and safe reproduction steps.
