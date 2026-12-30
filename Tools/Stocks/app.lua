-- Stocks and crypto: your watchlist with today's change, three stocks then two coins + stocks come through mooboard's
-- /quotes in the order asked and coins from CoinGecko by ticker, so nobody needs a key u906 c7619
local up, down, flat, dim = "#34d378", "#ff5252", "#96a0aa", "#a1b5bd"

local function price(value)
  if value >= 1000 then
    -- a comma between the thousands
    local s = string.format("%.0f", value)
    local out = string.sub(s, -3)
    s = string.sub(s, 1, -4)
    while #s > 3 do out, s = string.sub(s, -3) .. "," .. out, string.sub(s, 1, -4) end
    return s .. "," .. out
  end
  if value >= 100 then return string.format("%.1f", value) end
  if value >= 1 then return string.format("%.2f", value) end
  return string.format("%.4f", value)
end

-- a triangle up or down, or a dash, five columns wide with its top left at x, y
local function arrow(x, y, change)
  if change >= 0.05 then
    for k = 0, 2 do screen.line(x + 2 - k, y + 1 + k, x + 2 + k, y + 1 + k, up) end
    return up
  elseif change <= -0.05 then
    for k = 0, 2 do screen.line(x + 2 - k, y + 3 - k, x + 2 + k, y + 3 - k, down) end
    return down
  end
  screen.line(x, y + 2, x + 4, y + 2, flat)
  return flat
end

-- one stock or coin across the whole board
local function big(name, value, change, ms)
  local rise = change >= 0.05
  local fall = change <= -0.05
  local color = rise and up or fall and down or flat
  -- a wide arrow that nudges the way it went
  local step = (ms % 1600) < 260 and 1 or 0
  if rise then
    for k = 0, 7 do screen.rect(12 - k, 7 + k - step, 2 * k + 1, 1, color, true) end
    screen.rect(9, 15 - step, 7, 7, color, true)
  elseif fall then
    screen.rect(9, 9 + step, 7, 7, color, true)
    for k = 0, 7 do screen.rect(5 + k, 16 + k + step, 15 - 2 * k, 1, color, true) end
  else
    screen.rect(5, 14, 15, 4, color, true)
  end
  screen.text(name, 28, 11, 9, "#c8d4dc")
  local pct = string.format("%.1f%%", math.abs(change))
  screen.text(pct, math.floor(121 - #pct * 6.3), 11, 9, color)
  screen.text("$" .. (value >= 100 and value < 1000 and string.format("%.2f", value) or price(value)), 28, 28, 13, "#ffffff")
end

local function row(y, name, value, change)
  screen.text(name, 2, y, 8, "#ffffff")
  screen.text(price(value), 38, y, 8, "#ffffff")
  local color = arrow(84, y - 5, change)
  screen.text(string.format("%.1f%%", math.abs(change)), 92, y, 8, color)
end

local function stocks()
  local rows = {}
  local feed = (data.stocks or {}).value
  local q = type(feed) == "table" and type(feed.q) == "table" and feed.q or {}
  for i = 1, 3 do
    local quote = q[i]
    if type(quote) == "table" and type(quote.s) == "string" and type(quote.c) == "number" and quote.c > 0 then
      rows[#rows + 1] = {quote.s, quote.c, type(quote.dp) == "number" and quote.dp or 0}
    end
  end
  return rows
end

local function coins()
  local rows = {}
  local feed = (data.coins or {}).value
  for i = 1, 2 do
    local ticker = settings["coin" .. i]
    local coin = type(feed) == "table" and type(ticker) == "string" and feed[string.lower(ticker)] or nil
    if type(coin) == "table" and type(coin.usd) == "number" then
      rows[#rows + 1] = {string.upper(ticker), coin.usd, type(coin.usd_24h_change) == "number" and coin.usd_24h_change or 0}
    end
  end
  return rows
end

return {
  frame = function(ctx)
    local pages = {}
    local s, c = stocks(), coins()
    if #s > 0 then pages[#pages + 1] = s end
    if #c > 0 then pages[#pages + 1] = c end
    if #pages == 0 then
      screen.text(ctx.online == false and "No connection" or "Waiting for prices", 20, 20, 8, dim)
      -- three bars rise and fall while it waits
      for i = 0, 2 do
        local h = 4 + math.floor(5 + 5 * math.sin(ctx.monoMs / 380 + i * 1.3))
        screen.rect(3 + i * 5, 22 - h, 3, h, "#3a4c58", true)
      end
      return
    end
    if settings.look == "One by one" or (#pages == 1 and #pages[1] == 1) then
      local all = {}
      for _, p in ipairs(pages) do for _, r in ipairs(p) do all[#all + 1] = r end end
      local r = all[(ctx.elapsedMs // 5000) % #all + 1]
      big(r[1], r[2], r[3], ctx.monoMs)
      return
    end
    local page = pages[(ctx.elapsedMs // 6000) % #pages + 1]
    for i, r in ipairs(page) do row(i * 10 + (#page == 2 and 4 or -1), r[1], r[2], r[3]) end
  end
}
