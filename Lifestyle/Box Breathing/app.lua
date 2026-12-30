-- breathe in, hold, breathe out, and hold, a few seconds each + the square opens as you breathe in and closes as you
-- breathe out, and a dot walks the big square's sides, one side a phase + nothing leaves the board
local PATTERNS = {   -- each phase: its name, seconds, and the stretch of the square's sides it walks
  ["Box 4-4-4-4"] = {{"in", 4, 0, 1}, {"hold", 4, 1, 2}, {"out", 4, 2, 3}, {"rest", 4, 3, 4}},
  ["Relax 4-7-8"] = {{"in", 4, 0, 1}, {"hold", 7, 1, 2}, {"out", 8, 2, 4}},
  ["Even 5-5"] = {{"in", 5, 0, 2}, {"out", 5, 2, 4}},
}
local WORDS = {["in"] = "BREATHE IN", hold = "HOLD", out = "BREATHE OUT", rest = "HOLD"}
local X0, Y0, L = 4, 2, 27   -- the square's top left corner and its side, corner to corner
local t0, mono = nil, 0

local function rgb(hex)
  return tonumber(hex:sub(2, 3), 16) or 119, tonumber(hex:sub(4, 5), 16) or 237, tonumber(hex:sub(6, 7), 16) or 215
end

local function shade(r, g, b, k)
  return (math.floor(r * k) << 16) | (math.floor(g * k) << 8) | math.floor(b * k)
end

local function at(p)
  -- a point p of the way round the square, 0 to 4: up the left, across the top, down the right, back on the bottom
  local side, u = math.floor(p) % 4, p - math.floor(p)
  local d = math.floor(u * L + 0.5)
  if side == 0 then return X0, Y0 + L - d end
  if side == 1 then return X0 + d, Y0 end
  if side == 2 then return X0 + L, Y0 + d end
  return X0 + L - d, Y0 + L
end

local function where(ms, phases)
  local total = 0
  for _, ph in ipairs(phases) do total = total + ph[2] end
  local t = (ms % (total * 1000)) / 1000
  for _, ph in ipairs(phases) do
    if t < ph[2] then return ph, t end
    t = t - ph[2]
  end
  return phases[1], 0
end

local function ease(u)
  return u * u * (3 - 2 * u)
end

return {
  input = function()
    if input.control == "restart" then t0 = mono end
  end,
  frame = function(ctx)
    mono = ctx.monoMs
    if not t0 or mono < t0 then t0 = mono end
    local phases = PATTERNS[settings.pattern] or PATTERNS["Box 4-4-4-4"]
    local total = 0
    for _, ph in ipairs(phases) do total = total + ph[2] end
    local ms = mono - t0
    local ph, t = where(ms, phases)
    local u = t / ph[2]
    state.phase = ph[1]
    state.left = math.ceil(ph[2] - t - 0.0005)
    state.rounds = ms // (total * 1000)

    local k = ctx.night and 0.45 or 1
    local r, g, b = rgb(settings.color or "#77EDD7")
    local open = ph[1] == "in" and ease(u) or ph[1] == "hold" and 1 or ph[1] == "out" and 1 - ease(u) or 0
    -- the big square's sides, dim
    screen.rect(X0, Y0, L + 1, L + 1, shade(r, g, b, 0.16 * k), false)
    -- the breath: a square that opens from the middle, soft at its rim and bright at its heart
    local most = 1 + math.floor(open * 10 + 0.5)
    local glow = ph[1] == "hold" and 0.06 * math.sin(ms / 400) or 0
    for ring = most, 1, -1 do
      local part = 1 - (ring - 1) / most
      local x, y = X0 + 14 - ring, Y0 + 14 - ring
      screen.rect(x, y, ring * 2, ring * 2, shade(r, g, b, math.min(0.95, 0.24 + 0.62 * part * part + glow) * k), true)
    end
    -- this phase's walk so far, bright, and the dot at its head
    local p0, p1 = ph[3], ph[3] + (ph[4] - ph[3]) * u
    local p = p0
    while p < p1 do
      local x, y = at(p)
      screen.pixel(x, y, shade(r, g, b, k))
      p = p + 1 / (L * 2)
    end
    local x, y = at(p1)
    screen.rect(x - 1, y - 1, 3, 3, shade(255, 255, 255, 0.9 * k), true)
    -- the words and the count, with a dot for each second left
    screen.text(WORDS[ph[1]], 38, 13, 9, shade(r, g, b, k))
    screen.text(tostring(state.left), 38, 28, 13, shade(255, 255, 255, 0.9 * k))
    for i = 1, ph[2] do
      local on = i <= state.left
      screen.rect(53 + (i - 1) * 8, 22, 4, 4, shade(r, g, b, (on and 0.8 or 0.14) * k), true)
    end
  end
}
