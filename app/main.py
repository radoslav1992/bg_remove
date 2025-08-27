from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
import os
import asyncio

from app.core.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
	async def dispatch(self, request: Request, call_next):
		response = await call_next(request)
		response.headers.setdefault("X-Frame-Options", "DENY")
		response.headers.setdefault("X-Content-Type-Options", "nosniff")
		response.headers.setdefault("Referrer-Policy", "no-referrer")
		response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=()")
		return response


app = FastAPI(title=settings.app_name, version=settings.app_version)

# CORS
app.add_middleware(
	CORSMiddleware,
	allow_origins=settings.allowed_origins,
	allow_credentials=False,
	allow_methods=["GET", "POST", "OPTIONS"],
	allow_headers=["Authorization", "Content-Type"],
)

app.add_middleware(SecurityHeadersMiddleware)


@app.on_event("startup")
async def on_startup() -> None:
	# Configure Replicate token for SDK
	if settings.replicate_api_token:
		os.environ["REPLICATE_API_TOKEN"] = settings.replicate_api_token
	# Initialize Redis connection and attach to app state
	from redis import asyncio as aioredis
	app.state.redis = aioredis.from_url(settings.redis_url, encoding="utf-8", decode_responses=True)
	# Perform a quick ping to validate connectivity (don't crash if fails)
	try:
		await app.state.redis.ping()
	except Exception:
		pass


@app.on_event("shutdown")
async def on_shutdown() -> None:
	redis = getattr(app.state, "redis", None)
	if redis:
		try:
			await redis.close()
		except Exception:
			pass


@app.get("/health", tags=["meta"])
async def health() -> dict:
	return {"status": "ok"}


# Routers
from app.routers.token import router as token_router
from app.routers.replicate_routes import router as replicate_router

app.include_router(token_router, prefix="/v1/token")
app.include_router(replicate_router, prefix="/v1") 