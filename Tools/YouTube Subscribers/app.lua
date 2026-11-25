-- channel counts, mooboard route
local DAY = {
  number = {255, 255, 255}, label = {170, 170, 170}, words = {220, 220, 220}, red = {255, 0, 51}, play = {255, 255, 255},
  stale = {255, 149, 0},
}
local ROLL_MS = 1200
local REFUSED = "data source returned an error"
local UNREACHABLE = "data source is unreachable"
local SHOW = {["Subscribers"] = {"subscribers", "subscriber", "SUBSCRIBERS"},
  ["Views"] = {"views", "view", "VIEWS"}, ["Videos"] = {"videos", "video", "VIDEOS"}}

local function paint(rgb, ctx, k)
  k = (k or 1) * (ctx.night and 0.45 or 1)
  return (math.floor(rgb[1] * k) << 16) | (math.floor(rgb[2] * k) << 8) | math.floor(rgb[3] * k)
end

local function commas(n)
  local s, out = tostring(n), ""
  for i = 1, #s do
    out = out .. s:sub(i, i)
    if i < #s and (#s - i) % 3 == 0 then out = out .. "," end
  end
  return out
end

-- every digit under a million, then three figures and M or B, cut down and never rounded up, as YouTube does
local function short(n)
  n = math.max(0, math.floor(n))
  if n < 1000000 then return commas(n) end
  local unit, base = "M", 1000000
  if n >= 1000000000 then unit, base = "B", 1000000000 end
  local s
  if n < 10 * base then
    local h = n // (base // 100)
    local whole, part = h // 100, h % 100
    s = part == 0 and tostring(whole) or part % 10 == 0 and (whole .. "." .. part // 10) or
      string.format("%d.%02d", whole, part)
  elseif n < 100 * base then
    local t = n // (base // 10)
    s = t % 10 == 0 and tostring(t // 10) or (t // 10 .. "." .. t % 10)
  else s = tostring(n // base) end
  return s .. unit
end

local function trimmed(s)
  s = tostring(s or "")
  local a, b = 1, #s
  while a <= b and s:byte(a) <= 32 do a = a + 1 end
  while b >= a and s:byte(b) <= 32 do b = b - 1 end
  return s:sub(a, b)
end

-- count, unit, label, stale
local function reading()
  local feed = type(data) == "table" and type(data.yt) == "table" and data.yt or {}
  local channel = trimmed(settings.channel)
  local show = SHOW[settings.show] or SHOW.Subscribers
  if channel == "" then return nil, "Add a channel name", {"ADD A", "CHANNEL NAME"} end
  local v = feed.value
  -- only this channel's answer
  if type(v) == "table" and type(v.asked) == "string" and trimmed(v.asked) == channel then
    if v.error == "not_found" then return nil, "Channel not found", {"CHANNEL NOT", "FOUND"} end
    if show[1] == "subscribers" and (v.hidden == true or v.subscribers == nil) then
      return nil, "Subscribers hidden", {"SUBSCRIBERS", "HIDDEN"}
    end
    local n = tonumber(v[show[1]])
    if n then return n, show[2], show[3], feed.status ~= nil and feed.status ~= "ok" end
  end
  if feed.status == "offline" or feed.error == "offline" or feed.error == UNREACHABLE then
    return nil, "No connection", {"NO", "CONNECTION"}
  end
  if feed.error == REFUSED then return nil, "Try again later", {"TRY AGAIN", "LATER"} end
  return nil, "Waiting for YouTube", {"WAITING FOR", "YOUTUBE"}
end

-- a red play button that glows
local function mark(ctx)
  local c = paint(DAY.red, ctx, 0.9 + 0.1 * math.sin(ctx.monoMs / 400))
  screen.rect(8, 8, 16, 16, c, true)
  screen.rect(7, 9, 18, 14, c, true)
  screen.rect(6, 10, 20, 12, c, true)
  local w = paint(DAY.play, ctx)
  for i = 0, 5 do
    screen.rect(14, 10 + i, i + 1, 1, w, true)
    screen.rect(14, 21 - i, i + 1, 1, w, true)
  end
end

local roll = {from = 0, to = nil, at = 0}
local function rolled(target, now)
  if roll.to ~= target then
    local shown = roll.to and roll.from + (roll.to - roll.from) * math.min(1, (now - roll.at) / ROLL_MS) or 0
    roll.from, roll.to, roll.at = shown, target, now
  end
  local t = math.min(1, math.max(0, (now - roll.at) / ROLL_MS))
  return roll.from + (target - roll.from) * (1 - (1 - t) ^ 3)
end

return {
  frame = function(ctx)
    mark(ctx)
    local value, unit, label, stale = reading()
    if value == nil then
      state.count = unit
      screen.text(label[1], 33, 14, 8, paint(DAY.words, ctx))
      screen.text(label[2], 33, 25, 8, paint(DAY.words, ctx))
      roll.to = nil
      return
    end
    state.count = short(value) .. " " .. (value == 1 and unit or unit .. "s")
    screen.text(short(rolled(value, ctx.monoMs)), 33, 17, 13, paint(DAY.number, ctx))
    screen.text(label, 33, 27, 6, paint(DAY.label, ctx))
    if stale then screen.pixel(126, 2, paint(DAY.stale, ctx)) end
  end
}
