from __future__ import annotations
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status

from app.core.config import settings


def _seconds_until_midnight_utc(now: datetime | None = None) -> int:
	now = now or datetime.now(timezone.utc)
	tomorrow = (now + timedelta(days=1)).date()
	midnight = datetime.combine(tomorrow, datetime.min.time(), tzinfo=timezone.utc)
	return max(1, int((midnight - now).total_seconds()))


async def ensure_daily_quota_or_raise(redis, subject: str) -> None:
	"""Increment the subject's daily counter and raise if exceeds limit."""
	key = f"{settings.rate_limit_namespace}:{subject}:{datetime.now(timezone.utc).date().isoformat()}"
	# INCR and set expiry so the key resets at midnight UTC
	count = await redis.incr(key)
	if count == 1:
		await redis.expire(key, _seconds_until_midnight_utc())
	if count > settings.daily_free_calls:
		raise HTTPException(
			status_code=status.HTTP_429_TOO_MANY_REQUESTS,
			detail={"message": "Daily free quota exceeded", "limit": settings.daily_free_calls},
		)

# --- New issuance limiter ---

def _seconds_until_minute_end(now: datetime | None = None) -> int:
	now = now or datetime.now(timezone.utc)
	end = now.replace(second=59, microsecond=999000)
	return max(1, int((end - now).total_seconds()) + 1)


async def ensure_issuance_quota_or_raise(redis, ip: str) -> None:
	"""Limit token issuance attempts per IP (burst/minute and daily)."""
	now = datetime.now(timezone.utc)
	date_str = now.date().isoformat()
	minute_bucket = now.strftime("%Y%m%d%H%M")

	# Daily
	daily_key = f"{settings.issuance_limit_namespace}:day:{ip}:{date_str}"
	daily_count = await redis.incr(daily_key)
	if daily_count == 1:
		await redis.expire(daily_key, _seconds_until_midnight_utc(now))
	if daily_count > settings.token_issuance_daily_per_ip:
		raise HTTPException(
			status_code=status.HTTP_429_TOO_MANY_REQUESTS,
			detail={"message": "Token issuance daily limit exceeded", "limit": settings.token_issuance_daily_per_ip},
		)

	# Burst per minute
	minute_key = f"{settings.issuance_limit_namespace}:min:{ip}:{minute_bucket}"
	minute_count = await redis.incr(minute_key)
	if minute_count == 1:
		await redis.expire(minute_key, _seconds_until_minute_end(now))
	if minute_count > settings.token_issuance_burst_per_minute:
		raise HTTPException(
			status_code=status.HTTP_429_TOO_MANY_REQUESTS,
			detail={"message": "Too many token requests, slow down", "limit": settings.token_issuance_burst_per_minute},
		) 