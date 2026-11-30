-- ams_state.lua
-- Bridge configuration, atomic file IPC helpers, heartbeat, quarantine, and logging.

local json = require("ams_json")

local M = {}

M.PROTOCOL_VERSION = "1.0.0"
M.BRIDGE_VERSION = "0.2.0"
M.MAX_REQUEST_BYTES = 1048576

local function sep()
  if package.config:sub(1, 1) == "\\" then
    return "\\"
  end
  return "/"
end

function M.join_path(a, b)
  local s = sep()
  if a:sub(-1) == "\\" or a:sub(-1) == "/" then
    return a .. b
  end
  return a .. s .. b
end

function M.ensure_dir(path)
  if reaper and reaper.RecursiveCreateDirectory then
    reaper.RecursiveCreateDirectory(path, 0)
  end
end

function M.init(script_dir)
  local state = {
    script_dir = script_dir,
    bridge_instance_id = string.format("lua-%d-%d", os.time(), math.random(100000, 999999)),
    seen_request_ids = {},
    seen_order = {},
    max_seen = 1000,
    bridge_dir = nil,
    verbose_console = false,
  }

  -- Read optional ams_bridge_config.json next to ams_bridge.lua
  local cfg_path = M.join_path(script_dir, "ams_bridge_config.json")
  local f = io.open(cfg_path, "rb")
  if f then
    local raw = f:read("*a")
    f:close()
    local ok, parsed = pcall(json.decode, raw)
    if ok and type(parsed) == "table" and type(parsed.ipc_directory) == "string" and parsed.ipc_directory ~= "" then
      state.bridge_dir = M.join_path(parsed.ipc_directory, "bridge")
      if parsed.verbose_console == true then
        state.verbose_console = true
      end
    end
  end

  if not state.bridge_dir then
    local local_app = os.getenv("LOCALAPPDATA") or os.getenv("HOME") or script_dir
    state.bridge_dir = M.join_path(M.join_path(M.join_path(local_app, "AI-Music-Studio"), "ipc_runtime"), "bridge")
  end

  state.requests_dir = M.join_path(state.bridge_dir, "requests")
  state.processing_dir = M.join_path(state.bridge_dir, "processing")
  state.responses_dir = M.join_path(state.bridge_dir, "responses")
  state.quarantine_dir = M.join_path(state.bridge_dir, "quarantine")
  state.state_dir = M.join_path(state.bridge_dir, "state")
  state.logs_dir = M.join_path(state.bridge_dir, "logs")
  state.heartbeat_path = M.join_path(state.state_dir, "heartbeat.json")
  state.log_path = M.join_path(state.logs_dir, "lua_bridge.log")

  M.ensure_dir(state.requests_dir)
  M.ensure_dir(state.processing_dir)
  M.ensure_dir(state.responses_dir)
  M.ensure_dir(state.quarantine_dir)
  M.ensure_dir(state.state_dir)
  M.ensure_dir(state.logs_dir)

  return state
end

function M.log(state, level, msg)
  local line = string.format("[%s] [%s] %s\n", os.date("!%Y-%m-%dT%H:%M:%SZ"), level, tostring(msg))
  local f = io.open(state.log_path, "ab")
  if f then
    f:write(line)
    f:close()
  end
  if state.verbose_console and reaper and reaper.ShowConsoleMsg then
    reaper.ShowConsoleMsg("[AI Music Studio] " .. line)
  end
end

function M.atomic_write_json(target_path, tbl)
  local encoded = json.encode(tbl)
  local tmp_path = target_path .. "." .. tostring(math.random(10000, 99999)) .. ".tmp"
  local f, err = io.open(tmp_path, "wb")
  if not f then
    return false, "Failed to open tmp file: " .. tostring(err)
  end
  f:write(encoded)
  f:flush()
  f:close()

  -- On Windows, os.rename fails if target exists; remove target first then rename.
  os.remove(target_path)
  local ok, rename_err = os.rename(tmp_path, target_path)
  if not ok then
    os.remove(tmp_path)
    return false, "Atomic rename failed: " .. tostring(rename_err)
  end
  return true, nil
end

function M.read_file_bounded(file_path, max_bytes)
  local f, err = io.open(file_path, "rb")
  if not f then
    return nil, "Cannot open file: " .. tostring(err)
  end
  local size = f:seek("end")
  if size and size > (max_bytes or M.MAX_REQUEST_BYTES) then
    f:close()
    return nil, "File exceeds maximum allowed IPC size"
  end
  f:seek("set", 0)
  local content = f:read("*a")
  f:close()
  return content, nil
end

function M.move_file(src_path, dst_path)
  os.remove(dst_path)
  local ok = os.rename(src_path, dst_path)
  return ok == true
end

function M.quarantine(state, src_path, filename, reason)
  local dst = M.join_path(state.quarantine_dir, tostring(os.time()) .. "_" .. filename)
  M.move_file(src_path, dst)
  local rf = io.open(dst .. ".reason.txt", "wb")
  if rf then
    rf:write(tostring(reason))
    rf:close()
  end
  M.log(state, "WARNING", "Quarantined " .. filename .. ": " .. tostring(reason))
end

function M.record_seen_request(state, request_id)
  if state.seen_request_ids[request_id] then
    return false
  end
  state.seen_request_ids[request_id] = true
  state.seen_order[#state.seen_order + 1] = request_id
  if #state.seen_order > state.max_seen then
    local oldest = table.remove(state.seen_order, 1)
    state.seen_request_ids[oldest] = nil
  end
  return true
end

function M.get_project_identity()
  if not reaper then
    return "UNKNOWN"
  end
  local proj, proj_fn = reaper.EnumProjects(-1)
  if proj_fn and proj_fn ~= "" then
    return proj_fn
  end
  return tostring(proj or "DEFAULT_PROJECT")
end

function M.write_heartbeat(state, capabilities, unsupported_capabilities)
  local reaper_ver = reaper and reaper.GetAppVersion() or "UNKNOWN"
  local _, proj_fn = reaper.EnumProjects(-1)
  local proj_name = (proj_fn and proj_fn ~= "") and proj_fn or "(Unsaved Project)"
  local track_count = reaper and reaper.CountTracks(0) or 0

  local hb = {
    protocol_version = M.PROTOCOL_VERSION,
    bridge_version = M.BRIDGE_VERSION,
    bridge_instance_id = state.bridge_instance_id,
    reaper_version = reaper_ver,
    project_identity = M.get_project_identity(),
    project_name = proj_name,
    track_count = track_count,
    capabilities = capabilities,
    unsupported_capabilities = unsupported_capabilities,
    updated_at_epoch = os.time(),
  }
  M.atomic_write_json(state.heartbeat_path, hb)
end

return M
