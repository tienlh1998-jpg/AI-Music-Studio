"""Heartbeat reader and health monitor for the persistent Lua REAPER Bridge."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from reaper_bridge.protocol.models import BridgeHeartbeat
from reaper_bridge.transport.exceptions import BridgeProtocolError, BridgeSecurityError
from reaper_bridge.transport.session import safe_read_json


@dataclass(frozen=True)
class HeartbeatStatus:
    """Measured health of the Lua REAPER Bridge heartbeat."""

    alive: bool
    age_sec: float | None
    heartbeat: BridgeHeartbeat | None
    error: str | None = None


class HeartbeatMonitor:
    """Reads and validates state/heartbeat.json written by ams_bridge.lua."""

    def __init__(self, heartbeat_path: Path, max_age_sec: float = 5.0) -> None:
        self.heartbeat_path = heartbeat_path
        self.max_age_sec = max_age_sec

    def check(self, now_epoch: float | None = None) -> HeartbeatStatus:
        if not self.heartbeat_path.is_file():
            return HeartbeatStatus(
                alive=False,
                age_sec=None,
                heartbeat=None,
                error="Heartbeat file not found. Start ams_bridge.lua inside REAPER.",
            )
        try:
            raw = safe_read_json(self.heartbeat_path)
            hb = BridgeHeartbeat.model_validate(raw)
        except (BridgeProtocolError, BridgeSecurityError, ValidationError) as exc:
            return HeartbeatStatus(
                alive=False,
                age_sec=None,
                heartbeat=None,
                error=f"Invalid heartbeat payload: {exc}",
            )

        now = now_epoch if now_epoch is not None else time.time()
        age = max(0.0, now - hb.updated_at_epoch)
        if age > self.max_age_sec:
            return HeartbeatStatus(
                alive=False,
                age_sec=round(age, 2),
                heartbeat=hb,
                error=f"Bridge heartbeat is stale ({age:.1f}s > {self.max_age_sec:.1f}s).",
            )
        return HeartbeatStatus(alive=True, age_sec=round(age, 2), heartbeat=hb, error=None)
