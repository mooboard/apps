-- Trivia's board part + the game runs on the server, which sends the whole picture as an input event whenever it changes
-- and every few seconds, and this draws it: the code to scan, the category, the seconds, the reveal, the scores, and the
-- winner + it knows no answers and asks nothing + the room's lights and sounds are the game moments every game has
-- a letter's step at each size, in quarters of a light, as the board's own type sets it
local WIDTHS = {
  [6] = {12, 12, 20, 24, 24, 36, 28, 12, 16, 16, 20, 24, 12, 20, 12, 16, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 12, 12, 24, 24, 24, 20, 36, 28, 28, 28, 28, 24, 24, 28, 28, 12, 16, 28, 24, 32, 28, 32, 24, 32, 28, 24, 24, 28, 28, 40, 28, 24, 24, 16, 16, 16, 24, 20, 16, 24, 24, 20, 24, 24, 16, 24, 24, 12, 12, 20, 16, 32, 24, 24, 24, 24, 16, 20, 16, 24, 20, 32, 24, 20, 20, 16, 12, 16, 24},
  [8] = {12, 12, 20, 28, 28, 40, 32, 12, 16, 16, 20, 28, 12, 20, 12, 12, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 12, 12, 28, 28, 28, 20, 44, 32, 32, 32, 32, 28, 24, 32, 36, 12, 16, 28, 24, 40, 32, 36, 28, 36, 32, 28, 28, 32, 32, 48, 28, 28, 28, 16, 12, 16, 28, 24, 16, 24, 28, 20, 28, 24, 16, 28, 24, 12, 12, 24, 16, 40, 24, 24, 28, 28, 16, 20, 16, 24, 24, 36, 24, 24, 20, 16, 12, 16, 28},
  [9] = {12, 12, 24, 28, 28, 48, 36, 12, 16, 16, 24, 28, 12, 20, 12, 13, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 12, 12, 28, 28, 28, 24, 48, 36, 36, 32, 40, 28, 28, 36, 40, 16, 16, 32, 28, 44, 36, 40, 32, 40, 36, 32, 32, 36, 36, 56, 32, 32, 32, 16, 16, 16, 28, 24, 20, 28, 28, 24, 28, 28, 20, 32, 28, 12, 12, 28, 16, 44, 28, 28, 28, 28, 20, 24, 20, 28, 28, 44, 28, 28, 24, 20, 16, 20, 28},
  [11] = {16, 16, 28, 36, 36, 60, 44, 16, 24, 24, 28, 36, 16, 28, 16, 17, 36, 36, 36, 36, 36, 36, 36, 36, 36, 36, 16, 16, 36, 36, 36, 28, 56, 44, 44, 40, 48, 36, 36, 44, 48, 20, 24, 40, 36, 52, 44, 48, 40, 48, 44, 40, 40, 44, 44, 68, 40, 41, 36, 24, 20, 24, 36, 32, 24, 32, 36, 28, 36, 32, 24, 36, 36, 16, 16, 32, 20, 56, 36, 36, 36, 36, 24, 28, 21, 36, 35, 55, 36, 35, 28, 24, 20, 24, 36},
  [13] = {20, 16, 32, 44, 44, 68, 52, 16, 24, 24, 32, 44, 16, 32, 16, 21, 44, 44, 44, 44, 44, 44, 44, 44, 44, 44, 16, 16, 44, 44, 44, 32, 68, 52, 48, 48, 56, 44, 40, 52, 56, 20, 24, 48, 40, 64, 52, 56, 48, 56, 48, 44, 44, 52, 52, 80, 48, 45, 44, 24, 24, 24, 44, 36, 28, 40, 44, 36, 44, 40, 28, 44, 44, 20, 20, 40, 24, 64, 44, 40, 44, 44, 28, 36, 25, 40, 43, 63, 40, 39, 36, 28, 20, 28, 44},
}
-- the four answers at each size, and the big seconds, a row of lights as bits
local SHAPES = {
  [7] = {{28,62,127,127,127,62,28}, {8,8,127,62,28,62,34}, {54,127,127,62,28,28,8}, {30,60,56,126,28,48,32}},
  [11] = {{248,508,1022,2047,2047,2047,2047,2047,1022,508,248}, {32,32,112,248,2047,1022,508,508,508,396,260}, {396,1022,2047,2047,2047,1022,508,248,112,112,32}, {124,120,248,240,510,1020,1016,112,96,192,0}},
  [15] = {{992,4088,8188,16382,16382,32767,32767,32767,32767,32767,16382,16382,8188,4088,992}, {128,128,448,448,992,32767,16382,8188,4088,2032,4088,4088,3960,3096,0}, {0,8060,16382,32767,32767,32767,32767,16382,8188,4088,2032,992,448,448,0}, {504,1016,1008,2032,2016,4094,4092,8184,16368,480,448,896,768,1536,0}},
  [21] = {{16256,65504,131056,262136,524284,1048574,1048574,2097151,2097151,2097151,2097151,2097151,2097151,2097151,1048574,1048574,524284,262136,131056,65504,16256}, {1024,3584,3584,3584,7936,7936,16256,2097151,2097151,1048574,262136,131056,65504,65504,65504,65504,131056,127472,123120,98352,0}, {0,254200,523260,1048574,2097151,2097151,2097151,2097151,2097151,1048574,524284,262136,131056,65504,32704,32704,16256,7936,3584,1024,0}, {8176,8176,16352,16352,32704,65408,65408,130944,131068,262136,262128,524256,524224,7936,7680,7168,14336,12288,24576,16384,0}},
}
local DIGITS = {
  ["0"] = {12, {240,1020,1020,2046,1950,3855,3855,3855,3855,3855,3855,3855,3855,3855,3855,1950,2046,1020,1020,240}},
  ["1"] = {7, {8,28,60,124,124,124,124,28,28,28,28,28,28,28,28,28,127,127,127,127}},
  ["2"] = {12, {496,2044,4092,4094,3646,30,30,30,62,60,124,248,496,496,992,1984,2047,4095,4095,2046}},
  ["3"] = {12, {504,2044,4094,4094,1822,30,30,30,510,508,510,510,31,15,15,3871,4095,4094,2044,504}},
  ["4"] = {12, {24,60,60,124,252,252,508,508,1020,956,1980,1852,3900,4095,4095,4095,1020,60,60,24}},
  ["5"] = {12, {2046,4094,4094,4094,3840,3840,3840,4088,4092,4094,4095,1823,15,15,15,3871,4094,4094,2044,496}},
  ["6"] = {12, {124,510,1023,2047,1990,1920,3840,3896,4092,4094,4095,3983,3855,3855,3855,1935,2046,1022,508,248}},
  ["7"] = {12, {2046,4095,4095,4095,31,30,62,60,124,120,120,248,240,496,480,992,960,960,896,896}},
  ["8"] = {12, {504,1020,2046,2046,3999,3855,1806,1950,2046,1020,2046,2046,3855,3855,3855,3855,4095,2046,1020,504}},
  ["9"] = {12, {496,1016,2044,2046,3870,3855,3855,3855,3871,4095,2047,1023,495,15,30,1598,4094,4092,2040,992}},
}
local ICONS = {
  Animals = {792, 1980, 1980, 1980, 792, 6147, 7919, 7919, 3574, 1016, 2044, 2044, 952},
  Science = {1016, 272, 272, 272, 272, 792, 520, 1220, 1028, 3066, 4094, 4094, 2044},
  World = {496, 1612, 2210, 2322, 8191, 4369, 4369, 4369, 8191, 2322, 2210, 1612, 496},
  History = {64, 496, 2044, 8191, 0, 3302, 3302, 3302, 3302, 3302, 0, 8191, 8191},
  Food = {48, 96, 192, 1980, 4094, 7935, 7679, 7679, 8191, 8191, 4094, 2044, 952},
  Music = {511, 511, 257, 257, 257, 257, 257, 257, 3855, 7967, 7967, 7967, 3598},
  Stories = {0, 3870, 8127, 4321, 5709, 4161, 5709, 4161, 5709, 4161, 8031, 224, 0},
  Sports = {4094, 4094, 6141, 6141, 6141, 6141, 4094, 1016, 496, 224, 224, 1016, 2044},
}

-- the server's words, as {t = "tv"} + every one is the whole picture, so a lost one costs nothing
local tv, off, mono, heard, prev = nil, 0, 0, 0, nil
local bits, told, padAt = {}, {}, nil
local rng = 7

local COLORS = {0x2ee6b0, 0xffb000, 0xff3d7f, 0x4c8dff}   -- circle, star, heart, bolt
local PEOPLE = {0x2ee6b0, 0xffb000, 0xff5c8a, 0x4c8dff, 0xb06bff, 0xff7a2e, 0x7ee03a, 0xe8f0ff}
local CATS = {Animals = 0xffa04d, Science = 0x5ce0ff, World = 0x4c8dff, History = 0xe0b060, Food = 0xff5a4d,
  Music = 0xc77dff, Stories = 0xff7ab8, Sports = 0x7ee03a}
local WHITE, SOFT, GOLD = 0xf2f6ff, 0x9fb0cc, 0xffb000

local floor, min, max, abs, sin = math.floor, math.min, math.max, math.abs, math.sin
local function clamp(v, a, b) return v < a and a or v > b and b or v end
local function ease(u) u = clamp(u, 0, 1) return 1 - (1 - u) * (1 - u) * (1 - u) end
local function shade(c, k)
  if k >= 1 then return c end
  if k <= 0 then return 0 end
  return (floor((c >> 16) * k) << 16) | (floor(((c >> 8) & 255) * k) << 8) | floor((c & 255) * k)
end
local function rand(n) rng = (rng * 1103515245 + 12345) & 0x7fffffff return (rng >> 8) % n end

-- a word's width, as the board sets it
local function wide(s, size)
  local w, row = 0, WIDTHS[size]
  for _, c in utf8.codes(s) do w = w + (row[c - 31] or row[34]) end
  return w / 4
end
local function say(s, x, y, size, c) screen.text(s, floor(x + 0.5), floor(y), size, c) end
local function center(s, x, y, size, c) say(s, x - wide(s, size) / 2, y, size, c) end
local function right(s, x, y, size, c) say(s, x - wide(s, size), y, size, c) end
local function fit(s, room, sizes)
  for _, z in ipairs(sizes) do if wide(s, z) <= room then return z end end
  return sizes[#sizes]
end
-- cut to its room, with no dots + one pass, as is lines(), so a long one of little words costs no more
local function trim(s, room, size)
  local w, row = 0, WIDTHS[size]
  for at, c in utf8.codes(s) do
    w = w + (row[c - 31] or row[34])
    if w > room * 4 then return s:sub(1, max(at, utf8.offset(s, 2)) - 1) end
  end
  return s
end
-- one line, or two as even as they can be + nil when two won't hold it
local function lines(s, room, size)
  local w, row, cuts = 0, WIDTHS[size], {}
  for at, c in utf8.codes(s) do
    if c == 32 and at > 1 and at < #s then cuts[#cuts + 1] = {at, w} end
    w = w + (row[c - 31] or row[34])
  end
  if w <= room * 4 then return {s} end
  local best, least
  for _, cut in ipairs(cuts) do
    local wide = max(cut[2], w - cut[2] - row[1])
    if wide <= room * 4 and (not least or wide < least) then best, least = cut[1], wide end
  end
  return best and {s:sub(1, best - 1), s:sub(best + 1)}
end

-- rows of bits, each run one box
local function draw(rows, width, x, y, c)
  for r = 1, #rows do
    local v, yy = rows[r], y + r - 1
    if v ~= 0 and yy >= 0 and yy < 32 then
      local col = 0
      while col < width do
        if (v >> (width - 1 - col)) & 1 == 1 then
          local e = col
          while e + 1 < width and (v >> (width - 2 - e)) & 1 == 1 do e = e + 1 end
          screen.rect(x + col, yy, e - col + 1, 1, c)
          col = e
        end
        col = col + 1
      end
    end
  end
end
-- a shape with its middle at x, y, in the drawn size nearest the one asked
local function shape(i, size, x, y, c)
  local z = size < 9 and 7 or size < 13 and 11 or size < 18 and 15 or 21
  draw(SHAPES[z][i], z, floor(x + 0.5) - z // 2, floor(y + 0.5) - z // 2, c or COLORS[i])
end
local function number(n, x, y, c)
  local s = tostring(n)
  for i = #s, 1, -1 do
    local d = DIGITS[s:sub(i, i)]
    x = x - d[1]
    draw(d[2], d[1], x, y, c)
    x = x - 2
  end
end

-- once a phase
local function once(key, fn) if not told[key] then told[key] = true fn() end end

local function burst(x, y, n, c)
  for _ = 1, min(n, 70 - #bits) do
    bits[#bits + 1] = {x, y, (rand(100) - 50) / 22, -(rand(100) + 20) / 45, c or PEOPLE[1 + rand(8)], 50 + rand(40)}
  end
end
local function sparks()
  local keep = {}
  for _, b in ipairs(bits) do
    b[1], b[2], b[4], b[6] = b[1] + b[3], b[2] + b[4], b[4] + 0.07, b[6] - 1
    if b[6] > 0 and b[2] < 33 then
      keep[#keep + 1] = b
      screen.pixel(b[1], b[2], shade(b[5], b[6] / 30))
    end
  end
  bits = keep
end

-- a box a player, filled once they have answered
local function people(x, y)
  for i, p in ipairs(tv.pl) do
    local c, xx = PEOPLE[p[2] + 1], x + (i - 1) * 9
    if p[4] == 1 then
      screen.rect(xx, y, 7, 5, c)
    else
      screen.rect(xx, y, 7, 5, shade(c, p[6] == 1 and 0.5 or 0.2), false)
    end
  end
end

-- what came, made safe to draw: whole numbers in their range, words that fit, and 8 players at most + so nothing the
-- server sends, or leaves out, can stop the app
local FAR = 1000000000000000
local function int(v, least, most, other)
  if type(v) ~= "number" or v ~= v then return other end
  return floor(clamp(v, least, most))
end
local function words(v, most)
  local n = type(v) == "string" and utf8.len(v)
  if not n then return "" end
  return n > most and v:sub(1, utf8.offset(v, most + 1) - 1) or v
end
local function clean(i)
  local pl, qr, q, r = {}, type(i.qr) == "table" and {} or nil, words(i.q, 61), int(i.r, -1, 4, -1)
  for k = 1, 8 do
    local p = i.pl[k]
    if type(p) == "table" then
      pl[#pl + 1] = {words(p[1], 12), int(p[2], 0, 7, 0), int(p[3], 0, 9999999, 0), int(p[4], 0, 1, 0), int(p[5], 0, 9999999, 0),
        int(p[6], 0, 1, 0), int(p[7], 0, FAR, k)}
    end
  end
  for k = 1, 25 do
    local row = qr and int(i.qr[k], 0, 0x1ffffff)
    if row then qr[k] = row else qr = nil end
  end
  local now = int(i.now, 0, FAR)
  local a = int(i.a, 0, FAR, now)
  return {now = now, a = a, e = int(i.e, 0, FAR, a + 20000), p = words(i.p, 12), w = words(i.w, 12), g = int(i.g, 0, FAR), z = int(i.z, 0, 1, 0),
    n = int(i.n, 0, 999), of = int(i.of, 0, 999), c = words(i.c, 20), x = int(i.x, 0, 1, 0), o = words(i.o, 40), pl = pl, qr = qr,
    r = r >= 0 and r < 4 and r or nil, q = #q > 0 and utf8.len(q) < 61 and q or nil}
end

local scenes = {}
-- everyone left
local function nobody() center("Trivia", 64, 20, 13, WHITE) end

function scenes.lobby()
  local x = 38
  if tv.qr then
    -- dark on light, as a camera wants it
    screen.rect(0, 0, 31, 32, 0xffffff)
    draw(tv.qr, 25, 3, 3, 0)
  end
  local n = #tv.pl
  local fresh = tv.pl[n]
  if fresh and fresh[7] > (prev or 0) then
    prev, told.at = fresh[7], mono
    sound.play("move")
  end
  local age = told.at and mono - told.at or 9999
  if fresh and age < 1700 then
    say(fresh[1], x + 14 * (1 - ease(age / 250)), 13, fit(fresh[1], 89, {13, 11, 9}), PEOPLE[fresh[2] + 1])
    say("is in", x, 23, 8, WHITE)
  else
    say("play.mooboard.co", x, 7, 6, SOFT)
    say(tv.w, x, 22, 13, GOLD)
  end
  for i = 1, 8 do
    local p = tv.pl[i]
    if p then screen.rect(x + (i - 1) * 9, 27, 7, 5, PEOPLE[p[2] + 1]) else screen.rect(x + (i - 1) * 9 + 3, 29, 1, 1, 0x34405a) end
  end
end

scenes["next"] = function(t)
  local c = CATS[tv.c] or WHITE
  if tv.x == 1 then
    if t < 1500 then
      once("double", function() sound.play("phase") lights.cue("powerUp", "#ffb000") end)
      center("Last one", 64, 11, 9, WHITE)
      center("Worth double", 64, 27, 13, shade(GOLD, 0.7 + 0.3 * sin(t / 80)))
      return
    end
    t = t - 1500
  end
  once("cat", function() sound.play("step") end)
  local x = 64 + 100 * (1 - ease(t / 320))
  screen.rect(0, 0, 128, 2, c)
  screen.rect(0, 30, 128, 2, c)
  center(tv.c, x, 18, 13, c)
  local art, slide = ICONS[tv.c], 24 * (1 - ease((t - 200) / 350))
  if art then
    draw(art, 13, floor(6 - slide), 9, c)
    draw(art, 13, floor(109 + slide), 9, c)
  end
  if tv.n and tv.of then center(tv.n .. " of " .. tv.of, 128 - x, 27, 6, WHITE) end
end

function scenes.ask(t)
  local left = clamp(tv.e - tv.a - t, 0, 20000)
  local secs = math.ceil(left / 1000)
  local hot = secs <= 5
  local c = hot and COLORS[3] or secs <= 10 and GOLD or COLORS[1]
  if tv.z == 0 and hot and secs > 0 then once(secs, function() sound.play("step") end) end
  number(secs, 128, 4, hot and shade(c, 1 - 0.45 * (1 - (left % 1000) / 1000)) or c)
  screen.rect(0, 30, 128, 2, 0x141a26)
  screen.rect(0, 30, math.ceil(128 * left / 20000), 2, c)
  -- a short question in words, and a long one on the phones
  if told.text == nil then
    told.size = tv.q and (lines(tv.q, 97, 9) and 9 or 8)
    told.text = tv.q and lines(tv.q, 97, told.size) or false
  end
  if told.text then
    local l = told.text
    say(l[1], 1, l[2] and 9 or 14, told.size, WHITE)
    if l[2] then say(l[2], 1, 20, told.size, WHITE) end
  elseif t < 2400 then
    say("Look at", 1, 9, 9, WHITE)
    say("your phone", 1, 20, 9, WHITE)
  else
    for i = 1, 4 do
      local u = (t - 2400 - i * 80) / 260
      if u > 0 then shape(i, 15, 9 + (i - 1) * 24, 10 + 6 * (1 - ease(u))) end
    end
  end
  people(1, 24)
end

function scenes.reveal(t)
  if not tv.r then return center("Look at your phone", 64, 19, 9, WHITE) end
  local r, got = tv.r + 1, 0
  for _, p in ipairs(tv.pl) do if p[5] > 0 then got = got + 1 end end
  if t < 1750 then
    local k = 0
    for i = 1, 4 do
      local y, c = 15, COLORS[i]
      if i ~= r then
        k = k + 1
        local f = (t - 200 - k * 380) / 33
        if f > 0 then
          once("fall" .. i, function() sound.play("bounce") end)
          y, c = y - 1.2 * f + 0.16 * f * f, shade(c, 1 - f / 28)
        end
      else
        y = y - floor(1.5 * sin(t / 90) + 0.5)
      end
      if y < 42 then shape(i, 15, 16 + (i - 1) * 32, y, c) end
    end
    return
  end
  local u = ease((t - 1750) / 350)
  once("right", function()
    sound.play(got > 0 and "bonus" or "lose")
    lights.flash(COLORS[r])
    burst(12, 14, 22, COLORS[r])
    if got == #tv.pl and got > 1 then lights.cue("powerUp", COLORS[r]) end
  end)
  local from = 16 + (r - 1) * 32
  shape(r, 15 + 6 * u, from + (11 - from) * u, 15)
  if t > 1850 then
    local z = fit(tv.o, 101, {13, 11, 9, 8})
    say(tv.o, 27 + 60 * (1 - ease((t - 1850) / 350)), 15, z, WHITE)
  end
  if t > 2300 then
    local x = 27
    if got == 0 then
      say("Nobody got it", x, 28, 8, SOFT)
    elseif #tv.pl == 1 then
      say("+" .. tv.pl[1][5], x, 28, 9, COLORS[1])
    else
      -- the ones who got it hop in
      local a = t - 2300
      for _, p in ipairs(tv.pl) do
        if p[5] > 0 then
          if a > 0 then screen.rect(x, 24 - (a < 360 and floor(4 * sin(a / 115)) or 0), 7, 5, PEOPLE[p[2] + 1]) end
          x, a = x + 9, a - 90
        end
      end
    end
  end
  sparks()
end

function scenes.scores(t)
  once("scores", function() sound.play("point") end)
  -- from the order before the question to the one after
  if not told.list then
    local list, top = {}, 1
    for i, p in ipairs(tv.pl) do list[i], top = {p = p, was = p[3] - p[5], to = i}, max(top, p[3]) end
    table.sort(list, function(a, b) return a.was > b.was or a.was == b.was and a.p[7] < b.p[7] end)
    for i, e in ipairs(list) do e.from = i end
    told.list, told.top = list, top
  end
  local list, n, top = told.list, #told.list, told.top
  if n == 0 then return nobody() end
  local grow, move = ease((t - 300) / 1100), ease((t - 1600) / 600)
  for _, e in ipairs(list) do
    local p, c = e.p, PEOPLE[e.p[2] + 1]
    local lit = shade(WHITE, p[6] == 1 and 1 or 0.45)
    local at = e.from + (e.to - e.from) * move - 1
    local score = floor(e.was + p[5] * grow + 0.5)
    if n > 4 then
      -- two columns of four
      local over = clamp(at - 3, 0, 1)
      local x, y = floor(66 * over), (at <= 3 and at or at >= 4 and at - 4 or 3 * (1 - over)) * 8
      screen.rect(x, y + 1, 2, 6, c)
      say(trim(p[1], 56 - wide(tostring(score), 6), 6), x + 4, y + 7, 6, lit)
      right(tostring(score), x + 62, y + 7, 6, c)
    else
      local h, z = 32 / n, n > 3 and 6 or 8
      local y = floor(at * h + h / 2 + 0.5)
      say(trim(p[1], 42, z), 0, y + z // 2, z, lit)
      local w = max(1, floor(50 * score / top))
      screen.rect(45, y - 2, w, 5, shade(c, 0.7))
      screen.rect(45, y - 2, w, 1, c)
      right(tostring(score), 128, y + z // 2, z, c)
    end
  end
end

local CROWN = {273, 443, 511, 511, 511}
local STEPS = {{43, 16, GOLD}, {1, 12, 0xb8c4d8}, {85, 9, 0xd98a4a}}

function scenes.final(t)
  local first, second = tv.pl[1], tv.pl[2]
  if not first then return nobody() end
  if not second then t = t + 1700 end
  if t < 1700 then
    once("roll", function() sound.play("phase") end)
    center("The winner is", 64, 13, 9, WHITE)
    for i = 1, 4 do shape(1 + (i + t // 140) % 4, 7, 40 + i * 9.6, 24) end
    return
  end
  local a, c = t - 1700, PEOPLE[first[2] + 1]
  once("win", function()
    sound.play("win")
    lights.cue("levelClear", c)
    burst(30, 20, 30)
    burst(98, 20, 30)
  end)
  if a < 12000 and a // 900 ~= told.boom then
    told.boom = a // 900
    burst(20 + rand(88), 6 + rand(10), 12)
  end
  if not second then
    center(first[1], 64, 15, 13, c)
    center(first[3] .. " points", 64, 27, 8, WHITE)
  elseif (a // 5500) % 2 == 0 then
    if second[3] == first[3] then
      local both = first[1] .. " + " .. second[1]
      center("It's a tie", 64, 10, 9, WHITE)
      center(both, 64, 25, fit(both, 126, {13, 11, 9, 8}), c)
    else
      local y = 19 - floor(2 * abs(sin(a / 260)))
      center(first[1], 64, y, 13, c)
      draw(CROWN, 9, 60, y - 17, GOLD)
      center(first[3] .. " points", 64, 30, 8, WHITE)
    end
  else
    local up = ease((a % 5500) / 500)
    for i, s in ipairs(STEPS) do
      local p, h = tv.pl[i], floor(s[2] * up)
      if p then
        screen.rect(s[1], 32 - h, 42, h, shade(s[3], 0.4))
        screen.rect(s[1], 32 - h, 42, 1, s[3])
        if h > 8 then center(tostring(i), s[1] + 21, 31, 6, WHITE) end
        center(trim(p[1], 42, 6), s[1] + 21, 30 - h, 6, PEOPLE[p[2] + 1])
      end
    end
  end
  sparks()
end

local function idle()
  for i = 1, 4 do
    shape(i, 11, i <= 2 and i * 15 - 7 or 128 + (i - 5) * 15 + 7, 14 - floor(3 * abs(sin(mono / 420 + i * 0.7)) + 0.5))
  end
  center("Trivia", 64, 17, 13, WHITE)
  -- an app from before Trivia opens its pad
  center(padAt and mono - padAt < 4000 and "Update the app" or "Start it in the app", 64, 29, 6, SOFT)
end

return {
  start = function() state.paused = false end,
  pause = function() state.paused = true end,
  resume = function() state.paused = false end,
  input = function()
    if input.t == "tv" and type(input.now) == "number" and type(input.pl) == "table" then
      local new = clean(input)
      local fresh = not tv or tv.w ~= new.w
      if not fresh and new.now < tv.now then return end
      -- the one that was least late is the truest clock
      off = fresh and new.now - mono or max(off, new.now - mono)
      if fresh or tv.p ~= new.p or tv.n ~= new.n or tv.g ~= new.g then
        told, bits = {}, {}
        if fresh then prev = #new.pl > 0 and new.pl[#new.pl][7] or 0 end
      end
      tv, heard = new, mono
    elseif input.connected and input.buttons then
      padAt = mono
    end
  end,
  frame = function(ctx)
    mono = ctx.monoMs
    state.phase = tv and tv.p or ""
    -- the server says something every few seconds while a game is on
    if tv and mono - heard > 25000 then tv = nil end
    local scene = tv and scenes[tv.p]
    if not scene then return idle() end
    scene(max(0, (tv.z == 1 and tv.now or mono + off) - tv.a))
    if tv.z == 1 then
      screen.rect(88, 24, 40, 8, 0)
      right("Paused", 128, 31, 6, GOLD)
    end
  end,
}
