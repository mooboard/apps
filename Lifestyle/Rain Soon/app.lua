-- a heads-up when rain or snow starts within the hour, and when it stops, from Open-Meteo's 15 minute forecast at the board's place, no key
-- each slot's amount (mm) is the sum of the 15 minutes before its time, so a slot covers [time - 900, time)
local QUARTER, HOUR = 900, 3600
local LIGHT = 0.1          -- the least Open-Meteo reports
local STEADY = 0.5         -- 2 mm an hour
local HEAVY = 1.0          -- 4 mm an hour, a brighter bar

local DAY = {
  cloud = {161, 181, 189}, dimCloud = {58, 70, 80}, words = {255, 255, 255}, now = {159, 216, 255},
  quiet = {90, 110, 120}, drop = {60, 170, 255}, heavy = {159, 216, 255}, flake = {223, 232, 240},
  faint = {36, 80, 110}, dry = {29, 42, 51}, stale = {255, 149, 0}, marks = {96, 116, 128}, sun = {130, 88, 14},
  belly = {104, 124, 136}, dimBelly = {38, 47, 56}, snowBar = {223, 232, 240}, snowFaint = {110, 122, 134},
}

local function paint(rgb, ctx)
  local k = ctx.night and 0.45 or 1
  return (math.floor(rgb[1] * k) << 16) | (math.floor(rgb[2] * k) << 8) | math.floor(rgb[3] * k)
end

local function least()
  if settings.warn == "Steady rain" then return STEADY end
  return LIGHT
end

-- the slot whose 15 minutes hold t: its amount and whether it snows, or nil when the forecast has no such slot
local function slotAt(m, t)
  local times, amounts, snow = m.time, m.precipitation, m.snowfall or {}
  for i = 1, #times do
    local ends = tonumber(times[i])
    if ends and ends - QUARTER <= t and t < ends then
      return tonumber(amounts[i]) or 0, (tonumber(snow[i]) or 0) > 0
    end
  end
  return nil
end

-- what the next hour holds: kind (rain, now, dry, or nil while waiting), seconds until it starts, and whether it snows
local function outlook(value, now)
  local m = type(value) == "table" and value.minutely_15
  if type(m) ~= "table" or type(m.time) ~= "table" or type(m.precipitation) ~= "table" then return nil end
  local need = least() - 0.000001
  local amount, snowing = slotAt(m, now)
  if amount == nil then return nil end   -- an old forecast says nothing about now
  if amount >= need then return "now", 0, snowing end
  local last = 0
  for i = 1, #m.time do
    local ends = tonumber(m.time[i]) or 0
    local starts = ends - QUARTER
    last = math.max(last, ends)
    if starts > now and starts <= now + HOUR and (tonumber(m.precipitation[i]) or 0) >= need then
      return "rain", starts - now, (tonumber((m.snowfall or {})[i]) or 0) > 0
    end
  end
  if last < now + HOUR then return nil end   -- the forecast stops short of the hour
  return "dry"
end

local function minutes(sec)
  return math.max(1, math.floor(sec / 60 + 0.5))
end

-- when rain falling now lets up: seconds until the first slot under what counts, or nil past the forecast
local function letup(m, now)
  local need = least() - 0.000001
  for i = 1, #m.time do
    local starts = (tonumber(m.time[i]) or 0) - QUARTER
    if starts > now and (tonumber(m.precipitation[i]) or 0) < need then return starts - now end
  end
  return nil
end

local CLOUD = {
  ".........#####.........", ".......#########.......", "..####.##########......", ".#################.###.",
  ".######################", "#######################", "#######################", "#######################",
  ".#####################.", "...#################...",
}

local function cloud(ctx, rgb, belly)
  for j = 1, #CLOUD do
    local row = CLOUD[j]
    local color = paint(j >= 8 and belly or rgb, ctx)
    local i = 1
    while i <= #row do
      local last = i
      while last < #row and string.sub(row, last + 1, last + 1) == string.sub(row, i, i) do last = last + 1 end
      if string.sub(row, i, i) == "#" then screen.rect(3 + i, 3 + j, last - i + 1, 1, color, true) end
      i = last + 1
    end
  end
end

-- the sun beside a dry hour's cloud, dim
local function sun(ctx)
  local c = paint(DAY.sun, ctx)
  screen.rect(20, 3, 7, 7, c, true)
  screen.rect(19, 4, 9, 5, c, true)
  for i = 0, 2 do screen.pixel(29 + i % 2, 3 + i * 3, c) end
  screen.pixel(23, 1, c)
  screen.pixel(18, 2, c)
  screen.pixel(28, 2, c)
end

-- drops fall in five lanes under the cloud, each at its own height
local function drops(ctx, snow, rgb)
  local c = paint(rgb, ctx)
  for lane = 0, snow and 3 or 4 do
    local x = 8 + lane * 4
    if snow then
      local y = 17 + ((ctx.monoMs // 150) + lane * 5) % 13
      x = x + ((y + lane) // 3) % 2
      screen.pixel(x, y, c)
      if y < 29 and x > 2 then
        screen.pixel(x - 1, y + 1, c)
        screen.pixel(x + 1, y + 1, c)
        screen.pixel(x, y + 1, c)
      end
      if y < 28 then screen.pixel(x, y + 2, c) end
    else
      local y = 17 + ((ctx.monoMs // 60) + lane * 5) % 12
      screen.rect(x, y, 1, 2, c, true)
    end
  end
end

-- the next hour as four quarters, taller for more rain, with the minutes under them
local MARKS = {"", "15", "30", "45"}
local function bar(ctx, m, now, need)
  for q = 0, 3 do
    local amount, snow = slotAt(m, now + q * QUARTER + QUARTER // 2)
    amount = amount or 0
    local rgb, tall = DAY.dry, 1
    if amount >= HEAVY then rgb, tall = DAY.heavy, 7
    elseif amount >= STEADY and amount >= need then rgb, tall = DAY.drop, 5
    elseif amount >= need then rgb, tall = DAY.drop, 3
    elseif amount >= LIGHT then rgb, tall = DAY.faint, 2 end
    if snow and amount >= LIGHT then rgb = amount >= need and DAY.snowBar or DAY.snowFaint end
    screen.rect(34 + q * 22, 23 - tall, 21, tall, paint(rgb, ctx), true)
    screen.text(MARKS[q + 1], 34 + q * 22, 30, 6, paint(DAY.marks, ctx))
  end
end

return {
  frame = function(ctx)
    local feed = data.rain or {}
    local now = tonumber(ctx.epochSec) or 0
    local kind, wait, snow
    if ctx.timeValid ~= false then kind, wait, snow = outlook(feed.value, now) end
    if kind == nil then
      state.next = "Waiting for the forecast"
      cloud(ctx, DAY.dimCloud, DAY.dimBelly)
      local dots = math.floor(ctx.monoMs / 400) % 4
      screen.text("RAIN SOON" .. string.sub("...", 1, dots), 34, 18, 9, paint(DAY.cloud, ctx))
    elseif kind == "dry" then
      state.next = "Dry this hour"
      sun(ctx)
      cloud(ctx, DAY.dimCloud, DAY.dimBelly)
      screen.text("DRY THIS HOUR", 34, 18, 8, paint(DAY.quiet, ctx))
    else
      local what = snow and "SNOW" or "RAIN"
      local words
      if kind == "now" then
        words = snow and "SNOWING NOW" or "RAINING NOW"
        state.next = snow and "Snowing now" or "Raining now"
        -- the time left takes turns with it, once the forecast shows an end
        local rest = letup(feed.value.minutely_15, now)
        if rest and (ctx.monoMs // 4000) % 2 == 0 then
          -- three digits need the shorter word
          words = (minutes(rest) > 99 and "ENDS IN " or "STOPS IN ") .. minutes(rest) .. " MIN"
        end
      else
        local n = minutes(wait)
        words = what .. " IN " .. n .. " MIN"
        state.next = (snow and "Snow" or "Rain") .. " in " .. n .. " min"
      end
      cloud(ctx, DAY.cloud, DAY.belly)
      drops(ctx, snow, snow and DAY.flake or DAY.drop)
      screen.text(words, 34, 12, 8, paint(kind == "now" and DAY.now or DAY.words, ctx))
      bar(ctx, feed.value.minutely_15, now, least() - 0.000001)
    end
    if feed.status ~= nil and feed.status ~= "ok" and feed.value ~= nil then
      screen.pixel(126, 2, paint(DAY.stale, ctx))
    end
  end
}
