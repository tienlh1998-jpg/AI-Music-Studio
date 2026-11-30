-- ams_json.lua
-- Minimal, self-contained pure-Lua JSON encoder/decoder (MIT License)
-- Designed for REAPER's built-in Lua 5.3/5.4 runtime with zero external DLLs.

local M = {}

local escape_char_map = {
  ["\\"] = "\\\\",
  ["\""] = "\\\"",
  ["\b"] = "\\b",
  ["\f"] = "\\f",
  ["\n"] = "\\n",
  ["\r"] = "\\r",
  ["\t"] = "\\t",
}

local function escape_char(c)
  return escape_char_map[c] or string.format("\\u%04x", c:byte())
end

local function encode_string(val)
  return '"' .. val:gsub('[%z\1-\31\\"]', escape_char) .. '"'
end

local function is_array(tbl)
  local max_idx = 0
  local count = 0
  for k, _ in pairs(tbl) do
    if type(k) ~= "number" or k < 1 or math.floor(k) ~= k then
      return false
    end
    if k > max_idx then
      max_idx = k
    end
    count = count + 1
  end
  if count == 0 then
    return getmetatable(tbl) == M.array_mt
  end
  return max_idx == count
end

M.array_mt = { __ams_is_array = true }

function M.empty_array()
  return setmetatable({}, M.array_mt)
end

local function encode_value(val, stack)
  local t = type(val)
  if val == nil then
    return "null"
  elseif t == "boolean" then
    return val and "true" or "false"
  elseif t == "number" then
    if val ~= val or val == math.huge or val == -math.huge then
      return "null"
    end
    return string.format("%.14g", val)
  elseif t == "string" then
    return encode_string(val)
  elseif t == "table" then
    if stack[val] then
      error("Circular reference in JSON encode")
    end
    stack[val] = true
    local out = {}
    if is_array(val) then
      for i = 1, #val do
        out[i] = encode_value(val[i], stack)
      end
      stack[val] = nil
      return "[" .. table.concat(out, ",") .. "]"
    else
      for k, v in pairs(val) do
        if type(k) == "string" then
          out[#out + 1] = encode_string(k) .. ":" .. encode_value(v, stack)
        end
      end
      stack[val] = nil
      return "{" .. table.concat(out, ",") .. "}"
    end
  end
  error("Unsupported JSON type: " .. t)
end

function M.encode(val)
  return encode_value(val, {})
end

-- Decoder
local function skip_ws(str, pos)
  local _, next_pos = str:find("^[ \t\r\n]*", pos)
  return (next_pos or pos - 1) + 1
end

local function codepoint_to_utf8(n)
  if n <= 0x7f then
    return string.char(n)
  elseif n <= 0x7ff then
    return string.char(0xc0 + math.floor(n / 64), 0x80 + (n % 64))
  elseif n <= 0xffff then
    return string.char(
      0xe0 + math.floor(n / 4096),
      0x80 + (math.floor(n / 64) % 64),
      0x80 + (n % 64)
    )
  end
  return string.char(
    0xf0 + math.floor(n / 262144),
    0x80 + (math.floor(n / 4096) % 64),
    0x80 + (math.floor(n / 64) % 64),
    0x80 + (n % 64)
  )
end

local parse_value

local function parse_string(str, pos)
  pos = pos + 1 -- skip opening quote
  local chunks = {}
  local len = #str
  while pos <= len do
    local c = str:sub(pos, pos)
    if c == '"' then
      return table.concat(chunks), pos + 1
    elseif c == "\\" then
      local nxt = str:sub(pos + 1, pos + 1)
      if nxt == '"' or nxt == "\\" or nxt == "/" then
        chunks[#chunks + 1] = nxt
        pos = pos + 2
      elseif nxt == "b" then chunks[#chunks + 1] = "\b"; pos = pos + 2
      elseif nxt == "f" then chunks[#chunks + 1] = "\f"; pos = pos + 2
      elseif nxt == "n" then chunks[#chunks + 1] = "\n"; pos = pos + 2
      elseif nxt == "r" then chunks[#chunks + 1] = "\r"; pos = pos + 2
      elseif nxt == "t" then chunks[#chunks + 1] = "\t"; pos = pos + 2
      elseif nxt == "u" then
        local hex = str:sub(pos + 2, pos + 5)
        local cp = tonumber(hex, 16)
        if not cp then error("Invalid \\u escape at pos " .. pos) end
        chunks[#chunks + 1] = codepoint_to_utf8(cp)
        pos = pos + 6
      else
        error("Invalid escape sequence at pos " .. pos)
      end
    else
      chunks[#chunks + 1] = c
      pos = pos + 1
    end
  end
  error("Unterminated JSON string")
end

local function parse_number(str, pos)
  local s, e = str:find("^-?%d+%.?%d*[eE]?[+-]?%d*", pos)
  if not s then error("Invalid JSON number at pos " .. pos) end
  local num = tonumber(str:sub(s, e))
  if not num then error("Failed to parse number at pos " .. pos) end
  return num, e + 1
end

local function parse_array(str, pos)
  pos = skip_ws(str, pos + 1)
  local res = {}
  if str:sub(pos, pos) == "]" then
    return res, pos + 1
  end
  while true do
    local val
    val, pos = parse_value(str, pos)
    res[#res + 1] = val
    pos = skip_ws(str, pos)
    local sep = str:sub(pos, pos)
    if sep == "]" then
      return res, pos + 1
    elseif sep == "," then
      pos = skip_ws(str, pos + 1)
    else
      error("Expected ',' or ']' in JSON array at pos " .. pos)
    end
  end
end

local function parse_object(str, pos)
  pos = skip_ws(str, pos + 1)
  local res = {}
  if str:sub(pos, pos) == "}" then
    return res, pos + 1
  end
  while true do
    if str:sub(pos, pos) ~= '"' then
      error("Expected string key in JSON object at pos " .. pos)
    end
    local key
    key, pos = parse_string(str, pos)
    pos = skip_ws(str, pos)
    if str:sub(pos, pos) ~= ":" then
      error("Expected ':' after object key at pos " .. pos)
    end
    pos = skip_ws(str, pos + 1)
    local val
    val, pos = parse_value(str, pos)
    res[key] = val
    pos = skip_ws(str, pos)
    local sep = str:sub(pos, pos)
    if sep == "}" then
      return res, pos + 1
    elseif sep == "," then
      pos = skip_ws(str, pos + 1)
    else
      error("Expected ',' or '}' in JSON object at pos " .. pos)
    end
  end
end

parse_value = function(str, pos)
  pos = skip_ws(str, pos)
  local c = str:sub(pos, pos)
  if c == '"' then return parse_string(str, pos)
  elseif c == "{" then return parse_object(str, pos)
  elseif c == "[" then return parse_array(str, pos)
  elseif str:sub(pos, pos + 3) == "true" then return true, pos + 4
  elseif str:sub(pos, pos + 4) == "false" then return false, pos + 5
  elseif str:sub(pos, pos + 3) == "null" then return nil, pos + 4
  else return parse_number(str, pos)
  end
end

function M.decode(str)
  if type(str) ~= "string" or str == "" then
    error("JSON input must be a non-empty string")
  end
  local val, pos = parse_value(str, 1)
  pos = skip_ws(str, pos)
  if pos <= #str then
    error("Trailing characters in JSON at pos " .. pos)
  end
  return val
end

return M
