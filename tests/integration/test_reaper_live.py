r"""Live REAPER integration tests (explicitly opt-in; requires real REAPER + ams_bridge.lua).

Run ONLY when a real REAPER instance is running with ams_bridge.lua loaded:
  $env:AMS_RUN_REAPER_LIVE="1"
  .\.venv\Scripts\python.exe -m pytest -m reaper_live -v
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from reaper_bridge.transport.file_ipc import FileIPCReaperBridgeClient
from scripts.demo_reaper_e2e import run_demo

LIVE_ENABLED = os.environ.get("AMS_RUN_REAPER_LIVE") == "1"


@pytest.mark.reaper_live
@pytest.mark.skipif(
    not LIVE_ENABLED,
    reason="Live REAPER tests require AMS_RUN_REAPER_LIVE=1 and a real running REAPER with ams_bridge.lua.",
)
def test_live_reaper_e2e_workflow(tmp_path: Path) -> None:
    ipc_dir = Path(os.environ.get("AMS_IPC_DIR", str(Path.cwd() / "ipc_runtime")))
    client = FileIPCReaperBridgeClient(ipc_root=ipc_dir)
    assert client.is_mock is False
    exit_code = run_demo(client, tmp_path)
    assert exit_code == 0
