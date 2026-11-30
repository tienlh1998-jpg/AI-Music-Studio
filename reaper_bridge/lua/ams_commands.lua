-- ams_commands.lua
-- Implements allowlisted REAPER Bridge commands (Groups A-G) using official ReaScript APIs.

local json = require("ams_json")
local state_mod = require("ams_state")

local M = {}

M.SUPPORTED_CAPABILITIES = {
  "ping",
  "get_reaper_version",
  "get_project_info",
  "list_tracks",
  "get_transport_state",
  "create_track",
  "rename_track",
  "import_audio",
  "import_stems",
  "set_track_volume",
  "set_track_pan",
  "set_track_mute",
  "set_track_solo",
  "play",
  "pause",
  "stop",
  "save_project",
  "undo",
  "redo",
  "set_project_tempo",
  "list_track_fx",
  "add_track_fx",
  "get_fx_parameters",
  "set_fx_parameter",
  "configure_render",
  "render_project",
}

M.UNSUPPORTED_CAPABILITIES = {}

local function db_to_linear(db)
  if db <= -150.0 then
    return 0.0
  end
  return 10.0 ^ (db / 20.0)
end

local function linear_to_db(val)
  if not val or val <= 1e-8 then
    return -150.0
  end
  return 20.0 * (math.log(val) / math.log(10.0))
end

local function serialize_track(track, index)
  local _, name = reaper.GetSetMediaTrackInfo_String(track, "P_NAME", "", false)
  local guid = reaper.GetTrackGUID(track)
  local vol = reaper.GetMediaTrackInfo_Value(track, "D_VOL")
  local pan = reaper.GetMediaTrackInfo_Value(track, "D_PAN")
  local mute = reaper.GetMediaTrackInfo_Value(track, "B_MUTE") == 1
  local solo = reaper.GetMediaTrackInfo_Value(track, "I_SOLO") > 0
  local item_count = reaper.CountTrackMediaItems(track)
  local fx_count = reaper.TrackFX_GetCount(track)

  local items = json.empty_array()
  for i = 0, item_count - 1 do
    local item = reaper.GetTrackMediaItem(track, i)
    local pos = reaper.GetMediaItemInfo_Value(item, "D_POSITION")
    local len = reaper.GetMediaItemInfo_Value(item, "D_LENGTH")
    items[#items + 1] = {
      index = i,
      position_sec = pos,
      length_sec = len,
    }
  end

  return {
    index = index,
    guid = guid,
    name = name,
    volume_db = math.floor(linear_to_db(vol) * 1000 + 0.5) / 1000,
    pan = math.floor(pan * 10000 + 0.5) / 10000,
    mute = mute,
    solo = solo,
    item_count = item_count,
    items = items,
    fx_count = fx_count,
  }
end

local function resolve_track(params)
  local count = reaper.CountTracks(0)
  if type(params.track_guid) == "string" and params.track_guid ~= "" then
    for i = 0, count - 1 do
      local tr = reaper.GetTrack(0, i)
      if tr and reaper.GetTrackGUID(tr) == params.track_guid then
        return tr, i
      end
    end
    return nil, nil, "TRACK_NOT_FOUND", "Track GUID not found in active project: " .. params.track_guid
  end

  if type(params.track_index) == "number" then
    local idx = math.floor(params.track_index)
    if idx >= 0 and idx < count then
      return reaper.GetTrack(0, idx), idx
    end
    return nil, nil, "TRACK_OUT_OF_RANGE", "Track index out of range: " .. tostring(idx)
  end

  return nil, nil, "INVALID_PARAMS", "Either track_guid or track_index is required."
end

local function with_undo_block(desc, fn)
  reaper.Undo_BeginBlock()
  reaper.PreventUIRefresh(1)
  local ok, res_or_err, err_code = pcall(fn)
  reaper.PreventUIRefresh(-1)
  reaper.UpdateArrange()
  reaper.Undo_EndBlock(desc, -1)
  if not ok then
    return false, nil, "REAPER_API_ERROR", tostring(res_or_err)
  end
  if err_code then
    return false, nil, err_code, tostring(res_or_err)
  end
  return true, res_or_err, nil, nil
end

local function get_transport_name()
  local st = reaper.GetPlayState()
  if (st & 2) == 2 then
    return "paused"
  elseif (st & 1) == 1 then
    return "playing"
  end
  return "stopped"
end

local function select_only_track(track)
  local count = reaper.CountTracks(0)
  for i = 0, count - 1 do
    local tr = reaper.GetTrack(0, i)
    reaper.SetTrackSelected(tr, tr == track)
  end
end

local handlers = {}

-- GROUP A — CONNECTION & DISCOVERY
function handlers.ping(state, _params)
  return true, {
    pong = true,
    protocol_version = state_mod.PROTOCOL_VERSION,
    bridge_version = state_mod.BRIDGE_VERSION,
    bridge_instance_id = state.bridge_instance_id,
    reaper_version = reaper.GetAppVersion(),
    project_identity = state_mod.get_project_identity(),
    capabilities = M.SUPPORTED_CAPABILITIES,
    unsupported_capabilities = M.UNSUPPORTED_CAPABILITIES,
  }
end

function handlers.get_reaper_version(_state, _params)
  return true, {
    reaper_version = reaper.GetAppVersion(),
    os = reaper.GetOS(),
  }
end

function handlers.get_project_info(_state, _params)
  local _, proj_fn = reaper.EnumProjects(-1)
  local tempo = reaper.Master_GetTempo()
  return true, {
    project_identity = state_mod.get_project_identity(),
    project_path = proj_fn or "",
    project_name = (proj_fn and proj_fn ~= "") and proj_fn or "(Unsaved Project)",
    tempo_bpm = tempo,
    track_count = reaper.CountTracks(0),
    dirty = reaper.IsProjectDirty(0) == 1,
    transport_state = get_transport_name(),
  }
end

function handlers.list_tracks(_state, _params)
  local count = reaper.CountTracks(0)
  local tracks = json.empty_array()
  for i = 0, count - 1 do
    local tr = reaper.GetTrack(0, i)
    if tr then
      tracks[#tracks + 1] = serialize_track(tr, i)
    end
  end
  return true, {
    project_identity = state_mod.get_project_identity(),
    tracks = tracks,
    count = #tracks,
  }
end

function handlers.get_transport_state(_state, _params)
  return true, {
    transport_state = get_transport_name(),
    play_position_sec = reaper.GetPlayPosition(),
    cursor_position_sec = reaper.GetCursorPosition(),
  }
end

-- GROUP B — TRACK & MEDIA MANAGEMENT
function handlers.create_track(_state, params)
  local name = type(params.name) == "string" and params.name or ""
  return with_undo_block("AI Music Studio: Create Track", function()
    local idx = reaper.CountTracks(0)
    reaper.InsertTrackAtIndex(idx, true)
    local tr = reaper.GetTrack(0, idx)
    if name ~= "" then
      reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
    end
    return { track = serialize_track(tr, idx) }
  end)
end

function handlers.rename_track(_state, params)
  local tr, idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local name = params.name
  return with_undo_block("AI Music Studio: Rename Track", function()
    reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
    return { track = serialize_track(tr, idx) }
  end)
end

local function insert_audio_item_on_track(tr, file_path, pos)
  local src = reaper.PCM_Source_CreateFromFile(file_path)
  if not src then
    return nil, "PCM_Source_CreateFromFile failed for: " .. tostring(file_path)
  end
  local src_len, is_qn = reaper.GetMediaSourceLength(src)
  if is_qn then
    src_len = reaper.TimeMap2_QNToTime(0, src_len)
  end
  local item = reaper.AddMediaItemToTrack(tr)
  if not item then
    reaper.PCM_Source_Destroy(src)
    return nil, "AddMediaItemToTrack failed"
  end
  local take = reaper.AddTakeToMediaItem(item)
  if not take then
    return nil, "AddTakeToMediaItem failed"
  end
  reaper.SetMediaItemTake_Source(take, src)
  reaper.SetMediaItemInfo_Value(item, "D_POSITION", pos)
  if src_len and src_len > 0 then
    reaper.SetMediaItemInfo_Value(item, "D_LENGTH", src_len)
  end
  reaper.UpdateItemInProject(item)
  return item, nil
end

function handlers.import_audio(_state, params)
  local file_path = params.file_path
  local pos = tonumber(params.position_sec) or 0.0
  local track_name = params.track_name

  if reaper.file_exists and not reaper.file_exists(file_path) then
    return false, nil, "FILE_NOT_FOUND", "Audio file does not exist: " .. tostring(file_path)
  end

  return with_undo_block("AI Music Studio: Import Audio", function()
    local idx = reaper.CountTracks(0)
    reaper.InsertTrackAtIndex(idx, true)
    local tr = reaper.GetTrack(0, idx)
    if type(track_name) == "string" and track_name ~= "" then
      reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", track_name, true)
    end
    local item, err = insert_audio_item_on_track(tr, file_path, pos)
    if not item then
      return err or ("Failed to insert media file: " .. tostring(file_path)), "IMPORT_AUDIO_FAILED"
    end
    return { track = serialize_track(tr, idx) }
  end)
end

function handlers.import_stems(_state, params)
  local stems = params.stems
  local align_pos = tonumber(params.align_to_sec) or 0.0
  if type(stems) ~= "table" or #stems == 0 then
    return false, nil, "INVALID_PARAMS", "stems must be a non-empty array"
  end
  for _, stem in ipairs(stems) do
    if reaper.file_exists and not reaper.file_exists(stem.file_path) then
      return false, nil, "FILE_NOT_FOUND", "Stem file does not exist: " .. tostring(stem.file_path)
    end
  end

  return with_undo_block("AI Music Studio: Import Stems", function()
    local created = json.empty_array()
    for _, stem in ipairs(stems) do
      local idx = reaper.CountTracks(0)
      reaper.InsertTrackAtIndex(idx, true)
      local tr = reaper.GetTrack(0, idx)
      if type(stem.track_name) == "string" and stem.track_name ~= "" then
        reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", stem.track_name, true)
      end
      local item, err = insert_audio_item_on_track(tr, stem.file_path, align_pos)
      if not item then
        return err or ("Failed to insert stem: " .. tostring(stem.file_path)), "IMPORT_STEM_FAILED"
      end
      created[#created + 1] = serialize_track(tr, idx)
    end
    return { tracks = created, count = #created, aligned_to_sec = align_pos }
  end)
end

-- GROUP C — MIXER CONTROL
function handlers.set_track_volume(_state, params)
  local tr, idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local vol_db = tonumber(params.volume_db)
  if not vol_db or vol_db < -150.0 or vol_db > 24.0 then
    return false, nil, "INVALID_PARAMS", "volume_db out of bounds [-150, 24]"
  end
  return with_undo_block("AI Music Studio: Set Track Volume", function()
    reaper.SetMediaTrackInfo_Value(tr, "D_VOL", db_to_linear(vol_db))
    return { track = serialize_track(tr, idx) }
  end)
end

function handlers.set_track_pan(_state, params)
  local tr, idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local pan = tonumber(params.pan)
  if not pan or pan < -1.0 or pan > 1.0 then
    return false, nil, "INVALID_PARAMS", "pan out of bounds [-1.0, 1.0]"
  end
  return with_undo_block("AI Music Studio: Set Track Pan", function()
    reaper.SetMediaTrackInfo_Value(tr, "D_PAN", pan)
    return { track = serialize_track(tr, idx) }
  end)
end

function handlers.set_track_mute(_state, params)
  local tr, idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local muted = params.muted and 1 or 0
  return with_undo_block("AI Music Studio: Set Track Mute", function()
    reaper.SetMediaTrackInfo_Value(tr, "B_MUTE", muted)
    return { track = serialize_track(tr, idx) }
  end)
end

function handlers.set_track_solo(_state, params)
  local tr, idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local solo = params.solo and 1 or 0
  return with_undo_block("AI Music Studio: Set Track Solo", function()
    reaper.SetMediaTrackInfo_Value(tr, "I_SOLO", solo)
    return { track = serialize_track(tr, idx) }
  end)
end

-- GROUP D — TRANSPORT
function handlers.play(_state, _params)
  reaper.OnPlayButton()
  return true, { transport_state = get_transport_name() }
end

function handlers.pause(_state, _params)
  reaper.OnPauseButton()
  return true, { transport_state = get_transport_name() }
end

function handlers.stop(_state, _params)
  reaper.OnStopButton()
  return true, { transport_state = get_transport_name() }
end

-- GROUP E — PROJECT MANAGEMENT
function handlers.save_project(_state, params)
  if type(params.project_path) == "string" and params.project_path ~= "" then
    reaper.Main_SaveProjectEx(0, params.project_path, 0)
  else
    reaper.Main_SaveProject(0, false)
  end
  local _, proj_fn = reaper.EnumProjects(-1)
  return true, {
    saved = true,
    project_path = proj_fn or "",
    dirty = reaper.IsProjectDirty(0) == 1,
  }
end

function handlers.undo(_state, _params)
  local ok = reaper.Undo_DoUndo2(0)
  if ok == 0 then
    return false, nil, "NOTHING_TO_UNDO", "REAPER undo stack is empty."
  end
  return true, { undone = true }
end

function handlers.redo(_state, _params)
  local ok = reaper.Undo_DoRedo2(0)
  if ok == 0 then
    return false, nil, "NOTHING_TO_REDO", "REAPER redo stack is empty."
  end
  return true, { redone = true }
end

function handlers.set_project_tempo(_state, params)
  local bpm = tonumber(params.tempo_bpm)
  if not bpm or bpm < 20.0 or bpm > 300.0 then
    return false, nil, "INVALID_PARAMS", "tempo_bpm must be between 20 and 300."
  end
  return with_undo_block("AI Music Studio: Set Project Tempo", function()
    reaper.SetCurrentBPM(0, bpm, true)
    return { tempo_bpm = reaper.Master_GetTempo() }
  end)
end

-- GROUP F — FX FOUNDATION
function handlers.list_track_fx(_state, params)
  local tr, _idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local count = reaper.TrackFX_GetCount(tr)
  local fx_list = json.empty_array()
  for i = 0, count - 1 do
    local _, fx_name = reaper.TrackFX_GetFXName(tr, i)
    fx_list[#fx_list + 1] = {
      fx_index = i,
      name = fx_name,
      enabled = reaper.TrackFX_GetEnabled(tr, i),
    }
  end
  return true, { fx = fx_list, count = #fx_list }
end

function handlers.add_track_fx(_state, params)
  local tr, _idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local fx_name = params.fx_name
  return with_undo_block("AI Music Studio: Add Track FX", function()
    local fx_idx = reaper.TrackFX_AddByName(tr, fx_name, false, -1)
    if fx_idx < 0 then
      return "FX not found or could not be added: " .. tostring(fx_name), "FX_ADD_FAILED"
    end
    local _, resolved_name = reaper.TrackFX_GetFXName(tr, fx_idx)
    return { fx_index = fx_idx, name = resolved_name }
  end)
end

function handlers.get_fx_parameters(_state, params)
  local tr, _idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local fx_idx = math.floor(tonumber(params.fx_index) or -1)
  if fx_idx < 0 or fx_idx >= reaper.TrackFX_GetCount(tr) then
    return false, nil, "FX_OUT_OF_RANGE", "FX index out of range."
  end
  local num = reaper.TrackFX_GetNumParams(tr, fx_idx)
  local out = json.empty_array()
  for p = 0, num - 1 do
    local _, p_name = reaper.TrackFX_GetParamName(tr, fx_idx, p)
    local val, min_v, max_v = reaper.TrackFX_GetParam(tr, fx_idx, p)
    local _, formatted = reaper.TrackFX_GetFormattedParamValue(tr, fx_idx, p)
    out[#out + 1] = {
      param_index = p,
      name = p_name,
      value = val,
      min = min_v,
      max = max_v,
      formatted = formatted,
    }
  end
  return true, { fx_index = fx_idx, parameters = out, count = #out }
end

function handlers.set_fx_parameter(_state, params)
  local tr, _idx, code, msg = resolve_track(params)
  if not tr then return false, nil, code, msg end
  local fx_idx = math.floor(tonumber(params.fx_index) or -1)
  local p_idx = math.floor(tonumber(params.param_index) or -1)
  local val = tonumber(params.value)
  if fx_idx < 0 or fx_idx >= reaper.TrackFX_GetCount(tr) then
    return false, nil, "FX_OUT_OF_RANGE", "FX index out of range."
  end
  if p_idx < 0 or p_idx >= reaper.TrackFX_GetNumParams(tr, fx_idx) then
    return false, nil, "PARAM_OUT_OF_RANGE", "Parameter index out of range."
  end
  if not val or val < 0.0 or val > 1.0 then
    return false, nil, "INVALID_PARAMS", "Parameter value must be normalized in [0.0, 1.0]."
  end
  return with_undo_block("AI Music Studio: Set FX Parameter", function()
    reaper.TrackFX_SetParam(tr, fx_idx, p_idx, val)
    local cur = reaper.TrackFX_GetParam(tr, fx_idx, p_idx)
    return { fx_index = fx_idx, param_index = p_idx, value = cur }
  end)
end

-- GROUP G — RENDER FOUNDATION
function handlers.configure_render(_state, params)
  return with_undo_block("AI Music Studio: Configure Render", function()
    if type(params.output_path) == "string" and params.output_path ~= "" then
      local dir, fname = params.output_path:match("^(.*)[\\/]([^\\/]+)$")
      if dir and fname then
        local stem = fname:gsub("%.[^%.]+$", "")
        reaper.GetSetProjectInfo_String(0, "RENDER_FILE", dir, true)
        reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", stem, true)
      else
        reaper.GetSetProjectInfo_String(0, "RENDER_FILE", params.output_path, true)
      end
    end
    -- Bounds = 1 (Entire project), Channels = 2 (Stereo)
    reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
    reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", 2, true)
    if type(params.sample_rate) == "number" then
      reaper.GetSetProjectInfo(0, "RENDER_SRATE", params.sample_rate, true)
    end
    local _, out_dir = reaper.GetSetProjectInfo_String(0, "RENDER_FILE", "", false)
    local _, out_pat = reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", "", false)
    local sr = reaper.GetSetProjectInfo(0, "RENDER_SRATE", 0, false)
    return { output_dir = out_dir, output_pattern = out_pat, sample_rate = sr }
  end)
end

function handlers.render_project(_state, _params)
  -- Action 42230: File: Render project, using the most recent render settings, auto-close render dialog
  reaper.Main_OnCommand(42230, 0)
  local _, out_dir = reaper.GetSetProjectInfo_String(0, "RENDER_FILE", "", false)
  local _, out_pat = reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", "", false)
  return true, {
    invoked = true,
    action_id = 42230,
    configured_output_dir = out_dir,
    configured_output_pattern = out_pat,
    note = "Caller must verify output file existence, duration, channels, and sample rate on disk.",
  }
end

M.handlers = handlers
return M
