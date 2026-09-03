"""Unit tests for RateLimitRepository primitives."""

import unittest
from unittest.mock import AsyncMock, patch

from app.repositories import rate_limit_repository as module
from app.repositories.rate_limit_repository import RateLimitRepository


class RateLimitRepositoryTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.repository = RateLimitRepository()
        # shape: id/count attrs on the returned entry
        self.entry = type("Entry", (), {"id": 7, "count": 3})()

    async def test_clear_expired_filters_by_expiry(self) -> None:
        with patch.object(module.RateLimitBucket, "filter") as filter_mock:
            filter_mock.return_value.delete = AsyncMock()

            await self.repository.clear_expired(12345)

        filter_mock.assert_called_once_with(expires_at__lt=12345)
        filter_mock.return_value.delete.assert_awaited_once()

    async def test_get_or_create_bucket_passes_key_and_defaults(self) -> None:
        with patch.object(module.RateLimitBucket, "get_or_create", new=AsyncMock(return_value=(self.entry, True))) as go_mock:
            entry, created = await self.repository.get_or_create_bucket("ip:1:100", {"count": 1, "expires_at": 200})

        go_mock.assert_awaited_once_with(bucket_key="ip:1:100", defaults={"count": 1, "expires_at": 200})
        self.assertTrue(created)
        self.assertEqual(entry.id, 7)

    async def test_increment_and_refresh_reloads_row(self) -> None:
        with (
            patch.object(module.RateLimitBucket, "filter") as filter_mock,
            patch.object(module.RateLimitBucket, "get", new=AsyncMock(return_value=self.entry)) as get_mock,
        ):
            filter_mock.return_value.update = AsyncMock()

            refreshed = await self.repository.increment_and_refresh(7, 260)

        filter_mock.assert_called_once_with(id=7)
        filter_mock.return_value.update.assert_awaited_once()
        get_mock.assert_awaited_once_with(id=7)
        self.assertEqual(refreshed.count, 3)

    async def test_clear_all_deletes_every_bucket(self) -> None:
        with patch.object(module.RateLimitBucket, "all") as all_mock:
            all_mock.return_value.delete = AsyncMock()

            await self.repository.clear_all()

        all_mock.return_value.delete.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
