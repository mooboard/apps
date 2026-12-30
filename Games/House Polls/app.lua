-- House Polls' board part + the server counts the votes, and this grows the bars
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

BLURB = "House Polls"

-- the four answers, Trivia's own colors
local COLORS = {0x2ee6b0, 0xffb000, 0xff3d7f, 0x4c8dff}
local shown, was, bump = {}, {}, {}      -- each bar as it is drawn, its votes, and when it last got one

local function total(c) local n = 0 for _, v in ipairs(c) do n = n + v end return n end

-- the question's lines, as big as all of them fit at once: one or two when that is still big, then three, then four
local function wrap(s, room, size, most)
  local out, line, from, w, gap = {}, nil, 1, 0, WIDTHS[size][1] / 4
  for k = 1, #s + 1 do
    if k > #s or s:byte(k) == 32 then
      local word = s:sub(from, k - 1)
      local ww = wide(word, size)
      if line and w + gap + ww <= room then w = w + gap + ww else
        if ww > room or line and #out + 1 >= most then return nil end
        if line then out[#out + 1] = s:sub(line, from - 2) end
        line, w = from, ww
      end
      from = k + 1
    end
  end
  out[#out + 1] = s:sub(line)
  return out
end
local SHAPES = {{13, 1}, {13, 2}, {11, 2}, {9, 2}, {8, 3}, {6, 4}}   -- a size, and at most so many lines
local asked = {}
local function layout(s)
  if asked.s == s then return asked end
  asked = {s = s}
  for _, f in ipairs(SHAPES) do
    local size, most = f[1], f[2]
    -- two as even as they can be, and more as they come
    local l = most == 2 and lines(s, 124, size) or most ~= 2 and wrap(s, 124, size, most)
    if l then
      asked.l, asked.size = l, size
      break
    end
  end
  -- still for 2.5 seconds, and longer for more to read + one that can't fit goes by at reading speed
  asked.ms = asked.l and max(2500, 1300 + 60 * utf8.len(s)) or floor(1000 * (128 + wide(s, 13)) / 45)
  return asked
end
local SLIDE = 300
local function question(t)
  local q = layout(tv.q.q)
  if not q.l then return say(tv.q.q, 128 - t * 45 / 1000, 22, 13, WHITE) end
  local n, size = #q.l, q.size
  local gap = n > 1 and min(3, (32 - n * size) // (n - 1)) or 0
  local top = (32 - n * size - (n - 1) * gap) // 2 + floor(16 * (1 - ease(t / SLIDE)))
  for k, line in ipairs(q.l) do center(line, 64, top + k * size + (k - 1) * gap, size, WHITE) end
end

local function bars(dt, k, count)
  local n, all = #tv.q.a, max(1, total(tv.c))
  local h = 32 // n
  local z = n == 2 and 11 or n == 3 and 9 or 6
  local top = 0
  for i = 1, n do top = max(top, tv.c[i]) end
  for i, word in ipairs(tv.q.a) do
    local want = tv.c[i] / all * k
    shown[i] = (shown[i] or 0) + (want - (shown[i] or 0)) * min(1, dt / 160)
    local y, c = (i - 1) * h, COLORS[i]
    local age = bump[i] and mono - bump[i] or 9999
    local w = max(2, floor(126 * shown[i] + 0.5))
    local tall = h - 1
    screen.rect(0, y, w, tall, shade(c, age < 220 and 0.85 or 0.42))
    screen.rect(max(0, w - 2), y, 2, tall, c)
    local base = y + tall // 2 + (z + 1) // 2
    local score = count and tostring(tv.c[i]) or ""
    say(trim(word, 122 - wide(score, z), z), 4, base, z, WHITE)
    if count then right(score, 126, base, z, tv.c[i] == top and top > 0 and WHITE or SOFT) end
  end
end

function scenes.vote(t, dt)
  if #tv.q.a < 2 then return nobody() end
  local ask = SLIDE + layout(tv.q.q).ms
  if t < ask then
    once("ask", function() sound.play("phase") end)
    return question(t)
  end
  local left = tv.e and tv.e - (tv.z == 1 and tv.now or mono + off) or 99999
  local secs = math.ceil(left / 1000)
  -- the bars, then the question again and the code for someone who just came, but never into the last seconds
  local back = 11000 + ask
  local turn = (t - ask) % (back + 3000)
  if turn >= 11000 and turn < back and left > back - turn + 5000 then
    question(turn - 11000)
  elseif turn >= back and tv.qr and left > back + 3000 - turn + 5000 then
    screen.rect(0, 0, 31, 32, 0xffffff)
    draw(tv.qr, 25, 3, 3, 0)
    local s, q = tv.q.q, layout(tv.q.q)
    if not q.beside then
      q.beside, q.z = lines(s, 90, 9), 9
      if not q.beside then q.beside, q.z = lines(s, 90, 8), 8 end
      if not q.beside then q.beside, q.z = wrap(s, 90, 6, 3) or {trim(s, 90, 6)}, 6 end
    end
    local l, z = q.beside, q.z
    for k, line in ipairs(l) do say(line, 36, (#l == 1 and 14 or z) + (k - 1) * (z == 6 and 7 or 10), z, WHITE) end
    say("Scan to vote", 36, 30, 6, GOLD)
  else
    bars(dt, 1, true)
  end
  if tv.z == 0 and secs <= 5 and secs > 0 then
    once(secs, function() sound.play("step") end)
    screen.rect(82, 3, 26, 26, 0)
    number(secs, 102, 6, 0xff3d7f)
  end
end

function scenes.final(t, dt)
  if #tv.q.a < 2 then return nobody() end
  local all = total(tv.c)
  if all == 0 then return center("Nobody voted", 64, 20, 11, SOFT) end
  if t < 1900 then
    once("roll", function() shown = {} sound.play("phase") end)
    -- they race once more
    return bars(dt, ease(t / 1700), false)
  end
  local best, who = 0, {}
  for i, v in ipairs(tv.c) do if v > best then best, who = v, {i} elseif v == best then who[#who + 1] = i end end
  local a, c = t - 1900, COLORS[who[1]]
  once("win", function()
    sound.play("win")
    lights.cue("levelClear", c)
    burst(24, 12, 28)
    burst(104, 12, 28)
  end)
  if a < 9000 and a // 800 ~= told.boom then
    told.boom = a // 800
    burst(16 + rand(96), 4 + rand(10), 10)
  end
  if #who > 1 then
    center("It's a tie", 64, 13, 11, WHITE)
    local words = {}
    for i, k in ipairs(who) do words[i] = tv.q.a[k] end
    -- each in its own color, side by side when they fit
    local z, w = 9, 0
    for i, s in ipairs(words) do w = w + wide(s, 9) + (i > 1 and 8 or 0) end
    if w > 126 then
      z, w = 6, 0
      for i, s in ipairs(words) do w = w + wide(s, 6) + (i > 1 and 6 or 0) end
    end
    local x = 64 - min(w, 126) / 2
    for i, k in ipairs(who) do
      say(words[i], x, 27, z, COLORS[k])
      x = x + wide(words[i], z) + (z == 9 and 8 or 6)
    end
  else
    -- the winner's color fills the wall from its own row
    local h = 32 // #tv.q.a
    local u = ease(a / 450)
    local y = floor((who[1] - 1) * h * (1 - u))
    local tall = floor(h + (32 - h) * u)
    screen.rect(0, y, 128, tall, shade(c, 0.34))
    screen.rect(0, y, 128, 1, c)
    screen.rect(0, y + tall - 1, 128, 1, c)
    if a > 250 then
      local word = tv.q.a[who[1]]
      center(word, 64, 18 - floor(1.5 * abs(sin(a / 300))), fit(word, 122, {13, 11, 9, 8}), WHITE)
      center(floor(100 * best / all + 0.5) .. "% of " .. all .. (all == 1 and " vote" or " votes"), 64, 28, 6, WHITE)
    end
  end
  sparks()
end

return party("hp", function()
  for i = 1, 4 do
    local w = floor(10 + 8 * sin(mono / 700 + i * 1.7))
    screen.rect(0, (i - 1) * 8 + 1, w, 6, shade(COLORS[i], 0.6))
    screen.rect(128 - w, (i - 1) * 8 + 1, w, 6, shade(COLORS[5 - i], 0.6))
  end
end, {
  fields = function(from, to)
    local q = type(from.q) == "table" and from.q or {}
    to.q = {q = words(q.q, 60), a = list(q.a, 4, function(v) return words(v, 16) end)}
    to.c = {}
    for i = 1, #to.q.a do to.c[i] = int(type(from.c) == "table" and from.c[i], 0, 999, 0) end
  end,
  word = function(reset)
    if tv.p == "lobby" or reset then shown, was, bump = {}, {}, {} end
    if tv.p == "lobby" then return end
    for i, v in ipairs(tv.c) do
      if v > (was[i] or 0) and tv.p == "vote" then
        bump[i] = mono
        sound.play("move")
      end
      was[i] = v
    end
  end,
})
