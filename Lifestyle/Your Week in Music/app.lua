-- day and night color palettes
local DAY = {
  white = "#ffffff",
  mint = "#77edd7",
  mintDim = "#458c80",
  amber = "#ffb81c",
  teal = "#2bb5a6",
  gray = "#9aa4ad",
  dot = "#26333b",
  box = "#182229",
}
local NIGHT = {
  white = "#666666",
  mint = "#305f56",
  mintDim = "#1c3833",
  amber = "#664a0b",
  teal = "#114842",
  gray = "#3e4245",
  dot = "#11171b",
  box = "#0b0f12",
}

-- weekday letters monday to sunday
local DAYS = {"M", "T", "W", "T", "F", "S", "S"}

-- playback state kept in memory
local showStart = nil
local lastElapsed = nil
local restarted = true
local wantShow = false
local wantClear = false
local clearedAt = nil
local cuedTop = false
local wasPopup = false
local askCleared = false
local waitingSince = nil
local askedNext = nil
local freshMinutes = true

-- the board's clock wraps at 49 days
local function since(now, was)
  return (now - was) & 0xffffffff
end

-- write state only when changed
local function setState(key, val)
  if state[key] ~= val then
    state[key] = val
  end
end

-- cut text at utf8 boundary
local function cutUtf8(s, limit)
  if #s <= limit then return s end
  local i = limit + 1
  local b = string.byte(s, i)
  while i > 1 and b >= 128 and b < 192 do
    i = i - 1
    b = string.byte(s, i)
  end
  return string.sub(s, 1, i - 1)
end

-- smooth ease out curve
local function easeOut(p)
  if p <= 0 then return 0 end
  if p >= 1 then return 1 end
  local q = 1 - p
  return 1 - q * q
end

-- horizontal scroll with end holds
local function scrollX(x0, room, w, ms)
  if w <= room or ms <= 0 then return x0 end
  local maxOff = w - room
  local t = ms % (2960 + maxOff * 40)
  if t < 1500 then return x0 end
  local step = (t - 1500) // 40 + 1
  if step > maxOff then step = maxOff end
  return x0 - step
end

-- check if week has songs
local function hasSongs(w)
  return w ~= nil and w.songs ~= nil and #w.songs > 0
end

-- pick active week and labels
local function pickWeek(ctx)
  local p = plays
  if not p then return nil, nil, nil, false end
  if hasSongs(p.week) then
    local words = (ctx.weekday == 0) and "Your week in music" or "Your week so far"
    return p.week, "week", words, true
  end
  if hasSongs(p.last) then
    return p.last, "last", "Last week", false
  end
  return nil, nil, nil, false
end

-- today's bar, monday first
local function resolveToday(w, isWeek)
  if not isWeek or w.day == nil then return 7 end
  return w.day + 1
end

-- next sunday seven pm epoch
local function nextSunday19(ctx)
  local secToday = ctx.hour * 3600 + ctx.minute * 60 + (ctx.second or 0)
  local target = 19 * 3600
  local days = (7 - ctx.weekday) % 7
  if days == 0 and secToday >= target then
    days = 7
  end
  return ctx.epochSec + days * 86400 + target - secToday
end

-- clear scheduled sunday live popup
local function clearPopupAsk()
  if state.next ~= nil or not askCleared then
    state.next = nil
    askedNext = nil
    askCleared = true
    if popup and popup.clear then
      popup.clear()
    end
  end
end

-- schedule weekly sunday live popup
local function syncPopup(ctx)
  if not settings.count then
    clearPopupAsk()
    return
  end
  askCleared = false
  if not ctx.timeValid then return end
  local wanted = nextSunday19(ctx)
  local cur = state.next
  if not cur or cur <= ctx.epochSec or math.abs(wanted - cur) > 5 or askedNext ~= wanted then
    setState("next", wanted)
    askedNext = wanted
    if popup and popup.live then
      popup.live(wanted, 900, 604800)
    end
  end
end

-- update readouts when values change
local function syncReadouts(w, forceEmpty)
  if forceEmpty then
    setState("minutes", "None yet")
    setState("top_song", "None yet")
    setState("top_artist", "None yet")
    return
  end
  local pw = plays and plays.week
  if w and w.minutes ~= nil then
    -- each change is written to flash, so by tens while it stays up
    local had = tonumber(state.minutes)
    if freshMinutes or not had or math.abs(w.minutes - had) >= 10 then
      setState("minutes", tostring(w.minutes))
    end
    freshMinutes = false
  elseif pw and (pw.minutes or 0) > 0 then
    setState("minutes", tostring(pw.minutes))
  else
    setState("minutes", "None yet")
  end

  local s = w and w.songs and w.songs[1]
  if s then
    local line = (s.title or "") .. " by " .. (s.artist or "")
    setState("top_song", cutUtf8(line, 60))
  else
    setState("top_song", "None yet")
  end

  local a = w and w.artist
  if a and a.name and a.name ~= "" then
    setState("top_artist", cutUtf8(tostring(a.name), 60))
  else
    setState("top_artist", "None yet")
  end
end

-- draw two centered message lines
local function drawTwoLines(l1, l2, pal)
  local w1 = screen.measure(l1, 9)
  local w2 = screen.measure(l2, 9)
  screen.text(l1, (128 - w1) // 2, 12, 9, pal.white)
  screen.text(l2, (128 - w2) // 2, 26, 9, pal.mint)
end

-- draw placeholder for missing cover
local function drawCoverBox(x, col, pal)
  screen.rect(x, 0, 32, 32, pal.box, true)
  screen.rect(x + 13, 8, 2, 12, col, true)
  screen.rect(x + 19, 6, 2, 12, col, true)
  screen.rect(x + 13, 6, 8, 2, col, true)
  screen.rect(x + 10, 18, 5, 4, col, true)
  screen.rect(x + 16, 16, 5, 4, col, true)
end

-- draw little amber pixel crown
local function drawCrown(x, y, col)
  screen.rect(x, y + 2, 7, 2, col, true)
  screen.pixel(x, y, col)
  screen.rect(x, y + 1, 2, 1, col, true)
  screen.pixel(x + 3, y, col)
  screen.pixel(x + 3, y + 1, col)
  screen.pixel(x + 6, y, col)
  screen.rect(x + 5, y + 1, 2, 1, col, true)
end

-- the week's name and its minutes
local function drawMinutes(w, words, partMs, pal)
  local ww = screen.measure(words, 9)
  screen.text(words, (128 - ww) // 2, 10, 9, pal.mint)

  local total = w.minutes or 0
  local shown = math.floor(total * easeOut(partMs / 1500) + 0.5)
  local label = total == 1 and "minute" or "minutes"
  -- placed by the last number, so nothing moves
  local nw = screen.measure(tostring(total), 13)
  local x = (128 - nw - 4 - screen.measure(label, 9)) // 2
  local mstr = tostring(shown)
  screen.text(mstr, x + nw - screen.measure(mstr, 13), 28, 13, pal.white)
  screen.text(label, x + nw + 4, 28, 9, pal.gray)
end

-- seven day bars, the whole wall wide
local function drawDays(w, isWeek, partMs, pal)
  local today = resolveToday(w, isWeek)
  local ds = w.days or {}
  local bestVal, bestDay = 0, 0
  for i = 1, today do
    local v = ds[i] or 0
    if v > bestVal then
      bestVal, bestDay = v, i
    end
  end
  for i = 1, 7 do
    local x = 3 + (i - 1) * 18
    local best = i == bestDay
    screen.text(DAYS[i], x + (14 - screen.measure(DAYS[i], 6)) // 2, 31, 6, best and pal.amber or pal.gray)
    if i > today then
      screen.rect(x + 6, 21, 2, 2, pal.dot, true)
    else
      local gp = easeOut((partMs - (i - 1) * 180) / 400)
      if gp > 0 then
        local v = ds[i] or 0
        local th = v > 0 and math.max(2, math.floor(v / bestVal * 22 + 0.5)) or 1
        local h = math.max(1, math.floor(th * gp + 0.5))
        screen.rect(x, 23 - h, 14, h, best and pal.amber or pal.teal, true)
      end
    end
  end
end

-- draw ranked song countdown card
local function drawSongCard(song, rank, prefix, partMs, pal)
  if rank == 1 and not cuedTop then
    cuedTop = true
    if lights and lights.cue then
      lights.cue("levelClear")
    end
  end

  local title = cutUtf8(song.title or "", 120)
  local tw = screen.measure(title, 9)
  if tw == 0 then
    title = "Look at your phone"
    tw = screen.measure(title, 9)
  end
  local tx = scrollX(38, 89, tw, partMs - 300)
  screen.text(title, tx, 21, 9, pal.white)

  local artist = cutUtf8(song.artist or "", 120)
  local aw = screen.measure(artist, 8)
  if aw > 0 then
    local ax = scrollX(38, 89, aw, partMs - 300)
    screen.text(artist, ax, 30, 8, pal.gray)
  end

  -- clip scrolled text around cover
  screen.rect(0, 0, 38, 32, "#000000", true)
  screen.rect(127, 0, 1, 32, "#000000", true)

  local rcol = rank == 1 and pal.amber or pal.mint
  local rstr = tostring(rank)
  -- the rank and its plays stand on one line, a row below the top
  screen.text(rstr, 38, 10, 9, rcol)
  if rank == 1 then
    drawCrown(38 + screen.measure(rstr, 9) + 3, 4, pal.amber)
  end

  local cnt = song.plays or 0
  local pstr = cnt == 1 and "1 play" or (tostring(cnt) .. " plays")
  local pw = screen.measure(pstr, 6)
  screen.text(pstr, 126 - pw, 10, 6, pal.mintDim)

  local sp = easeOut(partMs / 300)
  local cx = math.floor(-32 * (1 - sp) + 0.5)
  local block = 1
  if rank == 1 and partMs < 600 then
    if partMs < 150 then block = 16
    elseif partMs < 300 then block = 8
    elseif partMs < 450 then block = 4
    else block = 2 end
  end

  local pic = prefix .. tostring(rank)
  local ok = song.cover and screen.picture(pic, cx, 0, block, 0, 0, 32, 32)
  if not ok then
    drawCoverBox(cx, rcol, pal)
  end
end

-- draw top artist closing card
local function drawArtistCard(artist, partMs, pal)
  local hw = screen.measure("Top artist", 6)
  screen.text("Top artist", (128 - hw) // 2, 6, 6, pal.gray)

  local name = cutUtf8(artist.name or "", 120)
  local room = 122
  local sz = 13
  local nw = screen.measure(name, 13)
  if nw == 0 then
    name = "Look at your phone"
    sz = 9
    nw = screen.measure(name, 9)
  elseif nw > room then
    sz = 11
    nw = screen.measure(name, 11)
    if nw > room then
      sz = 9
      nw = screen.measure(name, 9)
    end
  end

  local ny = sz == 13 and 22 or 20
  if nw <= room then
    screen.text(name, (128 - nw) // 2, ny, sz, pal.white)
  else
    local nx = scrollX(3, room, nw, partMs)
    screen.text(name, nx, ny, sz, pal.white)
    screen.rect(0, 9, 3, 15, "#000000", true)
    screen.rect(125, 9, 3, 15, "#000000", true)
  end

  local mins = artist.minutes or 0
  local mstr = mins == 1 and "1 minute" or (tostring(mins) .. " minutes")
  local mw = screen.measure(mstr, 6)
  screen.text(mstr, (128 - mw) // 2, 30, 6, pal.mint)
end

-- quick wipe between show parts
local function drawWipe(partIdx, numParts, partMs, partDur, pal)
  if partIdx > 1 and partMs < 100 then
    local x = math.floor(128 * (partMs / 100))
    if x < 128 then
      screen.rect(x, 0, 128 - x, 32, "#000000", true)
    end
    if x >= 2 then
      screen.rect(x - 2, 0, 2, 32, pal.mint, true)
    end
  elseif partIdx < numParts and (partDur - partMs) < 100 then
    local p = 1 - (partDur - partMs) / 100
    local w = math.floor(128 * p)
    if w > 0 then
      screen.rect(0, 0, w, 32, "#000000", true)
    end
    if w <= 126 then
      screen.rect(w, 0, 2, 32, pal.mint, true)
    end
  end
end

return {
  start = function()
    restarted = true
  end,
  resume = function()
    restarted = true
    freshMinutes = true
  end,
  settings = function()
    if not settings.count then
      clearPopupAsk()
    end
  end,
  input = function()
    if input.control == "show" then
      wantShow = true
    elseif input.control == "clear" then
      if music and music.forget then
        music.forget()
      end
      wantClear = true
    end
  end,
  frame = function(ctx)
    local pal = ctx.night and NIGHT or DAY

    if wantClear then
      wantClear = false
      clearedAt = ctx.monoMs
      freshMinutes = true
    end

    local w, prefix, words, isWeek = pickWeek(ctx)
    local clearing = clearedAt ~= nil and since(ctx.monoMs, clearedAt) < 2000
    if clearedAt and not clearing then
      clearedAt = nil
      restarted = true
    end

    if ctx.popup and not wasPopup then
      restarted = true
    end
    wasPopup = ctx.popup and true or false

    if not ctx.popup then
      syncPopup(ctx)
    end

    local elapsed = ctx.elapsedMs or 0
    if lastElapsed and (elapsed < lastElapsed or (elapsed < 100 and lastElapsed >= 100)) then
      restarted = true
    end
    lastElapsed = elapsed

    if wantShow then
      wantShow = false
      restarted = true
    end

    if clearing then
      syncReadouts(nil, true)
      local cw = screen.measure("Cleared", 11)
      screen.text("Cleared", (128 - cw) // 2, 20, 11, pal.mint)
      return
    end

    -- the counts take a moment to come
    if settings.count and plays.on == nil then
      waitingSince = waitingSince or ctx.monoMs
      if ctx.popup or since(ctx.monoMs, waitingSince) < 10000 then
        local ww = screen.measure("Your week in music", 9)
        screen.text("Your week in music", (128 - ww) // 2, 19, 9, pal.mint)
        restarted = true
        return
      end
    else
      waitingSince = nil
    end
    syncReadouts(w, false)

    local isOn = settings.count and true or false
    if plays and plays.on ~= nil then
      isOn = plays.on
    end

    if not isOn then
      drawTwoLines("Turn on", "Count my music", pal)
      if ctx.popup then
        syncPopup(ctx)
        if popup and popup.done then popup.done() end
      end
      return
    end

    if not w then
      drawTwoLines("Play some music", "I will count it", pal)
      if ctx.popup then
        syncPopup(ctx)
        if popup and popup.done then popup.done() end
      end
      return
    end

    if restarted or not showStart then
      showStart = ctx.monoMs
      cuedTop = false
      restarted = false
    end

    local nSongs = math.min(5, #w.songs)
    local hasArtist = w.artist ~= nil and w.artist.name ~= nil and w.artist.name ~= ""
    local otherDur = (nSongs - 1) * 4000
    local totalMs = 7500 + otherDur + 6000 + (hasArtist and 5000 or 0)
    local numParts = 2 + nSongs + (hasArtist and 1 or 0)

    local showMs = since(ctx.monoMs, showStart)

    if showMs >= totalMs then
      if ctx.popup then
        syncPopup(ctx)
        if popup and popup.done then popup.done() end
        showMs = totalMs - 1
      elseif ctx.open then
        local loops = showMs // totalMs
        showStart = showStart + loops * totalMs
        showMs = showMs % totalMs
        cuedTop = false
      else
        showMs = totalMs - 1
      end
    end

    local partIdx, partMs, partDur
    if showMs < 3500 then
      partIdx, partMs, partDur = 1, showMs, 3500
      drawMinutes(w, words, partMs, pal)
    elseif showMs < 7500 then
      partIdx, partMs, partDur = 2, showMs - 3500, 4000
      drawDays(w, isWeek, partMs, pal)
    else
      local st = showMs - 7500
      if st < otherDur then
        local step = st // 4000
        local rank = nSongs - step
        partIdx, partMs, partDur = 3 + step, st % 4000, 4000
        drawSongCard(w.songs[rank], rank, prefix, partMs, pal)
      elseif st < otherDur + 6000 then
        partIdx, partMs, partDur = 2 + nSongs, st - otherDur, 6000
        drawSongCard(w.songs[1], 1, prefix, partMs, pal)
      else
        partIdx, partMs, partDur = numParts, st - otherDur - 6000, 5000
        drawArtistCard(w.artist, partMs, pal)
      end
    end

    drawWipe(partIdx, numParts, partMs, partDur, pal)
  end,
}
