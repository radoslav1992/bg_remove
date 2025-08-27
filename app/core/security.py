from datetime import datetime, timedelta, timezone
import uuid
import jwt
from typing import Any, Dict

from app.core.config import settings


def create_access_token(subject: str | None = None, ttl_minutes: int | None = None, extra_claims: Dict[str, Any] | None = None) -> str:
	"""Create a signed JWT with optional subject and extra claims."""
	if ttl_minutes is None:
		ttl_minutes = settings.access_token_ttl_minutes

	now = datetime.now(timezone.utc)
	exp = now + timedelta(minutes=ttl_minutes)
	payload: Dict[str, Any] = {
		"iss": settings.app_name,
		"iat": int(now.timestamp()),
		"exp": int(exp.timestamp()),
		"jti": str(uuid.uuid4()),
	}
	if subject:
		payload["sub"] = subject
	if extra_claims:
		payload.update(extra_claims)

	token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
	return token


def decode_access_token(token: str) -> Dict[str, Any]:
	"""Decode and validate a JWT, returning the payload or raising exceptions."""
	payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm], options={"require": ["exp", "iat"]})
	return payload 