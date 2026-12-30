-- a small pet in its own room + it wanders, plays with a ball, naps on its cushion at night, gets hungry after
-- 6 hours, eats when you feed it, and hearts float up when you pet it + nothing leaves the board
local HUNGRY, STARVING = 6 * 3600, 12 * 3600
local BOWL = 111            -- the bowl's left edge
local FLOOR = 28            -- the row its feet stand on
local BED = 34              -- the cushion's left edge
local now, mono = 0, 0
local fed_ask, pet_ask, eat_until, love_until = false, false, nil, nil
local known, held = false, false   -- whether the clock is set, and a meal that waits for it

-- the pet facing right: b body, d shade, l light belly, i inner ear, c cheek, e eye, w its glint, n nose
local PET = {
  "....bb........bb....",
  "...bibb......bbib...",
  "...biibbbbbbbbiib...",
  "...bbbbbbbbbbbbbb...",
  "..bbbbbbbbbbbbbbbb..",
  "..bbbbbbbewbbbbewb..",
  ".dbbbbbbbeebbbbeeb..",
  ".dbbbbbbbeebnnbeeb..",
  ".dbbbbbbccbbbbbbcc..",
  ".dbbbbbbbblllllbbb..",
  ".ddbbbbbblllllllbb..",
  "..ddbbbbblllllllb...",
  "...dddbbbblllllb....",
}
local CURLED = {
  ".....bb.....bb........",
  "....biib...biibbbb....",
  "...bbbbbbbbbbbbbbbbb..",
  "..bbbbbbbbbbbbbbbbbbb.",
  "..bbeeebbbeeebbbbbbbd.",
  "..bccbbnnbbccbbbbbbdd.",
  "..bbbbbbbbbbbbbbbbddd.",
  "...bbbbbbbbddddddddd..",
}
local WIDE = #PET[1]

local function parts(hex)
  return tonumber(hex:sub(2, 3), 16) or 255, tonumber(hex:sub(4, 5), 16) or 183, tonumber(hex:sub(6, 7), 16) or 201
end

local function mix(hex, k, to, u)
  -- the color at brightness k, moved u of the way to another
  local r, g, b = parts(hex)
  if to then
    local r2, g2, b2 = parts(to)
    r, g, b = r + (r2 - r) * u, g + (g2 - g) * u, b + (b2 - b) * u
  end
  local function level(v) return math.max(0, math.min(255, math.floor(v * k))) end
  return (level(r) << 16) | (level(g) << 8) | level(b)
end

-- the pet's colors, kept until its color or the light changes
local coat, coatKey
local function fur(k)
  local color = settings.color or "#FFB7C9"
  local key = color .. k
  if key ~= coatKey then
    coatKey = key
    coat = {b = mix(color, k), d = mix(color, k * 0.62), l = mix(color, k, "#ffffff", 0.6), i = mix(color, k * 0.8, "#ff4f7a", 0.5),
            c = mix("#ff6f8f", k), e = 0x000000, w = mix("#ffffff", k), n = mix("#7a2a3c", k)}
  end
  return coat
end

local function sprite(rows, x, y, dir, colors, blink)
  -- each row in runs of one color + mirrored when it faces left
  for j = 1, #rows do
    local row, n = rows[j], #rows[j]
    local i = 1
    while i <= n do
      local c = row:sub(i, i)
      local last = i
      while last < n and row:sub(last + 1, last + 1) == c do last = last + 1 end
      if c ~= "." then
        if blink and (c == "e" or c == "w") and j ~= 7 then c = "b" end
        local left = dir > 0 and x + i - 1 or x + n - last
        screen.rect(left, y + j - 1, last - i + 1, 1, colors[c], true)
      end
      i = last + 1
    end
  end
end

local function heart(x, y, color)
  -- 7 wide and 6 tall
  screen.rect(x + 1, y, 2, 1, color, true)
  screen.rect(x + 4, y, 2, 1, color, true)
  screen.rect(x, y + 1, 7, 2, color, true)
  screen.rect(x + 1, y + 3, 5, 1, color, true)
  screen.rect(x + 2, y + 4, 3, 1, color, true)
  screen.pixel(x + 3, y + 5, color)
end

local function disc(x, y, color)
  screen.rect(x + 1, y, 3, 5, color, true)
  screen.rect(x, y + 1, 5, 3, color, true)
end

local function sky(hour)
  -- the window's color by the hour, and whether it is dark out
  if hour >= 7 and hour < 17 then return "#1f7fd0", false end
  if hour == 6 or hour == 17 or hour == 18 then return "#c8602c", false end
  return "#0c1a44", true
end

local function room(ctx, k)
  -- the floor
  screen.rect(1, FLOOR + 1, 126, 1, mix("#6a4426", k), true)
  screen.rect(1, FLOOR + 2, 126, 1, mix("#38220f", k), true)
  -- the window, with the hour's own sky
  local color, dark = sky(ctx.hour or 12)
  screen.rect(5, 2, 23, 15, mix("#8a6a48", k), true)
  screen.rect(6, 3, 21, 13, mix(color, k * 0.75), true)
  if dark then
    disc(19, 5, mix("#e8e4d0", k))
    for i = 0, 3 do
      local on = (mono // 700 + i) % 4 ~= 0
      screen.pixel(8 + i * 4, 5 + (i * 5) % 8, mix("#ffffff", k * (on and 0.8 or 0.3)))
    end
  else
    disc(19, 5, mix("#ffd23c", k))
    -- a cloud drifts by
    local cx = 6 + (mono // 900) % 34 - 8
    for i = 0, 6 do
      local x = cx + i
      if x >= 6 and x <= 26 then
        screen.rect(x, (i > 1 and i < 5) and 10 or 11, 1, (i > 1 and i < 5) and 3 or 2, mix("#dfe8f0", k * 0.9), true)
      end
    end
  end
  screen.rect(16, 3, 1, 13, mix("#8a6a48", k), true)
  screen.rect(4, 17, 25, 1, mix("#b08a5c", k), true)
end

local function cushion(k)
  screen.rect(BED, FLOOR - 1, 30, 2, mix("#5a4fd0", k), true)
  screen.rect(BED + 2, FLOOR - 2, 26, 1, mix("#7a70f0", k), true)
end

local function bowl(k, food)
  for i = 1, food do screen.rect(BOWL + i * 2 - 1, 23 - (i % 3 == 2 and 1 or 0), 2, 2, mix("#d88838", k), true) end
  screen.rect(BOWL, 25, 14, 1, mix("#8fd0ff", k), true)
  screen.rect(BOWL + 1, 26, 12, 3, mix("#3c9aff", k), true)
end

local function spot(w)
  -- where the pet heads in window w, 32 to 86
  local h = (w * 1103515245 + 12345) % 2147483648
  return 32 + (h // 65536) % 55
end

local function walk(ms, slow)
  -- 5 s windows: walk to the next spot, then sit + slow (hungry) windows are 7 s
  local span = slow and 7000 or 5000
  local w = ms // span
  local a, b = spot(w - 1), spot(w)
  local pace = slow and 0.014 or 0.026   -- LEDs a millisecond
  local t = ms % span
  local need = math.abs(b - a) / pace
  if t >= need then return b, b >= a and 1 or -1, false end
  return math.floor(a + (b - a) * t / need + 0.5), b >= a and 1 or -1, true
end

local PLAY = 9000   -- a game of ball
local function play(t)
  -- the ball rolls off, the pet runs after it, and it rolls back: the pet's x, dir, moving, then the ball's x and height
  local u = t / PLAY
  local ball
  if u < 0.5 then ball = 60 + 42 * (1 - (1 - u * 2) ^ 2) else ball = 102 - 60 * (1 - (2 - u * 2) ^ 2) end
  local lag = math.max(0, u - 0.08)
  local chase
  if lag < 0.5 then chase = 58 + 42 * (1 - (1 - lag * 2) ^ 2) else chase = 100 - 60 * (1 - (2 - lag * 2) ^ 2) end
  local hop = math.floor(math.abs(math.sin(u * 22)) * 6 * (1 - (u * 2 % 1)))
  -- it runs up behind the ball and stops short of the bowl, then turns and follows it home
  local x
  if u < 0.5 then x = math.min(chase - WIDE, BOWL - WIDE - 3) else x = math.min(chase + 6, BOWL - WIDE - 3) end
  return math.floor(x), u < 0.54 and 1 or -1, true, math.floor(ball), hop
end

local function feet(x, dir, step, k, colors)
  -- two feet that trade places as it walks
  local a, b = 5, 12
  if dir < 0 then a, b = 6, 13 end
  local up = step == 1
  screen.rect(x + a, FLOOR - (up and 1 or 0), 3, 1, colors.d, true)
  screen.rect(x + b, FLOOR - (up and 0 or 1), 3, 1, colors.d, true)
end

local function tail(x, y, dir, colors, wag)
  -- it wags at the back
  local bx = dir > 0 and x or x + WIDE - 1
  local s = dir > 0 and -1 or 1
  screen.rect(bx, y + 8, 1, 3, colors.b, true)
  screen.pixel(bx + s, y + 7 - wag, colors.b)
  screen.pixel(bx + s, y + 8 - wag, colors.b)
  screen.pixel(bx + s * 2, y + 6 - wag, colors.b)
end

return {
  input = function()
    if input.control == "feed" then
      fed_ask = true
      if known then state.fed = now else held = true end
    elseif input.control == "pet" then
      pet_ask = true
    end
  end,
  frame = function(ctx)
    mono = ctx.monoMs
    -- with no clock there is no telling when it last ate, so nothing saved changes and it doesn't ask
    known = ctx.timeValid ~= false and (ctx.epochSec or 0) >= 1735689600
    if known then
      now = ctx.epochSec
      if held then state.fed, held = now, false end
      state.fed = state.fed or now
    end
    if fed_ask then eat_until, fed_ask = mono + 4000, false end
    if pet_ask then love_until, pet_ask = mono + 3000, false end
    if eat_until and mono >= eat_until then eat_until = nil end
    if love_until and mono >= love_until then love_until = nil end
    local hungry = known and now - state.fed or 0   -- below 0 while the clock is back
    local asleep = settings.sleep ~= false and ctx.night
    local mood = asleep and "sleeping" or hungry >= STARVING and "very hungry" or hungry >= HUNGRY and "hungry" or
      "happy"
    if known then state.mood = mood end
    local k = ctx.night and 0.5 or 1
    local colors = fur(k)
    room(ctx, k)
    cushion(k)
    bowl(k, eat_until and math.min(6, math.ceil((eat_until - mono) / 700)) or 0)
    if asleep then
      -- curled up on the cushion, breathing
      local breath = (mono // 1400) % 2
      sprite(CURLED, BED + 4, FLOOR - 9, 1, colors)
      if breath == 1 then screen.rect(BED + 13, FLOOR - 9, 7, 1, colors.b, true) end
      screen.rect(BED + 7, FLOOR - 5, 6, 1, colors.b, true)
      screen.rect(BED + 7, FLOOR - 4, 3, 1, 0x000000, true)
      screen.rect(BED + 14, FLOOR - 5, 3, 1, colors.b, true)
      screen.rect(BED + 14, FLOOR - 4, 3, 1, 0x000000, true)
      for i = 0, 2 do
        local t = (mono + i * 1400) % 4200
        screen.text("z", BED + 28 + t // 260, FLOOR - 9 - t // 400, t < 2100 and 6 or 8, mix("#9fb8e8", k * (1.2 - t / 4200)))
      end
      return
    end
    local x, dir, moving, ball, hop
    local round = mono % 40000
    if eat_until then
      x, dir, moving = BOWL - WIDE + 1, 1, false
    elseif hungry < HUNGRY and not love_until and round >= 26000 and round < 26000 + PLAY then
      x, dir, moving, ball, hop = play(round - 26000)
    else
      x, dir, moving = walk(mono, hungry >= HUNGRY)
    end
    local step = moving and (mono // 160) % 2 or 0
    local y = FLOOR - #PET - ((moving and step == 0) and 1 or 0)
    if eat_until and (mono // 220) % 2 == 0 then y = y + 1 end
    tail(x, y, dir, colors, (mood == "happy" and (mono // 240) % 2 == 0) and 1 or 0)
    if moving then feet(x, dir, step, k, colors) else
      screen.rect(x + 4, FLOOR, 5, 1, colors.d, true)
      screen.rect(x + 11, FLOOR, 5, 1, colors.d, true)
    end
    sprite(PET, x, y, dir, colors, (mono % 3600) < 150)
    if ball then
      screen.rect(ball, FLOOR - 4 - hop, 4, 5, mix("#ff4040", k), true)
      screen.rect(ball - 1, FLOOR - 3 - hop, 6, 3, mix("#ff4040", k), true)
      screen.rect(ball + (mono // 120) % 3, FLOOR - 3 - hop, 1, 2, mix("#ffffff", k), true)
    end
    if love_until then
      local t = 3000 - (love_until - mono)
      for i = 0, 1 do
        local rise = (t + i * 750) % 1500 // 110
        local hy = y - 1 - rise
        if hy > 0 then heart(x + 1 + i * 11, hy, mix("#ff3b5c", k * (1.1 - rise / 20))) end
      end
    elseif mood ~= "happy" and (mood == "hungry" or (mono // 500) % 2 == 0) then
      -- it thinks of its bowl
      local bx = x + WIDE + 1
      screen.pixel(bx - 2, y + 2, mix("#c8ced8", k))
      screen.rect(bx - 1, y - 2, 2, 2, mix("#c8ced8", k), true)
      screen.rect(bx + 1, 2, 16, 10, mix("#c8ced8", k), false)
      screen.rect(bx + 4, 7, 10, 2, mix("#3c9aff", k), true)
      screen.rect(bx + 5, 9, 8, 1, mix("#3c9aff", k), true)
      screen.rect(bx + 5, 5, 3, 2, mix("#d88838", k), true)
      screen.rect(bx + 9, 5, 3, 2, mix("#d88838", k), true)
    end
  end
}
