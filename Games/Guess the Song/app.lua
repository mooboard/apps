-- the game's name on the lights, on two lines + every screen reads it from here
local NAME, SONG = "Guess the", "song"
local WHOLE = NAME .. " " .. SONG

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
local held, lateAt = nil, nil   -- the round's own names, and its answer over the next song

-- a room of phones: the server's newest word, made safe
local room, roomAt, off = nil, 0, 0
local seen, seenAt, wonAt, joined = 0, nil, nil, nil
local PEOPLE = {"#2ee6b0", "#ffb000", "#ff5c8a", "#4c8dff", "#b06bff", "#ff7a2e", "#7ee03a", "#e8f0ff"}
local CROWN = {{0, 0, 1}, {4, 0, 1}, {8, 0, 1}, {0, 1, 2}, {3, 1, 3}, {7, 1, 2}, {0, 2, 9}, {0, 3, 9}, {0, 4, 9}}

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

local function whole(v, least, most, other)
  if type(v) ~= "number" or v ~= v then return other end
  return math.floor(math.max(least, math.min(most, v)))
end

local function sizeFor(s, width)
  for _, z in ipairs({13, 11, 9, 8}) do if screen.measure(s, z) <= width then return z end end
  return 6
end
local function trim(s, width)
  while screen.measure(s, 6) > width and utf8.len(s) > 1 do s = s:sub(1, utf8.offset(s, -1) - 1) end
  return s
end

-- 8 players at most, and words that fit
local function people(list)
  local out = {}
  for k = 1, 8 do
    local p = type(list) == "table" and list[k]
    if type(p) == "table" and type(p[1]) == "string" and utf8.len(p[1]) then
      out[#out + 1] = {name = trim(cutUtf8(p[1], 24), 89), ink = PEOPLE[whole(p[2], 0, 7, 0) + 1], score = whole(p[3], 0, 999999, 0), id = whole(p[4], 0, 999999, k)}
    end
  end
  return out
end

local function heardRoom(m)
  local mono = lastMono or 0
  local now = whole(m.now, 0, 1000000000000000)
  if not now or type(m.p) ~= "string" then return end
  local code = type(m.w) == "string" and m.w or ""
  local fresh = not room or room.code ~= code
  if not fresh and now < room.now then return end
  -- the least late word is the truest clock
  off = fresh and now - mono or math.max(off, now - mono)
  local qr = {}
  if type(m.qr) == "table" and #m.qr == 25 then
    for k = 1, 25 do qr[k] = whole(m.qr[k], 0, 0x1ffffff, 0) end
  end
  local game = whole(m.g, 0, 9999, 0)
  -- a game's first round starts now, and past any the room knows + a quiet spell starts nothing
  local key = code .. "/" .. game
  if key ~= joined or m.p == "lobby" then
    joined, songId = key, nil
    rounds = math.max(rounds, whole(m.r, 0, 1000000, 0))
  end
  if fresh then seen = 0 end
  if room and room.phase ~= m.p then wonAt = nil end
  room = {now = now, code = cutUtf8(code, 8), phase = m.p, game = game, qr = #qr == 25 and qr or nil, list = people(m.pl), paused = m.z == 1,
    round = whole(m.r, 0, 1000000, 0), done = m.d == 1, buzz = whole(m.b, 0, 999999), ends = whole(m.e, 0, 1000000000000000, now),
    who = whole(m.k, 0, 999999), pts = whole(m.s, 0, 999, 0)}
  roomAt = mono
end

local function person(id)
  for _, p in ipairs(room.list) do if p.id == id then return p end end
end

local function centered(s, x, y, size, color)
  screen.text(s, x - screen.measure(s, size) // 2, y, size, color)
end
-- the code to scan, the letters to type, and who is in
local function drawLobby(ctx, pal)
  local x = 38
  if room.qr then
    screen.rect(0, 0, 31, 32, "#ffffff", true)
    for r = 1, 25 do
      for c = 0, 24 do
        if (room.qr[r] >> (24 - c)) & 1 == 1 then screen.pixel(3 + c, 2 + r, 0) end
      end
    end
  end
  local top = 0
  local new = nil
  for _, p in ipairs(room.list) do if p.id > top then top, new = p.id, p end end
  if top > seen then
    seen, seenAt = top, ctx.monoMs
    if sound and sound.play then sound.play("move") end
  end
  if new and seenAt and ((ctx.monoMs - seenAt) & 0xffffffff) < 2200 then
    screen.text(new.name, x, 13, sizeFor(new.name, 89), new.ink)
    screen.text("is in", x, 23, 8, pal.white)
  else
    screen.text((ctx.monoMs // 3500) % 2 == 0 and WHOLE or "play.mooboard.co", x, 7, 6, pal.gray)
    screen.text(room.code, x, 22, 13, "#ffb000")
  end
  for i, p in ipairs(room.list) do screen.rect(x + (i - 1) * 9, 27, 7, 5, p.ink, true) end
end

-- who buzzed, and the seconds they have
local function drawBuzz(ctx, pal)
  local p = person(room.buzz)
  if not p then return end
  screen.text(p.name, 38, 14, sizeFor(p.name, 89), p.ink)
  screen.text("has it", 38, 25, 8, pal.white)
  local left = room.paused and room.ends - room.now or room.ends - (ctx.monoMs + off)
  local w = math.floor(87 * math.max(0, math.min(1, left / 12000)) + 0.5)
  if w > 0 then screen.rect(38, 30, w, 2, p.ink, true) end
end

local function drawWinner(ctx, pal)
  local a, b = room.list[1], room.list[2]
  if not a then return centered(WHOLE, 64, 20, 11, pal.mint) end
  if not wonAt then
    wonAt = ctx.monoMs
    if lights and lights.cue then lights.cue("levelClear") end
    if sound and sound.play then sound.play("win") end
  end
  if b and b.score == a.score then
    local both = trim(a.name, 57) .. " + " .. trim(b.name, 57)
    centered("It's a tie", 64, 11, 9, pal.white)
    return centered(both, 64, 26, sizeFor(both, 126), a.ink)
  end
  for _, r in ipairs(CROWN) do screen.rect(60 + r[1], r[2], r[3], 1, "#ffb000", true) end
  centered(a.name, 64, 20, sizeFor(a.name, 126), a.ink)
  centered(a.score .. " points", 64, 31, 8, pal.white)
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
  held, lateAt = {title = song.title, artist = song.artist}, nil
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
  setState("answer", room and "On the lights" or answerWords(song))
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
  local w = screen.measure(WHOLE, 11)
  screen.text(WHOLE, (128 - w) // 2, 27, 11, pal.mint)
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
  if room and room.phase == "buzz" and person(room.buzz) then return drawBuzz(ctx, pal) end
  screen.text(NAME, 38, 12, 11, pal.white)
  screen.text(SONG, 38, 25, 11, pal.mint)
  local w1 = screen.measure(NAME, 11)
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
    local artist, ink = cutUtf8(song.artist or "", 120), pal.gray
    -- who had it, for a moment
    local p = room and room.round == rounds and room.who and person(room.who)
    if p and ansMs < 4000 then artist, ink = p.name .. " +" .. room.pts, p.ink end
    local aw = screen.measure(artist, 9)
    if aw > 0 then
      local ap = easeOut((ansMs - 200) / 220)
      local ay = math.floor(41 + (26 - 41) * ap + 0.5)
      local ax = scrollX(38, 89, aw, ansMs - 420)
      screen.text(artist, ax, ay, 9, ink)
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

-- the last game's round is nothing to the next
local function noRound()
  setState("r", 0)
  setState("done", false)
  setState("still", false)
end

return {
  start = function()
    state.paused = false
    setState("answer", "Hidden")
    setState("round", "0")
    noRound()
  end,
  input = function()
    if input.t == "nt" then
      heardRoom(input)
    elseif input.control == "reveal" then
      wantReveal = true
    end
  end,
  pause = function(c)
    pausedAt = (c and c.monoMs) or lastMono
    state.paused = true
    frameMono = nil
  end,
  resume = function()
    frameMono = nil
    state.paused = false
  end,
  stop = function()
    showMusic()
  end,
  frame = function(ctx)
    lastMono = ctx.monoMs
    local pal = ctx.night and NIGHT or DAY

    if pausedAt then
      if ctx.monoMs - pausedAt > 600000 then
        rounds, joined = 0, nil   -- a room says where it is
        if not answered then songId = nil end
        setState("round", "0")
      end
      pausedAt = nil
    end

    -- the room says something every few seconds
    if room and (room.phase == "over" or ((ctx.monoMs - roomAt) & 0xffffffff) > 25000) then room = nil end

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
      music.hide(WHOLE)
      hiding = true
    end

    if room and room.phase ~= "play" and room.phase ~= "buzz" then
      setState("answer", "Hidden")
      noRound()
      if room.phase == "final" then drawWinner(ctx, pal) else drawLobby(ctx, pal) end
      return
    end

    local song = ctx.song
    -- a buzz is played to its end, and its answer shown, with the next song already on
    if room and songId and (not song or song.id ~= songId) and (not answered or lateAt) then
      setState("still", not (song and song.playing))
      if room.phase == "buzz" and not answered then
        drawMissingCover(pal)
        drawBuzz(ctx, pal)
        return
      end
      if not answered and room.done and room.round == rounds then
        answered, revealMono, lateAt = true, ctx.monoMs, ctx.monoMs
        setState("done", true)
      end
      if lateAt and ((ctx.monoMs - lateAt) & 0xffffffff) < 5000 then
        drawAnswered(ctx, held, pal)
        return
      end
      lateAt = nil
    end
    if not song then
      songId = nil
      answered = false
      wantReveal = false
      setState("answer", "Hidden")
      noRound()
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
      -- a buzz holds the cover, and the room's word shows it
      local buzzed = room and room.phase == "buzz"
      if song.playing and not buzzed and not (room and room.paused) then
        gameMs = gameMs + dt
      end
      if room and room.done and room.round == rounds then wantReveal = true end
      local len = song.length
      local knownLen = len ~= nil and len > 0
      local nearEnd = knownLen and song.at ~= nil and song.at >= len - 15000
      local timeUp = (not knownLen) and gameMs >= 75000
      if not buzzed and (wantReveal or nearEnd or timeUp) then
        triggerAnswer(ctx, song)
      end
    else
      wantReveal = false
    end

    -- what a room reads, and never the song
    setState("r", rounds)
    setState("done", answered)
    setState("still", not song.playing)
    if not answered then
      setState("answer", "Hidden")
      drawGuessing(ctx, song, pal)
    else
      setState("answer", room and "On the lights" or answerWords(song))
      drawAnswered(ctx, song, pal)
    end
  end,
}
