-- Party Arcade's board part + the server says who plays and keeps the wins, and the rounds run here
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

BLURB = "Party Arcade"

-- ---- the rounds, played here on the board, so a press has one way to go + the server says who plays and hears who won ----

local COUNT, TITLE = 4600, 1600          -- the name of the game, then 3, 2, 1
local NAMES = {snake = "Snake", cycles = "Light Cycles", pong = "Pong"}
-- up, right, down, left
local DX, DY = {0, 1, 0, -1}, {-1, 0, 1, 0}
local G                                  -- this round
local games = {}

local function alive()
  local mask, n, last = 0, 0, nil
  for i, r in ipairs(G.riders) do if r.up then mask, n, last = mask | (1 << (i - 1)), n + 1, i end end
  return mask, n, last
end
local function finish(seats)
  if G.done then return end
  G.done, G.win, G.at = true, seats, 0
  state.done, state.win = true, {}
  for i, s in ipairs(seats) do state.win[i] = s - 1 end
  local one = seats[1] and G.riders[seats[1]]
  sound.play(one and "bonus" or "lose")
  if one then
    lights.cue("powerUp", one.c)
    for _, s in ipairs(seats) do burst(24 + rand(80), 14, 16, G.riders[s].c) end
  end
end

local function begin()
  local make = games[tv.k]
  G = nil
  if not make or #tv.st < 2 then return end
  G = {r = tv.r, k = tv.k, t = 0, late = 0, riders = {}, game = make}
  rng = tv.s or 7
  for i, s in ipairs(tv.st) do
    G.riders[i] = {name = s[1], c = ink(s), moo = s[3] == 0, up = true, q = {}}
  end
  make.start()
  state.r, state.done, state.win, state.alive = tv.r, false, nil, (alive())
end

-- one way to turn at a time, two may wait + never straight back
local function turn(r, way)
  local last = r.q[#r.q] or r.way
  if #r.q < 2 and way >= 1 and way <= 4 and (way - last) % 2 == 1 then r.q[#r.q + 1] = way end
end

-- ---- snake: 42 by 10 squares of 3 lights, round the edges ----
do
  local W, H, LONG = 42, 10, 50000
  local grid
  local function at(x, y) return y * W + x + 1 end
  local function feed()
    for _ = 1, 40 do
      local x, y = rand(W), rand(H)
      if not grid[at(x, y)] then
        G.food[#G.food + 1] = {x, y}
        return
      end
    end
  end
  local function start()
    grid, G.food = {}, {}
    local n = #G.riders
    for i, r in ipairs(G.riders) do
      local left = i % 2 == 1
      local y = n < 3 and (left and 3 or 6) or (i < 3 and (left and 1 or 8) or (left and 6 or 3))
      r.way, r.body, r.grow = left and 2 or 4, {}, 0
      for k = 0, 3 do
        local x = left and 7 - k or W - 8 + k
        r.body[k + 1] = {x, y}
        grid[at(x, y)] = i
      end
    end
    for _ = 1, n + 1 do feed() end
  end
  local function gone(i, r)
    r.up, r.gone = false, G.t
    for _, b in ipairs(r.body) do if grid[at(b[1], b[2])] == i then grid[at(b[1], b[2])] = nil end end
    burst(r.body[1][1] * 3 + 2, r.body[1][2] * 3 + 2, 14, r.c)
    sound.play("hit")
    lights.flash(r.c)
  end
  -- moo: the way to the nearest apple that isn't into someone, and now and then it doesn't look
  local function think(r)
    local h, best, least = r.body[1], nil, 1e9
    for way = 1, 4 do
      if way == r.way or (way - r.way) % 2 == 1 then
        local x, y = (h[1] + DX[way]) % W, (h[2] + DY[way]) % H
        local cost = grid[at(x, y)] and 900 or 0
        local xx, yy = (x + DX[way]) % W, (y + DY[way]) % H
        if grid[at(xx, yy)] then cost = cost + 60 end
        local near = 1e3
        for _, f in ipairs(G.food) do
          local dx, dy = abs(f[1] - x), abs(f[2] - y)
          near = min(near, min(dx, W - dx) + min(dy, H - dy))
        end
        cost = cost + near + rand(3)
        if cost < least then best, least = way, cost end
      end
    end
    if best ~= r.way and rand(12) > 0 then r.q = {best} end
  end
  local function move()
    local heads = {}
    for i, r in ipairs(G.riders) do
      if r.up then
        if r.moo then think(r) end
        r.way = table.remove(r.q, 1) or r.way
        local h = r.body[1]
        local x, y = (h[1] + DX[r.way]) % W, (h[2] + DY[r.way]) % H
        heads[i] = {x, y}
        for k = #G.food, 1, -1 do
          if G.food[k][1] == x and G.food[k][2] == y then
            table.remove(G.food, k)
            r.grow, G.hungry = r.grow + 2, (G.hungry or 0) + 1
            sound.play("eat")
          end
        end
        -- the tail leaves first, so following it is fine
        if r.grow > 0 then r.grow = r.grow - 1 else
          local b = table.remove(r.body)
          grid[at(b[1], b[2])] = nil
        end
      end
    end
    local hit = {}
    for i, h in pairs(heads) do
      if grid[at(h[1], h[2])] then hit[i] = true end
      for j, o in pairs(heads) do if i ~= j and o[1] == h[1] and o[2] == h[2] then hit[i] = true end end
    end
    -- all at once, so two that meet both go, and the longer of the last two has it
    local _, before = alive()
    local left, most, who = before, 0, {}
    for i in pairs(hit) do left = left - 1 end
    if left == 0 then
      for i in pairs(hit) do
        local n = #G.riders[i].body
        if n > most then most, who = n, {i} elseif n == most then who[#who + 1] = i end
      end
    end
    for i, r in ipairs(G.riders) do
      local h = heads[i]
      if h and hit[i] then gone(i, r) elseif h then
        table.insert(r.body, 1, h)
        grid[at(h[1], h[2])] = i
      end
    end
    -- once everyone has moved, so none lands under a head
    for _ = 1, G.hungry or 0 do feed() end
    G.hungry = 0
    local _, n, last = alive()
    if n == 1 then finish({last}) elseif n == 0 then finish(who) end
  end
  local function draw3(b, c) screen.rect(b[1] * 3 + 1, b[2] * 3 + 1, 3, 3, c) end
  games.snake = {start = start, press = turn, step = function(dt)
    G.late = G.late + dt
    local pace = max(115, 170 - G.t / 800)
    while G.late >= pace and not G.done do
      G.late = G.late - pace
      move()
    end
    if G.t >= LONG and not G.done then
      -- the longest has it
      local most, who = 0, {}
      for i, r in ipairs(G.riders) do
        if r.up then
          local n = #r.body
          if n > most then most, who = n, {i} elseif n == most then who[#who + 1] = i end
        end
      end
      finish(who)
    end
  end, draw = function()
    for _, f in ipairs(G.food) do
      local x, y = f[1] * 3 + 1, f[2] * 3 + 1
      local c = shade(0xff2a2a, 0.88 + 0.12 * sin(mono / 160 + f[1]))
      screen.rect(x, y, 3, 3, c)
      screen.pixel(x + 1, y, 0x40ff60)
    end
    for _, r in ipairs(G.riders) do
      if r.up then
        for k = #r.body, 2, -1 do draw3(r.body[k], shade(r.c, k % 2 == 0 and 0.72 or 0.95)) end
        draw3(r.body[1], WHITE)
        local h = r.body[1]
        screen.pixel(h[1] * 3 + 2, h[2] * 3 + 2, r.c)
      end
    end
    -- the last ten seconds
    local left = (LONG - G.t) / 10000
    if left < 1 and not G.done then
      local w = floor(128 * max(0, left))
      screen.rect(64 - w // 2, 31, w, 1, GOLD)
    end
  end}
end

-- ---- light cycles: 64 by 16 squares of 2 lights, and the edge is a wall ----
do
  local W, H, CLOSE = 64, 16, 34000
  local grid
  local function free(x, y) return x >= G.wall and x < W - G.wall and y >= 0 and y < H and not grid[y * W + x + 1] end
  local function mark(i, r)
    grid[r.y * W + r.x + 1] = i
    local s = r.trail[#r.trail]
    if not s or s.way ~= r.way then
      s = {way = r.way, x0 = r.x, y0 = r.y, x1 = r.x, y1 = r.y}
      r.trail[#r.trail + 1] = s
    end
    s.x0, s.y0, s.x1, s.y1 = min(s.x0, r.x), min(s.y0, r.y), max(s.x1, r.x), max(s.y1, r.y)
  end
  local function start()
    grid, G.wall = {}, 0
    local n = #G.riders
    for i, r in ipairs(G.riders) do
      local left = i % 2 == 1
      -- no two on one row, or they meet before anyone has turned
      r.y = n < 3 and (left and 5 or 10) or (i < 3 and (left and 2 or 13) or (left and 9 or 6))
      r.way, r.trail = left and 2 or 4, {}
      for k = 0, 6 do
        r.x = left and k or W - 1 - k
        mark(i, r)
      end
    end
  end
  local function room(x, y, way)
    local n = 0
    while n < 24 do
      x, y = x + DX[way], y + DY[way]
      if not free(x, y) then break end
      n = n + 1
    end
    return n
  end
  local function think(r)
    local ahead = room(r.x, r.y, r.way)
    if ahead > 2 and rand(24) > 0 then return end
    local best, most = r.way, ahead
    for k = 1, 3, 2 do
      local way = (r.way - 1 + k) % 4 + 1
      local n = room(r.x, r.y, way) + rand(4)
      if n > most then best, most = way, n end
    end
    if best ~= r.way then r.q = {best} end
  end
  local function move()
    local heads, hit = {}, {}
    for i, r in ipairs(G.riders) do
      if r.up then
        if r.moo then think(r) end
        r.way = table.remove(r.q, 1) or r.way
        r.x, r.y = r.x + DX[r.way], r.y + DY[r.way]
        heads[i] = r
        if not free(r.x, r.y) then hit[i] = true end
      end
    end
    for i, a in pairs(heads) do for j, b in pairs(heads) do if i ~= j and a.x == b.x and a.y == b.y then hit[i] = true end end end
    for i, r in ipairs(G.riders) do
      if heads[i] and hit[i] then
        r.up, r.gone = false, G.t
        burst(clamp(r.x, 0, W - 1) * 2 + 1, clamp(r.y, 0, H - 1) * 2 + 1, 18, r.c)
        sound.play("hit")
        lights.flash(r.c)
      elseif heads[i] then
        mark(i, r)
      end
    end
    for i, r in ipairs(G.riders) do
      -- a crashed one's trail goes, and there is room again
      if hit[i] and r.trail then
        for _, s in ipairs(r.trail) do for y = s.y0, s.y1 do for x = s.x0, s.x1 do if grid[y * W + x + 1] == i then grid[y * W + x + 1] = nil end end end end
      end
    end
    local _, n, last = alive()
    if n == 1 then return finish({last}) end
    -- the last ones out on the same step share it
    if n == 0 then
      local who = {}
      for i in ipairs(G.riders) do if hit[i] then who[#who + 1] = i end end
      finish(who)
    end
  end
  games.cycles = {start = start, press = turn, step = function(dt)
    G.late = G.late + dt
    local pace = max(75, 130 - G.t / 350)
    if G.t > CLOSE then
      local wall = min(W // 2, (G.t - CLOSE) // 480)
      if wall > G.wall then
        G.wall = wall
        sound.play("step")
      end
    end
    while G.late >= pace and not G.done do
      G.late = G.late - pace
      move()
    end
  end, draw = function()
    if G.wall > 0 then
      local c = shade(0xff3d3d, 0.55 + 0.25 * sin(mono / 90))
      screen.rect(0, 0, G.wall * 2, 32, 0x240808)
      screen.rect(128 - G.wall * 2, 0, G.wall * 2, 32, 0x240808)
      screen.rect(G.wall * 2 - 1, 0, 1, 32, c)
      screen.rect(128 - G.wall * 2, 0, 1, 32, c)
    end
    for _, r in ipairs(G.riders) do
      local fade = r.up and 0.7 or 0.7 * (1 - (G.t - r.gone) / 450)
      if fade > 0 then
        for _, s in ipairs(r.trail) do screen.rect(s.x0 * 2, s.y0 * 2, (s.x1 - s.x0 + 1) * 2, (s.y1 - s.y0 + 1) * 2, shade(r.c, fade)) end
      end
      if r.up then screen.rect(r.x * 2, r.y * 2, 2, 2, WHITE) end
    end
  end}
end

-- ---- pong: the paddle goes where the thumb is, so late is late and never wrong ----
do
  local LONG, LAST, GOALS = 45000, 55000, 3
  local function side(i) return #G.riders > 2 and (i < 3 and 1 or 2) or i end
  local function serve(to)
    local b = G.ball
    b.x, b.y, b.wait, b.hits = 63, 15, 800, 0
    b.vx, b.vy = to == 1 and -66 or 66, (rand(2) == 0 and -1 or 1) * (14 + rand(22))
  end
  local function start()
    G.goals, G.ball = {0, 0}, {tail = {}}
    local pairs4 = #G.riders > 2
    for i, r in ipairs(G.riders) do
      local s, front = side(i), pairs4 and i % 2 == 0
      r.h = pairs4 and 7 or 9
      -- a pair stands one behind the other
      r.x = s == 1 and (front and 26 or 2) or (front and 100 or 124)
      r.y, r.to, r.err = 16 - r.h / 2, 16 - r.h / 2, 0
    end
    serve(1 + rand(2))
  end
  local function goal(s)
    G.goals[s] = G.goals[s] + 1
    for i, r in ipairs(G.riders) do if side(i) == s then lights.flash(r.c) burst(s == 1 and 122 or 4, G.ball.y, 10, r.c) end end
    sound.play("point")
    if G.goals[s] >= GOALS or G.t >= LONG then
      local who = {}
      for i in ipairs(G.riders) do if side(i) == s then who[#who + 1] = i end end
      if G.goals[1] ~= G.goals[2] then return finish(who) end
    end
    serve(3 - s)
  end
  games.pong = {start = start, press = function(r, v) r.to = (v - 1) * (32 - r.h) / 14 end, step = function(dt)
    local b = G.ball
    for i, r in ipairs(G.riders) do
      local pace = 150
      if r.moo then
        pace = 40
        local coming = side(i) == 1 and b.vx < 0 or side(i) == 2 and b.vx > 0
        r.to = clamp((coming and b.y + r.err or 16) - r.h / 2, 0, 32 - r.h)
      end
      r.y = r.y + clamp(r.to - r.y, -pace * dt / 1000, pace * dt / 1000)
    end
    if G.done then return end
    if G.t >= LAST or (G.t >= LONG and G.goals[1] ~= G.goals[2]) then
      local s, who = G.goals[1] == G.goals[2] and 0 or G.goals[1] > G.goals[2] and 1 or 2, {}
      for i in ipairs(G.riders) do if side(i) == s then who[#who + 1] = i end end
      return finish(who)
    end
    if b.wait > 0 then b.wait = b.wait - dt return end
    local was = b.x
    b.x, b.y = b.x + b.vx * dt / 1000, b.y + b.vy * dt / 1000
    if b.y < 0 then b.y, b.vy = -b.y, abs(b.vy) sound.play("bounce") end
    if b.y > 30 then b.y, b.vy = 60 - b.y, -abs(b.vy) sound.play("bounce") end
    for i, r in ipairs(G.riders) do
      local s = side(i)
      local met = s == 1 and b.vx < 0 and was >= r.x + 2 and b.x < r.x + 2 or s == 2 and b.vx > 0 and was + 2 <= r.x and b.x + 2 > r.x
      if met and b.y + 2 > r.y - 1 and b.y < r.y + r.h + 1 then
        b.hits, G.met = b.hits + 1, (G.met or 0) + 1
        state.tally = {G.met, G.goals[1] + G.goals[2]}
        -- faster with each hit, and with the clock, so somebody always scores
        local fast = min(170, 66 * 1.08 ^ b.hits + G.t / 900)
        b.vx = s == 1 and fast or -fast
        b.vy = clamp((b.y + 1 - r.y - r.h / 2) / (r.h / 2), -1, 1) * 0.75 * fast + (rand(13) - 6)
        b.x = s == 1 and r.x + 2 or r.x - 2
        r.lit = G.t
        for _, m in ipairs(G.riders) do if m.moo then m.err = rand(11) - 5 end end
        sound.play("hit")
        break
      end
    end
    table.insert(b.tail, 1, {b.x, b.y})
    b.tail[6] = nil
    if b.x < -2 then goal(2) elseif b.x > 128 then goal(1) end
  end, draw = function()
    for y = 1, 31, 4 do screen.rect(63, y, 2, 2, 0x1b2333) end
    for s = 1, 2 do
      local c = G.riders[s == 1 and 1 or #G.riders > 2 and 3 or 2].c
      number(G.goals[s], s == 1 and 57 or 83, 6, shade(c, 0.3))
    end
    for i, r in ipairs(G.riders) do
      screen.rect(r.x, floor(r.y + 0.5), 2, r.h, r.lit and G.t - r.lit < 120 and WHITE or r.c)
    end
    if not G.done and (G.ball.wait <= 0 or (mono // 120) % 2 == 0) then
      for k, p in ipairs(G.ball.tail) do if G.ball.wait <= 0 then screen.rect(floor(p[1]), floor(p[2]), 2, 2, shade(WHITE, 0.4 - k * 0.07)) end end
      screen.rect(floor(G.ball.x), floor(G.ball.y), 2, 2, WHITE)
    end
  end}
end

-- where each name stands while the count goes: beside its own start
local function names(t)
  local n = #G.riders
  local u = ease((t - TITLE) / 300)
  for i, r in ipairs(G.riders) do
    local left = G.k == "pong" and (n > 2 and i < 3 or n < 3 and i == 1) or G.k ~= "pong" and i % 2 == 1
    local low = n > 2 and (G.k == "pong" and i % 2 == 0 or G.k ~= "pong" and (i == 2 or i == 3))
    local y = n < 3 and 20 or low and 28 or 12
    local z = n < 3 and fit(r.name, 48, {11, 9, 8}) or 8
    local name = trim(r.name, 48, z)
    if left then say(name, 2 - 50 * (1 - u), y, z, r.c) else right(name, 127 + 50 * (1 - u), y, z, r.c) end
  end
end

-- who has the round
local function banner()
  local who = {}
  for i, s in ipairs(G.win) do who[i] = G.riders[s] end
  local u = ease((G.at - 700) / 250)
  if #who == 0 then
    center("Nobody gets it", 64, 20, 11, SOFT)
  elseif #who == 1 then
    center(who[1].name, 64, 18 - 6 * (1 - u), 13, who[1].c)
    center("wins the round", 64, 29, 8, WHITE)
  elseif #who > 2 then
    center("It's a tie", 64, 18, 13, WHITE)
    center("share the round", 64, 29, 8, WHITE)
  else
    -- each name in its own color
    local z = fit(who[1].name .. " + " .. who[2].name, 126, {13, 11, 9, 8, 6})
    local a, b, c = wide(who[1].name, z), wide(" + ", z), wide(who[2].name, z)
    local x = 64 - (a + b + c) / 2
    say(who[1].name, x, 18, z, who[1].c)
    say(" + ", x + a, 18, z, WHITE)
    say(who[2].name, x + a + b, 18, z, who[2].c)
    center(G.k == "pong" and "win the round" or "share the round", 64, 29, 8, WHITE)
  end
end

function scenes.play(_, dt)
  if not G or G.r ~= tv.r then begin() end
  if not G then return nobody() end
  if tv.z == 1 then dt = 0 end
  G.t = G.t + dt
  if G.t < COUNT and not G.live then
    local t = G.t
    if t < TITLE then
      once("title", function() sound.play("phase") end)
      center(NAMES[G.k], 64, 17, 13, WHITE)
      center(tv.n > 5 and "One more" or "Round " .. tv.n, 64, 28, 6, SOFT)
      return
    end
    names(t)
    local n = 3 - (t - TITLE) // 1000
    if n > 0 then
      once("n" .. n, function() sound.play("step") end)
      number(n, 70, 6, shade(WHITE, 1 - 0.6 * ((t - TITLE) % 1000) / 1000))
    end
    return
  end
  if not G.live then
    G.live, G.t, dt = true, 0, 0
    sound.play("move")
    -- the pressing starts now, but for a paddle, which may be anywhere already
    if G.k ~= "pong" then for _, r in ipairs(G.riders) do r.q = {} end end
  end
  if G.done then G.at = G.at + dt end
  G.game.step(dt)
  state.alive = (alive())
  if not G.done or G.at < 700 then G.game.draw() else banner() end
  sparks()
end

-- the wins so far, a square each
function scenes.round(t, dt)
  if not tv.pl[1] then return nobody() end
  -- the name first, for as long whenever the server's word came
  if G and G.done and G.at < 2700 then
    G.at = max(G.at, 700) + dt
    banner()
    return sparks()
  end
  if G then G, told.from = nil, t end
  t = t - (told.from or 0)
  once("round", function() sound.play("point") end)
  local n = min(4, #tv.pl)
  local h = 32 / n
  local got = {}
  for _, id in ipairs(tv.o or {}) do got[id] = true end
  for i = 1, n do
    local p = tv.pl[i]
    local c = ink(p)
    local z = n < 3 and 11 or n == 3 and 9 or 6
    local y = floor((i - 1) * h + h / 2 + 0.5)
    local x = -60 * (1 - ease((t - i * 70) / 300))
    say(trim(p[1], 60, z), x, y + z // 2, z, shade(c, p[5] == 1 and 1 or 0.4))
    -- three fill the right half, and more get thinner
    local s, many = n > 3 and 5 or 7, clamp(p[3], 3, 9)
    local w = 64 // many - 3
    for k = 1, many do
      local xx = 67 + (k - 1) * (w + 3)
      if xx + w <= 128 then
        local new = k == p[3] and got[p[4]]
        if k <= p[3] and (not new or t > 700) then
          local up = new and t < 1100 and floor(2 * sin((t - 700) / 127)) or 0
          screen.rect(xx, y - s // 2 - up, w, s, new and t < 900 and WHITE or c)
        else
          screen.rect(xx, y - s // 2, w, s, shade(c, 0.25), false)
        end
      end
    end
  end
end

function scenes.final(t)
  G = nil
  winner(t, function(n) return n == 1 and "1 win" or n .. " wins" end)
end

return party("pa", function()
  -- a little snake goes round the edge
  local at = mono // 60
  for k = 0, 9 do
    local d = (at - k * 2) % 304
    local x, y
    if d < 124 then x, y = d, 0 elseif d < 152 then x, y = 125, d - 124 elseif d < 276 then x, y = 276 - d, 29 else x, y = 0, 304 - d end
    screen.rect(x, y, 3, 3, k == 0 and WHITE or shade(PEOPLE[1], 1 - k * 0.07))
  end
end, {
  fields = function(from, to)
    to.r, to.s = int(from.r, 0, FAR, 0), int(from.s, 1, 1000000000, 7)
    to.k = NAMES[words(from.k, 12)] and from.k or nil
    to.st = list(from.st, 4, function(p) return type(p) == "table" and {words(p[1], 12), int(p[2], 0, 7, 0), int(p[3], 0, FAR, 0)} end)
    to.o = list(from.o, 8, function(v) return int(v, 0, FAR) end)
  end,
  -- nothing of the last game's, on the wall or in what the room hears
  word = function(reset)
    if tv.p == "lobby" or reset then
      G = nil
      state.r, state.done, state.win, state.tally = 0, false, nil, nil
    end
  end,
  press = function(seat, v)
    local r = G and G.riders[seat + 1]
    if r and not r.moo then G.game.press(r, v) end
  end,
  -- a moment to find your place again
  away = function() end,
})
