-- day and night color palettes
local DAY = {
  white = "#ffffff",
  mint = "#77edd7",
  gray = "#9aa4ad",
  dim = "#5a646e",
  box = "#1a242b",
}
local NIGHT = {
  white = "#666666",
  mint = "#305f56",
  gray = "#3e4245",
  dim = "#24282c",
  box = "#0b0f12",
}

-- wave speeds for six bars
local SPEEDS = {0.0063, 0.0087, 0.0111, 0.0075, 0.0099, 0.0069}

-- cover clearing stages over minute
local STAGES = {
  {t0 = 6000, t1 = 16000, coarse = 16, fine = 8, grid = 2, tile = 16, count = 4},
  {t0 = 18000, t1 = 30000, coarse = 8, fine = 4, grid = 4, tile = 8, count = 16},
  {t0 = 32000, t1 = 46000, coarse = 4, fine = 2, grid = 8, tile = 4, count = 64},
  {t0 = 48000, t1 = 60000, coarse = 2, fine = 1, grid = 16, tile = 2, count = 256},
}

-- round state kept in memory
local songId = nil
local gameMs = 0
local answered = false
local revealMono = 0
local rounds = 0
local orders = nil
local lastMono = nil
local frameMono = nil
local pausedAt = nil
local wantReveal = false
local hiding = false

-- write state only on change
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

-- end music hide when needed
local function showMusic()
  if music and music.show then
    music.show()
  end
  hiding = false
end

-- deterministic shuffle from song id
local function makeOrder(n, id)
  local t = {}
  for i = 1, n do t[i] = i - 1 end
  local s = 1
  if type(id) == "number" then
    s = math.floor(id % 2147483647)
  end
  local h = (s * 2654435761 + n * 40503) & 0x7fffffff
  if h == 0 then h = 1357911 end
  for i = n, 2, -1 do
    h = (h * 1103515245 + 12345) & 0x7fffffff
    local j = ((h >> 8) % i) + 1
    t[i], t[j] = t[j], t[i]
  end
  return t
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

-- six bars for music state
local function drawBars(x0, step, baseY, maxH, ms, mode, pal)
  for i = 1, 6 do
    local bx = x0 + (i - 1) * step
    if mode == "pause" then
      screen.rect(bx, baseY - 2, 3, 2, pal.dim, true)
    else
      local rate = mode == "slow" and (SPEEDS[i] * 0.32) or SPEEDS[i]
      local w1 = math.sin(ms * rate + i * 1.15)
      local w2 = math.sin(ms * rate * 0.61 + i * 2.1)
      local v = (w1 * 0.65 + w2 * 0.35 + 1) * 0.5
      local h = 2 + math.floor(v * (maxH - 2) + 0.5)
      screen.rect(bx, baseY - h, 3, h, pal.mint, true)
    end
  end
end

-- dim square with question mark
local function drawMissingCover(pal)
  screen.rect(0, 0, 32, 32, pal.box, true)
  local qw = screen.measure("?", 13)
  screen.text("?", (32 - qw) // 2, 21, 13, pal.mint)
end

-- draw cover for game time
local function drawCoverAt(ms)
  if ms < 6000 then
    return screen.picture("song", 0, 0, 16, 0, 0, 32, 32)
  end
  if ms >= 60000 then
    return screen.picture("song", 0, 0, 1, 0, 0, 32, 32)
  end
  for i = 1, 4 do
    local st = STAGES[i]
    if ms < st.t0 then
      return screen.picture("song", 0, 0, st.coarse, 0, 0, 32, 32)
    end
    if ms < st.t1 then
      if not screen.picture("song", 0, 0, st.coarse, 0, 0, 32, 32) then
        return false
      end
      local p = (ms - st.t0) / (st.t1 - st.t0)
      local split = math.floor(p * (st.count - 1)) + 1
      local ord = orders and orders[i]
      if ord then
        local g, sz, fine = st.grid, st.tile, st.fine
        for k = 1, split do
          local idx = ord[k]
          screen.picture("song", 0, 0, fine, (idx % g) * sz, (idx // g) * sz, sz, sz)
        end
      end
      return true
    end
  end
  return screen.picture("song", 0, 0, 1, 0, 0, 32, 32)
end

-- finish opening cover by stage
local function drawRevealCover(atMs, ansMs)
  local step = ansMs // 100
  if step <= 0 then
    return drawCoverAt(atMs)
  end
  local cur = 5
  if atMs < 16000 then cur = 1
  elseif atMs < 30000 then cur = 2
  elseif atMs < 46000 then cur = 3
  elseif atMs < 60000 then cur = 4 end
  local done = cur + step - 1
  if done >= 4 then
    return screen.picture("song", 0, 0, 1, 0, 0, 32, 32)
  end
  return screen.picture("song", 0, 0, STAGES[done].fine, 0, 0, 32, 32)
end

-- begin a new song round
local function startRound(song)
  songId = song.id
  gameMs = 0
  answered = false
  revealMono = 0
  wantReveal = false
  orders = {
    makeOrder(4, songId),
    makeOrder(16, songId),
    makeOrder(64, songId),
    makeOrder(256, songId),
  }
  rounds = rounds + 1
  setState("round", tostring(rounds))
end

-- format song for answer readout
local function answerWords(song)
  local t = song.title or ""
  local a = song.artist or ""
  return cutUtf8(cutUtf8(t, 60) .. " by " .. cutUtf8(a, 60), 60)
end

-- reveal answer with sound cue
local function triggerAnswer(ctx, song)
  answered = true
  revealMono = ctx.monoMs
  wantReveal = false
  setState("answer", answerWords(song))
  if lights and lights.cue then
    lights.cue("levelClear")
  end
  if sound and sound.play then
    sound.play("win")
  end
end

-- draw rotation title screen
local function drawClosedTitle(ctx, pal)
  drawBars(50, 5, 12, 10, ctx.monoMs, "slow", pal)
  local w = screen.measure("Name that tune", 11)
  screen.text("Name that tune", (128 - w) // 2, 27, 11, pal.mint)
end

-- draw waiting for song screen
local function drawNoSong(ctx, pal)
  drawBars(50, 5, 13, 10, ctx.monoMs, "slow", pal)
  local w = screen.measure("Play a song to start", 9)
  screen.text("Play a song to start", (128 - w) // 2, 27, 9, pal.white)
end

-- draw active guessing round
local function drawGuessing(ctx, song, pal)
  local ok = song.cover and drawCoverAt(gameMs)
  if not ok then
    drawMissingCover(pal)
  end
  screen.text("Name that", 38, 12, 11, pal.white)
  screen.text("tune", 38, 25, 11, pal.mint)
  local w1 = screen.measure("Name that", 11)
  local maxH = (38 + w1 <= 98) and 15 or 11
  local mode = song.playing and "play" or "pause"
  drawBars(101, 4, 25, maxH, ctx.monoMs, mode, pal)
  local rem = 1 - gameMs / 60000
  if rem > 0 then
    local bw = math.floor(87 * rem + 0.5)
    if bw > 0 then
      screen.rect(38, 30, bw, 2, pal.mint, true)
    end
  end
end

-- draw revealed song and cover
local function drawAnswered(ctx, song, pal)
  local ansMs = (ctx.monoMs - revealMono) & 0xffffffff

  local title = cutUtf8(song.title or "", 120)
  local tw = screen.measure(title, 11)
  if tw == 0 then
    title = "Look at your phone"
    tw = screen.measure(title, 11)
  end
  local tp = easeOut(ansMs / 220)
  local ty = math.floor(43 + (13 - 43) * tp + 0.5)
  local tx = scrollX(38, 89, tw, ansMs - 220)
  screen.text(title, tx, ty, 11, pal.white)

  if ansMs >= 200 then
    local artist = cutUtf8(song.artist or "", 120)
    local aw = screen.measure(artist, 9)
    if aw > 0 then
      local ap = easeOut((ansMs - 200) / 220)
      local ay = math.floor(41 + (26 - 41) * ap + 0.5)
      local ax = scrollX(38, 89, aw, ansMs - 420)
      screen.text(artist, ax, ay, 9, pal.gray)
    end
  end

  -- clip text around cover area
  screen.rect(0, 0, 38, 32, "#000000", true)
  screen.rect(127, 0, 1, 32, "#000000", true)

  local ok = song.cover and drawRevealCover(gameMs, ansMs)
  if not ok then
    drawMissingCover(pal)
  end
end

return {
  start = function()
    setState("answer", "Hidden")
    setState("round", "0")
  end,
  input = function()
    if input.control == "reveal" then
      wantReveal = true
    end
  end,
  pause = function(c)
    pausedAt = (c and c.monoMs) or lastMono
    frameMono = nil
  end,
  resume = function()
    frameMono = nil
  end,
  stop = function()
    showMusic()
  end,
  frame = function(ctx)
    lastMono = ctx.monoMs
    local pal = ctx.night and NIGHT or DAY

    if pausedAt then
      if ctx.monoMs - pausedAt > 600000 then
        rounds = 0
        if not answered then songId = nil end
        setState("round", "0")
      end
      pausedAt = nil
    end

    if not ctx.open then
      frameMono = nil
      wantReveal = false
      if hiding then showMusic() end
      if not (ctx.song and ctx.song.id == songId and answered) then
        setState("answer", "Hidden")
      end
      drawClosedTitle(ctx, pal)
      return
    end

    local dt = 0
    if frameMono then
      dt = ctx.monoMs - frameMono
      if dt < 0 then dt = 0 elseif dt > 200 then dt = 200 end
    end
    frameMono = ctx.monoMs

    -- while it is open, so a new song under another card stays hidden too
    if music and music.hide then
      music.hide("Name that tune")
      hiding = true
    end

    local song = ctx.song
    if not song then
      songId = nil
      answered = false
      wantReveal = false
      setState("answer", "Hidden")
      drawNoSong(ctx, pal)
      return
    end

    if song.id ~= songId then
      startRound(song)
    elseif rounds == 0 then
      rounds = 1
      setState("round", "1")
    end

    if not answered then
      if song.playing then
        gameMs = gameMs + dt
      end
      local len = song.length
      local knownLen = len ~= nil and len > 0
      local nearEnd = knownLen and song.at ~= nil and song.at >= len - 15000
      local timeUp = (not knownLen) and gameMs >= 75000
      if wantReveal or nearEnd or timeUp then
        triggerAnswer(ctx, song)
      end
    else
      wantReveal = false
    end

    if not answered then
      setState("answer", "Hidden")
      drawGuessing(ctx, song, pal)
    else
      setState("answer", answerWords(song))
      drawAnswered(ctx, song, pal)
    end
  end,
}
