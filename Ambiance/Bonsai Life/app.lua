-- a bonsai on a shelf by a wide window, with the season outside: blossoms and petals in spring, deep green in summer,
-- red hills and falling leaves in fall, and snow on bare branches in winter + a scroll, a paper lantern that warms the
-- room at night, and tea that steams + the season follows the date (flipped south of the equator) or the one you pick
-- + with the room off, the tree alone on black + nothing leaves the board
local SEASONS = {["Spring"] = "spring", ["Summer"] = "summer", ["Fall"] = "fall", ["Winter"] = "winter"}
local BY_MONTH = {"winter", "winter", "spring", "spring", "spring", "summer", "summer", "summer", "fall", "fall", "fall",
                  "winter"}
-- the sky high and low, far and near hills, leaves dark to lit, what falls
local LOOK = {
  spring = {0x5A9CD8, 0xF4D4DC, 0x9CB4C0, 0x74A878, {0x1C5C30, 0x338C44, 0x62B858, 0xFFA0C8, 0xFFD8E8}, 0xFFB0D0},
  summer = {0x2C80D0, 0xA4DCEC, 0x5C98A8, 0x2F8458, {0x0C4A28, 0x1C7838, 0x38A848, 0x74D05C, 0xB4EC78}, 0x74D05C},
  fall = {0xB06848, 0xFFD090, 0xB87058, 0x944030, {0x74200C, 0xB43C14, 0xEC6C1C, 0xFF9C34, 0xFFD064}, 0xFF9C34},
  winter = {0x6C88AC, 0xD8E4F0, 0xA8BCD4, 0xC8D4E8, {0x9CB0CC, 0xC4D4E8, 0xE8F0FC, 0xFFFFFF, 0xFFFFFF}, 0xF0F6FF},
}
local PADS = {{48, 14, 9, 3}, {82, 11, 9, 3}, {67, 6, 9, 3}, {56, 10, 6, 2}, {76, 15, 5, 1}}   -- center, half sizes
local TWIGS = {{61, 18, 49, 15}, {65, 14, 81, 11}, {66, 13, 67, 7}, {62, 16, 56, 10}, {68, 14, 76, 15}}
local BARE = {{49, 15, 44, 12}, {53, 16, 51, 12}, {81, 11, 87, 9}, {75, 12, 77, 8}, {67, 7, 63, 3}, {67, 8, 71, 4},
              {56, 10, 53, 7}, {76, 15, 80, 15}}
local TRUNK = {{64, 23, 5}, {63, 22, 4}, {62, 21, 4}, {61, 20, 4}, {61, 19, 3}, {61, 18, 3}, {61, 17, 3}, {62, 16, 3},
               {63, 15, 3}, {64, 14, 3}, {65, 13, 2}, {66, 12, 2}}
local LEFT, RIGHT, TOP, SILL = 26, 101, 1, 27

local function mix(a, b, t)
  local ar, ag, ab = a >> 16, a >> 8 & 255, a & 255
  local br, bg, bb = b >> 16, b >> 8 & 255, b & 255
  return math.floor(ar + (br - ar) * t) << 16 | math.floor(ag + (bg - ag) * t) << 8 | math.floor(ab + (bb - ab) * t)
end

local function hash(n)
  return ((n * 1103515245 + 12345) % 2147483648) // 65536
end

-- each pad's leaves, once: how far from its center and how lit
local LEAVES = {}
for i, p in ipairs(PADS) do
  local list = {}
  for dy = -p[4], p[4] + 1 do
    local half = math.floor(p[3] * math.sqrt(math.max(0, 1 - (dy / (p[4] + 0.9)) ^ 2)) + 0.5)
    if dy == p[4] + 1 then half = p[3] - 3 end
    for dx = -half, half do
      local h = hash(dx * 31 + dy * 577 + i * 97)
      local tone = 3 - (dy * 1.5 + dx * 1.2 / p[3]) / p[4] + (h % 5 == 0 and 1 or h % 5 == 1 and -1 or 0)
      if dy <= p[4] or h % 2 == 0 then
        list[#list + 1] = {dx, dy, math.max(1, math.min(5, math.floor(tone + 0.5)))}
      end
    end
  end
  LEAVES[i] = list
end

local function hills(x, near)
  if near then return 21 + math.floor(math.sin(x * 0.09 + 1) * 1.6 + math.sin(x * 0.23) * 0.8) end
  return 16 + math.floor(math.sin(x * 0.07 + 4) * 3 + math.sin(x * 0.19 + 1) * 1.3)
end

local kept, art   -- the colors of the season, the hour, and the pot
local function paint(season, night, pot, room)
  local look, a = LOOK[season], {}
  local dusk = night and 0.86 or 0
  a.sky = {}
  for y = TOP, SILL - 1 do
    local d = (y - TOP) / (SILL - TOP - 6)
    local day = mix(look[1], look[2], math.min(1, d * d))
    a.sky[y] = night and mix(0x050A24, 0x1C2A58, math.min(1, d)) or day
  end
  a.back = room and a.sky or {}
  a.far, a.near = mix(look[3], 0x101C40, dusk), mix(look[4], 0x0A1430, dusk * 0.95)
  a.lip = mix(a.near, night and 0x8090C0 or 0xFFFFFF, 0.22)
  a.leaf = {}
  for i, c in ipairs(look[5]) do a.leaf[i] = mix(c, night and 0x201830 or c, night and 0.42 or 0) end
  a.falls = mix(look[6], 0x202038, night and 0.4 or 0)
  a.wall = {}
  for y = 0, 27 do a.wall[y] = night and mix(0x1C1210, 0x2C1C16, y / 27) or mix(0x4A3830, 0x5E483A, y / 27) end
  local k = night and 0.45 or 0
  a.frame, a.frameLit = mix(0x6A4024, 0x180C08, k), mix(0xA06A3C, 0x2C180E, k)
  a.wood = {mix(0xC08048, 0x3A2010, k), mix(0x8A5630, 0x28160C, k), mix(0x6E4226, 0x20100A, k), mix(0x58341E, 0x180C08, k)}
  a.bark = {mix(0x3A2418, 0x120A10, k), mix(0x6E4A30, 0x201420, k), mix(0xA87C50, 0x382838, k)}
  a.pot = {mix(pot, 0xFFFFFF, night and 0.2 or 0.45), mix(pot, 0x000000, night and 0.35 or 0), mix(pot, 0x000000, night and 0.55 or 0.35),
           mix(pot, 0x000000, night and 0.7 or 0.55)}
  a.moss = {mix(0x5C9034, 0x142010, k), mix(0x8CBC48, 0x203018, k)}
  a.paper, a.ink, a.seal = mix(0xE0D0AC, 0x3C2C24, k * 1.5), mix(0x302820, 0x0C0808, k), mix(0xC83828, 0x401018, k)
  a.cup, a.cupLit = mix(0x7C9484, 0x202830, k), mix(0xB8CCB8, 0x384848, k)
  a.glow = {}
  if night then for i = 1, 6 do a.glow[i] = mix(0x2A1A14, 0xB06428, (i / 6) ^ 2 * 0.6) end end
  a.lamp = night and {0xD87828, 0xFFB054, 0xFFE0A0} or {0xB09878, 0xD8C49C, 0xECDCB8}
  return a
end

local function wall(a, ms, night)
  for y = 0, 27 do screen.rect(0, y, 128, 1, a.wall[y]) end
  if night then   -- the lantern's light, wide to close
    local breath = math.sin(ms / 2600) > 0.4 and 1 or 0
    for i = 1, 6 do screen.circle(114, 11, 20 - i * 2 - (i < 3 and breath or 0), a.glow[i]) end
  end
  -- a scroll with one brush circle
  screen.rect(8, 2, 11, 1, a.frameLit)
  screen.rect(9, 3, 9, 20, a.paper)
  screen.rect(8, 23, 11, 1, a.frameLit)
  for i = 0, 10 do
    local t = i * 0.52 - 1.2
    screen.pixel(math.floor(13.5 + math.cos(t) * 2.9), math.floor(9.5 + math.sin(t) * 3.4), a.ink)
  end
  screen.rect(13, 17, 1, 3, a.ink)
  screen.rect(11, 20, 2, 2, a.seal)
  -- the lantern
  screen.rect(114, 0, 1, 4, a.ink)
  screen.rect(112, 4, 5, 1, a.ink)
  for y = 5, 17 do
    local half = (y == 5 or y == 17) and 3 or (y == 6 or y == 16) and 4 or 5
    local rib = (y - 5) % 3 == 2
    screen.rect(114 - half, y, half * 2 + 1, 1, a.lamp[rib and 1 or 2])
    if not rib then screen.rect(114 - half + 2, y, half * 2 - 3, 1, a.lamp[(y > 7 and y < 16) and 3 or 2]) end
  end
  screen.rect(112, 18, 5, 1, a.ink)
  screen.rect(114, 19, 1, 3, a.seal)
end

local function outside(a, ms, night, season)
  for y = TOP, SILL - 1 do screen.rect(LEFT, y, RIGHT - LEFT + 1, 1, a.sky[y]) end
  if night then
    for i = 1, 16 do
      local x, y = LEFT + 1 + hash(i * 17) % 74, TOP + hash(i * 29) % 13
      screen.pixel(x, y, mix(a.sky[y], 0xC8D4F8, 0.4 + 0.25 * math.sin(ms / 1300 + i * 2)))
    end
    screen.circle(93, 6, 3, 0xF0E8D0)
    screen.pixel(92, 5, 0xD0C8B8)
  else   -- a long cloud goes by
    local x = LEFT - 24 + ms // 900 % 104
    for i, row in ipairs({{5, 9}, {1, 18}, {-2, 24}}) do
      local from, to = math.max(LEFT, x + row[1]), math.min(RIGHT, x + row[1] + row[2])
      if to >= from then screen.rect(from, 2 + i, to - from + 1, 1, mix(a.sky[2 + i], 0xFFFFFF, 0.3 + i * 0.08)) end
    end
    if season ~= "winter" then screen.circle(94, 6, 3, season == "fall" and 0xFFE0A0 or 0xFFF6D8) end
  end
  for x = LEFT, RIGHT do
    local far, near = hills(x, false), hills(x, true)
    screen.rect(x, far, 1, near - far, a.far)
    screen.rect(x, near, 1, SILL - near, a.near)
    screen.pixel(x, near, a.lip)
  end
end

local function fallers(ms, count, color, speed, drift, a)
  -- each on its own loop past the window, behind the tree
  for i = 1, count do
    local period = 7000 + hash(i) % 5000
    local t = ((ms + hash(i * 7) % period) % period) / period
    local x = LEFT + (hash(i * 13) % 76 + math.floor(drift * t * 26 + math.sin(t * 9 + i) * 2.4)) % 76
    local y = TOP + math.floor(t * 26 * speed) % 26
    screen.pixel(x, y, i % 3 == 0 and mix(color, a.back[y] or 0, 0.45) or color)
  end
end

local function shelf(a, ms, night)
  screen.rect(LEFT - 1, 0, RIGHT - LEFT + 3, 1, a.frameLit)
  screen.rect(LEFT - 1, 1, 1, 26, a.frameLit)
  screen.rect(RIGHT + 1, 1, 1, 26, a.frame)
  for i = 1, 4 do screen.rect(0, 27 + i, 128, 1, a.wood[i]) end
  screen.rect(0, 27, 128, 1, a.frame)
  for i = 1, 9 do screen.rect(hash(i * 41) % 120, 29 + i % 3, 5 + i, 1, a.wood[4]) end   -- grain
  screen.rect(47, 31, 35, 1, a.wood[4])
  screen.rect(50, 30, 30, 1, a.wood[4])
  -- tea, and its steam
  screen.rect(91, 25, 7, 1, a.cupLit)
  screen.rect(91, 26, 7, 2, a.cup)
  screen.rect(92, 28, 5, 1, a.cup)
  screen.pixel(91, 26, a.cupLit)
  for i = 0, 5 do
    local t = (ms / 3400 + i / 6) % 1
    local y = math.floor(24 - t * 9)
    local x = math.floor(94.5 + math.sin(t * 7 + ms / 1700) * (0.5 + t * 1.6))
    screen.pixel(x, y, mix(a.sky[y], 0xFFFFFF, (night and 0.4 or 0.6) * (1 - t)))
  end
end

local function potted(a, winter)
  screen.rect(50, 24, 29, 1, a.pot[1])
  screen.rect(50, 25, 29, 1, a.pot[2])
  for i = 0, 2 do
    screen.rect(52, 26 + i, 25, 1, a.pot[2])
    screen.rect(69, 26 + i, 8, 1, a.pot[3])
  end
  screen.rect(54, 26, 3, 2, a.pot[1])
  screen.rect(53, 29, 4, 1, a.pot[4])
  screen.rect(72, 29, 4, 1, a.pot[4])
  screen.rect(53, 23, 23, 1, winter and 0xE8F0FC or a.moss[1])
  if not winter then for i = 1, 8 do screen.pixel(53 + hash(i * 23) % 23, 23, a.moss[2]) end end
end

local function trunk(a, winter)
  for _, t in ipairs(TWIGS) do
    screen.line(t[1], t[2], t[3], t[4], a.bark[2])
    screen.line(t[1], t[2] + 1, (t[1] + t[3]) // 2, (t[2] + t[4]) // 2 + 1, a.bark[1])
  end
  for _, p in ipairs(TRUNK) do
    screen.rect(p[1] - 1, p[2], p[3], 1, a.bark[2])
    screen.pixel(p[1] - 1, p[2], a.bark[3])
    screen.pixel(p[1] + p[3] - 2, p[2], a.bark[1])
  end
  screen.rect(59, 23, 3, 1, a.bark[2])
  if not winter then return end
  for _, b in ipairs(BARE) do screen.line(b[1], b[2], b[3], b[4], a.bark[2]) end
  for _, t in ipairs(TWIGS) do screen.line(t[1] + (t[3] > t[1] and 2 or -2), t[2] - 1, t[3], t[4] - 1, a.leaf[3]) end
  for _, b in ipairs(BARE) do screen.pixel(b[3], b[4] - 1, a.leaf[4]) screen.pixel((b[1] + b[3]) // 2, (b[2] + b[4]) // 2 - 1, a.leaf[2]) end
end

return {
  frame = function(ctx)
    local season = SEASONS[settings.season]
    if settings.season == "By the date" or not season then
      local m = ctx.month or 1
      if ctx.lat and ctx.lat < 0 then m = (m + 5) % 12 + 1 end
      season = BY_MONTH[m]
    end
    state.season = season
    local night, ms = ctx.night and true or false, ctx.monoMs
    local pot = settings.pot or "#3C6E8C"
    local room = settings.room ~= false
    local key = season .. (night and "n" or "d") .. (room and "r" or "b") .. pot
    if key ~= kept then kept, art = key, paint(season, night, tonumber(pot:sub(2, 7), 16) or 0x3C6E8C, room) end
    local a, winter = art, season == "winter"

    if room then
      wall(a, ms, night)
      outside(a, ms, night, season)
    end
    -- now and then a gust brings more down
    local gust = ms % 52000 < 9000
    if winter then fallers(ms, gust and 40 or 26, a.falls, 1, 0.3, a)
    elseif season == "summer" then
      if night then   -- fireflies over the hills
        for i = 1, 7 do
          local x = LEFT + 8 + hash(i * 17) % 58 + math.floor(math.sin(ms / 2300 + i * 1.9) * 5)
          local y = 12 + hash(i * 19) % 10 + math.floor(math.cos(ms / 1900 + i) * 2)
          local lit = math.sin(ms / 900 + i * 2.1)
          if lit > 0 then screen.pixel(x, y, mix(a.back[y] or 0, 0xD8FF60, lit)) end
        end
      end
    else fallers(ms, gust and 26 or 11, a.falls, 0.95, 1, a) end
    if room then shelf(a, ms, night) else screen.rect(40, 30, 49, 1, a.wood[2]) end
    potted(a, winter)
    trunk(a, winter)
    if winter then return end
    for i, p in ipairs(PADS) do
      local x = p[1] + math.floor(math.sin(ms / 3100 + i * 1.7) * (gust and 1.2 or 0.75) + 0.5)
      for _, l in ipairs(LEAVES[i]) do screen.pixel(x + l[1], p[2] + l[2], a.leaf[l[3]]) end
    end
    -- a butterfly in the warm months, by day
    local t = (ms + 20000) % 46000 / 11000
    if not night and season ~= "fall" and t < 1 then
      local x = math.floor(LEFT + 2 + t * 70)
      local y = math.floor(9 + math.sin(t * 17) * 3 - math.sin(t * 3.14) * 5)
      local wing = season == "spring" and 0xFFF4B0 or 0x50B8FF
      if y < 1 then y = 1 end
      screen.pixel(x, y, 0x201820)
      local open = ms // 160 % 2
      screen.pixel(x - 1, y - open, wing)
      screen.pixel(x + 1, y - open, wing)
      if open == 1 then screen.pixel(x - 1, y, wing) screen.pixel(x + 1, y, wing) end
    end
  end
}
