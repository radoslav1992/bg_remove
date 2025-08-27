# Useful APIs (FastAPI + Replicate)

A FastAPI service that proxies selected Replicate models behind a secure token with per-token daily quotas. Designed for public FE apps with no user registration.

## Features
- Turnstile-backed anonymous token issuance (or trusted server-side issuance)
- Bearer JWT auth on all model routes
- Redis-backed daily quota (default 3 calls/day/token)
- CORS allowlist and security headers
- Endpoints for:
  - Background removal
  - Ideogram character
  - Real-ESRGAN Upscale
  - Image edit (google/nano-banana)

## Requirements
- Python 3.11+
- Redis 6+
- Replicate API token

## Setup
1. Create and fill `.env`:
```
ENVIRONMENT=production
ALLOWED_ORIGINS=["https://your-frontend.example.com"]
JWT_SECRET_KEY=change-me
ACCESS_TOKEN_TTL_MINUTES=1440
TURNSTILE_SECRET_KEY=your-turnstile-secret
REPLICATE_API_TOKEN=your-replicate-token
REDIS_URL=redis://localhost:6379/0
DAILY_FREE_CALLS=3
RATE_LIMIT_NAMESPACE=quota
```

2. Install deps and run:
```
python3 -m venv .venv
source .venv/bin/activate
# If you hit SSL errors on macOS, run once: /Applications/Python\ 3.11/Install\ Certificates.command
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## API
- POST `/v1/token/exchange` → `{ token, expires_in }`
  - body: `{ turnstile_token? string, issuer_secret? string }`
- POST `/v1/replicate/background-removal` → `{ url }`
- POST `/v1/replicate/idiogram-character` → `{ url }`
- POST `/v1/replicate/upscale` → `{ url }`
- POST `/v1/replicate/image-edit` → `{ url }`

Use `Authorization: Bearer <token>` for model routes.

## Caddy example
```
example.com {
  encode gzip
  reverse_proxy 127.0.0.1:8080
  header {
    Strict-Transport-Security "max-age=31536000; includeSubDomains; preload"
  }
}
```

## Notes
- Quota resets at midnight UTC.
- To bypass Turnstile for trusted servers, send `issuer_secret` that equals `JWT_SECRET_KEY`.
- Frontend must never see `REPLICATE_API_TOKEN`. 