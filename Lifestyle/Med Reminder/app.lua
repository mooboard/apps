-- the day's doses at their times + when one is due the bottle opens and a pill hops out until you say you took it +
-- a capsule a dose, in color once taken, and the count starts over each day + it pops up when a dose is due, and again
-- every half hour that day until you take it, but never in the board's sleep hours + nothing leaves the board
local DOSES = {["Once a day"] = {0}, ["Twice a day"] = {0, 12}, ["Three times"] = {0, 6, 12}}
local AGAIN = 30 * 60   -- seconds between pop-ups while a dose waits
local FIRST = {["6 am"] = 6, ["7 am"] = 7, ["8 am"] = 8, ["9 am"] = 9, ["10 am"] = 10}

local function dim(hex, k)
  if k >= 1 then return hex end
  local r, g, b = tonumber(hex:sub(2, 3), 16), tonumber(hex:sub(4, 5), 16), tonumber(hex:sub(6, 7), 16)
  return string.format("#%02x%02x%02x", math.floor(r * k), math.floor(g * k), math.floor(b * k))
end

local function clock(h, c24)
  if c24 then return string.format("%d:00", h) end
  local twelve = (h % 12 == 0) and 12 or h % 12
  return twelve .. (h < 12 and " am" or " pm")
end

local function capsule(x, y, taken, k)
  -- red and white once taken, else its outline
  if taken then
    screen.rect(x + 1, y, 4, 3, dim("#ff3b48", k), true)
    screen.pixel(x, y + 1, dim("#ff3b48", k))
    screen.rect(x + 5, y, 4, 3, dim("#f5f5f5", k), true)
    screen.pixel(x + 9, y + 1, dim("#f5f5f5", k))
  else
    local c = dim("#3a4c58", k)
    screen.rect(x + 1, y, 8, 1, c, true)
    screen.rect(x + 1, y + 2, 8, 1, c, true)
    screen.pixel(x, y + 1, c)
    screen.pixel(x + 9, y + 1, c)
  end
end

-- whether the clocks go forward on the date `ahead` days from now, by the rule where the board is + the board gives
-- the time as it is, never the change to come
local MONTH = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31}
local function springs(ctx, ahead)
  if ((ctx.weekday or 1) + ahead) % 7 ~= 0 then return false end   -- always a Sunday
  local m, d = ctx.month or 1, (ctx.day or 1) + ahead
  if d > MONTH[m] and not (m == 2 and d == 29) then m, d = m % 12 + 1, d - MONTH[m] end
  local lat, lon = tonumber(ctx.lat) or 40, tonumber(ctx.lon) or -75
  if lat < 0 then return m == 10 and d <= 7 or m == 9 and d >= 24 end
  if lon < -30 then return m == 3 and d >= 8 and d <= 14 end
  return m == 3 and d >= 25
end

-- seconds from now to the hour `h` today, or tomorrow
local function untilHour(ctx, h, tomorrow)
  local sec = h * 3600 - (ctx.hour * 3600 + (ctx.minute or 0) * 60 + (ctx.second or 0)) + (tomorrow and 86400 or 0)
  local short = springs(ctx, 0) and ctx.hour < 2 and h > 2 or tomorrow and springs(ctx, 1)
  return sec - (short and 3600 or 0)
end

local known, held = false, 0   -- whether the clock is set, and the presses that wait for it
local rung = nil               -- the alert last heard

-- each alert is on the half hour from the dose, and every dose is on the hour, so one never puts off another + the
-- board keeps the ask while the app is off screen + the last of the day leads to tomorrow's first
local function alert(ctx, doses, first, due, taken)
  local now = ctx.epochSec
  local tomorrow = now + untilHour(ctx, first, true)
  if due == 0 then
    if ctx.popup and popup then popup.done() end
    if popup and settings.popup ~= false then
      popup.at(taken < #doses and now + untilHour(ctx, first + doses[taken + 1], false) or tomorrow, 8, AGAIN)
    end
    return
  end
  local into = (ctx.minute % 30) * 60 + (ctx.second or 0)
  local slot = now - into
  if sound and rung ~= slot and (ctx.popup or into < 300) then sound.play("phase") end
  if ctx.popup or into < 300 then rung = slot end
  if not popup or settings.popup == false then return end
  local last = ctx.hour == 23 and ctx.minute >= 30   -- no alert after midnight for the day before
  if into >= 300 then   -- this one's time is over
    if last then popup.at(tomorrow, 8, AGAIN) return end
    slot, last = slot + AGAIN, ctx.hour == 23
  end
  popup.at(slot, 8, last and tomorrow - slot or AGAIN)
end

local function took(n)
  local doses = DOSES[settings.doses] or DOSES["Once a day"]
  state.taken = math.min(#doses, (state.taken or 0) + n)
end

-- a new day starts at none taken + a clock put back over midnight gets that day's count back
local function turnTo(today)
  if state.day == today then return end
  local day, taken = state.day, state.taken
  state.taken = state.was == today and state.had or 0
  state.day, state.was, state.had = today, day, taken
end

local function bottle(k, open, ms, done)
  local lift = 0
  if open then lift = ({0, 2, 3, 2})[(ms // 150) % 4 + 1] end
  screen.rect(7, 5 - lift, 13, 4, dim("#f5f5f5", k), true)       -- the cap
  screen.rect(8, 9, 11, 1, dim("#c46a00", k), true)              -- the neck
  screen.rect(7, 10, 13, 19, dim("#ff9f1c", k), true)            -- the bottle
  screen.rect(8, 15, 11, 8, dim("#f5e9d6", k), true)             -- its label
  if done then
    -- a check on it once the day's doses are taken
    local green = dim("#12a03c", k)
    for i = 0, 2 do screen.rect(9 + i, 18 + i, 1, 2, green, true) end
    for i = 0, 4 do screen.rect(12 + i, 19 - i, 1, 2, green, true) end
  else
    screen.rect(12, 16, 3, 6, dim("#ff3b48", k), true)           -- a cross on it
    screen.rect(10, 18, 7, 2, dim("#ff3b48", k), true)
  end
  if open then
    -- a capsule hops out over the bottle's shoulder and back, 1.2 s a hop
    local t = (ms % 1200) / 1200
    local x = math.floor(14 + 10 * t)
    local y = math.floor(9 - 7 * math.sin(t * math.pi))
    screen.rect(x, y, 2, 2, dim("#ff3b48", k), true)
    screen.rect(x + 2, y, 2, 2, dim("#f5f5f5", k), true)
  end
end

return {
  input = function()
    if input.control == "took" then
      if known then took(1) else held = held + 1 end
    end
  end,
  frame = function(ctx)
    -- with no clock there is no telling what day it is, so nothing saved changes and nothing is asked
    known = ctx.timeValid ~= false and (ctx.year or 0) >= 2025
    if not known then
      local k = ctx.night and 0.5 or 1
      bottle(k, false, 0)
      screen.text("WAITING FOR", 30, 14, 8, dim("#a1b5bd", k))
      screen.text("THE CLOCK", 30, 25, 8, dim("#a1b5bd", k))
      return
    end
    turnTo(ctx.year * 10000 + (ctx.month or 1) * 100 + (ctx.day or 1))
    if held > 0 then
      took(held)
      held = 0
    end
    state.nag = nil
    if popup and settings.popup == false then popup.clear() end
    local first = FIRST[settings.first] or 8
    local doses = DOSES[settings.doses] or DOSES["Once a day"]
    local passed = 0
    for _, add in ipairs(doses) do
      if ctx.hour >= first + add then passed = passed + 1 end
    end
    local taken = math.min(#doses, state.taken or 0)
    state.due = math.max(0, passed - taken)
    state.today = taken .. " of " .. #doses
    if state.due > 0 then
      state.next = "now"
    elseif taken >= #doses then
      state.next = "tomorrow"
    else
      state.next = clock(first + doses[taken + 1], ctx.clock24)
    end
    local done = state.due == 0 and taken >= #doses
    alert(ctx, doses, first, state.due, taken)
    local k = ctx.night and 0.5 or 1
    bottle(k, state.due > 0, ctx.monoMs, done)
    if state.due > 0 then
      local on = (ctx.monoMs // 700) % 2 == 0
      screen.text(string.upper(clock(first + doses[math.min(taken + 1, #doses)], ctx.clock24)) .. " DOSE", 30, 9, 6, dim("#ff8a92", k))
      screen.text("TAKE MEDS", 30, 22, 11, dim(on and "#ffffff" or "#b8c4cc", k))
    elseif done then
      screen.text("TOMORROW " .. string.upper(clock(first, ctx.clock24)), 30, 9, 6, dim("#8fa6b4", k))
      screen.text("ALL DONE", 30, 22, 11, dim("#5ff08a", k))
    else
      screen.text("NEXT DOSE", 30, 9, 6, dim("#8fa6b4", k))
      screen.text(string.upper(state.next), 30, 22, 11, dim("#ffffff", k))
    end
    for i = 1, #doses do capsule(30 + (i - 1) * 13, 26, i <= taken, k) end
  end
}
