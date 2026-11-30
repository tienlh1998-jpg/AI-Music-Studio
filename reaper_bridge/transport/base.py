"""Abstract REAPER Bridge client interface for both Live File-IPC and Mock adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from threading import Event
from typing import Any

from reaper_bridge.protocol.models import BridgeCommandRequest, BridgeCommandResponse
from reaper_bridge.transport.heartbeat import HeartbeatStatus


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
    def send_command(
        self,
        request: BridgeCommandRequest,
        timeout_sec: float = 10.0,
        cancel_event: Event | None = None,
    ) -> BridgeCommandResponse:
        """Execute a validated protocol command and return a structured response."""

    def get_heartbeat_status(self) -> HeartbeatStatus | None:
        """Return heartbeat health for live adapters, or None for mock."""
        return None

    def get_capabilities(self) -> list[str]:
        """Return currently discovered supported commands."""
        return []

    def get_unsupported_capabilities(self) -> dict[str, str]:
        """Return commands explicitly advertised as unsupported with reasons."""
        return {}

    def execute(
        self,
        command: str,
        params: dict[str, Any] | None = None,
        project_identity: str | None = None,
        timeout_sec: float = 10.0,
        cancel_event: Event | None = None,
    ) -> BridgeCommandResponse:
        req = BridgeCommandRequest(
            command=command,
            params=params or {},
            project_identity=project_identity,
        )
        return self.send_command(req, timeout_sec=timeout_sec, cancel_event=cancel_event)

    # Group A — Connection & Discovery
    def ping(self) -> BridgeCommandResponse:
        return self.execute("ping")

    def get_reaper_version(self) -> BridgeCommandResponse:
        return self.execute("get_reaper_version")

    def get_project_info(self) -> BridgeCommandResponse:
        return self.execute("get_project_info")

    def list_tracks(self) -> BridgeCommandResponse:
        return self.execute("list_tracks")

    def get_transport_state(self) -> BridgeCommandResponse:
        return self.execute("get_transport_state")

    # Group B — Track & Media Management
    def create_track(
        self, name: str, project_identity: str | None = None
    ) -> BridgeCommandResponse:
        return self.execute("create_track", {"name": name}, project_identity=project_identity)

    def rename_track(
        self,
        name: str,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"name": name}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("rename_track", params, project_identity=project_identity)

    def import_audio(
        self,
        file_path: str,
        track_name: str | None = None,
        position_sec: float = 0.0,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"file_path": file_path, "position_sec": position_sec}
        if track_name:
            params["track_name"] = track_name
        return self.execute("import_audio", params, project_identity=project_identity)

    def import_stems(
        self,
        stems: list[dict[str, Any]],
        align_to_sec: float = 0.0,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        return self.execute(
            "import_stems",
            {"stems": stems, "align_to_sec": align_to_sec},
            project_identity=project_identity,
        )

    # Group C — Mixer Control
    def set_track_volume(
        self,
        track_index: int | None = None,
        volume_db: float = 0.0,
        track_guid: str | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"volume_db": volume_db}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("set_track_volume", params, project_identity=project_identity)

    def set_track_pan(
        self,
        track_index: int | None = None,
        pan: float = 0.0,
        track_guid: str | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"pan": pan}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("set_track_pan", params, project_identity=project_identity)

    def set_track_mute(
        self,
        muted: bool,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"muted": muted}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("set_track_mute", params, project_identity=project_identity)

    def set_track_solo(
        self,
        solo: bool,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"solo": solo}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("set_track_solo", params, project_identity=project_identity)

    # Group D — Transport
    def play(self) -> BridgeCommandResponse:
        return self.execute("play")

    def pause(self) -> BridgeCommandResponse:
        return self.execute("pause")

    def stop(self) -> BridgeCommandResponse:
        return self.execute("stop")

    # Group E — Project Management
    def save_project(
        self, project_path: str | None = None, project_identity: str | None = None
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {}
        if project_path:
            params["project_path"] = project_path
        return self.execute("save_project", params, project_identity=project_identity)

    def undo(self, project_identity: str | None = None) -> BridgeCommandResponse:
        return self.execute("undo", project_identity=project_identity)

    def redo(self, project_identity: str | None = None) -> BridgeCommandResponse:
        return self.execute("redo", project_identity=project_identity)

    def set_project_tempo(
        self, tempo_bpm: float, project_identity: str | None = None
    ) -> BridgeCommandResponse:
        return self.execute(
            "set_project_tempo", {"tempo_bpm": tempo_bpm}, project_identity=project_identity
        )

    # Group F — FX Foundation
    def list_track_fx(
        self,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("list_track_fx", params, project_identity=project_identity)

    def add_track_fx(
        self,
        fx_name: str,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"fx_name": fx_name}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("add_track_fx", params, project_identity=project_identity)

    def get_fx_parameters(
        self,
        fx_index: int,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {"fx_index": fx_index}
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("get_fx_parameters", params, project_identity=project_identity)

    def set_fx_parameter(
        self,
        fx_index: int,
        param_index: int,
        value: float,
        track_guid: str | None = None,
        track_index: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {
            "fx_index": fx_index,
            "param_index": param_index,
            "value": value,
        }
        if track_guid is not None:
            params["track_guid"] = track_guid
        elif track_index is not None:
            params["track_index"] = track_index
        return self.execute("set_fx_parameter", params, project_identity=project_identity)

    # Group G — Render Foundation
    def configure_render(
        self,
        output_path: str | None = None,
        sample_rate: int | None = None,
        project_identity: str | None = None,
    ) -> BridgeCommandResponse:
        params: dict[str, Any] = {}
        if output_path is not None:
            params["output_path"] = output_path
        if sample_rate is not None:
            params["sample_rate"] = sample_rate
        return self.execute("configure_render", params, project_identity=project_identity)

    def render_project(
        self, project_identity: str | None = None, timeout_sec: float = 60.0
    ) -> BridgeCommandResponse:
        return self.execute(
            "render_project",
            project_identity=project_identity,
            timeout_sec=timeout_sec,
        )
