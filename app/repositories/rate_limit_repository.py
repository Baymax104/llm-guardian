"""Rate-limit bucket data access primitives."""

from __future__ import annotations

from tortoise.expressions import F

from app.models import RateLimitBucket
from app.repositories.base import BaseRepository


class RateLimitRepository(BaseRepository):
    """Repository for the fixed-window rate-limit bucket table."""

    def __init__(self) -> None:
        super().__init__(model=RateLimitBucket)

    async def clear_expired(self, current_time: int) -> None:
        """Delete buckets whose window has already passed."""
        await RateLimitBucket.filter(expires_at__lt=current_time).delete()

    async def get_or_create_bucket(self, bucket_key: str, defaults: dict) -> tuple[RateLimitBucket, bool]:
        """Return the bucket for ``bucket_key``, creating it with ``defaults`` when missing."""
        return await RateLimitBucket.get_or_create(bucket_key=bucket_key, defaults=defaults)

    async def increment_and_refresh(self, bucket_id: int, expires_at: int) -> RateLimitBucket:
        """Atomically increment the bucket count, refresh expiry, and reload the row."""
        await RateLimitBucket.filter(id=bucket_id).update(count=F("count") + 1, expires_at=expires_at)
        return await RateLimitBucket.get(id=bucket_id)

    async def clear_all(self) -> None:
        """Delete every bucket (used after security settings change)."""
        await RateLimitBucket.all().delete()
