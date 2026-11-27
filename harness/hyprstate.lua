-- Usage: lua hyprstate.lua <home>
-- Runs the user's own Hyprland Lua files (everything ~/.config/hypr/hyprland.lua
-- loads past Omarchy's defaults) against a recording stand-in for hl and o, and
-- prints what they set as JSON: the merged hl.config, binds, unbinds, window
-- rules, monitors, start-up commands, and any other call, in order.
local home = arg[1]
local calls, config = {}, {}

local function merge(dst, src)
  for k, v in pairs(src) do
    if type(v) == "table" and type(dst[k]) == "table" and #v == 0 then merge(dst[k], v) else dst[k] = v end
  end
end

local function recorder(prefix)
  return setmetatable({}, {
    __index = function(t, k)
      local f = recorder(prefix .. "." .. k)
      rawset(t, k, f)
      return f
    end,
    __call = function(_, ...)
      local args = { ... }
      if prefix == "hl.config" and type(args[1]) == "table" then merge(config, args[1]) end
      table.insert(calls, { fn = prefix, args = args })
      return recorder(prefix .. "()")
    end,
  })
end

hl = recorder("hl")
o = recorder("o")
o.cmd_present = function() return true end
o.cmd_missing = function() return false end
o.shell_succeeds = function() return true end
o.preinstalled_bindings_enabled = function() return true end
o.region = function() return "US" end
o.shell_quote = function(s) return "'" .. tostring(s) .. "'" end
o.chromium_browsers, o.self_framed_apps = "chrome", "chrome"
o.floating_apps, o.bind_commands, o.bind_expressions = { class = {}, title = {}, tags = {}, tagged = {} }, {}, {}

package.path = home .. "/.config/?.lua;" .. home .. "/.config/?/init.lua;" .. package.path
-- Omarchy's own modules are taken as loaded: only the user's files are read.
setmetatable(package.preload, { __index = function(_, name)
  if name:match("^default%.") or name:match("^omarchy%.") then return function() return {} end end
end })
local real_dofile = dofile
dofile = function(path)
  if path and path:match("/default/hypr/") then return end
  return real_dofile(path)
end

-- With "binds", Omarchy's own default bindings are recorded first, as the
-- running Hyprland would have them, then the user's files on top.
if arg[2] == "binds" then
  local root = os.getenv("OMARCHY_PATH") or "/usr/share/omarchy"
  for _, f in ipairs({ "media", "clipboard", "input-method", "tiling", "utilities", "dictation", "applications", "regions/global" }) do
    pcall(real_dofile, root .. "/default/hypr/bindings/" .. f .. ".lua")
  end
end
local ok, err = pcall(real_dofile, home .. "/.config/hypr/hyprland.lua")

local function encode(v, seen)
  local t = type(v)
  if t == "nil" then return "null" end
  if t == "boolean" or t == "number" then return tostring(v) end
  if t == "string" then
    return '"' .. v:gsub('[%c"\\]', function(c)
      return ({ ['"'] = '\\"', ['\\'] = '\\\\', ['\n'] = '\\n', ['\t'] = '\\t' })[c] or string.format("\\u%04x", c:byte())
    end) .. '"'
  end
  if t == "function" then return '"<function>"' end
  if t ~= "table" then return '"<' .. t .. '>"' end
  seen = seen or {}
  if seen[v] then return '"<cycle>"' end
  seen[v] = true
  local out = {}
  if getmetatable(v) then return '"<recorder>"' end
  if #v > 0 or next(v) == nil then
    for _, x in ipairs(v) do table.insert(out, encode(x, seen)) end
    seen[v] = nil
    return "[" .. table.concat(out, ",") .. "]"
  end
  for k, x in pairs(v) do table.insert(out, encode(tostring(k)) .. ":" .. encode(x, seen)) end
  seen[v] = nil
  return "{" .. table.concat(out, ",") .. "}"
end

if arg[2] == "binds" then
  -- The bindings in force after every bind, rebind and unbind, in order.
  local function norm(k) return (tostring(k):upper():gsub("%s+", "")) end
  local table_, order = {}, {}
  local function describe(d)
    if type(d) == "string" then return "exec", d end
    if type(d) == "table" and not getmetatable(d) then
      for k, v in pairs(d) do if type(v) ~= "table" then return k, tostring(v) end end
    end
    return "lua", ""
  end
  for _, c in ipairs(calls) do
    local k = c.args[1] and norm(c.args[1])
    if k and (c.fn == "hl.unbind" or c.fn == "o.rebind") then table_[k] = nil end
    if k and (c.fn == "o.bind" or c.fn == "o.rebind" or c.fn == "hl.bind" or c.fn == "o.bind_toggle") then
      local dsp, argv = describe(c.fn == "hl.bind" and c.args[2] or c.args[3])
      if c.fn == "o.bind_toggle" then dsp, argv = "exec", "omarchy-toggle-" .. tostring(c.args[3]) end
      table_[k] = { keys = tostring(c.args[1]), description = type(c.args[2]) == "string" and c.args[2] or "", dispatcher = dsp, arg = argv }
      table.insert(order, k)
    end
  end
  local out, seen = {}, {}
  for _, k in ipairs(order) do
    if table_[k] and not seen[k] then seen[k] = true; table.insert(out, table_[k]) end
  end
  print(encode({ ok = ok, error = (not ok) and tostring(err) or nil, binds = out }))
else
  print(encode({ ok = ok, error = (not ok) and tostring(err) or nil, config = config, calls = calls }))
end
