-- the day's doses at their times + when one is due the bottle opens and a pill hops out until you say you took it +
-- a capsule a dose, in color once taken, and the count starts over each day + it pops up when a dose is due, and again
-- every half hour until you take it + nothing leaves the board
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

-- the board raises it when a dose is due, and half an hour after each time it goes unanswered
local function ask(ctx, waits)
  if not popup then return end
  if settings.popup == false or ctx.timeValid == false then popup.clear() return end
  local now = ctx.epochSec
  if waits then
    state.nag = nil
    if ctx.popup then popup.done() end
    popup.at(now + waits, 8, AGAIN)
    return
  end
  if not state.nag or now >= state.nag then
    state.nag = now + AGAIN
    if ctx.popup and sound then sound.play("phase") end
  end
  popup.at(state.nag, 8, AGAIN)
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
      local doses = DOSES[settings.doses] or DOSES["Once a day"]
      state.taken = math.min(#doses, (state.taken or 0) + 1)
      state.nag = nil
      if popup then popup.clear() end
    end
  end,
  frame = function(ctx)
    -- the board's date, or the day count before its clock is set
    local today = ctx.year and (ctx.year * 10000 + (ctx.month or 1) * 100 + (ctx.day or 1)) or (ctx.epochSec or 0) // 86400
    if state.day ~= today then state.day, state.taken = today, 0 end
    local first = FIRST[settings.first] or 8
    local doses = DOSES[settings.doses] or DOSES["Once a day"]
    local passed = 0
    for _, add in ipairs(doses) do
      if ctx.hour >= first + add then passed = passed + 1 end
    end
    local taken = state.taken or 0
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
    -- seconds to the next dose, or nil while one waits
    local waits = nil
    if state.due == 0 then
      local clockSec = ctx.hour * 3600 + (ctx.minute or 0) * 60 + (ctx.second or 0)
      waits = (first + doses[done and 1 or taken + 1]) * 3600 - clockSec + (done and 86400 or 0)
    end
    ask(ctx, waits)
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
