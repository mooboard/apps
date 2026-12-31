-- Draw and Guess's board part + the server sends the ink as it lands, and this paints it as the phone does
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

BLURB = "Draw and Guess"

-- ---- the drawing: 96 by 32, in whole numbers alone, light for light what the phone paints (src/party/ink.js on the server)
local W, H = 96, 32
local INKS = {0xf2f6ff, 0xff2e2e, 0xff8a00, 0xffd400, 0x22d65a, 0x2f7bff, 0xa64dff, 0xff5ca8}
local BRUSHES = {
  {{-1, -1, 0}, {0, -1, 0}},
  {{-2, -1, 0}, {-1, -2, 1}, {0, -2, 1}, {1, -1, 0}},
  {{-3, -1, 1}, {-2, -2, 2}, {-1, -3, 3}, {0, -3, 3}, {1, -3, 3}, {2, -2, 2}, {3, -1, 1}},
}
local COST = {8, 20, 48}
local ART_MAX, OP_MAX = 9000, 90         -- the server's own limits, held here too

local function dark()
  local all = {}
  for i = 1, W * H do all[i] = false end
  return all
end
-- the lights as they are, and the canvas beside them that an undo or a clear is painted on and then shown whole
local spots, back = dark(), dark()
local redo, swept, hold = false, 0, 0     -- hold: frames an undo may be painted out of sight
-- each row as runs of one color, made again only when it changed
local runs, stale, total = {}, {}, 0
-- a stroke's points are one number each, x and y together, as a full drawing has thousands
local strokes, art = {}, 0               -- art is how many numbers they hold
local at, point, along = 1, 1, 1         -- where the painting is: the stroke, its point, and the step on the way there
local todo, head, tail = {}, 1, 0        -- what came and is not taken in yet
local turn, have = nil, 0

local function restart(frames) redo, swept, hold, at, point, along = true, 0, frames, 1, 1, 1 end
local function show()
  spots, back, redo = back, spots, false
  for y = 0, H - 1 do stale[y] = true end
end
local function wipe()
  strokes, art, runs, stale, total = {}, 0, {}, {}, 0   -- gone from the wall at once
  restart(0)
end

local function stamp(to, x, y, c, b)
  for _, row in ipairs(BRUSHES[b]) do
    local yy = y + row[1]
    if yy >= 0 and yy < H then
      local from = yy * W + 1
      for xx = max(0, x + row[2]), min(W - 1, x + row[3]) do to[from + xx] = c end
      stale[yy] = true
    end
  end
end

-- the strokes in their order, from where it was
local function paint(left)
  while redo and swept < H do
    if left <= 0 then return end
    for i = swept * W + 1, swept * W + W do back[i] = false end
    swept, left = swept + 1, left - 40
  end
  -- a cleared canvas shows at once, and a long undo as far as it is
  hold = hold - 1
  if redo and hold < 0 then show() end
  local to = redo and back or spots
  while left > 0 do
    local s = strokes[at]
    local v = s and s.p[point]
    if not v then
      if not strokes[at + 1] then break end
      at, point, along, left = at + 1, 1, 1, left - 4
    else
      local c, cost = s.c < 8 and s.c + 1, COST[s.b]
      if point == 1 then
        stamp(to, v % W, v // W, c, s.b)
        point, left = 2, left - cost
      else
        local u = s.p[point - 1]
        local x0, y0 = u % W, u // W
        local dx, dy = v % W - x0, v // W - y0
        local n, i = max(abs(dx), abs(dy)), along
        while i <= n and left > 0 do
          stamp(to, x0 + (2 * dx * i + n) // (2 * n), y0 + (2 * dy * i + n) // (2 * n), c, s.b)
          i, left = i + 1, left - cost
        end
        if i > n then point, along = point + 1, 1 else along = i end
        left = left - 6
      end
    end
  end
  if redo and left > 0 then show() end
end

-- points onto a stroke, held to the canvas, and none where the last one is
local function points(p, op, from)
  for k = from, #op - 1, 2 do
    local v = int(op[k], 0, W - 1, 0) + int(op[k + 1], 0, H - 1, 0) * W
    if v ~= p[#p] then p[#p + 1] = v end
  end
end

local function take(op)
  local kind = type(op) == "table" and int(op[1], 0, 9)
  local s = strokes[#strokes]
  if kind == 2 and s then
    strokes[#strokes], art = nil, art - s.cost
    restart(45)
  elseif kind == 3 then
    wipe()
  elseif kind == 0 or kind == 1 and s then
    -- one that is no op paints nothing
    local n, from = #op, kind == 0 and 4 or 2
    if n > OP_MAX or n < from + 1 or (n - from) % 2 == 0 or art + n > ART_MAX then return end
    if kind == 0 then
      s = {c = int(op[2], 0, 8, 0), b = int(op[3], 0, 2, 0) + 1, p = {}, cost = 0}
      strokes[#strokes + 1] = s
    end
    points(s.p, op, from)
    s.cost, art = s.cost + n, art + n
  end
end

-- a few of the ones that came, a frame's share at a time + how much of it they took
local function digest(most)
  local spent = 0
  while head <= tail and spent < most do
    local op = todo[head]
    todo[head], head = nil, head + 1
    take(op)
    spent = spent + 60 + (type(op) == "table" and 22 * min(#op, OP_MAX) or 0)
  end
  return spent
end

-- a frame has 40000 instructions for all of it: a run takes about 16, a row made again about 1400, and a light painted
-- about 8 + so a busier picture is painted slower, and past the most runs, which only noise has, the last rows stay dark
local RUNS_MAX, A_FRAME = 1500, 1500
local dims = {}
local function canvas(dim)
  local spare = 30000 - 16 * min(total, RUNS_MAX)
  spare = spare - digest(clamp(spare // 3, 1500, 8000))
  local quota = clamp(spare // 2800, 2, 10)
  paint(clamp((spare - quota * 1400) // 8, 150, A_FRAME))
  for y = 0, H - 1 do
    if stale[y] and quota > 0 and not redo then
      stale[y], quota = nil, quota - 1
      local row, x, from = {}, 0, y * W + 1
      while x < W do
        local c = spots[from + x]
        if c then
          local e = x
          while e + 1 < W and spots[from + e + 1] == c do e = e + 1 end
          row[#row + 1] = x | (e - x + 1) << 8 | c << 16   -- from, how many, and the ink, in one number
          x = e
        end
        x = x + 1
      end
      total = total + #row - (runs[y] and #runs[y] or 0)
      runs[y] = row
    end
  end
  local inks = INKS
  if dim then
    if dims[1] == nil then for i, c in ipairs(INKS) do dims[i] = shade(c, dim) end end
    inks = dims
  end
  local left, rect = RUNS_MAX, screen.rect
  for y = 0, H - 1 do
    local row = runs[y]
    if row then
      left = left - #row
      if left < 0 then return end
      for k = 1, #row do
        local r = row[k]
        rect(r & 255, y, r >> 8 & 255, 1, inks[r >> 16])
      end
    end
  end
end

-- the players beside it, filled once they have it
local function boxes(x, y)
  local n = 0
  for _, p in ipairs(tv.pl) do
    if p[7] ~= 2 then
      local c, xx, yy = ink(p), x + (n % 4) * 7, y + (n // 4) * 5
      if p[7] == 1 then screen.rect(xx, yy, 6, 4, c) elseif p[7] == 3 then screen.rect(xx, yy + 3, 6, 1, shade(c, 0.4)) else screen.rect(xx, yy, 6, 4, shade(c, p[5] == 1 and 0.55 or 0.2), false) end
      n = n + 1
    end
  end
end

local PENCIL = {3, 7, 14, 28, 56, 112, 96}

function scenes.pick(t)
  if not tv.by then return nobody() end
  local c = PEOPLE[tv.by[2] + 1]
  once("pick", function() sound.play("step") end)
  local x = 64 + 100 * (1 - ease(t / 320))
  center(tv.by[1], x, 14, 13, c)
  center("draws next", 128 - x, 27, 9, WHITE)
  local sway = floor(2 * sin(t / 160))
  draw(PENCIL, 7, 4 + sway, 18, c)
  draw(PENCIL, 7, 117 + sway, 18, c)
end

function scenes.draw()
  canvas()
  screen.rect(97, 0, 1, 32, 0x1b2333)
  local left = clamp((tv.e or tv.a + 60000) - (tv.z == 1 and tv.now or mono + off), 0, 60000)
  local secs = math.ceil(left / 1000)
  local c = secs <= 10 and 0xff3d7f or secs <= 20 and GOLD or 0x2ee6b0
  -- who got it says so over the seconds
  for _, p in ipairs(tv.pl) do
    if p[7] == 1 and not told["g" .. p[4]] then
      told["g" .. p[4]], told.name, told.at = true, p, mono
      sound.play("point")
      lights.flash(ink(p))
    end
  end
  if told.name and mono - told.at < 1300 then
    local p = told.name
    local u = ease((mono - told.at) / 200)
    screen.rect(99, floor(20 - 20 * u), 29, max(1, floor(20 * u)), ink(p))
    center(trim(p[1], 28, 6), 113.5, 9, 6, 0)
    center("got it", 113.5, 17, 6, 0)
  else
    if tv.z == 0 and secs <= 5 and secs > 0 then once(secs, function() sound.play("step") end) end
    number(secs, 127, 1, c)
  end
  boxes(100, 23)
end

function scenes.reveal(t)
  local n = 0
  for _, p in ipairs(tv.pl) do if p[7] == 1 then n = n + 1 end end
  -- the drawing for a moment more, then the word over it
  if t < 700 then return canvas() end
  once("told", function()
    sound.play(n > 0 and "bonus" or "lose")
    if n > 0 then
      lights.cue("powerUp", PEOPLE[(tv.by and tv.by[2] or 0) + 1])
      burst(30, 10, 14)
      burst(98, 10, 14)
    end
  end)
  if t < 3900 then
    local u = ease((t - 700) / 300)
    canvas(0.22)
    local l = lines(tv.o, 124, 13) or lines(tv.o, 124, 11) or {tv.o}
    local z = wide(l[1], 13) <= 124 and (not l[2] or wide(l[2], 13) <= 124) and 13 or fit(tv.o, 124, {11, 9, 8})
    if l[2] then
      center(l[1], 64, 13 - 14 * (1 - u), z, WHITE)
      center(l[2], 64, 29 + 14 * (1 - u), z, WHITE)
    else
      center(l[1], 64, 21 + 12 * (1 - u), z, WHITE)
    end
  else
    once("who", function() sound.play("point") end)
    local a = t - 3900
    center(n == 0 and "Nobody got it" or n == #tv.pl - 1 and "Everyone got it" or n .. " got it", 64, 12, 9, WHITE)
    local w, i = 0, 0
    for _, p in ipairs(tv.pl) do if p[7] == 1 then w = w + 11 end end
    local x = 64 - w // 2 + 1
    for _, p in ipairs(tv.pl) do
      if p[7] == 1 then
        local d = a - i * 110
        if d > 0 then screen.rect(x, 20 - (d < 360 and floor(4 * sin(d / 115)) or 0), 9, 7, ink(p)) end
        x, i = x + 11, i + 1
      end
    end
  end
  sparks()
end

-- bars that grow by what the turn gave, and names that trade places
function scenes.scores(t)
  once("scores", function() sound.play("point") end)
  if not told.list then
    local list, top = {}, 1
    for i, p in ipairs(tv.pl) do list[i], top = {p = p, was = p[3] - p[6], to = i}, max(top, p[3]) end
    table.sort(list, function(a, b) return a.was > b.was or a.was == b.was and a.p[4] < b.p[4] end)
    for i, e in ipairs(list) do e.from = i end
    told.list, told.top = list, top
  end
  local list, n, top = told.list, #told.list, told.top
  if n == 0 then return nobody() end
  local grow, move = ease((t - 200) / 900), ease((t - 1300) / 600)
  for _, e in ipairs(list) do
    local p, c = e.p, ink(e.p)
    local lit = shade(WHITE, p[5] == 1 and 1 or 0.45)
    local at = e.from + (e.to - e.from) * move - 1
    local score = floor(e.was + p[6] * grow + 0.5)
    if n > 4 then
      local over = clamp(at - 3, 0, 1)
      local x, y = floor(66 * over), (at <= 3 and at or at >= 4 and at - 4 or 3 * (1 - over)) * 8
      screen.rect(x, y + 1, 2, 6, c)
      say(trim(p[1], 56 - wide(tostring(score), 6), 6), x + 4, y + 7, 6, lit)
      right(tostring(score), x + 62, y + 7, 6, c)
    else
      local h, z = 32 / n, n > 3 and 6 or 8
      local y = floor(at * h + h / 2 + 0.5)
      say(trim(p[1], 42, z), 0, y + z // 2, z, lit)
      screen.rect(45, y - 2, max(1, floor(50 * score / top)), 5, shade(c, 0.7))
      screen.rect(45, y - 2, max(1, floor(50 * score / top)), 1, c)
      right(tostring(score), 128, y + z // 2, z, c)
    end
  end
end

function scenes.final(t) winner(t, function(n) return n .. " points" end) end

return party("dg", function()
  -- a pencil draws a wave
  for x = 0, 127 do
    local d = (mono // 12 - x) % 220
    if d < 128 then
      local y = 28 + floor(2.5 * sin(x / 5))
      if y > 22 then screen.pixel(x, 2 + floor(1.5 * sin(x / 5)), shade(INKS[1 + (x // 16) % 8], 1 - d / 128)) end
    end
  end
end, {
  fields = function(from, to)
    to.d, to.k, to.o = int(from.d, 0, FAR, 0), int(from.k, 0, FAR, 0), words(from.o, 40)
    to.by = type(from.by) == "table" and {words(from.by[1], 12), int(from.by[2], 0, 7, 0)} or nil
    -- each op is looked at when it is taken in
    to.i = type(from.i) == "table" and from.i or nil
  end,
  word = function(reset)
    if tv.p == "lobby" or tv.d ~= turn or reset then
      turn, have, todo, head, tail = tv.d, 0, {}, 1, 0
      state.need = false
      wipe()
    end
    if not tv.i then return end
    state.need = tv.k > have
    if not state.need then
      for i = have - tv.k + 1, #tv.i do
        tail, have = tail + 1, have + 1
        todo[tail] = tv.i[i]
      end
    end
    tv.i = nil
  end,
})
