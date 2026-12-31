-- Photo Booth's board part + the lights a phone made come a piece at a time, and are held here only while they show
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

BLURB = "Photo Booth"

-- ---- the lights: four pieces of 32 by 32, a strip's photos or a wide one's parts, each with 64 colors of its own
-- + they are here and nowhere else on the board, and gone with the next sitting or once it is off the wall
local AT = {}
for i, s in ipairs({"ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", "0123456789-_"}) do
  for k = 1, #s do AT[s:byte(k)] = (i - 1) * 26 + k - 1 end
end
local pieces, landed, sitting = {}, {}, nil
local function forget() pieces, landed = {}, {} end

-- a piece as rows of colors + about 16,000 of an event's 40,000 instructions
local function develop(colors, dots)
  local ink = {}
  for i = 0, 63 do
    local a, b, c, d = colors:byte(i * 4 + 1, i * 4 + 4)
    ink[i] = (AT[a] or 0) << 18 | (AT[b] or 0) << 12 | (AT[c] or 0) << 6 | (AT[d] or 0)
  end
  local rows, at = {}, AT
  for y = 0, 31 do
    local row = {dots:byte(y * 32 + 1, y * 32 + 32)}
    for x = 1, 32 do row[x] = ink[at[row[x]] or 0] end
    rows[y] = row
  end
  return rows
end
-- rows `from` to `to` of a piece at x + four at once is 4096 lights, about 26,000 of a frame's instructions
local function piece(rows, x, from, to)
  local pixel = screen.pixel
  for y = from, to do
    local row = rows[y]
    for i = 1, 32, 4 do
      local xx = x + i
      pixel(xx - 1, y, row[i])
      pixel(xx, y, row[i + 1])
      pixel(xx + 1, y, row[i + 2])
      pixel(xx + 2, y, row[i + 3])
    end
  end
end

local ROLL = 700
-- what there is of it, the newest rolling down from the top
local function strip()
  for i = 0, 3 do
    local rows = pieces[i]
    if rows then
      local a = mono - (landed[i] or 0)
      local n = a >= ROLL and 32 or floor(32 * ease(a / ROLL))
      if n > 0 then piece(rows, i * 32, 0, n - 1) end
      if n < 32 then screen.rect(i * 32, n, 32, 1, WHITE) end
    end
  end
end
local function shots()
  local n = 0
  while (tv.h >> n) & 1 == 1 do n = n + 1 end
  return n
end

local LENS = {240, 1020, 2046, 1806, 3591, 3123, 3123, 3591, 1806, 2046, 1020, 240}
local BODY = {{0, 3, 20, 13}, {5, 0, 10, 3}}
local function camera(x, y, c)
  for _, b in ipairs(BODY) do screen.rect(x + b[1], y + b[2], b[3], b[4], c) end
  draw(LENS, 12, x + 4, y + 3, 0x05060c)
  screen.rect(x + 8, y + 7, 4, 4, 0x4c8dff)
  screen.rect(x + 17, y + 5, 2, 2, WHITE)
end
-- the booth's curtain, u is how far it is open
local function curtain(u)
  local w = floor(64 * (1 - u))
  for i = 0, w - 1, 4 do
    local k = 0.45 + 0.3 * sin(i / 2.6 + mono / 900)
    local c = shade(0xd0204a, k)
    screen.rect(i, 0, min(4, w - i), 32, c)
    screen.rect(128 - i - min(4, w - i), 0, min(4, w - i), 32, c)
  end
end

function scenes.open(t)
  once("open", function() sound.play("done") end)
  if tv.qr then
    screen.rect(0, 0, 31, 32, 0xffffff)
    draw(tv.qr, 25, 3, 3, 0)
  end
  local x = tv.qr and 38 or 20
  if (t // 4000) % 2 == 0 then
    say("Step into", x, 13, 11, WHITE)
    say("the booth", x, 26, 9, 0xff5c8a)
  elseif tv.ok == 1 then
    say("Scan to join", x, 11, 9, WHITE)
    say(tv.w, x, 26, 13, GOLD)
  else
    say("The host", x, 12, 9, WHITE)
    say("takes the photos", x, 23, 8, SOFT)
  end
  local blink = t % 3000 > 2850
  camera(105, 9, blink and WHITE or 0x3a4a68)
end

function scenes.pose(t)
  if not tv.by then return nobody() end
  local c = PEOPLE[tv.by[2] + 1]
  once("pose", function() sound.play("phase") end)
  local n = shots()
  if n == 0 then
    curtain(0.62 * ease(t / 700))
    center(tv.by[1], 64, 15, fit(tv.by[1], 76, {13, 11, 9, 8}), c)
    center("Get ready", 64, 27, 9, WHITE)
    return
  end
  strip()
  if n < 4 and tv.x == 0 then camera(n * 32 + 6, 8, 0x3a4a68) end
end

function scenes.count()
  if not tv.by then return nobody() end
  local left = (tv.s or tv.a) - (tv.z == 1 and tv.now or mono + off)
  local secs = math.ceil(left / 1000)
  local n = tv.x == 1 and 0 or shots()
  local x, wide = n * 32, tv.x == 1
  strip()
  if n > 3 or pieces[0] and wide then return end
  if left > 3000 then
    if not wide and n > 0 then return camera(x + 6, 8, 0x3a4a68) end
    center(tv.by[1], 64, 20, fit(tv.by[1], 120, {13, 11, 9}), PEOPLE[tv.by[2] + 1])
  elseif left > 0 then
    once("c" .. n .. secs, function() sound.play("step") end)
    local mid = wide and 64 or x + 16
    number(secs, mid + 6, 6, secs == 1 and 0xff5c8a or WHITE)
    -- the seconds close in around it
    local u = (left % 1000) / 1000
    local w = wide and 128 or 32
    screen.rect(mid - floor(w / 2 * u), 30, max(1, floor(w * u)), 2, GOLD)
    if wide then
      center("Everyone", 26, 20, 8, PEOPLE[1 + secs])
      center("smile", 102, 20, 8, PEOPLE[2 + secs])
    end
  elseif left > -260 then
    -- a glow to light the faces, around the edge alone, as a full white wall is a lot of power
    once("f" .. n, function()
      sound.play("point")
      lights.flash(0xffffff)
    end)
    if wide then
      screen.rect(0, 0, 128, 32, 0xffffff, false)
      screen.rect(1, 1, 126, 30, 0xffffff, false)
      screen.rect(2, 2, 124, 28, 0xc0c8d8, false)
    else
      screen.rect(x, 0, 32, 32, 0xe8f0ff)
    end
  else
    -- on its way
    local d = (mono // 160) % 6
    for i = 0, 2 do screen.rect((wide and 57 or x + 9) + i * 6, 15, 3, 3, (d == i or d == i + 1) and WHITE or 0x2b3550) end
  end
end

function scenes.show(t)
  once("show", function()
    sound.play("win")
    lights.cue("levelClear", tv.by and PEOPLE[tv.by[2] + 1])
    burst(32, 12, 20)
    burst(96, 12, 20)
  end)
  if not pieces[0] then
    if tv.by then center(tv.by[1], 64, 20, fit(tv.by[1], 120, {13, 11, 9}), PEOPLE[tv.by[2] + 1]) else nobody() end
    return
  end
  strip()
  -- fewer than four, and the name has the rest
  local n = shots()
  if n < 4 and tv.x == 0 and tv.by then
    local from, room = n * 32, (4 - n) * 32
    local c, name = PEOPLE[tv.by[2] + 1], tv.by[1]
    if room >= 64 then center(trim(name, room - 6, fit(name, room - 6, {13, 11, 9, 8})), from + room / 2, 20, fit(name, room - 6, {13, 11, 9, 8}), c)
    else screen.rect(from + 6, 6, 20, 20, shade(c, 0.5)) center(name:sub(1, max(1, (utf8.offset(name, 2) or 2) - 1)), from + 16, 21, 13, WHITE) end
  end
  if t < 2600 then sparks() end
end

function scenes.final(t)
  once("end", function()
    forget()
    sound.play("win")
    lights.cue("levelClear", 0xff5c8a)
    burst(30, 12, 26)
    burst(98, 12, 26)
  end)
  curtain(0.3 + 0.5 * ease(t / 900))
  number(floor(tv.c * ease(t / 1100) + 0.5), 60, 3, WHITE)
  say(tv.c == 1 and "photo" or "photos", 65, 15, 8, WHITE)
  say("tonight", 65, 24, 8, 0xff5c8a)
  sparks()
end

return party("pb", function()
  if not tv then forget() end   -- the room has gone quiet, and takes them along
  curtain(0.24 + 0.05 * sin(mono / 1400))
end, {
  -- off the wall is out of memory + after an alarm the room sends them again, if it still has them
  away = forget,
  fields = function(from, to)
    to.c, to.d, to.h, to.b = int(from.c, 0, 999, 0), int(from.d, 0, FAR, 0), int(from.h, 0, 15, 0), int(from.b, 0, 15, 0)
    to.x, to.ok, to.s = int(from.x, 0, 1, 0), int(from.ok, 0, 1, 0), int(from.s, 0, FAR)
    to.by = type(from.by) == "table" and {words(from.by[1], 12), int(from.by[2], 0, 7, 0)} or nil
    if type(from.q) == "string" and type(from.l) == "string" and #from.q == 256 and #from.l == 1024 then to.i, to.q, to.l = int(from.i, 0, 3), from.q, from.l end
  end,
  word = function(reset)
    -- the next sitting, or one taken down
    if reset or tv.d ~= sitting or tv.h == 0 then forget() end
    sitting = tv.d
    if tv.i and (tv.h >> tv.i) & 1 == 1 then
      if not pieces[tv.i] then landed[tv.i] = mono end
      pieces[tv.i] = develop(tv.q, tv.l)
    end
    tv.q, tv.l, tv.i = nil, nil, nil
    -- one the room thinks is here and isn't
    state.need = false
    for i = 0, 3 do if (tv.b >> i) & 1 == 1 and not pieces[i] then state.need = true end end
    state.has = 0
    for i = 0, 3 do if pieces[i] then state.has = state.has | 1 << i end end
  end,
})
