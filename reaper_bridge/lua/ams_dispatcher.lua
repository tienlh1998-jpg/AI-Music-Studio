-- ams_dispatcher.lua
-- Validates incoming JSON requests and dispatches allowlisted commands safely.

local state_mod = require("ams_state")
local commands = require("ams_commands")

local M = {}

local function make_response(request_id, ok, data, error_code, error_message)
  return {
    protocol_version = state_mod.PROTOCOL_VERSION,
    request_id = tostring(request_id or "unknown"),
    ok = ok == true,
    status = ok and "ok" or "error",
    data = data or {},
    error_code = error_code,
    error_message = error_message,
    adapter_mode = "reaper_live",
    is_mock = false,
    timestamp = os.date("!%Y-%m-%dT%H:%M:%SZ"),
  }
end

function M.dispatch(state, req)
  if type(req) ~= "table" then
    return make_response("unknown", false, {}, "INVALID_REQUEST", "Request must be a JSON object.")
  end

  local req_id = req.request_id
  if type(req_id) ~= "string" or req_id == "" then
    return make_response("unknown", false, {}, "INVALID_REQUEST_ID", "Missing request_id.")
  end

  if req.protocol_version ~= state_mod.PROTOCOL_VERSION then
    return make_response(
      req_id,
      false,
      {},
      "PROTOCOL_MISMATCH",
      "Expected protocol_version " .. state_mod.PROTOCOL_VERSION
    )
  end

  if not state_mod.record_seen_request(state, req_id) then
    return make_response(req_id, false, {}, "DUPLICATE_REQUEST_ID", "Duplicate request_id rejected.")
  end

  local cmd = req.command
  if type(cmd) ~= "string" or not commands.handlers[cmd] then
    return make_response(req_id, false, {}, "COMMAND_NOT_ALLOWED", "Command not in allowlist: " .. tostring(cmd))
  end

  -- Project identity check (when specified by caller)
  if type(req.project_identity) == "string" and req.project_identity ~= "" then
    local active_id = state_mod.get_project_identity()
    if req.project_identity ~= active_id then
      return make_response(
        req_id,
        false,
        { active_project_identity = active_id },
        "PROJECT_IDENTITY_MISMATCH",
        "Target project_identity does not match active REAPER project."
      )
    end
  end

  local params = type(req.params) == "table" and req.params or {}
  local ok_call, ok_cmd, data, err_code, err_msg = pcall(commands.handlers[cmd], state, params)
  if not ok_call then
    state_mod.log(state, "ERROR", "Unhandled error in command '" .. cmd .. "': " .. tostring(ok_cmd))
    return make_response(req_id, false, {}, "INTERNAL_BRIDGE_ERROR", tostring(ok_cmd))
  end

  if not ok_cmd then
    return make_response(req_id, false, {}, err_code or "COMMAND_FAILED", err_msg or "Command failed.")
  end

  return make_response(req_id, true, data or {}, nil, nil)
end

return M
