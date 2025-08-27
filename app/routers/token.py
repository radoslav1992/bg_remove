from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field
import httpx
from typing import Optional

from app.core.config import settings
from app.core.security import create_access_token
from app.core.rate_limit import ensure_issuance_quota_or_raise

router = APIRouter(tags=["auth"]) 


class TokenRequest(BaseModel):
	turnstile_token: Optional[str] = Field(default=None)
	# Optional secret for server-server issuance if needed
	issuer_secret: Optional[str] = Field(default=None)


class TokenResponse(BaseModel):
	token: str
	expires_in: int


async def verify_turnstile(token: str, remote_ip: Optional[str]) -> bool:
	if not settings.turnstile_secret_key:
		return False
	url = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
	payload = {"secret": settings.turnstile_secret_key, "response": token}
	if remote_ip:
		payload["remoteip"] = remote_ip
	async with httpx.AsyncClient(timeout=10) as client:
		resp = await client.post(url, data=payload)
		data = resp.json()
		return bool(data.get("success"))


def _get_client_ip(req: Request) -> str:
	# Prefer Cloudflare / proxy headers if present
	xff = req.headers.get("x-forwarded-for")
	if xff:
		return xff.split(",")[0].strip()
	cf_ip = req.headers.get("cf-connecting-ip")
	if cf_ip:
		return cf_ip
	x_real = req.headers.get("x-real-ip")
	if x_real:
		return x_real
	return req.client.host if req.client else "unknown"


@router.post("/exchange", response_model=TokenResponse)
async def exchange_token(req: Request, body: TokenRequest):
	# Enforce issuance limits per IP first (applies to any issuance path)
	client_ip = _get_client_ip(req)
	await ensure_issuance_quota_or_raise(req.app.state.redis, client_ip)

	# Allow trusted server-to-server issuance
	if body.issuer_secret and body.issuer_secret == settings.jwt_secret_key:
		token = create_access_token(subject=None, ttl_minutes=settings.access_token_ttl_minutes)
		return TokenResponse(token=token, expires_in=settings.access_token_ttl_minutes * 60)

	if not body.turnstile_token:
		raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="turnstile_token required")

	remote_ip = client_ip
	verified = await verify_turnstile(body.turnstile_token, remote_ip)
	if not verified:
		raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Turnstile verification failed")

	token = create_access_token(subject=None, ttl_minutes=settings.access_token_ttl_minutes)
	return TokenResponse(token=token, expires_in=settings.access_token_ttl_minutes * 60) 