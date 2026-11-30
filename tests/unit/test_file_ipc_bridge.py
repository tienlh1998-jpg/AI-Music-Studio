"""Unit tests for Phase 2 File-IPC reliability, security, heartbeat, and edge cases."""

from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from pydantic import ValidationError

from reaper_bridge.protocol.models import (
    PROTOCOL_VERSION,
    BridgeCommandRequest,
    BridgeCommandResponse,
    ProtocolValidationError,
    validate_command_params,
)
from reaper_bridge.transport.file_ipc import FileIPCReaperBridgeClient
from reaper_bridge.transport.session import atomic_write_json, safe_read_json


def _write_heartbeat(
    client: FileIPCReaperBridgeClient,
    instance_id: str = "lua-test-1",
    age_sec: float = 0.0,
    protocol_version: str = PROTOCOL_VERSION,
    unsupported: dict[str, str] | None = None,
) -> None:
    hb = {
        "protocol_version": protocol_version,
        "bridge_version": "0.2.0",
        "bridge_instance_id": instance_id,
        "reaper_version": "7.25/x64",
        "project_identity": "TEST-RPP",
        "project_name": "test.rpp",
        "track_count": 0,
        "capabilities": ["ping", "get_reaper_version", "create_track", "import_audio"],
        "unsupported_capabilities": unsupported or {},
        "updated_at_epoch": time.time() - age_sec,
    }
    atomic_write_json(client.session.heartbeat_path, hb)


def _start_responder(
    client: FileIPCReaperBridgeClient,
    handler: object,
    stop_event: threading.Event,
) -> threading.Thread:
    def _loop() -> None:
        while not stop_event.is_set():
            for req_file in list(client.session.requests_dir.glob("*.json")):
                proc = client.session.processing_dir / req_file.name
                try:
                    req_file.replace(proc)
                except OSError:
                    continue
                raw = json.loads(proc.read_text(encoding="utf-8"))
                resp_payload = handler(raw)  # type: ignore[operator]
                if resp_payload is not None:
                    resp_path = client.session.responses_dir / f"{raw['request_id']}.json"
                    if isinstance(resp_payload, str):
                        resp_path.write_text(resp_payload, encoding="utf-8")
                    else:
                        atomic_write_json(resp_path, resp_payload)
                proc.unlink(missing_ok=True)
            time.sleep(0.01)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    return t


@pytest.mark.unit
def test_file_ipc_handshake_unicode_path_and_restart_detection(tmp_path: Path) -> None:
    client = FileIPCReaperBridgeClient(tmp_path / "ipc", poll_interval_sec=0.01)
    assert client.is_mock is False

    # Fails cleanly when heartbeat missing (never silently falls back to Mock)
    assert client.connect() is False
    assert client.is_connected() is False

    # Fails cleanly when heartbeat is stale
    _write_heartbeat(client, age_sec=15.0)
    assert client.connect() is False

    # Live handshake succeeds with fresh heartbeat + responder
    _write_heartbeat(client, instance_id="lua-inst-A")
    stop = threading.Event()

    def _responder(req: dict[str, object]) -> dict[str, object]:
        return BridgeCommandResponse(
            request_id=str(req["request_id"]),
            ok=True,
            status="ok",
            data={"pong": True, "reaper_version": "7.25/x64", "echo": req["params"]},
            adapter_mode="reaper_live",
            is_mock=False,
        ).model_dump()

    t = _start_responder(client, _responder, stop)
    try:
        assert client.connect() is True
        assert client.is_connected() is True
        assert client.reaper_version == "7.25/x64"

        # Unicode / Vietnamese path with spaces
        vn_path = r"D:\Âm nhạc\Suno AI\Bài hát tiếng Việt 01.wav"
        resp = client.import_audio(vn_path, track_name="Giọng hát chính")
        assert resp.ok is True
        assert resp.is_mock is False
        assert resp.data["echo"]["file_path"] == vn_path

        # Simulate REAPER restart (bridge_instance_id changes)
        _write_heartbeat(client, instance_id="lua-inst-B")
        assert client.is_connected() is False
    finally:
        stop.set()
        t.join(timeout=2)


@pytest.mark.unit
def test_file_ipc_timeout_and_unknown_execution_state(tmp_path: Path) -> None:
    client = FileIPCReaperBridgeClient(tmp_path / "ipc", poll_interval_sec=0.01)
    _write_heartbeat(client)
    client._connected = True  # Bypass handshake to test timeout directly

    # 1. Clean timeout when Lua never picked up the request
    resp_timeout = client.execute("list_tracks", timeout_sec=0.1)
    assert resp_timeout.ok is False
    assert resp_timeout.error_code == "COMMAND_TIMEOUT"
    assert list(client.session.requests_dir.glob("*.json")) == []

    # 2. Mutating command picked up into processing/ but never responds -> UNKNOWN_EXECUTION_STATE
    req = BridgeCommandRequest(command="create_track", params={"name": "Vocal"})

    def _claim_without_reply() -> None:
        deadline = time.monotonic() + 2.0
        req_file = client.session.request_path(req.request_id)
        proc_file = client.session.processing_path(req.request_id)
        while time.monotonic() < deadline:
            if req_file.is_file():
                req_file.replace(proc_file)
                return
            time.sleep(0.005)

    claimer = threading.Thread(target=_claim_without_reply, daemon=True)
    claimer.start()
    resp_uncertain = client.send_command(req, timeout_sec=0.15)
    claimer.join(timeout=2)
    assert resp_uncertain.ok is False
    assert resp_uncertain.error_code == "UNKNOWN_EXECUTION_STATE"


@pytest.mark.unit
def test_file_ipc_malformed_json_protocol_mismatch_and_cancellation(tmp_path: Path) -> None:
    client = FileIPCReaperBridgeClient(tmp_path / "ipc", poll_interval_sec=0.01)
    _write_heartbeat(
        client,
        unsupported={"render_project": "Render disabled in test capability profile"},
    )
    client._connected = True
    client._unsupported_capabilities = {"render_project": "Render disabled in test"}

    # Unsupported capability blocked before writing request
    unsup = client.render_project()
    assert unsup.ok is False
    assert unsup.error_code == "UNSUPPORTED_CAPABILITY"

    # Cancellation returns WAIT_CANCELLED
    cancel_evt = threading.Event()
    cancel_evt.set()
    cancelled = client.execute("list_tracks", cancel_event=cancel_evt)
    assert cancelled.ok is False
    assert cancelled.error_code == "WAIT_CANCELLED"

    # Malformed response JSON is quarantined
    stop = threading.Event()
    t = _start_responder(client, lambda _req: "{NOT_VALID_JSON", stop)
    try:
        bad = client.execute("list_tracks", timeout_sec=1.0)
        assert bad.ok is False
        assert bad.error_code == "MALFORMED_RESPONSE"
        assert len(list(client.session.quarantine_dir.glob("*.json"))) == 1
    finally:
        stop.set()
        t.join(timeout=2)


@pytest.mark.unit
def test_protocol_security_path_traversal_and_bounds() -> None:
    with pytest.raises(ProtocolValidationError, match="traversal"):
        validate_command_params("import_audio", {"file_path": r"..\..\Windows\System32\cmd.exe"})

    with pytest.raises(ProtocolValidationError, match="null byte"):
        validate_command_params("import_audio", {"file_path": "song.wav\x00.exe"})

    with pytest.raises(ValidationError):
        BridgeCommandRequest(request_id="../escape", command="ping")

    expired = BridgeCommandRequest(
        command="ping",
        expires_at=(datetime.now(tz=timezone.utc) - timedelta(seconds=1)).isoformat(),
    )
    assert expired.is_expired() is True


@pytest.mark.unit
def test_atomic_write_and_safe_read_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "sample.json"
    atomic_write_json(target, {"hello": "Xin chào Tiếng Việt", "value": 42})
    loaded = safe_read_json(target)
    assert loaded["hello"] == "Xin chào Tiếng Việt"
    assert loaded["value"] == 42
