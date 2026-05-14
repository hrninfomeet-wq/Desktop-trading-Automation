from __future__ import annotations

import os
from datetime import datetime, timezone


class OpenAlgoAdapter:
    def __init__(self):
        self.base_url = os.getenv("OPENALGO_BASE_URL", "")
        self.api_key = os.getenv("OPENALGO_API_KEY", "")

    def status(self) -> dict:
        if not self.base_url or not self.api_key:
            return {
                "status": "disabled",
                "connected": False,
                "reason": "OPENALGO_BASE_URL and OPENALGO_API_KEY are not configured",
                "live_execution_enabled": False,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        return {
            "status": "configured_read_only",
            "connected": False,
            "reason": "Read-only adapter boundary is configured; live calls are not enabled in MVP",
            "live_execution_enabled": False,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def empty_book(self, name: str) -> dict:
        return {"status": self.status()["status"], name: [], "live_execution_enabled": False}


def live_execution_disabled() -> dict:
    return {
        "status": "disabled",
        "message": "Live execution is disabled in the MVP. Use paper mode only.",
    }
