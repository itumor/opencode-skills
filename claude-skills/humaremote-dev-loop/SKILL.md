---
name: humaremote-dev-loop
description: Change, test or deploy HumaRemote (~/humaremote), the web app that controls this Mac from an iPhone. Use for bug reports from the phone (scroll, touch, trackpad, keys, sound), new settings under More, or any edit, build or deploy in that repo.
---

# HumaRemote dev loop

Code: `/Users/eramadan/humaremote`. Its `dist/` is **live**: the gateway reads it from disk on every request, so `npm run build` or `npm run check` in the repo reaches the user's phone at once.

1. **Look for other sessions' work.** `git status --short`. Several sessions share this checkout; edit only what your task needs, and re-read a file before editing it.
2. **Reproduce red.** For touch bugs, feed uneven fingers through `web/src/gestures.ts` (pure, no DOM; see `gestures.test.ts`): one lands late, one lags, one rests. Done when a new test fails for the reported reason.
3. **Fix**, with a browser test in `e2e/app.spec.ts` for anything visible.
4. **Test in a clean copy** (about 35 s): `~/.claude/scripts/humaremote-ship.sh`. Done when types, lint, unit and e2e all say ok.
5. **Deploy** when the user wants it on the phone: `~/.claude/scripts/humaremote-ship.sh --deploy`. It repeats the checks and builds live only if they pass. Then tell the user to close the app fully and reopen it.
6. **Ask the user to try it on the phone.** Speed and feel are settled there, not by tests.
7. **Commit** when asked, adding files by name so other sessions' work stays out.

Frontend changes need no gateway restart; changes in `server/` or `shared/` used by the server do: `launchctl kickstart -k gui/$(id -u)/com.humaremote.gateway` (logins survive, the live screen reconnects). `stop`, `unexpose`, `setup`, `revoke-all` and `uninstall` cut the user's remote access: run those only on the user's request.

## Where things are

| Need | Place |
|---|---|
| Fingers to actions, base scroll speed (`SCROLL_SPEED`, `scrollGain`) | `web/src/gestures.ts` |
| Actions to Mac events; the user's scroll multiplier (`scrollSpeed`) | `web/src/remote.ts` |
| Settings under More, kept in `localStorage` as `humaremote.*` | `web/src/Menu.tsx`, loaded in `web/src/main.tsx` |

## Traps

- `page.screenshot()` in WebKit injects a style, which fails the test's CSP check. Take screenshots in a throwaway copy of the spec.
- The gateway answers 421 to `curl http://127.0.0.1:7870`: it accepts only its configured host name. That is not an outage.
- A terminal tab that ran `humaremote setup` shows the TOTP key: leave it unread.
- One finger drags (Touch) or moves the pointer (Trackpad), and two fingers pan when zoomed in Touch mode. Both are by design.
