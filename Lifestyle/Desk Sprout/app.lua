-- a sprout in a pot that asks you to water your real plant every few days + its pot smiles, then frowns, and the
-- leaves droop and yellow as the day comes + it grows a leaf pair a week, and flowers in its sixth + nothing leaves the board
local EVERY = {["2 days"] = 2, ["3 days"] = 3, ["5 days"] = 5, ["1 week"] = 7, ["10 days"] = 10, ["2 weeks"] = 14}
local DAY = 86400
local LOOKS = {   -- leaf, its lit edge, stem
  happy = {"#22b04c", "#7dff8a", "#1c8a3c"},
  thirsty = {"#8fae30", "#d8e060", "#6e8a2c"},
  wilting = {"#a8701c", "#d8a040", "#7a5420"},
}
-- a leaf to the right of the stem, by how it hangs: each row's first column, length, and lit columns
local LEAVES = {
  {{2, 4, 4}, {1, 5, 2}, {1, 3, 0}},   -- up
  {{2, 3, 3}, {1, 5, 1}, {2, 3, 0}},   -- flat
  {{1, 3, 2}, {2, 4, 1}, {4, 2, 0}},   -- down
}
local now, splash, pour = 0, false, nil
local known, held = false, false   -- whether the clock is set, and a watering that waits for it
local SX, SOIL = 16, 21   -- the stem's column and the soil's row
local WORDS = 42          -- the words' left edge

local function rgb(hex)
  return tonumber(hex:sub(2, 3), 16) or 200, tonumber(hex:sub(4, 5), 16) or 100, tonumber(hex:sub(6, 7), 16) or 60
end

local function dim(hex, k)
  local r, g, b = rgb(hex)
  return (math.floor(r * k) << 16) | (math.floor(g * k) << 8) | math.floor(b * k)
end

local function pot(mood, k, blink)
  local color, light, dark = settings.pot or "#C8643C", nil, nil
  light, dark = dim(color, k), dim(color, 0.72 * k)
  screen.rect(6, SOIL, 21, 1, dim("#5a3820", k), true)
  screen.rect(5, 22, 23, 2, light, true)
  for row = 0, 6 do
    local inset = 1 + row // 3
    screen.rect(5 + inset, 24 + row, 23 - inset * 2, 1, row == 0 and dark or light, true)
  end
  -- its face: a smile, a straight mouth, or a frown
  local ink = 0x000000
  if blink then
    screen.rect(10, 26, 3, 1, ink, true)
    screen.rect(20, 26, 3, 1, ink, true)
  else
    screen.rect(11, 25, 2, 2, ink, true)
    screen.rect(20, 25, 2, 2, ink, true)
  end
  if mood == "happy" then
    screen.pixel(14, 27, ink)
    screen.pixel(18, 27, ink)
    screen.rect(15, 28, 3, 1, ink, true)
  elseif mood == "thirsty" then
    screen.rect(14, 28, 5, 1, ink, true)
  else
    screen.rect(15, 27, 3, 1, ink, true)
    screen.pixel(14, 28, ink)
    screen.pixel(18, 28, ink)
  end
end

local function leaf(x, y, side, hang, small, body, lit)
  local rows = LEAVES[hang]
  for j = 1, 3 do
    local first, long, bright = rows[j][1], rows[j][2] - (small and 1 or 0), rows[j][3]
    local left = side > 0 and x + first or x - first - long + 1
    screen.rect(left, y + j - 2, long, 1, body, true)
    if bright > 0 and long > bright - 1 then
      local n = math.min(bright, long)
      screen.rect(side > 0 and left + long - n or left, y + j - 2, n, 1, lit, true)
    end
  end
end

local function flower(x, y, k)
  local petal, heart = dim("#ff5fa8", k), dim("#ffd23c", k)
  screen.rect(x - 1, y - 3, 3, 7, petal, true)
  screen.rect(x - 3, y - 1, 7, 3, petal, true)
  screen.rect(x - 2, y - 2, 5, 5, petal, true)
  screen.pixel(x - 2, y - 2, 0)
  screen.pixel(x + 2, y - 2, 0)
  screen.pixel(x - 2, y + 2, 0)
  screen.pixel(x + 2, y + 2, 0)
  screen.rect(x - 1, y - 1, 3, 3, heart, true)
end

local function plant(pairs_, blooms, mood, ctx, k)
  local look = LOOKS[mood]
  local body, lit, stemc = dim(look[1], k), dim(look[2], k), dim(look[3], k)
  local hang = mood == "happy" and 1 or mood == "thirsty" and 2 or 3
  local wind = mood == "happy" and math.sin(ctx.monoMs / 1100) or 0
  local h = 2 + pairs_ * 3
  local function sway(i)   -- how far the stem leans at height i
    if mood == "wilting" then return i > h - 4 and 1 or 0 end
    return i > h // 2 and math.floor(wind + 0.5) or 0
  end
  for i = 0, h - 1 do screen.pixel(SX + sway(i), SOIL - 1 - i, stemc) end
  for j = 1, pairs_ do
    local i = j * 3 - 1
    local x, y = SX + sway(i), SOIL - 1 - i
    leaf(x, y, -1, hang, j == pairs_, body, lit)
    leaf(x, y - 1, 1, hang, j == pairs_, body, lit)
  end
  local tx, ty = SX + sway(h), SOIL - h
  if blooms and mood ~= "wilting" then
    flower(tx, math.max(4, ty - 1), k)
  else
    screen.rect(tx - 1, ty - 1, 3, 2, lit, true)
    screen.pixel(tx, ty - 2, lit)
  end
end

local function watering(ms, k)
  -- the can tips in from the right and rains on the soil
  local can, edge = dim("#4f8fd0", k), dim("#a8d0ff", k)
  screen.rect(35, 3, 10, 7, can, true)
  screen.rect(35, 3, 10, 1, edge, true)
  screen.rect(46, 4, 1, 4, edge, true)
  screen.pixel(45, 3, edge)
  screen.pixel(45, 8, edge)
  screen.line(34, 7, 29, 4, can)
  screen.line(34, 8, 29, 5, can)
  screen.rect(27, 3, 2, 4, edge, true)
  for i = 0, 5 do
    local y = 7 + (ms // 40 + i * 5) % 14
    screen.rect(24 + (i * 2) % 5, y, 1, 2, dim("#3caaff", k), true)
  end
end

local function drop(x, y, color)
  screen.pixel(x + 1, y, color)
  screen.rect(x, y + 1, 3, 2, color, true)
  screen.pixel(x + 1, y + 3, color)
end

return {
  input = function()
    if input.control == "watered" then
      splash = true
      if known then state.watered = now else held = true end
    end
  end,
  frame = function(ctx)
    if splash then pour, splash = ctx.monoMs + 3500, false end
    if pour and ctx.monoMs >= pour then pour = nil end
    -- with no clock the days can't be counted, so nothing saved changes
    known = ctx.timeValid ~= false and (ctx.epochSec or 0) >= 1735689600
    if not known then
      local k = ctx.night and 0.5 or 1
      plant(1, false, "happy", ctx, k)
      pot("happy", k, ctx.monoMs % 4100 < 160)
      if pour then watering(ctx.monoMs, k) end
      screen.text("WAITING FOR", pour and 54 or WORDS, 14, 8, dim("#a1b5bd", k))
      screen.text("THE CLOCK", pour and 54 or WORDS, 25, 8, dim("#a1b5bd", k))
      return
    end
    now = ctx.epochSec
    if held then state.watered, held = now, false end
    state.born = state.born or now
    state.watered = state.watered or now
    -- a clock that went back counts from now and keeps what was saved
    local watered = math.min(state.watered, now)
    local days = EVERY[settings.every] or 7
    local every = days * DAY
    local left = watered + every - now
    local f = (now - watered) / every
    state.mood = f < 0.8 and "happy" or f < 1 and "thirsty" or "wilting"
    if left <= 0 then
      state.next = "now"
    elseif left < DAY then
      state.next = "in " .. math.ceil(left / 3600) .. " h"
    else
      local d = math.ceil(left / DAY)
      state.next = "in " .. d .. (d == 1 and " day" or " days")
    end
    local weeks = math.max(0, now - state.born) // (7 * DAY)
    local k = ctx.night and 0.5 or 1
    local mood = pour and "happy" or state.mood
    plant(math.min(4, 1 + weeks), weeks >= 5, mood, ctx, k)
    pot(mood, k, ctx.monoMs % 4100 < 160)
    if pour then
      watering(ctx.monoMs, k)
      screen.text("THANK", 54, 14, 9, dim("#ffffff", k))
      screen.text("YOU", 54, 26, 9, dim("#ffffff", k))
      return
    end
    local wet, dry = dim("#3caaff", k), dim("#1c3a52", k)
    if left <= 0 then
      local on = (ctx.monoMs // 700) % 2 == 0
      screen.text("WATER ME", WORDS, 20, 11, dim(on and "#ffffff" or "#8fb0c4", k))
      for i = 0, 2 do drop(WORDS + 1 + i * 6, 24 + ((ctx.monoMs // 250 + i) % 3 == 0 and 1 or 0), wet) end
      return
    end
    screen.text("WATER IN", WORDS, 8, 6, dim("#8fa6b4", k))
    local hours = left < DAY
    local n = hours and math.ceil(left / 3600) or math.ceil(left / DAY)
    local unit = hours and (n == 1 and " HOUR" or " HOURS") or (n == 1 and " DAY" or " DAYS")
    screen.text(n .. unit, WORDS, 21, 11, dim(state.mood == "happy" and "#ffffff" or "#ffd880", k))
    -- a drop for each day, and the ones left are full
    for i = 0, days - 1 do drop(WORDS + 1 + i * 6, 25, i < math.ceil(left / DAY) and wet or dry) end
  end
}
