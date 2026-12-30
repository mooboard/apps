local WATER = {["30 min"] = 30, ["45 min"] = 45, ["1 hour"] = 60, ["90 min"] = 90, ["2 hours"] = 120}
local STAND = {["20 min"] = 20, ["30 min"] = 30, ["45 min"] = 45, ["1 hour"] = 60, ["90 min"] = 90}
local QUIET = {["9 pm to 7 am"] = {21, 7}, ["10 pm to 7 am"] = {22, 7}, ["11 pm to 8 am"] = {23, 8}}
local SNOOZE = 10 * 60
local MOMENT_MS = 5000
-- older boards play the second
local SOUNDS = {water = {"drip", "bonus"}, stand = {"bell", "phase"}}
local LOOKS = {
  Calm = {water = "#2f8fd8", drop = "#5aa6dc", edge = "#6e8793", body = "#d9a441", skin = "#d8cbb8",
          floor = "#2a3944", label = "#5f7682", text = "#9fb4c0"},
  Bold = {water = "#3caaff", drop = "#9fd8ff", edge = "#a1b5bd", body = "#ffb81c", skin = "#f5e9d6",
          floor = "#3a4a55", label = "#a1b5bd", text = "#ffffff"},
  Rest = {water = "#1d3a52", drop = "#1d3a52", edge = "#2a3944", body = "#4a4030", skin = "#4a4540",
          floor = "#1d2a33", label = "#2a3944", text = "#4a5a66"},
}
-- head, shoulder, hip, knee, foot, hand
local SIT = {16, 12, 16, 15, 16, 20, 21, 20, 21, 26, 20, 18}
local UP = {20, 6, 20, 9, 20, 16, 20, 21, 20, 26, 22, 14}
local now = 0
local moment = nil
local known, held = false, {}   -- whether the clock is set, and the presses that wait for it

local function quiet(ctx)
  if settings.quiet == "Night mode" then return ctx.night end
  local q = QUIET[settings.quiet]
  if not q then return false end
  local h = ctx.hour
  if q[1] > q[2] then return h >= q[1] or h < q[2] end
  return h >= q[1] and h < q[2]
end

local function shows(kind)
  if settings.show == "Water" then return kind == "water" end
  if settings.show == "Stand" then return kind == "stand" end
  return true
end

local function mins(kind)
  if kind == "water" then return WATER[settings.water] or 60 end
  return STAND[settings.stand] or 45
end

local function left(kind)
  local due = state[kind .. "_at"] + mins(kind) * 60
  return math.max(due - now, (state.snooze or 0) - now)
end

local function words(sec)
  local m = math.ceil(sec / 60)
  if m >= 60 then return (m // 60) .. "h" .. (m % 60 == 0 and "" or (" " .. (m % 60) .. "m")) end
  return m .. " min"
end

-- straight glass, 10 by 16
local function glass(x, y, fill, look)
  screen.rect(x, y, 1, 16, look.edge, true)
  screen.rect(x + 9, y, 1, 16, look.edge, true)
  screen.rect(x, y + 15, 10, 1, look.edge, true)
  local h = math.floor(fill * 12 + 0.5)
  if h > 0 then screen.rect(x + 1, y + 15 - h, 8, h, look.water, true) end
  return y + 15 - h
end

local function pour(x, y, ms, look)
  local fill = math.min(1, ms / 3000)
  local top = glass(x, y, fill, look)
  if fill < 1 then screen.rect(x + 4, y - 5, 2, top - y + 5, look.drop, true) end
end

local function figure(dx, from, to, p, look, floor)
  local q = {}
  for i = 1, #from do q[i] = math.floor(from[i] + (to[i] - from[i]) * p + 0.5) end
  for i = 1, #q, 2 do q[i] = q[i] + dx end
  if floor then screen.rect(dx + 8, 27, 20, 1, look.floor, true) end
  screen.rect(dx + 11, 21, 7, 1, look.edge, true)
  screen.rect(dx + 11, 15, 1, 12, look.edge, true)
  screen.rect(dx + 17, 22, 1, 5, look.edge, true)
  screen.line(q[3], q[4], q[5], q[6], look.body)
  screen.line(q[3] + 1, q[4], q[5] + 1, q[6], look.body)
  screen.line(q[5], q[6], q[7], q[8], look.body)
  screen.line(q[7], q[8], q[9], q[10], look.body)
  screen.line(q[3], q[4] + 1, q[11], q[12], look.body)
  screen.circle(q[1], q[2], 2, look.skin)
end

local function ease(p)
  return p * p * (3 - 2 * p)
end

local function half(x0, kind, look, line)
  if kind == "water" then
    glass(x0 + 3, 8, look == LOOKS.Rest and 0.4 or math.max(0, math.min(1, left("water") / (mins("water") * 60))), look)
    screen.text("WATER", x0 + 17, 11, 6, look.label)
  else
    local pose = state.standing and UP or SIT
    figure(x0 - 8, pose, pose, 0, look, false)
    screen.text(state.standing and "UP" or "SEATED", x0 + 17, 11, 6, look.label)
  end
  screen.text(line, x0 + 17, 25, 8, look.text)
end

local function idle(look, rest)
  local both = settings.show ~= "Water" and settings.show ~= "Stand"
  for _, kind in ipairs({"water", "stand"}) do
    local key = kind .. "_left"
    if not shows(kind) then
      state[key] = "off"
    else
      state[key] = rest and "quiet" or words(left(kind))
      half(both and (kind == "water" and 1 or 65) or 34, kind, look, string.upper(state[key]))
    end
  end
  if both then screen.rect(64, 4, 1, 24, "#1d2a33", true) end
end

local function play(ms)
  local look = LOOKS.Bold
  local line
  if moment.kind == "water" then
    pour(11, 8, ms, look)
    line = "DRINK UP"
  else
    local from, to = SIT, UP
    if state.standing then from, to = UP, SIT end
    figure(0, from, to, ease(math.min(1, ms / 2000)), look, true)
    line = state.standing and "SIT DOWN" or "STAND UP"
  end
  screen.text("TIME TO", 34, 13, 6, look.label)
  screen.text(line, 34, 25, 9, look.text)
end

local function finish(kind)
  state[kind .. "_at"] = now
  if kind == "stand" then state.standing = not state.standing end
  moment = nil
end

-- quiet hours push it past their end
local function afterQuiet(ctx, at, every)
  local q = QUIET[settings.quiet]
  if not q then return at end
  local offset = (ctx.hour * 3600 + ctx.minute * 60 + (ctx.second or 0) - now) % 86400
  local local_at = (at + offset) % 86400
  local h = local_at // 3600
  local inside
  if q[1] > q[2] then inside = h >= q[1] or h < q[2] else inside = h >= q[1] and h < q[2] end
  if not inside then return at end
  return at + (q[2] * 3600 - local_at) % 86400 + every
end

-- the board raises it then
local function ask(ctx)
  if not popup then return end
  local at, every
  for _, kind in ipairs({"water", "stand"}) do
    if shows(kind) then
      local d = state[kind .. "_at"] + mins(kind) * 60
      if not at or d < at then at, every = d, mins(kind) * 60 end
    end
  end
  if not at then popup.clear() return end
  at = afterQuiet(ctx, math.max(at, state.snooze or 0), every)
  popup.at(at, 10, every)
end

local function handBack(ctx)
  ask(ctx)
  if ctx.popup and popup then popup.done() end
end

local function due()
  for _, kind in ipairs({"water", "stand"}) do
    if shows(kind) and left(kind) <= 0 then return kind end
  end
end

local function press(input)
  if input.control == "drank" then
    state.water_at = now
    if moment and moment.kind == "water" then moment = nil end
  elseif input.control == "moved" then
    state.stand_at = now
    state.standing = not state.standing
    if moment and moment.kind == "stand" then moment = nil end
  elseif input.control == "snooze" then
    state.snooze = now + SNOOZE
    moment = nil
  end
end

return {
  start = function()
    state.standing = state.standing or false
  end,
  input = function()
    if known then press(input) else held[#held + 1] = {control = input.control} end
  end,
  frame = function(ctx)
    -- with no clock the timers can't run, so nothing saved changes and nothing is asked
    known = ctx.timeValid ~= false and (ctx.epochSec or 0) >= 1735689600
    if not known then
      local both = settings.show ~= "Water" and settings.show ~= "Stand"
      for _, kind in ipairs({"water", "stand"}) do
        if shows(kind) then half(both and (kind == "water" and 1 or 65) or 34, kind, LOOKS.Rest, "WAIT") end
      end
      return
    end
    now = ctx.epochSec
    state.water_at = state.water_at or now
    state.stand_at = state.stand_at or now
    if state.water_at > now then state.water_at = now end
    if state.stand_at > now then state.stand_at = now end
    for i = 1, #held do press(held[i]) end
    if #held > 0 then held = {} end
    if quiet(ctx) then
      -- fresh timers after quiet
      state.water_at, state.stand_at, state.snooze, moment = now, now, 0, nil
      idle(LOOKS.Rest, true)
      handBack(ctx)
      return
    end
    if moment then
      local ms = ctx.monoMs - moment.at
      if ms < 0 or ms >= MOMENT_MS or not shows(moment.kind) then finish(moment.kind) end
    end
    if not moment then
      local kind = due()
      if kind then
        moment = {kind = kind, at = ctx.monoMs}
        if sound then
          for _, name in ipairs(SOUNDS[kind]) do sound.play(name) end
        end
      end
    end
    if not moment then
      idle(LOOKS.Calm, false)
      handBack(ctx)
      return
    end
    for _, kind in ipairs({"water", "stand"}) do
      local r = left(kind)
      state[kind .. "_left"] = not shows(kind) and "off" or (r <= 0 and "now" or words(r))
    end
    play(ctx.monoMs - moment.at)
  end
}
