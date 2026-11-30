-- ams_bridge.lua
-- Persistent REAPER ReaScript Bridge for AI Music Studio (Phase 2).
-- Load via REAPER -> Actions -> Show action list -> New action -> Load ReaScript...
-- Uses reaper.defer() with bounded polling and reaper.atexit() for clean shutdown.

local info = debug.getinfo(1, "S")
local script_path = info.source:match("^@?(.*)$")
local script_dir = script_path:match("^(.*)[\\/][^\\/]+$") or "."

-- Add script directory to Lua package.path so sibling modules load cleanly.
package.path = script_dir .. "/?.lua;" .. script_dir .. "\\?.lua;" .. package.path

local json = require("ams_json")
local state_mod = require("ams_state")
local commands = require("ams_commands")
local dispatcher = require("ams_dispatcher")

local state = state_mod.init(script_dir)
local EXT_SECTION = "AI_MUSIC_STUDIO_BRIDGE"
local EXT_KEY = "active_instance_id"
reaper.SetExtState(EXT_SECTION, EXT_KEY, state.bridge_instance_id, false)

local POLL_INTERVAL_SEC = 0.05
local HEARTBEAT_INTERVAL_SEC = 1.0
local MAX_REQUESTS_PER_TICK = 4

local last_poll = 0.0
local last_heartbeat = 0.0

local function list_request_files()
  local files = {}
  local idx = 0
  while true do
    local fname = reaper.EnumerateFiles(state.requests_dir, idx)
    if not fname then
      break
    end
    if fname:match("%.json$") and not fname:match("^%.") then
      files[#files + 1] = fname
    end
    idx = idx + 1
  end
  table.sort(files)
  return files
end

local function process_one_request(fname)
  local src_path = state_mod.join_path(state.requests_dir, fname)
  local proc_path = state_mod.join_path(state.processing_dir, fname)

  -- Move to processing/ before executing so Python knows REAPER claimed it
  if not state_mod.move_file(src_path, proc_path) then
    return
  end

  local raw, read_err = state_mod.read_file_bounded(proc_path, state_mod.MAX_REQUEST_BYTES)
  if not raw then
    state_mod.quarantine(state, proc_path, fname, read_err or "read_failed")
    return
  end

  local ok_json, req = pcall(json.decode, raw)
  if not ok_json or type(req) ~= "table" then
    state_mod.quarantine(state, proc_path, fname, "malformed_json: " .. tostring(req))
    return
  end

  local response = dispatcher.dispatch(state, req)
  local resp_name = (type(req.request_id) == "string" and req.request_id ~= "")
    and (req.request_id .. ".json")
    or fname
  local resp_path = state_mod.join_path(state.responses_dir, resp_name)

  local ok_write, write_err = state_mod.atomic_write_json(resp_path, response)
  if not ok_write then
    state_mod.log(state, "ERROR", "Failed to write response " .. resp_name .. ": " .. tostring(write_err))
  end

  os.remove(proc_path)
end

local function main_loop()
  -- Single-instance guard: exit cleanly if a newer bridge instance took over.
  if reaper.GetExtState(EXT_SECTION, EXT_KEY) ~= state.bridge_instance_id then
    state_mod.log(state, "INFO", "Superseded by newer bridge instance; exiting cleanly.")
    return
  end

  local now = reaper.time_precise()

  if (now - last_heartbeat) >= HEARTBEAT_INTERVAL_SEC then
    state_mod.write_heartbeat(state, commands.SUPPORTED_CAPABILITIES, commands.UNSUPPORTED_CAPABILITIES)
    last_heartbeat = now
  end

  if (now - last_poll) >= POLL_INTERVAL_SEC then
    local files = list_request_files()
    local limit = math.min(#files, MAX_REQUESTS_PER_TICK)
    for i = 1, limit do
      process_one_request(files[i])
    end
    last_poll = now
  end

  reaper.defer(main_loop)
end

local function on_exit()
  if reaper.GetExtState(EXT_SECTION, EXT_KEY) == state.bridge_instance_id then
    os.remove(state.heartbeat_path)
  end
  state_mod.log(state, "INFO", "AI Music Studio Lua Bridge stopped cleanly.")
end

state_mod.log(state, "INFO", "AI Music Studio Lua Bridge started (v" .. state_mod.BRIDGE_VERSION .. ", IPC=" .. state.bridge_dir .. ")")
state_mod.write_heartbeat(state, commands.SUPPORTED_CAPABILITIES, commands.UNSUPPORTED_CAPABILITIES)
reaper.atexit(on_exit)
reaper.defer(main_loop)
