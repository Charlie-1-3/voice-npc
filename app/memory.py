import hashlib
import hmac
import logging
from datetime import datetime, timezone

import httpx
from app.monitor import counts

from app.config import require_env

logger = logging.getLogger("uvicorn.error")
WITHHELD_NUMBERS = {"+266696687", "+86282452253"}


class CallerStore:
    def __init__(self) -> None:
        self._hash_secret = require_env("CALLER_HASH_SECRET").encode()
        self._client = httpx.AsyncClient(
            base_url=f"{require_env('SUPABASE_URL').rstrip('/')}/rest/v1",
            headers={"apikey": require_env("SUPABASE_SECRET_KEY")},
            timeout=1.5,
        )

    async def open(self, number: str) -> "CallerMemory":
        """Never raises: an unreadable record disables saving, so it isn't overwritten."""
        if not number.startswith("+") or number in WITHHELD_NUMBERS:
            return CallerMemory(self, None, None)
        caller_id = hmac.new(self._hash_secret, number.encode(), hashlib.sha256).hexdigest()
        try:
            response = await self._client.get(
                "/callers", params={"id": f"eq.{caller_id}", "select": "data"}
            )
            response.raise_for_status()
            rows = response.json()
            if not isinstance(rows, list) or (rows and (not isinstance(rows[0], dict)
                    or not isinstance(rows[0].get("data"), dict))):
                raise ValueError("Invalid record")
        except (httpx.HTTPError, ValueError) as error:
            counts["memory_errors"] += 1
            logger.error("Memory load failed")
            return CallerMemory(self, None, None)
        return CallerMemory(self, caller_id, rows[0]["data"] if rows else None)

    async def is_reachable(self) -> bool:
        try:
            response = await self._client.get("/callers", params={"select": "id", "limit": 1})
            response.raise_for_status()
        except httpx.HTTPError as error:
            logger.error("Database check failed: %s", error)
            return False
        return True

    async def put(self, caller_id: str, record: dict) -> None:
        row = {
            "id": caller_id,
            "data": record,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        response = await self._client.post(
            "/callers", json=row, headers={"Prefer": "resolution=merge-duplicates"}
        )
        response.raise_for_status()

    async def delete(self, caller_id: str) -> None:
        response = await self._client.delete("/callers", params={"id": f"eq.{caller_id}"})
        response.raise_for_status()


class CallerMemory:
    def __init__(self, store: CallerStore, caller_id: str | None, record: dict | None) -> None:
        self._store = store
        self._id = caller_id
        self.record = record

    async def save(self, record: dict) -> bool:
        if not self._id:
            return False
        try:
            await self._store.put(self._id, record)
        except httpx.HTTPError:
            counts["memory_errors"] += 1
            logger.error("Memory save failed")
            return False
        self.record = record
        return True

    async def forget(self) -> bool:
        if not self._id:
            return False
        try:
            await self._store.delete(self._id)
        except httpx.HTTPError as error:
            counts["memory_errors"] += 1
            logger.error("Memory delete failed")
            return False
        self.record = None
        return True
