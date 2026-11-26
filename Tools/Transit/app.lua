-- the mooboard route's answer
--   {"at": {"name": "Harvard Sq"}, "live": true,
--    "arrivals": [{"route": "77", "color": "#ffc72c", "to": "Arlington Hts", "at": 1795100000, "live": true}]}
-- an old pasted link's two shapes
--   MBTA style: {"data": [{"attributes": {"arrival_time": "2026-11-19T14:32:00-05:00"},
--                          "relationships": {"route": {"data": {"id": "Red"}}}}]}
--   plain: {"arrivals": [{"route": "7", "at": 1795100000}]}
local CUM = {0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334}
local COLORS = {
  Red = "#ff3b30", Orange = "#ff9500", Blue = "#3c8cff", Mattapan = "#ff3b30",
  ["Green-B"] = "#34c759", ["Green-C"] = "#34c759", ["Green-D"] = "#34c759", ["Green-E"] = "#34c759",
}
local LABELS = {Red = "RED", Orange = "ORG", Blue = "BLU", Mattapan = "M", ["Green-B"] = "B", ["Green-C"] = "C", ["Green-D"] = "D", ["Green-E"] = "E"}
local SOFT, DIM, LIVE, STALE = "#a1b5bd", "#6f8793", "#34c759", "#ff9500"

local function num(s, a, b) return tonumber(string.sub(s, a, b)) end

local function days(y, m, d)
  local leap = (y % 4 == 0 and (y % 100 ~= 0 or y % 400 == 0)) and 1 or 0
  local n = CUM[m] + d + ((m > 2) and leap or 0)
  local py = y - 1
  return py * 365 + py // 4 - py // 100 + py // 400 + n
end

-- epoch seconds from "2026-11-19T14:32:00-05:00" or a number
local function epoch(v)
  if type(v) == "number" then return v end
  if type(v) ~= "string" or #v < 19 then return nil end
  local y, mo, d, h, mi, s = num(v, 1, 4), num(v, 6, 7), num(v, 9, 10), num(v, 12, 13), num(v, 15, 16), num(v, 18, 19)
  if not (y and mo and d and h and mi and s) or mo < 1 or mo > 12 then return nil end
  local t = (days(y, mo, d) - days(1970, 1, 1)) * 86400 + h * 3600 + mi * 60 + s
  local sign = string.sub(v, 20, 20)
  if sign == "+" or sign == "-" then
    local off = (num(v, 21, 22) or 0) * 3600 + (num(v, 24, 25) or 0) * 60
    t = t - (sign == "-" and -off or off)
  end
  return t
end

-- a size 9 line's width
local function wide(s)
  local w = 0
  for i = 1, #s do
    local b = string.byte(s, i)
    w = w + ((b >= 48 and b <= 57) and 7 or (b == 32 and 4 or 11))
  end
  return w
end

local function chipColor(a)
  if type(a.color) == "string" and #a.color == 7 then return a.color end
  if COLORS[a.route] then return COLORS[a.route] end
  if string.sub(a.route, 1, 3) == "CR-" then return "#af52de" end
  return "#ffd60a"
end

-- light letters on dark
local function ink(c)
  local r, g, b = tonumber(string.sub(c, 2, 3), 16), tonumber(string.sub(c, 4, 5), 16), tonumber(string.sub(c, 6, 7), 16)
  if not (r and g and b) then return "#000000" end
  return (r * 299 + g * 587 + b * 114) < 110000 and "#ffffff" or "#000000"
end

-- an old link's arrivals
local function linked(value)
  local out = {}
  local list, plain = value.data, value.arrivals
  if type(plain) == "table" then
    for i = 1, #plain do
      local t = epoch(plain[i].at)
      if t then out[#out + 1] = {route = tostring(plain[i].route or "?"), at = t, live = true} end
    end
  elseif type(list) == "table" then
    for i = 1, #list do
      local p = list[i]
      local at = p.attributes or {}
      local rel = p.relationships and p.relationships.route and p.relationships.route.data
      local t = epoch(at.arrival_time) or epoch(at.departure_time)
      if t then out[#out + 1] = {route = rel and rel.id or "?", at = t, live = true} end
    end
  end
  table.sort(out, function(a, b) return a.at < b.at end)
  return out
end

local function row(y, a, now, ctx)
  local mins = (a.at - now) // 60
  if mins < 0 then mins = 0 end
  local cr = string.sub(a.route, 1, 3) == "CR-"
  local route = cr and "CR" or LABELS[a.route] or string.upper(string.sub(a.route, 1, 4))
  local c = chipColor(a)
  local w = 8 * #route + 3
  screen.rect(2, y - 8, w, 9, c, true)
  screen.text(route, 4, y, 8, ink(c))
  local label = mins == 0 and "NOW" or (mins .. " MIN")
  local x = 126 - wide(label)
  local color = "#ffffff"
  if not a.live then color = SOFT
  elseif mins <= 1 and (ctx.monoMs // 400) % 2 == 1 then color = c end
  screen.text(label, x, y, 9, color)
  -- where it is headed
  local room = (x - (w + 8)) // 6
  if type(a.to) == "string" and room >= 3 then screen.text(string.sub(a.to, 1, room), w + 5, y - 1, 6, SOFT) end
end

local function trim(s)
  local a, b = 1, #s
  while a <= b and string.byte(s, a) == 32 do a = a + 1 end
  while b >= a and string.byte(s, b) == 32 do b = b - 1 end
  return string.sub(s, a, b)
end

local function say(one, x1, two, x2, next)
  screen.text(one, x1, 14, 9, SOFT)
  screen.text(two, x2, 26, 9, DIM)
  state.next = next
end

local function dot(c)
  screen.rect(124, 2, 2, 2, c, true)
end

return {
  frame = function(ctx)
    local place = trim(tostring(settings.feed))
    local own = string.sub(place, 1, 8) == "https://"
    if place == "" or string.lower(place) == "none" then
      return say("ADD YOUR STOP", 16, "IN THE APP", 27, "Add your stop")
    end
    local feed = (own and data.link or data.board) or {}
    local value = feed.value
    if not value then
      if feed.status == "error" then return say("TRANSIT IS BUSY", 11, "TRYING AGAIN", 19, "Transit is busy") end
      local dots = (ctx.monoMs // 400) % 4
      screen.text(string.sub("...", 1, dots), 2, 25, 11, SOFT)
      return
    end
    if value.setup then return say("ADD YOUR STOP", 16, "IN THE APP", 27, "Add your stop") end
    if value.error == "place" then return say("LOCATION", 34, "NOT FOUND", 30, "Location not found") end
    if value.error == "stops" then return say("NO STOPS", 34, "NEAR THERE", 27, "No stops near there") end
    local list = own and linked(value) or (type(value.arrivals) == "table" and value.arrivals or {})
    local now = ctx.epochSec
    local shown, first = 0, nil
    for i = 1, #list do
      local a = list[i]
      if type(a.at) == "number" and type(a.route) == "string" and a.at >= now - 30 and shown < 2 then
        shown = shown + 1
        row(shown == 1 and 19 or 29, a, now, ctx)
        if not first then first = a end
      end
    end
    local name = own and "My stop" or (value.at and value.at.name) or "Your stop"
    screen.text(string.sub(tostring(name), 1, 19), 2, 8, 6, DIM)
    if first then
      local mins = (first.at - now) // 60
      state.next = first.route .. " " .. (mins <= 0 and "now" or (mins .. " min"))
    elseif value.wait then
      screen.text("TIMES UPDATING", 13, 24, 9, SOFT)
      state.next = "Times updating"
    else
      screen.text("NONE SOON", 30, 24, 9, SOFT)
      state.next = "None soon"
    end
    if feed.status ~= "ok" and feed.status ~= nil then dot(STALE)
    elseif value.live then dot(LIVE) end
  end
}
