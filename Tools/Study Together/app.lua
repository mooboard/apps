-- Study Together's board part + the server says the plan and who is in, and every second is worked out here, so a lost
-- connection changes nothing
-- a letter's step at each size, in quarters of a light, as the board's own type sets it
local WIDTHS = {
  [6] = {12, 12, 20, 24, 24, 36, 28, 12, 16, 16, 20, 24, 12, 20, 12, 16, 24, 24, 24, 24, 24, 24, 24, 24, 24, 24, 12, 12, 24, 24, 24, 20, 36, 28, 28, 28, 28, 24, 24, 28, 28, 12, 16, 28, 24, 32, 28, 32, 24, 32, 28, 24, 24, 28, 28, 40, 28, 24, 24, 16, 16, 16, 24, 20, 16, 24, 24, 20, 24, 24, 16, 24, 24, 12, 12, 20, 16, 32, 24, 24, 24, 24, 16, 20, 16, 24, 20, 32, 24, 20, 20, 16, 12, 16, 24},
  [9] = {12, 12, 24, 28, 28, 48, 36, 12, 16, 16, 24, 28, 12, 20, 12, 13, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 12, 12, 28, 28, 28, 24, 48, 36, 36, 32, 40, 28, 28, 36, 40, 16, 16, 32, 28, 44, 36, 40, 32, 40, 36, 32, 32, 36, 36, 56, 32, 32, 32, 16, 16, 16, 28, 24, 20, 28, 28, 24, 28, 28, 20, 32, 28, 12, 12, 28, 16, 44, 28, 28, 28, 28, 20, 24, 20, 28, 28, 44, 28, 28, 24, 20, 16, 20, 28},
  [13] = {20, 16, 32, 44, 44, 68, 52, 16, 24, 24, 32, 44, 16, 32, 16, 21, 44, 44, 44, 44, 44, 44, 44, 44, 44, 44, 16, 16, 44, 44, 44, 32, 68, 52, 48, 48, 56, 44, 40, 52, 56, 20, 24, 48, 40, 64, 52, 56, 48, 56, 48, 44, 44, 52, 52, 80, 48, 45, 44, 24, 24, 24, 44, 36, 28, 40, 44, 36, 44, 40, 28, 44, 44, 20, 20, 40, 24, 64, 44, 40, 44, 44, 28, 36, 25, 40, 43, 63, 40, 39, 36, 28, 20, 28, 44},
}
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

local floor, min, max, abs, sin, ceil = math.floor, math.min, math.max, math.abs, math.sin, math.ceil
local WHITE, SOFT, GREEN, LAMP = 0xfff4e0, 0x8b95a8, 0x2ee6b0, 0xffb45a
-- the twelve profile colors
local PEOPLE = {0xff3b30, 0xff9500, 0xffd60a, 0xa6e22e, 0x34c759, 0x77edd7, 0x5ac8fa, 0x3c9dff, 0x7d7aff, 0xbf5af2, 0xff2e88, 0xff9ebb}
local LEAVE_MS = 20000            -- the last moment, then the server lets the board go
local FAR = 1000000000000000

local mono, wall, last, server = 0, nil, nil, nil   -- wall: this board's own internet clock less mono, to the frame
local live, said = false, nil     -- mono is old until a frame runs, so the server's time waits for one
local over = nil                  -- when the server ended it: it goes once the screen does, or soon after
local chime = false
local plan, news, newsAt, shownPhase, red = nil, nil, 0, nil, false
local lit = {0, 0}                -- each lamp as it is now, 0 to 1

local function clamp(v, a, b) return v < a and a or v > b and b or v end
local function ease(u) u = clamp(u, 0, 1) return 1 - (1 - u) * (1 - u) * (1 - u) end
local function shade(c, k)
  k = clamp(k, 0, 1)
  local r, g, b = floor((c >> 16) * k), floor(((c >> 8) & 255) * k), floor((c & 255) * k)
  if red then return max(r, max(g, b)) << 16 end
  return (r << 16) | (g << 8) | b
end
local function wide(s, size)
  local w, row = 0, WIDTHS[size]
  for _, c in utf8.codes(s) do w = w + (row[c - 31] or row[34]) end
  return w / 4
end
local function trim(s, room, size)
  local w, row = 0, WIDTHS[size]
  for at, c in utf8.codes(s) do
    w = w + (row[c - 31] or row[34])
    if w > room * 4 then return s:sub(1, max(at, utf8.offset(s, 2)) - 1) end
  end
  return s
end
local function center(s, x, y, size, c) screen.text(s, floor(x - wide(s, size) / 2 + 0.5), y, size, c) end
local function digit(d, x, y, c)
  local rows, w = d[2], d[1]
  x = x + (12 - w) // 2
  for r = 1, #rows do
    local v, col = rows[r], 0
    while col < w do
      if (v >> (w - 1 - col)) & 1 == 1 then
        local e = col
        while e + 1 < w and (v >> (w - 2 - e)) & 1 == 1 do e = e + 1 end
        screen.rect(x + col, y + r - 1, e - col + 1, 1, c)
        col = e
      end
      col = col + 1
    end
  end
end
-- 25:00, each digit in a place of its own so nothing moves
local function clock(a, b, y, c, dots)
  local x = a > 9 and 34 or 27      -- in the middle with one digit fewer
  for i, n in ipairs({a // 10, a % 10, b // 10, b % 10}) do
    if i > 1 or n > 0 then digit(DIGITS[tostring(n)], x, y, c) end
    x = x + 14
    if i == 2 then
      if dots then screen.rect(x + 1, y + 5, 3, 3, c) screen.rect(x + 1, y + 12, 3, 3, c) end
      x = x + 7
    end
  end
end

-- what came, made safe to draw
local function int(v, least, most, other)
  if type(v) ~= "number" or v ~= v then return other end
  return floor(clamp(v, least, most))
end
local function read(i)
  if type(i) ~= "table" or type(i.s) ~= "number" or type(i.p) ~= "table" then return nil end
  local p = {}
  for k = 1, 2 do
    local v = type(i.p[k]) == "table" and i.p[k] or nil
    local name = v and type(v[1]) == "string" and utf8.len(v[1]) and v[1] or ""
    p[k] = {name, int(v and v[2], 0, 11, 5), int(v and v[3], 0, 2, 0)}
  end
  return {n = int(i.n, 0, FAR, 0), s = int(i.s, 0, FAR, 0), f = int(i.f, 1, 99, 25), b = int(i.b, 1, 60, 5), r = int(i.r, 1, 8, 1), p = p}
end
local function length(p) return (p.r * p.f + (p.r - 1) * p.b) * 60000 end

-- now, by this board's clock + by the server's last word when there is no clock, or it is wrong: a word can be up to
-- 10 seconds on its way, so one behind the clock by less says nothing against it
local function now()
  if wall and (not server or wall > server - 2000 and wall < server + 10000) then return floor(mono + wall) end
  return server and floor(mono + server) or nil
end

-- where the plan stands: focus, break, or done, what is left of it, its whole, and the round
local function where(p, t)
  local at = t - p.s
  if at < 0 then return "focus", p.f * 60000, p.f * 60000, 1 end
  if at >= length(p) then return "done", 0, 1, p.r, at - length(p) end
  local pair = (p.f + p.b) * 60000
  local round, into = at // pair, at % pair
  if into < p.f * 60000 then return "focus", p.f * 60000 - into, p.f * 60000, round + 1, into end
  return "break", pair - into, p.b * 60000, round + 1, into - p.f * 60000
end

-- a desk with a lamp, 32 wide + x is its left, and the right one is turned round
local function desk(x, turned, who, k, rest, t)
  local function px(c, w) return turned and x + 31 - c - (w - 1) or x + c end
  local function box(c, y, w, h, col) screen.rect(px(c, w), y, w, h, col) end
  local color = PEOPLE[who[2] + 1]
  local on = who[3] == 1
  local dim = on and 1 or 0.3
  -- the light on the desk, softer in a break
  local glow = k * (rest and 0.45 or 1)
  if glow > 0.02 then
    for y = 9, 20 do
      local spread = (y - 9) * 0.62
      local from, to = floor(12 - spread), floor(20 + spread)
      box(from, y, to - from + 1, 1, shade(LAMP, glow * (0.16 + 0.018 * (y - 9))))
    end
  end
  -- the desk, brighter under the lamp
  box(1, 21, 30, 2, shade(0x8a5a34, on and 0.45 + 0.35 * glow or 0.22))
  if glow > 0.02 then box(6, 21, 20, 1, shade(LAMP, 0.35 + 0.5 * glow)) end
  -- its foot, its arm, and its shade in their color
  local metal = shade(0xb8c4d8, on and 0.6 or 0.22)
  box(3, 20, 6, 1, metal)
  for i = 0, 7 do box(5 - i // 4, 19 - i, 1, 1, metal) end
  for i = 0, 7 do box(5 + i, 11 - (i * 5 + 3) // 7, 1, 1, metal) end
  local cap = shade(color, dim)
  box(14, 4, 4, 1, cap) box(13, 5, 6, 1, cap) box(12, 6, 8, 2, cap)
  if glow > 0.02 then box(13, 8, 6, 1, shade(0xffe9c4, glow)) end
  if on and rest then
    -- a mug, and its steam
    box(20, 16, 5, 5, shade(color, 0.85)) box(25, 17, 1, 3, shade(color, 0.6)) box(21, 16, 3, 1, shade(0x5a3420, 1))
    for i = 0, 5 do
      local up = (t / 170 + i * 1.0) % 6
      box(floor(22 + 1.2 * sin(t / 420 + up) + (i % 2)), floor(15 - up), 1, 1, shade(0xdfe8f5, 0.55 * (1 - up / 6)))
    end
  elseif on then
    -- a book, and a page that turns now and then
    local page = shade(0xf5ead2, 0.55 + 0.3 * glow)
    box(14, 19, 5, 1, page) box(20, 19, 5, 1, page) box(13, 20, 13, 1, shade(color, 0.7)) box(19, 20, 1, 1, shade(color, 0.4))
    local turn = (t + who[2] * 3700) % (17000 + who[2] * 900)
    if turn < 600 then
      local u = floor(turn / 100)
      box(23 - u * 2, 18 - min(u, 5 - u), 2, 1, page)
    end
  end
  if who[1] ~= "" then
    local name = trim(who[1], 32, 6)
    center(name, turned and x + 16 or x + 16, 31, 6, shade(on and color or 0xb8c4d8, on and 1 or 0.4))
  end
end

local function people(t, rest, dt)
  for k = 1, 2 do
    local who = plan.p[k]
    local want = who[3] == 1 and 1 or 0
    lit[k] = lit[k] + clamp(want - lit[k], -dt / 500, dt / 700)
    -- a bulb that catches as it comes on
    local flick = want == 1 and lit[k] < 1 and sin(t / 38) * 0.35 or 0
    if k == 1 or who[1] ~= "" then desk(k == 1 and 0 or 96, k == 2, who, clamp(lit[k] + flick * lit[k], 0, 1), rest, t) end
  end
end

local function dots(round, resting, t)
  if plan.r < 2 then return end
  local x = 64 - (plan.r * 5 - 2) // 2
  for i = 1, plan.r do
    local c = (i < round or i == round and resting) and GREEN or i == round and WHITE or shade(0x5a6478, 0.6)
    screen.rect(x + (i - 1) * 5, 26, 3, 2, shade(c, i == round and not resting and 0.75 + 0.25 * sin(t / 600) or 1))
  end
end

-- a room with two dark desks, before anything
local function idle()
  local was = plan
  plan = {p = {{"", 6, 1}, {"", 1, 1}}}
  desk(0, false, plan.p[1], 0.7, false, mono) desk(96, true, plan.p[2], 0.7, false, mono)
  plan = was
  center("Study", 64, 12, 9, shade(WHITE, 1))
  center("Together", 64, 22, 9, shade(WHITE, 1))
  center("Start it in the app", 64, 31, 6, shade(SOFT, 1))
end

-- the server's time to a mono that is now + a word that waited while another screen was up is late, never early, so the
-- latest time is the truest, and its news is old
local function heard()
  local at = said - mono
  if server and at < server - 5000 then news, chime = nil, false end
  server, said = server and max(server, at) or at, nil
end

local app = {}
function app.start()
  state.paused = false
  live = false
  -- a restart in the middle
  if type(state.plan) == "table" then
    plan = read(state.plan)
    state.n = plan and plan.n or 0
  else
    state.n = 0
  end
end
function app.pause()
  state.paused, live = true, false
  if over then plan, over = nil, nil end
end
function app.resume() state.paused = false end

function app.input()
  if input.t == "end" and plan and plan.n == input.n then
    state.plan, over = nil, live and mono or nil
    if not live then plan = nil end
    return
  end
  if input.t ~= "study" then return end
  local got = read(input)
  if not got then return end
  if type(input.now) == "number" then said = input.now end
  if plan and plan.n == got.n then
    for k = 1, 2 do
      local was, is = plan.p[k][3], got.p[k][3]
      if was ~= is and got.p[k][1] ~= "" then
        -- never this board's own
        if k == 2 and is == 1 then news, newsAt = got.p[k][1] .. " is in", nil chime = true
        elseif k == 2 and is == 2 then news, newsAt = got.p[k][1] .. " left", nil end
      end
    end
  else
    lit, news, shownPhase = {0, 0}, nil, nil
  end
  plan, over = got, nil
  state.n = got.n
  state.plan = {n = got.n, s = got.s, f = got.f, b = got.b, r = got.r, p = got.p}
end

function app.frame(ctx)
  local dt = clamp(ctx.monoMs - mono, 0, 100)
  mono, live = floor(ctx.monoMs), true
  if said then heard() end
  newsAt = newsAt or mono
  if chime then chime = false sound.play("move") end
  red = ctx.red == true
  if ctx.timeValid then
    if last and ctx.epochSec == last + 1 then
      local at = ctx.epochSec * 1000 - mono
      -- a frame is late by up to its own length, so the least late one is the truest
      wall = wall and abs(wall - at) < 250 and max(wall - 0.2, at) or at
    elseif not wall or last and abs(ctx.epochSec - last) > 1 then
      wall = ctx.epochSec * 1000 - mono
    end
    last = ctx.epochSec
  else
    wall, last = nil, nil
  end
  local t = plan and now()
  if not t then return idle() end
  local phase, left, whole, round, into = where(plan, t)
  into = into or 0
  if phase == "done" and into >= LEAVE_MS or over and mono - over > 2000 then
    -- still here with no one to let it go: the time + who was in is forgotten
    state.plan, over = nil, over or mono
    local h = ctx.hour or 0
    if not ctx.clock24 then h = (h + 11) % 12 + 1 end
    if ctx.timeValid then return clock(h, ctx.minute or 0, 6, shade(SOFT, 1), true) end
    return idle()
  end
  if shownPhase and shownPhase ~= phase .. round and into < 3000 then sound.play(phase == "done" and "done" or "phase") end
  shownPhase = phase .. round
  local resting = phase ~= "focus"
  people(t, resting, dt)
  if phase == "done" then
    local k = ease(into / 600)
    center("Nice", 64, 14, 13, shade(GREEN, k))
    center("work", 64, 28, 13, shade(GREEN, k))
    for i = 1, 14 do
      local a = i * 2.4 + t / 900
      screen.pixel(floor(64 + 30 * sin(a)), floor(16 + 14 * sin(a * 1.7 + i)), shade(i % 2 == 0 and LAMP or GREEN, 0.4 + 0.4 * sin(t / 200 + i)))
    end
    return
  end
  local secs = ceil(left / 1000)
  if into < 2600 and round + (resting and 1 or 0) > 1 then
    -- what comes now
    local k = min(ease(into / 300), ease((2600 - into) / 300))
    center(resting and "Break" or "Focus", 64, 15, 13, shade(resting and GREEN or WHITE, k))
    center((whole // 60000) .. (whole == 60000 and " minute" or " minutes"), 64, 26, 6, shade(SOFT, k))
  else
    clock(secs // 60, secs % 60, 3, shade(resting and GREEN or WHITE, 1), true)
    local age = mono - newsAt
    if news and age < 4000 then   -- in the dots' and the bar's place
      center(trim(news, 62, 6), 64, 31, 6, shade(WHITE, min(ease(age / 250), ease((4000 - age) / 250))))
    else
      dots(round, resting, t)
    end
  end
  if not (news and mono - newsAt < 4000) then
    screen.rect(34, 30, 61, 1, shade(0x3a4458, 0.8))
    screen.rect(34, 30, max(1, floor(61 * (1 - left / whole) + 0.5)), 1, shade(resting and GREEN or LAMP, 1))
  end
end

return app
