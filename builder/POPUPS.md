# Pop-ups for Lua apps

From api level 9 (firmware 0.4.7) a Lua app can ask the board to show it over whatever is on screen, then hand back.
The dev kit's docs/LIVE_APPS.md has the full rules.

- `popup.at(time, seconds, every)` asks for a pop-up at `time` in epoch seconds. `seconds` is 1 to 10, 5 when left
  out. `every` is the repeat a skipped pop-up moves to, 300 seconds or more, and 0 or left out drops it.
- `popup.clear()` drops the ask. `popup.done()` hands back before `seconds` run out.
- `ctx.popup` is true for the frames the board raised the app for.
- `popup.live(time, seconds)` holds the screen from `time` for up to 960 seconds, with no repeat. It starts late if
  the board can't raise it on time, still ends at `time` plus `seconds`, and ends early on `popup.done()`. An app
  opened in the web app or a ringing alarm takes the screen, and the hold comes back after if time is left. Messages
  and events wait as a dot.
- The board keeps the ask with the app's state, so it holds off screen and across a restart.
- It never raises at night, in rest hours, Sleep, Away, Focus, or Guest, during Pooja, or over an opened, played, or
  pinned app. It follows a new message's rules, skips one that can't show within 5 minutes, and waits 3 minutes
  between pop-ups.

Guard every call with `if popup then ... end`, and `popup.live` with `if popup and popup.live then ... end`, so a
board before 0.4.7 runs the app as before. Keep `minFirmware` as
it was and leave `api` out, so older boards still install the app.

## Testing in the Lua host

The dev kit's native runtime (`mooboard.native.Runtime`) takes the ask with `popup()`, which returns
`{"at", "seconds", "every"}` or None, with `"live": True` on a `popup.live` ask, and `popup_done()`. Raise a frame by adding `"popup": True` to its ctx.
`tests/test_v047_nudges.py` (NudgesPopsUp) shows both. Point `DEVKIT` at a dev kit built from firmware 0.4.7 or later.
