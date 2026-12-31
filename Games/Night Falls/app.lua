-- Night Falls's board part + the pasture by night and by day, and nothing about who is who before the end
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

BLURB = "Night Falls"

-- pictures as they look, made into rows of bits once
local function art(...)
  local out, rows = {}, {...}
  for i, row in ipairs(rows) do
    local v = 0
    for k = 1, #row do v = v << 1 | (row:byte(k) == 35 and 1 or 0) end
    out[i] = v
  end
  return {out, #rows[1], #rows}
end
local function put(a, x, y, c) draw(a[1], a[2], x, y, c) end

local WOOL = art(".#.##.#...", "#######...", "#######...", "#######...", ".#####....")
local FACE = art("......##..", ".....####.", "......###.")
local LEGS = {art(".#...#...."), art("#...#.....")}
local CREAM = 0xf4e6cf
local WOLF = art(
  "#..........#",
  "##........##",
  "###......###",
  "############",
  "############",
  "############",
  "############",
  ".##########.",
  "..########..",
  "...######...",
  "....####....",
  ".....##.....")
local EYES = art("#...#", "##.##", "#...#")
local MOON = art("..####..", ".###....", "###.....", "##......", "##......", "###.....", ".###...#", "..#####.")

local NIGHT, GRASS, MOONLIT = 0x0a0f2a, 0x0f3a22, 0xcfd6ff

-- a hill's height at x, the same all night
local function hill(x, far) return floor(27 + (far and -2 or 1) + 1.7 * sin(x / (far and 17 or 23) + (far and 2 or 0)) + sin(x / 9)) end
local function hills(near, far)
  for x = 0, 127, 2 do
    local a, b = hill(x, true), hill(x, false)
    if a < b then screen.rect(x, a, 2, b - a, far) end
    screen.rect(x, b, 2, 32 - b, near)
  end
end
local function stars(k)
  for i = 1, 26 do
    local x, y = (i * 47) % 128, (i * 31) % 22
    local tw = 0.45 + 0.4 * sin(mono / 500 + i * 1.9)
    screen.pixel(x, y, shade(MOONLIT, k * tw))
  end
end

-- a sheep in its player's color + `k` moves its legs, `lie` has it asleep
local function sheep(x, y, c, k, lie)
  local h = y + (lie and 2 or 0)
  put(WOOL, x, y, c)
  put(FACE, x, h, lie and 0x8a8272 or CREAM)
  screen.pixel(x + 7, h + 1, lie and 0x5a5448 or 0x101018)
  if not lie then put(LEGS[1 + k % 2], x, y + 5, CREAM) end
end
-- everyone still in it, spread over the pasture, each always in their own place
local function flock(lie, hop)
  local n = #tv.f
  if n == 0 then return end
  local step = 128 / n
  for i, p in ipairs(tv.f) do
    if p[2] == 1 then
      local x = floor((i - 0.5) * step) - 5
      -- one grazes, one looks up, one shuffles over
      local beat = (mono + i * 1370) // 900 % 7
      local y = (lie and 24 or 23) + (i % 2) * 2 - (hop and floor(3 * abs(sin(mono / 190 + i))) or 0)
      sheep(x + (not lie and beat == 3 and 1 or 0), y, PEOPLE[p[1] + 1], beat == 3 and mono // 200 or 0, lie)
    end
  end
end

-- the family's lobby, with everyone's square, as twelve may play
local lobby = scenes.lobby
function scenes.lobby()
  lobby()
  if #tv.f > 8 then
    screen.rect(38, 27, 90, 5, 0)
    for i, p in ipairs(tv.f) do screen.rect(38 + (i - 1) * 7, 27, 6, 5, PEOPLE[p[1] + 1]) end
  end
end

local function bar(all, c)
  local left = clamp((tv.e or tv.a) - (tv.z == 1 and tv.now or mono + off), 0, all)
  screen.rect(0, 31, max(1, floor(128 * left / all)), 1, c)
  return left
end

function scenes.roles(t)
  once("roles", function() sound.play("phase") end)
  screen.clear(NIGHT)
  stars(ease(t / 1500))
  put(MOON, 114, 24 - floor(21 * ease(t / 2500)), 0xffe9b0)
  local flip = (t // 3500) % 2 == 0
  center(flip and "Look at your phone" or tv.m == 1 and "1 wolf among " .. tv.of or tv.m .. " wolves among " .. tv.of, 55, 13, 8, WHITE)
  hills(0x0b2418, 0x0a1a2c)
  flock(true)
end

-- eyes in the dark, open for a moment here and there + where they are says nothing about anyone
local function eyes(k)
  for i = 0, 2 do
    local at = mono + i * 1700
    local turn, a = at // 5100, at % 5100
    if a < 2300 and (a < 1500 or a > 1640) then
      local x = (turn * 53 + i * 41 + tv.n * 19) % 104 + 8
      local y = hill(x, true) - 3
      local c = shade(0xffc02e, k)
      screen.rect(x, y, 2, 1, c)
      screen.rect(x + 4, y, 2, 1, c)
    end
  end
end

function scenes.night(t)
  once("night", function()
    sound.play("lose")
    lights.cue("death", 0x2a2f8a)
  end)
  screen.clear(NIGHT)
  stars(1)
  put(MOON, 114, 3, 0xffe9b0)
  if t < 2600 then
    center("Night " .. tv.n, 58, 6 + floor(12 * ease(t / 500)), 13, WHITE)
  else
    center("Pick someone", 57, 15, 11, shade(WHITE, 0.75 + 0.25 * sin(t / 600)))
  end
  hills(0x0b2418, 0x0a1a2c)
  eyes(ease((t - 1500) / 1500))
  flock(true)
  bar(25000, 0x6a74c8)
end

-- the sky from dark to light, k from 0 to 1
local function sky(k)
  for y = 0, 29, 2 do
    local u = y / 29
    local r = floor(10 + k * (30 + 200 * u * u * (1.35 - k)))
    local g = floor(15 + k * (50 + 60 * u))
    local b = floor(42 + k * (70 + 10 * (1 - u)))
    screen.rect(0, y, 128, 2, min(r, 255) << 16 | min(g, 255) << 8 | b)
  end
end

function scenes.dawn(t)
  local k = ease(t / 2600)
  sky(k)
  screen.circle(64, 38 - floor(18 * k), 9, 0xffc24a)
  hills(shade(GRASS, 0.5 + 0.7 * k), shade(0x1c5a3c, 0.4 + 0.5 * k))
  if t < 2200 then return flock(true) end
  local a = t - 2200
  if tv.o then
    local c = PEOPLE[tv.o[2] + 1]
    once("taken", function()
      sound.play("hit")
      lights.cue("hit", c)
    end)
    flock(false)
    local name = tv.o[1]
    local z = fit(name, 112, {11, 9})
    local w = floor(max(wide(name, z), 50)) + 10
    screen.rect(64 - w // 2, 1, w, 22, 0x06081a)
    center(name, 64, 12, z, c)
    center("was taken", 64, 21, 8, WHITE)
    -- a tuft of wool is all there is
    for i = 0, 5 do screen.pixel(60 + (i * 5) % 9 + 3 * sin(a / 300 + i), 23 + (i * 3) % 5 + min(4, a / 700), shade(c, 0.9)) end
  else
    once("safe", function()
      sound.play("bonus")
      lights.cue("powerUp", GOLD)
    end)
    flock(false, true)
    screen.rect(11, 4, 106, 15, 0x06081a)
    center("Everyone made it", 64, 15, 9, WHITE)
  end
end

local function mmss(left, x, y, c)
  local secs = math.ceil(left / 1000)
  local s = secs % 60
  number(s % 10, x, y, c)
  number(s // 10, x - 14, y, c)
  screen.rect(x - 30, y + 5, 2, 3, c)
  screen.rect(x - 30, y + 12, 2, 3, c)
  number(secs // 60, x - 33, y, c)
  return secs
end

function scenes.day(t)
  once("day", function() sound.play("phase") end)
  for y = 0, 28, 4 do screen.rect(0, y, 128, 4, 0x06203a + (y // 4) * 0x020604) end
  local left = clamp((tv.e or tv.a) - (tv.z == 1 and tv.now or mono + off), 0, 599000)
  hills(0x15502c, 0x12402c)
  flock(false)
  local secs = mmss(left, 56, 1, left <= 10000 and 0xff3d7f or WHITE)
  if secs <= 5 and secs > 0 and tv.z == 0 then once("s" .. secs, function() sound.play("step") end) end
  if t < 5000 or (t // 4000) % 3 == 0 then
    say("Who is", 66, 10, 8, WHITE)
    say("the wolf?", 66, 19, 8, WHITE)
  else
    say(tv.c[1] .. " of " .. tv.c[2], 66, 10, 8, WHITE)
    say("are ready", 66, 19, 8, WHITE)
  end
end

function scenes.vote(t)
  once("vote", function() sound.play("phase") end)
  screen.clear(0x0c0a18)
  if tv.c[1] > (told.votes or 0) then
    told.votes = tv.c[1]
    sound.play("move")
  end
  center(t < 3200 and "Vote on your phone" or "Who is the wolf?", 64, 11, 9, WHITE)
  -- a light for each vote that is in
  local n = tv.c[2]
  local x = 64 - n * 4
  for i = 1, n do screen.rect(x + (i - 1) * 8 + 1, 15, 6, 4, i <= tv.c[1] and GOLD or 0x2b2640) end
  hills(0x10351f, 0x0d2a20)
  flock(false)
  local left = bar(30000, 0xffb000)
  local secs = math.ceil(left / 1000)
  if secs <= 5 and secs > 0 and tv.z == 0 then once("s" .. secs, function() sound.play("step") end) end
end

function scenes.gone(t)
  -- the votes race first
  if t < 2800 then
    once("roll", function() sound.play("phase") end)
    local n, top = #tv.v, tv.v[1] and tv.v[1][3] or 1
    if n == 0 then return center("Nobody voted", 64, 20, 11, SOFT) end
    local h = 32 // n
    for i, v in ipairs(tv.v) do
      local y, c = (i - 1) * h, PEOPLE[v[2] + 1]
      local z = n < 3 and 11 or n == 3 and 9 or 6
      local w = max(2, floor(110 * v[3] / max(1, top) * ease(t / 1600)))
      screen.rect(0, y, w, h - 1, shade(c, 0.4))
      screen.rect(w - 2, y, 2, h - 1, c)
      say(v[1], 4, y + (h - 1) // 2 + (z + 1) // 2, z, WHITE)
      if t > 900 then right(tostring(v[3]), 126, y + (h - 1) // 2 + (z + 1) // 2, z, WHITE) end
    end
    return
  end
  local a = t - 2800
  for y = 0, 28, 4 do screen.rect(0, y, 128, 4, 0x1c1030 + (y // 4) * 0x080204) end
  hills(0x10351f, 0x0d2a20)
  flock(false)
  if tv.o then
    local c = PEOPLE[tv.o[2] + 1]
    once("sent", function()
      sound.play("fire")
      lights.cue("hit", c)
    end)
    center(tv.o[1], 64, 11, fit(tv.o[1], 120, {11, 9}), c)
    center("is sent off", 64, 21, 8, WHITE)
    -- from their own place in the flock, and away
    local from = 1
    for i, p in ipairs(tv.f) do if p[3] == tv.o[3] then from = i end end
    sheep(floor(min(140, (from - 0.5) * 128 / max(1, #tv.f) - 5 + max(0, a - 900) / 26)), 22, c, a > 900 and a // 130 or 0, false)
  else
    once("stays", function() sound.play("done") end)
    center("Nobody goes", 64, 15, 11, WHITE)
  end
end

local function wolf(x, y, c, eye)
  put(WOLF, x, y, c)
  if eye then
    screen.rect(x + 2, y + 5, 3, 1, 0xffd23d)
    screen.rect(x + 7, y + 5, 3, 1, 0xffd23d)
    screen.rect(x + 5, y + 10, 2, 1, 0x05060c)
  end
end

function scenes.final(t)
  if tv.won == "" then
    once("stop", function() sound.play("done") end)
    screen.clear(NIGHT)
    stars(1)
    center("Game over", 64, 15, 11, WHITE)
    hills(0x0b2418, 0x0a1a2c)
    return flock(true)
  end
  local herd = tv.won == "flock"
  if t < 1500 then
    once("roll", function() sound.play("phase") end)
    screen.clear(0x05060c)
    -- eyes, and then whose they are
    if (t // 90) % 9 ~= 0 then
      screen.rect(52, 14, 7, 2, 0xffd23d)
      screen.rect(69, 14, 7, 2, 0xffd23d)
    end
    return
  end
  local a = t - 1500
  local w = tv.pl[1]
  local c = w and ink(w) or WHITE
  once("won", function()
    sound.play(herd and "win" or "lose")
    lights.cue(herd and "levelClear" or "explosion", herd and MOONLIT or 0xff2e2e)
    if herd then burst(30, 14, 26) burst(98, 14, 26) end
  end)
  if (a // 4200) % 2 == 0 then
    if herd then
      for y = 0, 28, 4 do screen.rect(0, y, 128, 4, 0x06203a + (y // 4) * 0x020604) end
      hills(0x15502c, 0x12402c)
      flock(false, true)
      center("The flock wins", 64, 14, 11, WHITE)
    else
      screen.clear(0x16040a)
      wolf(3, 8 + floor(sin(a / 200)), 0x5a6480, true)
      wolf(113, 8 + floor(sin(a / 200 + 2)), 0x5a6480, true)
      center(#tv.pl == 1 and "The wolf wins" or "The wolves win", 64, 20, fit("The wolves win", 94, {11, 9}), WHITE)
    end
  else
    screen.clear(0x05060c)
    local n = #tv.pl
    if n == 1 then
      wolf(4, 9, c, true)
      say(w[1], 24, 15, fit(w[1], 102, {13, 11, 9}), c)
      say("was the wolf", 24, 27, 9, WHITE)
    else
      say("The wolves were", 2, 8, 8, WHITE)
      for i, p in ipairs(tv.pl) do
        if n == 2 then say(p[1], 4 + (i - 1) * 64, 25, fit(p[1], 58, {11, 9, 8, 6}), ink(p)) else say(p[1], 2, 8 + i * 8, 8, ink(p)) end
      end
      wolf(112, n == 2 and 1 or 10, 0x5a6480, true)
    end
  end
  if herd then
    if a < 9000 and a // 900 ~= told.boom then told.boom = a // 900 burst(16 + rand(96), 4 + rand(8), 8) end
    sparks()
  end
end

return party("nf", function()
  stars(0.8)
  put(MOON, 6, 4, 0xffe9b0)
  hills(0x0b2418, 0x0a1a2c)
  local a = mono % 5200
  if a < 3400 and (a < 2000 or a > 2130) then
    screen.rect(112, 20, 3, 1, 0xffc02e)
    screen.rect(118, 20, 3, 1, 0xffc02e)
  end
end, {
  fields = function(from, to)
    to.m = int(from.m, 1, 9, 1)
    to.won = type(from.o) == "string" and words(from.o, 8) or ""
    to.o = type(from.o) == "table" and {words(from.o[1], 12), int(from.o[2], 0, 7, 0), int(from.o[3], 0, FAR, 0)} or nil
    local c = type(from.c) == "table" and from.c or {}
    to.c = {int(c[1], 0, 12, 0), int(c[2], 0, 12, 0)}
    to.f = list(from.f, 12, function(p) return type(p) == "table" and {int(p[1], 0, 7, 0), int(p[2], 0, 1, 0), int(p[3], 0, FAR, 0)} end)
    to.v = list(from.v, 4, function(v) return type(v) == "table" and {words(v[1], 12), int(v[2], 0, 7, 0), int(v[3], 0, 99, 0)} end)
  end,
  word = function() end,
})
