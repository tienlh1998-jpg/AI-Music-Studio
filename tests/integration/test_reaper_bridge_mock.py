"""Mock REAPER Bridge protocol and adapter integration tests (NOT real REAPER)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from reaper_bridge.protocol.models import PROTOCOL_VERSION, BridgeCommandRequest
from reaper_bridge.transport.mock_adapter import MockReaperBridgeClient


@pytest.mark.integration
def test_protocol_rejects_unlisted_commands_and_wrong_version() -> None:
    with pytest.raises(ValidationError):
        BridgeCommandRequest(command="execute_arbitrary_lua", params={"code": "os.execute('calc')"})

    with pytest.raises(ValidationError):
        BridgeCommandRequest(protocol_version="9.9.9", command="ping")


@pytest.mark.integration
def test_mock_bridge_handshake_tracks_bounds_and_undo_redo() -> None:
    client = MockReaperBridgeClient()
    assert client.is_mock is True

    # Must fail cleanly when not connected
    disconnected_resp = client.ping()
    assert disconnected_resp.ok is False
    assert disconnected_resp.error_code == "NOT_CONNECTED"

    assert client.connect() is True
    ping_resp = client.ping()
    assert ping_resp.ok is True
    assert ping_resp.is_mock is True
    assert ping_resp.data["protocol_version"] == PROTOCOL_VERSION

    # Create track, adjust volume and pan
    t_resp = client.create_track("Lead Vocal")
    assert t_resp.ok is True
    assert t_resp.data["track"]["index"] == 0

    vol_ok = client.set_track_volume(0, -3.5)
    assert vol_ok.ok is True
    assert vol_ok.data["track"]["volume_db"] == -3.5

    # Out-of-bounds pan rejected
    pan_bad = client.set_track_pan(0, 2.5)
    assert pan_bad.ok is False
    assert pan_bad.error_code == "INVALID_PARAMS"

    # Undo restores volume to 0.0, Redo re-applies -3.5
    undo_resp = client.undo()
    assert undo_resp.ok is True
    tracks = client.list_tracks().data["tracks"]
    assert tracks[0]["volume_db"] == 0.0

    redo_resp = client.redo()
    assert redo_resp.ok is True
    tracks = client.list_tracks().data["tracks"]
    assert tracks[0]["volume_db"] == -3.5


@pytest.mark.integration
def test_mock_bridge_rejects_expired_and_duplicate_requests() -> None:
    client = MockReaperBridgeClient()
    client.connect()

    expired = BridgeCommandRequest(
        command="ping",
        expires_at=(datetime.now(tz=timezone.utc) - timedelta(seconds=5)).isoformat(),
    )
    resp = client.send_command(expired)
    assert resp.ok is False
    assert resp.error_code == "COMMAND_EXPIRED"

    req = BridgeCommandRequest(command="ping")
    first = client.send_command(req)
    second = client.send_command(req)
    assert first.ok is True
    assert second.ok is False
    assert second.error_code == "DUPLICATE_REQUEST_ID"
