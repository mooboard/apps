-- US air quality index and UV index from Open-Meteo, no key, at the board's place
local AQI = {
  {50, "#34c759", "GOOD"}, {100, "#ffd60a", "FAIR"}, {150, "#ff9500", "SENSITIVE"},
  {200, "#ff3b30", "BAD"}, {300, "#af52de", "VERY BAD"}, {9999, "#c2185b", "HAZARD"},
}
local UV = {
  {2, "#34c759", "LOW"}, {5, "#ffd60a", "MODERATE"}, {7, "#ff9500", "HIGH"},
  {10, "#ff3b30", "VERY HIGH"}, {99, "#af52de", "EXTREME"},
}

local function level(table_, value)
  for i = 1, #table_ do
    if value <= table_[i][1] then return i, table_[i] end
  end
  return #table_, table_[#table_]
end

local function gauge(x, y, width, steps, at, color)
  -- steps dim segments with the current one lit
  local seg = width // steps
  for i = 1, steps do
    local c = (i <= at) and color or "#2a3338"
    screen.rect(x + (i - 1) * seg, y, seg - 1, 2, c, true)
  end
end

local function rows(x, y, art, color)
  -- a small picture, # in the color and o dark
  for j = 1, #art do
    for i = 1, #art[j] do
      local c = string.sub(art[j], i, i)
      if c == "#" then screen.pixel(x + i - 1, y + j - 1, color)
      elseif c == "w" then screen.pixel(x + i - 1, y + j - 1, "#e6edf0") end
    end
  end
end

-- the air's face: glad, so so, unhappy, then behind a mask
local FACES = {
  {"....#####....", "..#########..", ".###########.", ".###########.", "####oo#oo####", "####oo#oo####", "#############",
   "#############", "###o#####o###", ".###ooooo###.", ".###########.", "..#########..", "....#####...."},
  {"....#####....", "..#########..", ".###########.", ".###########.", "####oo#oo####", "####oo#oo####", "#############",
   "#############", "#############", ".##ooooooo##.", ".###########.", "..#########..", "....#####...."},
  {"....#####....", "..#########..", ".###########.", ".##o#####o##.", "####oo#oo####", "####oo#oo####", "#############",
   "#############", "####ooooo####", ".##o#####o##.", ".###########.", "..#########..", "....#####...."},
  {"....#####....", "..#########..", ".###########.", ".##o#####o##.", "####oo#oo####", "####oo#oo####", "#############",
   "wwwwwwwwwwwww", "#wwwwwwwwwww#", ".wwwwwwwwwww.", ".#wwwwwwwww#.", "..#wwwwwww#..", "....#####...."},
}

local RAY_X, RAY_Y = {0, 1, 1, 1, 0, -1, -1, -1}, {-1, -1, 0, 1, 1, 1, 0, -1}
local function sun(cx, cy, level, color, ms)
  -- a ray more on each side for each level + they reach out and back
  screen.rect(cx - 3, cy - 2, 7, 5, color, true)
  screen.rect(cx - 2, cy - 3, 5, 7, color, true)
  local out = level >= 3 and (ms // 450) % 2 or 0
  for i = 0, 7 do
    if level >= 2 or i % 2 == 0 then
      local dx, dy = RAY_X[i + 1], RAY_Y[i + 1]
      local near = (i % 2 == 0) and 5 or 4
      for n = near, near + (level >= 4 and 1 or 0) + out do
        screen.pixel(cx + dx * n, cy + dy * n, color)
      end
    end
  end
end

local function moon(cx, cy, color)
  -- a crescent for the hours with no sun
  for dy = -5, 5 do
    for dx = -5, 5 do
      if dx * dx + dy * dy <= 29 and (dx - 3) * (dx - 3) + (dy + 2) * (dy + 2) > 20 then screen.pixel(cx + dx, cy + dy, color) end
    end
  end
end

local function panel(x0, label, number, word, color, steps, at, ctx)
  screen.text(label, x0, 8, 6, "#8fa6b4")
  screen.text(number, x0, 22, 13, color)
  screen.text(word, x0, 30, 6, color)
  gauge(x0 + 24, 3, 36, steps, at, color)
end

return {
  frame = function(ctx)
    local feed = data.air or {}
    local value = feed.value
    local current = value and value.current
    if not current or current.us_aqi == nil then
      -- a breeze blows past while it waits
      screen.text("AIR AND UV", 34, 14, 9, "#a1b5bd")
      screen.text(ctx.online == false and "NO CONNECTION" or "WAITING FOR AIR", 34, 26, 6, "#6f8793")
      for i = 0, 2 do
        local x = (ctx.monoMs // 70 + i * 9) % 26
        screen.rect(4 + x // 2, 9 + i * 5, 6 + i * 3, 1, "#4f6a78", true)
      end
      return
    end
    local aqi = math.floor(tonumber(current.us_aqi) + 0.5)
    local uv = tonumber(current.uv_index) or 0
    local ai, arow = level(AQI, aqi)
    -- each level by the whole number shown, as the complications pick their colors
    local ui, urow = level(UV, math.floor(uv + 0.5))
    state.aqi = aqi .. " " .. arow[3]
    state.uv = (math.floor(uv * 10 + 0.5) / 10) .. " " .. urow[3]
    panel(2, "AIR", tostring(aqi), arow[3], arow[2], 6, ai, ctx)
    screen.rect(64, 3, 1, 26, "#1d2a33", true)
    panel(67, "UV", tostring(math.floor(uv + 0.5)), urow[3], urow[2], 5, ui, ctx)
    local blink = ctx.monoMs % 4300 < 160
    rows(46, 9, FACES[math.min(ai, 4)], arow[2])
    if blink then screen.rect(50, 13, 5, 1, arow[2], true) end
    local dark = (ctx.hour or 12) < 6 or (ctx.hour or 12) >= 19
    if uv < 0.5 and dark then moon(114, 15, "#c8ced8") else sun(114, 15, ui, urow[2], ctx.monoMs) end
    if feed.status ~= "ok" and feed.status ~= nil then screen.pixel(126, 2, "#ff9500") end
  end
}
