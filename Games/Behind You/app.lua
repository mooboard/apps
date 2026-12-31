-- Behind You's board part + the server deals the words, and this sets them as big as they go
-- a letter's step at each size, in quarters of a light, as the board's own type sets it
local WIDTHS = {
  [6] = {12, 12, 20, 24, 24, 36, 28, 12, 16, 16, 20, 24, 12, 20, 12, 16, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 12, 12, 24, 24, 24, 20, 36, 28, 28, 28, 28, 24, 24, 28, 28, 12, 16, 28, 24, 32, 28, 32, 24, 32, 28, 24, 24, 28, 28, 40, 28, 24, 24, 16, 16, 16, 24, 20, 16, 24, 24, 20, 24, 24, 16, 24, 24, 12, 12, 20, 16, 32, 24, 24, 24, 24, 16, 20, 16, 24, 20, 32, 24, 20, 20, 16, 12, 16, 24},
  [8] = {12, 12, 20, 28, 28, 40, 32, 12, 16, 16, 20, 28, 12, 20, 12, 12, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 12, 12, 28, 28, 28, 20, 44, 32, 32, 32, 32, 28, 24, 32, 36, 12, 16, 28, 24, 40, 32, 36, 28, 36, 32, 28, 28, 32, 32, 48, 28, 28, 28, 16, 12, 16, 28, 24, 16, 24, 28, 20, 28, 24, 16, 28, 24, 12, 12, 24, 16, 40, 24, 24, 28, 28, 16, 20, 16, 24, 24, 36, 24, 24, 20, 16, 12, 16, 28},
  [9] = {12, 12, 24, 28, 28, 48, 36, 12, 16, 16, 24, 28, 12, 20, 12, 13, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 12, 12, 28, 28, 28, 24, 48, 36, 36, 32, 40, 28, 28, 36, 40, 16, 16, 32, 28, 44, 36, 40, 32, 40, 36, 32, 32, 36, 36, 56, 32, 32, 32, 16, 16, 16, 28, 24, 20, 28, 28, 24, 28, 28, 20, 32, 28, 12, 12, 28, 16, 44, 28, 28, 28, 28, 20, 24, 20, 28, 28, 44, 28, 28, 24, 20, 16, 20, 28},
  [11] = {16, 16, 28, 36, 36, 60, 44, 16, 24, 24, 28, 36, 16, 28, 16, 17, 36, 36, 36, 36, 36, 36, 36, 36, 36, 36, 16, 16, 36, 36, 36, 28, 56, 44, 44, 40, 48, 36, 36, 44, 48, 20, 24, 40, 36, 52, 44, 48, 40, 48, 44, 40, 40, 44, 44, 68, 40, 41, 36, 24, 20, 24, 36, 32, 24, 32, 36, 28, 36, 32, 24, 36, 36, 16, 16, 32, 20, 56, 36, 36, 36, 36, 24, 28, 21, 36, 35, 55, 36, 35, 28, 24, 20, 24, 36},
  [13] = {20, 16, 32, 44, 44, 68, 52, 16, 24, 24, 32, 44, 16, 32, 16, 21, 44, 44, 44, 44, 44, 44, 44, 44, 44, 44, 16, 16, 44, 44, 44, 32, 68, 52, 48, 48, 56, 44, 40, 52, 56, 20, 24, 48, 40, 64, 52, 56, 48, 56, 48, 44, 44, 52, 52, 80, 48, 45, 44, 24, 24, 24, 44, 36, 28, 40, 44, 36, 44, 40, 28, 44, 44, 20, 20, 40, 24, 64, 44, 40, 44, 44, 28, 36, 25, 40, 43, 63, 40, 39, 36, 28, 20, 28, 44},
}
-- the four answers at each size, and the big seconds, a row of lights as bits
-- the big digits, a row of lights as bits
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

-- the server's words + every one is the whole picture, so a lost one costs nothing
local tv, off, mono, heard, prev = nil, 0, 0, 0, nil
local bits, told, padAt = {}, {}, nil
local rng = 7

local PEOPLE = {0x2ee6b0, 0xffb000, 0xff5c8a, 0x4c8dff, 0xb06bff, 0xff7a2e, 0x7ee03a, 0xe8f0ff}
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
local function ink(p) return PEOPLE[p[2] + 1] or WHITE end

-- what came, made safe to draw, as Trivia's: whole numbers in their range, words that fit, and 8 players at most + so
-- nothing the server sends, or leaves out, can stop the app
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
-- a list of at most so many, each made by one(v, its place), and what that refuses is left out
local function list(v, most, one)
  local out = {}
  if type(v) == "table" then
    for k = 1, most do
      local made = v[k] ~= nil and one(v[k], k)
      if made then out[#out + 1] = made end
    end
  end
  return out
end
local function clean(i)
  local now = int(i.now, 0, FAR, 0)
  local qr = list(i.qr, 25, function(v) return int(v, 0, 0x1ffffff) end)
  return {now = now, a = int(i.a, 0, FAR, now), e = int(i.e, 0, FAR), p = words(i.p, 12), w = words(i.w, 12), g = int(i.g, 0, FAR, 0), z = int(i.z, 0, 1, 0),
    n = int(i.n, 0, 999, 1), of = int(i.of, 0, 999, 1), qr = #qr == 25 and qr or nil,
    -- name, color, score, id, here, what this turn gave, and how they stand in it
    pl = list(i.pl, 8, function(p, k)
      return type(p) == "table" and {words(p[1], 12), int(p[2], 0, 7, 0), int(p[3], 0, 9999999, 0), int(p[4], 0, FAR, k), int(p[5], 0, 1, 0), int(p[6], 0, 9999999, 0), int(p[7], 0, 3, 0)}
    end)}
end

local scenes = {}
local BLURB   -- each game's own name, for the wait
-- everyone left, or there is nothing to say yet
local function nobody() center(BLURB, 64, 20, fit(BLURB, 124, {13, 11, 9}), WHITE) end

-- the code to scan and who is here + the same in every party game
function scenes.lobby()
  local x = 38
  if tv.qr then
    -- dark on light, as a camera wants it
    screen.rect(0, 0, 31, 32, 0xffffff)
    draw(tv.qr, 25, 3, 3, 0)
  end
  local fresh = tv.pl[#tv.pl]
  if fresh and fresh[4] > (prev or 0) then
    prev, told.who, told.at = fresh[4], fresh, mono
    -- a big name now and then, and in the line over the code for the ones close behind, so the code is never gone for long
    told.big = mono - (told.last or -9999) > 5500
    if told.big then told.last = mono end
    sound.play("move")
  end
  local age = told.at and mono - told.at or 9999
  fresh = told.who
  if fresh and age < 2200 and told.big then
    -- both lines come in together, so they line up all the way
    local xx = x + 14 * (1 - ease(age / 250))
    say(fresh[1], xx, 13, fit(fresh[1], 89, {13, 11, 9}), ink(fresh))
    say("is in", xx, 23, 8, WHITE)
  else
    -- the game's name and the address take turns
    if fresh and age < 2200 then say(trim(fresh[1], 68, 6) .. " is in", x, 7, 6, ink(fresh))
    elseif (mono // 3500) % 2 == 0 then say(BLURB, x, 7, 6, WHITE) else say("play.mooboard.co", x, 7, 6, SOFT) end
    say(tv.w, x, 22, 13, GOLD)
  end
  for i = 1, 8 do
    local p = tv.pl[i]
    if p then screen.rect(x + (i - 1) * 9, 27, 7, 5, ink(p)) else screen.rect(x + (i - 1) * 9 + 3, 29, 1, 1, 0x34405a) end
  end
end

local CROWN = {273, 443, 511, 511, 511}
local STEPS = {{43, 16, GOLD}, {1, 12, 0xb8c4d8}, {85, 9, 0xd98a4a}}

-- the winner's moment, Trivia's own + `label` says a score
local function winner(t, label)
  local first, second = tv.pl[1], tv.pl[2]
  if not first then return nobody() end
  if t < 1700 then
    once("roll", function() sound.play("phase") end)
    center("The winner is", 64, 14, 9, WHITE)
    for i = 1, min(5, t // 240) do screen.rect(39 + i * 8, 22, 5, 5, PEOPLE[1 + (i + t // 140) % 7]) end
    return
  end
  local a, c = t - 1700, ink(first)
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
  if not second or (a // 5500) % 2 == 0 then
    if second and second[3] == first[3] then
      local both = first[1] .. " + " .. second[1]
      center("It's a tie", 64, 10, 9, WHITE)
      center(both, 64, 25, fit(both, 126, {13, 11, 9, 8}), c)
    else
      local y = 19 - floor(2 * abs(sin(a / 260)))
      center(first[1], 64, y, 13, c)
      draw(CROWN, 9, 60, y - 17, GOLD)
      center(label(first[3]), 64, 30, 8, WHITE)
    end
  else
    local up = ease((a % 5500) / 500)
    for i, s in ipairs(STEPS) do
      local p, h = tv.pl[i], floor(s[2] * up)
      if p then
        screen.rect(s[1], 32 - h, 42, h, shade(s[3], 0.4))
        screen.rect(s[1], 32 - h, 42, 1, s[3])
        if h > 8 then center(tostring(i), s[1] + 21, 31, 6, WHITE) end
        center(trim(p[1], 42, 6), s[1] + 21, 30 - h, 6, ink(p))
      end
    end
  end
  sparks()
end

local function idle(art)
  art()
  center(BLURB, 64, 17, fit(BLURB, 92, {13, 11, 9}), WHITE)
  -- an app from before the party games opens its pad
  center(padAt and mono - padAt < 4000 and "Update the app" or "Start it in the app", 64, 29, 6, SOFT)
end

-- the callbacks every party game has + `tag` is its own word's name, `extra` its own callbacks, with fields(from, to) for
-- what only its pictures have
local function party(tag, art, extra)
  local app, room, game = {}, nil, nil
  function app.start() state.paused = false end
  function app.pause() state.paused = true if extra.away then extra.away() end end
  function app.resume() state.paused = false end
  function app.input()
    if input.t == tag and type(input.now) == "number" and type(input.pl) == "table" then
      local new = clean(input)
      extra.fields(input, new)
      local fresh = not tv or tv.w ~= new.w
      if not fresh and new.now < tv.now then return end
      -- the one that was least late is the truest clock
      off = fresh and new.now - mono or max(off, new.now - mono)
      if fresh or tv.p ~= new.p or tv.n ~= new.n or tv.g ~= new.g then
        told, bits = {}, {}
        if fresh then
          prev = 0
          for _, p in ipairs(new.pl) do prev = max(prev, p[4]) end
        end
      end
      tv, heard = new, mono
      -- another room, or a new game in this one + not a long alarm, after which all is as it was
      local reset = room ~= new.w or game ~= new.g
      room, game = new.w, new.g
      extra.word(reset)
    elseif input.connected and type(input.buttons) == "table" then
      local b, v = input.buttons, 0
      for i, name in ipairs({"up", "down", "left", "right", "a", "b"}) do if b[name] then v = v | (1 << (i - 1)) end end
      if tv and extra.press then
        if v > 3 then extra.press(v & 3, v >> 2) end
      else
        padAt = mono
      end
    end
  end
  function app.frame(ctx)
    local dt = clamp(ctx.monoMs - mono, 0, 100)
    mono = floor(ctx.monoMs)
    state.phase = tv and tv.p or ""
    -- the server says something every few seconds while a game is on
    if tv and mono - heard > 25000 then tv = nil end
    local scene = tv and scenes[tv.p]
    if not scene then return idle(art) end
    scene(max(0, (tv.z == 1 and tv.now or mono + off) - tv.a), dt)
    if tv.z == 1 then
      screen.rect(88, 24, 40, 8, 0)
      right("Paused", 128, 31, 6, GOLD)
    end
  end
  return app
end

BLURB = "Behind You"

-- the word's own capitals, three heights, a row of lights as bits (tools/party/letters.py)
local BIG21 = {
  A = {16, {2016,2016,2016,4080,4080,4080,4080,8184,8056,7800,15996,15996,15996,16380,32766,32766,31806,30782,63519,63519,28686}},
  B = {14, {16380,16380,16382,16382,15934,15934,15934,15934,16380,16376,16380,16382,15935,15903,15903,15903,16383,16383,16382,16380,8184}},
  C = {14, {2044,4094,8191,8191,16143,15887,15872,15872,15872,15872,15872,15872,15872,15872,15887,16143,8191,8191,4094,2044,504}},
  D = {15, {32752,32764,32764,32766,31806,31775,31775,31775,31775,31775,31775,31775,31775,31775,31775,31806,32766,32764,32764,32752,16352}},
  E = {12, {4095,4095,4095,4092,3968,3968,3968,3968,4092,4094,4094,4094,4088,3968,3968,3968,4092,4095,4095,4095,2046}},
  F = {11, {2047,2047,2047,2044,1984,1984,1984,1984,2046,2046,2046,2046,2044,1984,1984,1984,1984,1984,1984,1984,896}},
  G = {16, {8184,16380,32764,32764,64572,63548,63488,63488,63742,63743,63743,63743,63615,63519,63519,64574,32766,32766,16380,8184,2016}},
  H = {15, {31775,31775,31775,31775,31775,31775,31775,32767,32767,32767,32767,32767,31775,31775,31775,31775,31775,31775,31775,31775,14350}},
  I = {5, {31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,31,14}},
  J = {13, {31,31,31,31,31,31,31,31,31,31,31,31,31,3615,7967,7967,8191,4094,4094,2044,496}},
  K = {14, {15903,15903,15934,15998,15996,16120,16120,16368,16368,16368,16376,16376,16380,16252,15998,15934,15935,15903,15903,15887,7175}},
  L = {11, {1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,1984,2044,2047,2047,2047,1023}},
  M = {20, {507966,1040511,1040511,1040511,1044735,1044735,1044735,1044735,1047039,1047039,1047039,1031647,1032159,1032159,1032095,1023903,1023903,1023903,1023775,1019679,460302}},
  N = {14, {15903,16159,16159,16159,16287,16287,16351,16351,16351,16383,16383,16127,16127,15999,15999,15935,15935,15935,15903,15903,7182}},
  O = {16, {8184,16380,32766,32766,31806,63519,63519,63519,63519,63519,63519,63519,63519,63519,63519,31806,32766,32766,16380,8184,2016}},
  P = {14, {16380,16382,16382,16383,15903,15903,15903,15903,15903,15935,16382,16382,16380,16376,16320,15872,15872,15872,15872,15872,7168}},
  Q = {16, {8184,16380,32766,32766,31806,63519,63519,63519,63519,63519,63519,63519,63519,63519,63519,31806,32766,32766,16380,8190,2046}},
  R = {14, {16380,16382,16382,16383,15903,15903,15903,15903,15935,16382,16382,16380,16380,16124,15998,15998,15935,15935,15903,15903,7182}},
  S = {13, {2044,4092,8190,8190,7966,7966,8064,4032,4080,2040,508,254,63,3103,7711,7967,8191,8190,4094,2044,1008}},
  T = {13, {8191,8191,8191,2044,496,496,496,496,496,496,496,496,496,496,496,496,496,496,496,496,224}},
  U = {14, {15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,15903,16383,8190,8188,4092,1008}},
  V = {16, {30750,63519,31806,31806,31806,31804,15932,15996,15996,15992,8056,8184,8184,4080,4080,4080,4064,2016,2016,1984,960}},
  W = {24, {16268319,16268831,16547359,8158750,8158782,8159038,8159038,4128574,4128572,4128636,4122620,4188156,2091000,2091000,2091000,2081784,2081784,1033200,1033200,1016304,458976}},
  X = {15, {31774,31807,32318,15998,16252,8188,8184,4080,4080,2016,2032,4080,4088,8188,8188,16254,32382,31807,31775,30751,28686}},
  Y = {15, {31775,31775,32286,15934,15934,8060,8060,8184,4088,4080,2032,2032,992,992,992,992,992,992,992,992,448}},
  Z = {13, {8191,8191,8191,2047,126,126,252,252,504,504,1008,1008,2016,2016,4032,4032,8188,8191,8191,8191,4094}},
}
local BIG17 = {
  A = {13, {496,496,496,1016,1016,1016,952,1980,1980,1980,3870,4094,4094,4094,7711,7695,3086}},
  B = {11, {2046,2047,2047,1935,1935,1935,1950,2046,2044,2046,1935,1935,1935,2047,2047,2046,1020}},
  C = {11, {510,1023,1023,1991,1927,1920,1920,1920,1920,1920,1920,1927,1991,1023,1023,510,252}},
  D = {12, {4092,4092,4094,3871,3855,3855,3855,3855,3855,3855,3855,3855,3871,4094,4092,4092,2032}},
  E = {9, {511,511,510,480,480,480,510,511,511,510,480,480,480,510,511,511,255}},
  F = {9, {511,511,510,480,480,480,510,510,510,510,480,480,480,480,480,480,192}},
  G = {13, {2044,4092,4094,7966,7708,7680,7742,7807,7807,7743,7695,7695,7967,4094,4094,2044,496}},
  H = {12, {3855,3855,3855,3855,3855,3855,4095,4095,4095,4095,3855,3855,3855,3855,3855,3855,1542}},
  I = {4, {15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,6}},
  J = {10, {15,15,15,15,15,15,15,15,15,15,271,911,975,1023,1022,510,248}},
  K = {12, {3870,3870,3900,3964,3960,4080,4080,4080,4088,4088,4092,4028,3902,3870,3871,3855,1550}},
  L = {9, {480,480,480,480,480,480,480,480,480,480,480,480,480,510,511,511,254}},
  M = {16, {63519,64575,64575,64575,64575,65151,65151,65151,65151,63471,63471,63471,63471,62415,62415,62415,24966}},
  N = {12, {3983,3983,4047,4047,4047,4079,4079,4095,4095,3967,3967,3903,3903,3871,3871,3855,1550}},
  O = {13, {2044,4094,4094,7967,7695,7695,7695,7695,7695,7695,7695,7695,7967,4094,4094,2044,496}},
  P = {11, {2044,2046,2047,1935,1935,1935,1935,1951,2047,2046,2044,2032,1920,1920,1920,1920,768}},
  Q = {13, {2044,4094,4094,7967,7695,7695,7695,7695,7695,7695,7695,7695,7967,4094,4094,2046,510}},
  R = {11, {2046,2046,2047,1935,1935,1935,1935,1951,2046,2044,2044,1982,1950,1951,1935,1935,775}},
  S = {11, {510,1023,1023,975,966,992,504,508,126,63,287,1935,1935,2047,1022,510,248}},
  T = {10, {1023,1023,510,120,120,120,120,120,120,120,120,120,120,120,120,120,48}},
  U = {11, {1935,1935,1935,1935,1935,1935,1935,1935,1935,1935,1935,1935,1935,2047,1022,508,248}},
  V = {12, {3847,3983,1935,1935,1935,1934,990,990,990,1020,508,508,508,248,248,248,112}},
  W = {19, {493455,493455,511887,249807,249807,249806,249822,130526,130526,130556,130300,130300,63740,63740,63736,63608,28720}},
  X = {13, {3855,3870,3998,1980,2044,1016,1016,496,504,1016,1020,2044,1982,3998,3871,7695,3590}},
  Y = {12, {3855,3855,1950,1950,1950,1020,1020,504,504,240,240,240,240,240,240,240,96}},
  Z = {10, {1023,1023,511,30,62,60,124,124,248,248,240,496,480,1022,1023,1023,510}},
}
local BIG14 = {
  A = {12, {240,248,504,504,504,1020,924,924,1950,2046,2046,4095,3855,1542}},
  B = {10, {1022,1022,991,975,974,1022,1020,1022,975,975,991,1023,1022,508}},
  C = {11, {510,1022,1023,1926,1920,1920,1920,1920,1920,1926,1023,1023,510,248}},
  D = {11, {2044,2046,1982,1935,1935,1935,1935,1935,1935,1935,1982,2046,2044,1008}},
  E = {9, {511,510,480,480,480,510,510,510,480,480,480,510,510,254}},
  F = {8, {255,255,240,240,240,254,255,255,240,240,240,240,240,96}},
  G = {12, {1020,2046,1950,3852,3840,3903,3903,3903,3855,3855,2015,2046,1020,504}},
  H = {11, {1935,1935,1935,1935,1935,2047,2047,2047,1935,1935,1935,1935,1935,774}},
  I = {4, {15,15,15,15,15,15,15,15,15,15,15,15,15,6}},
  J = {10, {15,15,15,15,15,15,15,15,15,463,1023,510,510,120}},
  K = {11, {1934,1950,1980,2044,2040,2032,2040,2040,2044,1982,1950,1951,1935,774}},
  L = {8, {240,240,240,240,240,240,240,240,240,240,240,255,255,127}},
  M = {15, {31775,31775,32319,32319,32319,32639,32639,32639,32751,31727,31727,31727,31183,12742}},
  N = {11, {1935,1999,1999,2031,2031,2047,2047,2047,1983,1983,1951,1951,1935,782}},
  O = {12, {1020,2046,2046,3855,3855,3855,3855,3855,3855,3855,2046,2046,1020,240}},
  P = {10, {1022,1023,991,975,975,975,1023,1022,1020,960,960,960,960,384}},
  Q = {12, {1020,2046,1950,3855,3855,3855,3855,3855,3855,3855,1950,2046,1023,511}},
  R = {10, {1022,1023,991,975,975,975,1022,1022,1020,990,991,975,967,391}},
  S = {10, {508,1022,1022,974,992,504,252,62,287,911,991,1022,510,248}},
  T = {10, {1023,1023,120,120,120,120,120,120,120,120,120,120,120,48}},
  U = {11, {1935,1935,1935,1935,1935,1935,1935,1935,1935,1935,2014,1022,1020,248}},
  V = {12, {3855,3855,1934,1950,1950,924,988,1020,504,504,504,240,240,96}},
  W = {18, {247695,247695,116622,126926,126942,126942,61404,64764,64764,64764,64760,30968,30840,12400}},
  X = {12, {1807,1951,2014,1020,508,504,248,504,508,1022,2014,1935,3855,1542}},
  Y = {11, {1927,1935,975,974,510,508,252,248,120,120,120,120,120,48}},
  Z = {10, {1023,1023,31,62,62,124,120,248,496,496,992,1023,1023,510}},
}
local TALL = {{BIG21, 21, 4}, {BIG17, 17, 6}, {BIG14, 14, 8}}

local function long(s, font)
  local w = -2
  for i = 1, #s do
    local g = font[s:sub(i, i)]
    w = w + (g and g[1] + 2 or 5)
  end
  return w
end
-- a line of it as runs of lights, each its place and its length in one number
local function runs(s, font, tall, y, out)
  local x = 64 - long(s, font) // 2
  for i = 1, #s do
    local g = font[s:sub(i, i)]
    if g then
      local w = g[1]
      for r = 1, tall do
        local v, col = g[2][r], 0
        while col < w do
          if (v >> (w - 1 - col)) & 1 == 1 then
            local e = col
            while e + 1 < w and (v >> (w - 2 - e)) & 1 == 1 do e = e + 1 end
            local from, to = max(0, x + col), min(127, x + e)
            if from <= to then out[#out + 1] = from | (y + r - 1) << 8 | (to - from + 1) << 16 end
            col = e
          end
          col = col + 1
        end
      end
      x = x + w + 2
    else
      x = x + 5
    end
  end
end
-- one line as tall as it fits, or two as even as they can be
local function set(word)
  local s, out = word:upper(), {}
  for _, f in ipairs(TALL) do
    if long(s, f[1]) <= 126 then
      runs(s, f[1], f[2], f[3], out)
      return out
    end
  end
  local best, least
  for i = 2, #s - 1 do
    if s:byte(i) == 32 then
      local wide = max(long(s:sub(1, i - 1), BIG14), long(s:sub(i + 1), BIG14))
      if not least or wide < least then best, least = i, wide end
    end
  end
  if best and least <= 126 then
    runs(s:sub(1, best - 1), BIG14, 14, 0, out)
    runs(s:sub(best + 1), BIG14, 14, 15, out)
  else
    -- longer than the wall, which no word of ours is, so what there is room for
    while long(s, BIG14) > 126 do s = s:sub(1, -2) end
    runs(s, BIG14, 14, 8, out)
  end
  return out
end
local up, before, seen = {}, {}, nil      -- the word's runs, the last one's, and which word that is
local swept, sweptAs, count = nil, 0, 0
local function show(list, c, from, to)
  local rect = screen.rect
  for i = 1, #list do
    local r = list[i]
    local x, w = r & 255, r >> 16
    if x >= from and x < to then rect(x, r >> 8 & 255, w, 1, c) end
  end
end

-- someone acting it out, in four ways
local POSES = {
  {{24, 24, 90, 126, 60, 24, 24, 60, 36, 102}, 7}, {{12, 12, 63, 124, 28, 28, 60, 102, 195, 129}, 8},
  {{129, 90, 90, 126, 24, 24, 24, 36, 66, 66}, 8}, {{48, 48, 28, 62, 91, 24, 28, 38, 67, 64}, 7},
}
local function actor(x, y, c, k)
  local pose = POSES[1 + (mono // 420 + k) % 4]
  draw(pose[1], pose[2], x, y, c)
end

-- an eye that shuts, as theirs should
local function eye(x, y, c)
  local shut = (mono // 300) % 6 > 1
  if shut then return screen.rect(x, y + 3, 11, 2, c) end
  draw({248, 1022, 2047, 1022, 248}, 11, x, y + 1, c)
  screen.rect(x + 4, y + 2, 3, 3, 0)
end
function scenes.ready(t)
  if not tv.by then return nobody() end
  once("ready", function() sound.play("phase") end)
  local c, name = PEOPLE[tv.by[2] + 1], tv.by[1]
  local x = 64 + 100 * (1 - ease(t / 320))
  if t < 3600 or (t // 3000) % 2 == 0 then
    center(name, x, 15, fit(name, 96, {13, 11, 9}), c)
    center("Turn around", 128 - x, 28, 9, WHITE)
    eye(4, 18, c)
    eye(113, 18, c)
  else
    center("Everyone else", 64, 12, 9, WHITE)
    center("acts it out", 64, 25, 9, WHITE)
    actor(5, 10, PEOPLE[1 + tv.by[2] % 8], 0)
    actor(115, 10, PEOPLE[1 + (tv.by[2] + 3) % 8], 2)
  end
end

local MINT, GRAY = 0x2ee6b0, 0x4a5a78
function scenes.play(t)
  if not tv.by then return nobody() end
  if t < 3000 then
    local n = 3 - t // 1000
    once("c" .. n, function() sound.play("step") end)
    local c = PEOPLE[tv.by[2] + 1]
    number(n, 70, 2 + floor(4 * (1 - ease((t % 1000) / 200))), WHITE)
    center(tv.by[1] .. ", no peeking", 64, 31, 6, c)
    return
  end
  once("go", function() sound.play("phase") end)
  -- the last one goes under a sweep of color, and the next comes out from under it
  local a = swept and mono - swept or 9999
  local edge = a < 200 and floor(128 * a / 200) or 128
  if a < 200 then show(before, WHITE, edge, 128) else show(up, WHITE, 0, a < 420 and floor(128 * (a - 200) / 220) or 128) end
  if a < 420 then
    local c, from = sweptAs == 1 and MINT or GRAY, a < 200 and 0 or floor(128 * (a - 200) / 220)
    screen.rect(from, 0, (a < 200 and edge or 128) - from, 30, c)
    if sweptAs == 1 and a > 130 and a < 280 then center("Got it", 64, 21, 13, 0) end
  end
  local left = clamp((tv.e or tv.a) - (tv.z == 1 and tv.now or mono + off), 0, 90000)
  local all = max(1, (tv.e or tv.a) - tv.a - 3000)
  local secs = math.ceil(left / 1000)
  local c = secs <= 10 and 0xff3d7f or secs <= 20 and GOLD or MINT
  if secs <= 5 and secs > 0 and tv.z == 0 then once("s" .. secs, function() sound.play("step") end) end
  if secs > 5 or left % 1000 > 400 then
    local w = 128 * min(1, left / all)
    screen.rect(floor(64 - w / 2), 30, max(1, floor(w)), 2, c)
  end
end

function scenes.recap(t)
  if not tv.by then return nobody() end
  local c, n = PEOPLE[tv.by[2] + 1], tv.b[3]
  once("up", function()
    sound.play(n > 0 and "bonus" or "lose")
    if n > 0 then lights.cue("powerUp", c) burst(100, 12, 6 + 3 * n) end
  end)
  if t < 1900 or #tv.l == 0 then
    number(floor(n * ease(t / 700) + 0.5), 122, 6, WHITE)
    say(trim(tv.by[1], 84, 13), 4, 16, fit(tv.by[1], 84, {13, 11, 9}), c)
    say(n == 1 and "word guessed" or "words guessed", 4, 28, 8, SOFT)
  else
    -- three at a time, in the seconds there are
    local pages = math.ceil(#tv.l / 3)
    local page = min(pages - 1, (t - 1900) // max(850, 5000 // pages))
    for i = 1, 3 do
      local w = tv.l[page * 3 + i]
      if w then
        local y = i * 10
        if w[2] == 1 then screen.rect(2, y - 5, 4, 4, MINT) else screen.rect(2, y - 3, 4, 1, GRAY) end
        say(w[1], 10, y, 8, w[2] == 1 and WHITE or 0x7a8aa8)
      end
    end
  end
  sparks()
end

function scenes.final(t) winner(t, function(n) return n == 1 and "1 word" or n .. " words" end) end

return party("by", function()
  for i = 0, 1 do
    actor(4 + i * 112, 12, PEOPLE[1 + (mono // 1700 + i * 3) % 8], i * 2)
  end
end, {
  fields = function(from, to)
    to.d, to.k, to.o = int(from.d, 0, FAR, 0), int(from.k, 0, FAR, 0), words(from.o, 24)
    to.by = type(from.by) == "table" and {words(from.by[1], 12), int(from.by[2], 0, 7, 0)} or nil
    local b = type(from.b) == "table" and from.b or {}
    to.b = {int(b[1], 0, 999, 0), int(b[2], 0, 2, 0), int(b[3], 0, 999, 0)}
    to.l = list(from.l, 16, function(w) return type(w) == "table" and {words(w[1], 24), int(w[2], 0, 2, 0)} end)
  end,
  word = function(reset)
    if reset or tv.p ~= "play" then up, before, seen, swept, count = {}, {}, nil, nil, 0 end
    if tv.p ~= "play" then return end
    local key = tv.d .. "|" .. tv.k .. "|" .. tv.o
    if key == seen then return end
    -- how the last one went, but not for one that is only back from a pause
    if seen and tv.b[1] > count then
      before, swept, sweptAs = up, mono, tv.b[2]
      sound.play(sweptAs == 1 and "point" or "move")
      if sweptAs == 1 then lights.flash(MINT) end
    end
    seen, up, count = key, set(tv.o), tv.b[1]
  end,
})
