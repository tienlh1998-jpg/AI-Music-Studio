"""Abstract REAPER Bridge client interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from reaper_bridge.protocol.models import BridgeCommandRequest, BridgeCommandResponse


class ReaperBridgeClient(ABC):
    """Capability-based interface for communicating with REAPER (or a mock adapter)."""

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """True if this adapter is a mock/simulator rather than a real REAPER instance."""

    @property
    @abstractmethod
    def adapter_name(self) -> str:
        """Human-readable adapter identifier."""

    @abstractmethod
    def connect(self) -> bool:
        """Establish or verify the bridge connection."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close the bridge connection."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Return True if the bridge is currently connected."""

    @abstractmethod
    def send_command(self, request: BridgeCommandRequest) -> BridgeCommandResponse:
        """Execute a validated protocol command and return a structured response."""

    def execute(
        self,
        command: str,
        params: dict[str, Any] | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        req = BridgeCommandRequest(
            command=command,
            params=params or {},
            project_identity=project_identity,
        )
        return self.send_command(req)

    def ping(self) -> BridgeCommandResponse:
        return self.execute("ping")

    def get_reaper_version(self) -> BridgeCommandResponse:
        return self.execute("get_reaper_version")

    def get_project_info(self) -> BridgeCommandResponse:
        return self.execute("get_project_info")

    def list_tracks(self) -> BridgeCommandResponse:
        return self.execute("list_tracks")

    def create_track(self, name: str) -> BridgeCommandResponse:
        return self.execute("create_track", {"name": name})

    def import_audio(
        self, file_path: str, track_name: str | None = None
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"file_path": file_path}
        if track_name:
            params["track_name"] = track_name
        return self.execute("import_audio", params)

    def set_track_volume(self, track_index: int, volume_db: float) -> BridgeCommandResponse:
        return self.execute(
            "set_track_volume",
            {"track_index": track_index, "volume_db": volume_db},
        )

    def set_track_pan(self, track_index: int, pan: float) -> BridgeCommandResponse:
        return self.execute("set_track_pan", {"track_index": track_index, "pan": pan})

    def undo(self) -> BridgeCommandResponse:
        return self.execute("undo")

    def redo(self) -> BridgeCommandResponse:
        return self.execute("redo")

    def save_project(self) -> BridgeCommandResponse:
        return self.execute("save_project")
