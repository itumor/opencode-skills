---
name: openskydive-ops
description: Use when working on OpenSkydive in ~/opendive (the Skydive alternative) - "OpenSkydive not working", "sometimes works, sometimes not", "task stopped", "rebuild the app", "switch the model to EIS/Claude/Opus", "which apps can Claude see", or testing a change in its panel. Covers build and signing, restart, tests, logs, config and the known failure causes.
---

# OpenSkydive operations

State and results: `~/opendive/PLAN.md`. Never touch port 8765 (the user's cockpit). The app's brain uses 8770; use 8771 or 8772 for tests.

## Diagnose "it stopped"
1. `~/Library/Application Support/OpenSkydive/readiness.json`: permissions, brain, problems. `disclosure` = the user must accept the notice.
2. `history.json` in the same folder: each task's steps, `ok`, notes.
3. Newest `~/opendive/runs/s_*.jsonl`: the error code per action.
   `jq -c 'select((.type=="action" and (.error or .verdict=="deny")) or .type=="run_done")' <file>`
4. `~/Library/Logs/OpenSkydive/brain.log`: model in use, why tasks ended.

| Sign | Cause |
|---|---|
| "no frames captured" | Screen Recording off: only the user can switch it on |
| `off_target_window` | another window really covers the app (invisible overlays are handled) |
| `stale_target` | the screen changed since the picture; there are TWO checks, `ClientSession.swift` and `server/dispatch.py` |
| `shortcut_disabled` | macOS disables it in background apps (Finder New Folder, TextEdit Save) |
| verdict `deny`, no error | approval not given in time, or a safety rule |
| `max_turns` | raise it in `eis.toml` |
| stops with no error in Drive | the user touched the mouse or keyboard |
| brain `off` | the mode was changed (this closes the session) or the notice is not accepted |
| shows steps, clicks nothing | mode is Dry-run |

## Configure
- `eis.toml`: models, `blocked_apps`, `external_apps` (exact names an outside model may see), `max_turns`. Restart the app after a change.
- Model: Settings > Models. An empty model box = the provider's default in `BrainLaunch.swift`.
- `~/Library/Application Support/OpenSkydive/brain.json` must point `python` to `~/opendive/app-brain.sh`; the project's installer may overwrite it.

## Change, test, rebuild
1. `bash scripts/check.sh` (this skill): Python in three parts + Swift, in parallel. Left out: `test_install_script.py` (one known failure) and the Swift voice test that hangs. `insertGoesToTheBrain...` can fail under load: rerun it alone.
2. Rebuild only with the fixed signature, or macOS drops the permissions:
   `cd ~/opendive/app/app && SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk OPENSKYDIVE_LOCAL_SIGN=1 scripts/bundle.sh`
3. Restart only if `python3 scripts/panel.py --ready` exits 0 (user idle, no task running): quit app id `ai.openskydive.app`, then `open -g ~/opendive/app/app/build/OpenSkydive.app`. Check readiness.json again.
4. Test through the real panel: `python3 scripts/panel.py 60 "Which page is open in Chrome?"`. Drive mode moves the user's mouse.
5. Model comparison: start `eis.sh serve --port 8771 --provider <spec>`, then `PORT=8771 python3 phase0.py <label> 4 5 6 7 8 9 10`. It closes all TextEdit documents WITHOUT saving: check for the user's own first.

## Rules
- Do not click or type in macOS permission dialogs, and do not flip the user's mode or permissions.
- Run brain commands through `eis.sh` or with `env -u OPENAI_API_KEY`.
- Undo: `app/` has no commits, so `git -C ~/opendive/app diff` is the only record; never reset it without asking.
