# Operations and deployment runbook

## Service characteristics

RAIN is a stateless FastAPI service with no database, queue, or external runtime dependency. The API does not persist submitted observations or results. The default local server binds to `127.0.0.1:8000`; the Compose configuration publishes the container port on host loopback only.

## Health probes

| Route | Purpose | Expected response |
|---|---|---|
| `GET /health` | Backwards-compatible liveness route | `{"status":"ok"}` |
| `GET /health/live` | Process liveness | `{"status":"ok"}` |
| `GET /health/ready` | Stateless service readiness | `{"status":"ready","checks":{"scoring_engine":"available"}}` |

The readiness check confirms that the application has loaded its in-process scoring component. Since RAIN currently has no database or external service, there are no upstream dependencies to probe. It is not a synthetic end-to-end assessment.

## Request tracing and logs

Successfully handled responses carry `X-Request-ID`. A caller-provided value is propagated only when it contains 1–64 ASCII letters, digits, periods, underscores, or hyphens. Missing or invalid values are replaced with a generated UUID.

The HTTP middleware logs request ID, method, route template, status code, and elapsed milliseconds. Existing application logs record assessment completion metadata. Request bodies, query strings, and raw submitted observations are not written to application logs.

Use the response request ID when correlating a client report with application logs. Treat identifiers as diagnostic metadata, not authentication credentials.

## Response headers

The service sets:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `Cache-Control: no-store`

These settings are conservative defaults. They do not replace TLS, authentication, authorisation, rate limiting, input-size controls at the edge, or a managed reverse proxy. TLS and HSTS should be configured at an HTTPS-terminating proxy rather than emitted by the application when its transport may be plain HTTP behind that proxy.

## Local container operations

Build and start:

```bash
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 rain-api
```

Probe readiness:

```bash
curl --fail http://127.0.0.1:8000/health/ready
```

Stop:

```bash
docker compose down
```

The container runs as a non-root user, drops Linux capabilities, enables a read-only root filesystem, and provides a temporary `/tmp`. The Compose host binding remains loopback-only by default.

## Production deployment checklist

Before an externally reachable deployment:

1. Place RAIN behind an actively maintained HTTPS reverse proxy or API gateway.
2. Enforce authentication and role-based authorisation appropriate to the data and operational context.
3. Apply request-body size limits, rate limits, network restrictions, and abuse monitoring at the gateway.
4. Restrict access to logs and avoid adding road identifiers or personal data to log fields.
5. Configure central log collection, alerting, uptime checks, and a tested incident-response process.
6. Define ownership, retention, deletion, backup, and access-review policies for any data stored by surrounding systems.
7. Obtain road-authority approval for the intended use and communicate the heuristic score limitations to operators.
8. Revalidate the deployment image and dependency audit before each release.

No public cloud host, TLS certificate, authentication provider, monitoring account, or live deployment is configured by this repository. Do not interpret the local Compose setup as production hosting.
