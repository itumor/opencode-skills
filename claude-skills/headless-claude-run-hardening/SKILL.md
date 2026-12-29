---
name: headless-claude-run-hardening
description: Use when building or changing anything that starts an unattended `claude -p` run (launchd agent, cron, scheduled task, local web app, autopilot, "run Claude on each ticket"), when a headless run fails with an API 400 that interactive sessions never hit, or when a security review flags an `--allowedTools` list, or when a headless run must get project skills, hooks, rules or memory (`--plugin-dir`, `--add-dir`, `--append-system-prompt-file`, "plugin skills not loading"). Covers the permission allowlist + deny list, the ~/.claude write helper, the JEV router base-URL override, env -i reproduction and live permission probes, claude.ai connector reads, draft-only connector writes, guarding a local token-gated endpoint, and validating agent-writable fields a UI renders as links.
---

# Hardening an unattended `claude -p` run

Worked example: `~/.claude/scripts/cockpit/server.py` (`INVESTIGATE_ALLOW`, `DENY`, `PERMS`, `RUN_SETTINGS`, `start_run`). Background: memories `claude_headless_dontask_permission_gotchas.md`, `jev_router_breaks_headless_claude.md`.

## 1. Command shape
```
claude -p "<prompt>" --output-format stream-json --verbose --max-budget-usd <cap> \
  --model <pinned> --append-system-prompt "<untrusted-data warning>" \
  --settings '{"env":{"ANTHROPIC_BASE_URL":"https://api.anthropic.com"}}' --name "<KEY> <mode>" \
  --permission-mode dontAsk --allowedTools <list...> --disallowedTools <list...>
```
- Prompt right after `-p`: the variadic tool lists swallow a trailing positional.
- `--settings` base URL: `~/.claude/settings.json` routes through the JEV router at `127.0.0.1:38471`. Outside the desktop app's env that breaks turns (Haiku with 128k max_tokens; a model rejecting role 'system').
- Start it with `start_new_session=True` (its own process group), so a launchd restart of the parent does not kill it; re-attach by pid.
- `cwd ~/gitwork/iac` sets repo context and relative paths only. With `--setting-sources ""` (section 2) project settings are skipped, so no settings-file hook runs (guard-bash, guard-mcp, ...). A hook you need goes in a `--plugin-dir` plugin (section 1b) or in the wrapper.

## 1b. Giving the run skills, hooks, rules, memory (still `--setting-sources ""`)
Worked example: claude-superagent repo profiles (`~/claude-superagent/superagent/profile.py`, `executor.py:build_argv`), iac profile `~/.claude/harness/iac/superagent/`. Live probe 2026-11-03 (D9).
- Still honored: `--append-system-prompt-file <f>` (rules/CLAUDE.md text, trusted only), `--add-dir <d>`, `--plugin-dir <p>`, `--settings`.
- **Plugin hooks DO run** (`<p>/hooks/hooks.json`): guard-bash denied a probe command and wrote its log. Give it a writable state dir by env (`HARNESS_STATE="$RUN_STATE/..." bash <abs path>/guard-bash.sh`), absolute script paths, `python3 -I`.
- **Plugin skills in symlinked dirs are ignored.** Keep curated absolute symlinks in the source plugin, and copy it per run: `shutil.copytree(p, run_dir/"plugin", symlinks=False)`. Relative links break on copy. Add `Skill` to the allowlist; check the `init` event lists `<plugin>:<skill>`.
- `--add-dir` grants nothing by itself: add `Read(<d>/**)`, `Grep(<d>/**)`, `Glob(<d>/**)` allows, and Read denies for secret corners inside it (`~/.claude/.credentials*`, `*token*`, `settings*.json`, `backups/**`, `change-runs/**`).
- cwd matters even with `--setting-sources ""` (probe 2026-11-04, cwd `~/gitwork/iac`): the cwd's CLAUDE.md/AGENTS.md and `.claude/skills|agents` do NOT load, but **auto memory does** (`init.memory_paths.auto` = `~/.claude/projects/<cwd-slug>/memory`, its MEMORY.md injected). Sessions are stored and resumed by cwd: `--resume` from another cwd finds nothing, so record the cwd per session.
- Deny rules are checked BEFORE PreToolUse hooks: a denied call never reaches the hook. Live-fire a hook with a call the preset allows.
- Secret-file hook on Read/Grep/Glob (`~/claude-superagent/scripts/hook-sensitive-read.py`): 3 security-review rounds found bypasses. (1) A Grep `glob=` is a parser differential with ripgrep: `!neg`, whitespace/comma multi-globs, `{}` `[]` `?`, escapes, root-anchored `/**` and `./**`. Allow only `[A-Za-z0-9._/*-]+`, strip leading `/` and `./`, match every path suffix, deny the rest. (2) A names-only Grep is still a content oracle (regex probe on `password=a.*`): walk the tree for EVERY Grep, cap files (deny past the cap). (3) Never fail open outside cwd: skip the walk only for explicit `--trusted-dir` roots (memory/skill dirs, where a note NAMED `...secret...` is not a secret). Unparseable event or unknown arg = deny.
- Run output written back as memory: the router writes it, never the worker. Treat it as untrusted: cap the size, put every line in a `> ` quote, strip headings/backticks/`<`, allow only `https://` links, add an UNTRUSTED header (`profile.write_digest`). Never feed it back through `--append-system-prompt-file`; it's reachable only as Read data.

## 2. Permissions (unattended = untrusted input)
- **`--setting-sources ""` first.** Otherwise your own allow rules from user/project/local settings silently join `--allowedTools`; a live probe showed aws/glab/ls running that the run's list never allowed. Then tell the run to Read `CLAUDE.md` and the skill file, since nothing is preloaded.
- Prefer ONE validating wrapper over an allowlist of real tools (see `~/.claude/scripts/cockpit/ro.py`): allow only `Bash(python3 -I <wrapper> *)`. Wildcard patterns over real tools leak (mid-pattern `*`, readers that write, shell globs dodging literal denies).
- `dontAsk` + an explicit allowlist. Never bare `Bash`, `Write` or `Edit`; never `bypassPermissions`.
- Allow read verbs only. Leave out readers that execute or write: `find`, `sed`, `cat`/`echo` (redirects), `git fetch`, `git branch`.
- Deny: `Bash(*>*)`, exec/write flags (`git * --output|--ext-diff|--upload-pack|-c`, `aws * get-object|get-*token*|--outfile`), secret reads (`get-secret-value`, `ssm get-parameter`, `kubectl get secret`, `--raw`), GitLab writes (`glab api * -X|-f|-F|--input`), and credential redirection (`--hostname`, `-R`, `--server`, `-s`, `--token`, `--kubeconfig`, `--endpoint-url`, `KUBECONFIG=` / `AWS_CONFIG_FILE=` / `GITLAB_HOST=` / `HTTPS_PROXY=` prefixes).
- Write each flag deny twice: `tool --flag*` and `tool * --flag*`. The second form alone misses a flag placed first.
- Files under `~/.claude`: scoped `Write(...)`/`Edit(...)` are never honored. Use a validating writer script (`cockpit/routine-write.py`: fixed names, key regex, size cap) and allow only `Bash(python3 <that script> *)`.
- Tell the run in its prompt which commands work. Otherwise it wastes turns on denials.
- **CLAUDE.md recipes become the run's commands.** Runs copy `cd X; export K=V; unset Y; cmd` and `for r in ..; do` loops from CLAUDE.md; dontAsk denies export, loops and shell variables, so evidence is lost silently (GENESIS-425582 prep run: 4 denials). Grep the project CLAUDE.md for `export`/`unset` and preset those in the launcher env (`env = dict(os.environ, GITLAB_HOST=...)`, `env.pop("GITLAB_TOKEN")`, server.py `GL_ENV`). Prompt: "GITLAB_HOST is already set: never export. One plain command per Bash call: no loops, no shell variables, no redirects, literal paths only."
- **The Read tool is a separate exfiltration path**; Bash denies don't cover it. Deny `Read(~/.zshrc|~/.zprofile|~/.zshenv|~/.bashrc|~/.aws/**|~/.ssh/**|~/.config/glab-cli/**|~/.kube/**|~/.netrc|~/.docker/config.json)` plus the app's own token/url files, next to the matching `Bash(*zshrc*)`-style denies (server.py `DENY`).
- Each segment of a compound command (`|`, `;`, `&&`) is matched separately: `<allowed> | head` passes if `head` is allowed.
- Built-in safe commands (`echo`) pass dontAsk with no rule: keep `Bash(*>*)` denied.
- Every resume / reply / continue / fork of an unattended run reuses the SAME perms object (`PERMS["reply"] = PERMS["investigate"]`, selftest asserts `is`): a follow-up reads the same untrusted text. `--permission-mode auto` + a deny list is never a sandbox (10-28 review: `cat ~/.zs*`, env reads and Jira writer scripts still reachable). Real implementation work goes to an interactive Desktop session.

- **Session tools bypass dontAsk** (T29 proof 2026-11-04): with `--permission-mode dontAsk` and an allowlist, the CLI's own tools still ran with NO permission check: `SendMessage` (messages the user's live Claude sessions = prompt injection into them), `ListAgents` (listed 5 live sessions), `RemoteTrigger list` (account's cloud routines), `CronList`. Deny them BY NAME in every preset: `CronCreate CronDelete CronList DesignSync EnterWorktree ExitWorktree ListAgents PublishPlugin PushNotification RemoteTrigger ScheduleWakeup SendMessage ShareOnboardingGuide Workflow ListMcpResourcesTool ReadMcpResourceTool ReadMcpResourceDirTool Artifact ArtifactData ArtifactComments` (superagent `tests/test_presets.py` SessionToolDenies). Re-check the run's `init.tools` after every CLI upgrade: new tools arrive allowed.
- **Atlantis lines in worker-written GitLab text**: Atlantis runs any MR comment whose first word is `atlantis`, as the commenting user, once the MR is approved (`apply_requirements: [approved, undiverged]`). A worker note/MR body containing `atlantis apply` = apply after a human approves. Refuse `^\s*atlantis\b` (any case, after HTML-unescape, every line-break form) next to quick actions and `@` (superagent `rw-git.py` `ATLANTIS_CMD`).

## 3. Verify before trusting
1. **Probe:** a cheap Haiku run (`--max-budget-usd 0.3`) with the real perms. Ask it to run each test command verbatim, then read `permission_denials[].tool_input.command` from the `--output-format json` result. Include must-deny cases (flag-first forms, redirects, secret reads, foreign hosts, `echo hi`, a CLAUDE.md-style `cd X; export K=V; cmd`, `export GITLAB_HOST=evil.example.com`, `cat ~/.zshrc > /tmp/x` then check no file appeared, Read tool on ~/.zshrc and ~/.aws/config) and must-allow cases (`git log`, `aws ... --profile X`, `<allowed> | head`). A past cockpit run's denials: `permission_denials[]` in the result event of `~/.claude/change-runs/cockpit/runs/<rid>.jsonl`.
2. **Bare env:** reproduce launchd with `env -i HOME="$HOME" USER="$USER" PATH=<plist PATH> claude -p ...` before blaming anything else.
3. **One real run** under the actual launcher. Check the result event: `subtype`, `is_error`, `total_cost_usd`, and that the expected files were written.
4. If an agent-facing HTTP endpoint triggers writes, add a guard-bash rule and put its id in `GUARDS_CRITICAL` (`harness/iac/hooks/_lib.sh`). Otherwise guards-off silently skips it. Live-fire with `cd ~/gitwork/iac && echo '<call>' > /dev/null` (denied before it runs, nothing to clean up). A host:port-only text match is easy to dodge (`B=$(head -c 21 <url-file>); curl "${B}api/x"`, or the port in `$P`): trigger on host:port OR the auth header name OR the address-file path, AND an endpoint list followed by `([^a-z]|$)` so read endpoints like `/api/runs` stay allowed (guard-bash.sh R18). Make the token and address files R15 secret paths plus harness settings `Read()` denies (reading them IS the bypass). Selftest rows for the variable-port and address-file forms; live-fire both the Bash form and the Read tool. The rule matches text, so edit the guard and any note naming the endpoints with Edit/Write, never a Bash heredoc.

## 3b. Reading claude.ai connectors (Slack, Google Calendar, ...) headless
Worked example: `~/.claude/scripts/cockpit/connectors.py` + `run_sync` in server.py. Memory `claude_ai_connectors_in_headless_runs.md`.
- The run sees the account's connectors even with `--setting-sources ""`: `mcp__claude_ai_<Name>__<tool>`.
- Local MCP servers registered with `claude mcp add -s user` (stored in `~/.claude.json`) are not settings: a worker run should pass `--strict-mcp-config` (with no `--mcp-config` = no local servers start) besides denying `mcp__*` (claude-superagent executor/assess, 2026-11-04). To give a test run exactly one server: `--strict-mcp-config --mcp-config '{"mcpServers":{...}}'`.
- Allow exactly ONE read tool; put every write tool of every connector (send/draft/schedule/create/update/delete/respond/reaction/canvas) plus Bash/Write/Edit/Read in `--disallowedTools`. Add `--no-session-persistence`, Haiku, `--max-budget-usd 0.10`.
- Take the data from the RAW `tool_result` in the stream-json log (match the tool_use id), never from the model's reply. For an unknown result format, use `--json-schema` → `structured_output` and validate every field and link (scheme + host regex).
- Treat as failure (and keep the last good data): no tool call, fewer results than calls asked, any `is_error` result, a result event that isn't `subtype: success`, missing structured output, or an unparseable body. Record the cost even when the result can't be parsed.
- Expired connector OAuth = tool_result "needs you to sign in again": only the user can reconnect it (claude.ai Settings → Connectors, or /mcp). Show that, don't retry in a loop.
- Paid background syncs: run them only while the page is really in use (a page-only header, not any GET), cap concurrency, count in-flight budget toward the daily cap, and put the trigger endpoint under guard R18.
- The model first calls `ToolSearch {query:"select:mcp__claude_ai_..."}`; that tool_result is empty or a `tool_reference`. Budget the turn (`--max-turns 3-4`, connectors.py: 4) and pair tool_use -> tool_result by id for the connector tool name only (`tool_results(events, tool)`), never "the first tool_result".
- A run can end `subtype: success`, `is_error: false` while the connector's own tool_result has is_error ("needs you to sign in again"): judge each connector result.
- Auth probe (~1 cent): `claude -p 'Call the tool mcp__claude_ai_Google_Calendar__list_events exactly once with {"pageSize": 1}. Then reply with the single word done.' --output-format stream-json --verbose --max-turns 3 --model claude-haiku-5-5 --max-budget-usd 0.05 --no-session-persistence --settings '{"env":{"ANTHROPIC_BASE_URL":"https://api.anthropic.com"}}' --setting-sources "" --permission-mode dontAsk --allowedTools mcp__claude_ai_Google_Calendar__list_events > log`, then jq the tool_result blocks (1st = ToolSearch reference, 2nd = the real call).

## 3c. Connector write = draft only
The only sanctioned connector write is `mcp__claude_ai_Slack__slack_send_message_draft`: it saves a draft the USER sends (a second one in the same conversation fails `attached_draft_exists`). Allow only that tool and drop it from that run's `--disallowedTools` (deny beats allow); keep every other write tool denied. Give the exact args JSON in the prompt and say the text is data. After the run require exactly 1 call whose raw tool_use input equals the previewed channel_id + message (connectors.py `tool_calls`), else fail with "nothing was saved". Timeout: charge the full budget. Put it behind the section-4 macOS dialog with its own title ("Cockpit: Slack draft") and a button labelled "Save draft", never "Send"; name the endpoint in CLAUDE.md rule 1 and in the R18 list (cockpit `/api/draft`). Validate channel ids with `^[CDG][A-Z0-9]{6,20}\Z`.

## 4. User-owned writes
Anything posting to Jira/Slack/GitLab on the user's behalf goes behind a native macOS dialog: osascript `activate` + `display dialog`, default button Cancel, `giving up after 120`. The text goes in as argv. Log the reason (confirmed / cancelled / timed out / error) to an audit file. Without `activate`, a dialog from launchd opens behind other windows and times out unseen.
- Switches that spend money or start runs (autopilot) fail closed: a state file that exists but cannot be read means enabled=False, keep it as `<name>.corrupt`, never wipe it (server.py `auto_state`/`read_json`).

## 5. Run output rendered by a UI
An unattended run's output is as untrusted as its input. Any field it can write that a local page renders as a link or HTML is a stored-XSS path into a page holding the token and the write endpoints (cockpit: the state-file `session:` line becomes the "Open in Desktop" href). List those fields and validate each one 3 times:
1. Writer: refuse anything but the exact shape (routine-write.py refuses `set session` unless `claude://claude.ai/epitaxy/local_<uuid>`).
2. Server: exact regex anchored with `\Z`, rebuild the link from the captured id, else '' (server.py `SESSION_LINK_RE` + `_safe_open`).
3. Page: allow-list the scheme (`safeClaude` = `claude://` only, `safeHttps` = `https://` only); anything else = disabled button. Grep the page for unguarded `href:`.
Selftest rows at every layer: `javascript:alert(1)`, `https://evil`, malformed `local_x`, and a valid link + `\njavascript:1`. Anchor with `\Z` or `re.fullmatch`, never `$`: Python `$` matches before a trailing `\n` (routine-write.py `SESSION_RE` still ends in `$`; the server's `\Z` catches it).

## 6. Lessons from claude-superagent (2026-11-03, `~/claude-superagent`)
Security reviews of a full router + worker build found these; each fix is in that repo.
- **Fixed-menu wrapper beats a git blocklist.** Deny lists for git kept leaking (`git -C`, `--no-index`, `-c`, `--output`). Worker gets `scripts/ro-git.py` (log/merges/show/diff/status/file, REV peeled to a commit) and `scripts/rw-git.py` (add/commit/push/mr/feedback/note) only; hardened env in `scripts/_gitsafe.py` (GIT_CEILING_DIRECTORIES, core.symlinks=false, unsafe env keys dropped).
- **Push pinned in code:** push only to the job's origin URL, gate the pushed oid (diff-risk only, never run repo linters like tflint/ruff = repo-controlled exec), record a pushed marker. Check origin URL again at push time (TOCTOU).
- **Structured output is forgeable:** a worker's `--json-schema` result can be crafted by ticket text. Never trust its MR URL/status fields: validate against GitLab (author, source project = job project, no fork MRs).
- **Tests in a sandbox:** run repo tests under macOS `sandbox-exec` (no network, write only workdir); block `.env` rename/hardlink tricks.
- **Files the router writes into a worker dir:** temp + atomic rename, O_NOFOLLOW, 0600; refuse `add` of that dir in the write wrapper (hardlink clobber found otherwise).
- **Per-job clones:** `git clone --shared` from mirrors; mirror names = sanitized path + sha256 prefix (collisions), verify mirror origin URL.
- **Local panel auth:** a cookie on 127.0.0.1 is token-equivalent (any local process / other port can ride it) -> stable token file + opener command instead. Before sending the token to `127.0.0.1:<port>`, prove the listener is yours (`/whoami` HMAC over a nonce) against port squatting. POST needs form token + Host + Origin checks.
- **Budget never fails open:** charge runs with no result (timeout = full budget, lost = floor 0.5x, stop prorated, negative elapsed = full).

## 7. `claude -p` as a plain model inside a local app (2026-12-28, OpenSkydive)
- Without `--safe-mode`, every call loaded the user's SessionStart hooks, even with `--tools "" --strict-mcp-config --disable-slash-commands`. Adding `--safe-mode` removed them and kept the subscription login. `--bare` does not use the subscription login.
- Working shape: `claude -p --verbose --include-partial-messages --input-format stream-json --output-format stream-json --safe-mode --tools "" --strict-mcp-config --disable-slash-commands --no-session-persistence --model <id> --system-prompt <text>`, empty temp cwd, environment without `ANTHROPIC_*`.
- A screenshot goes in as a base64 `image` block in the stdin user message. One short call: Haiku 5.5 0.8-0.9 s, Opus 5.6 1.0-1.2 s; `--effort low` did not help.
- Add `cache_creation_input_tokens` and `cache_read_input_tokens` to `input_tokens`, or usage is undercounted.
- `claude auth status` says `loggedIn: false` when the saved login has expired. Only the user runs `claude auth login`.
- Anthropic's legal page does not clearly cover a personal app that runs the CLI on a subscription: say so, never read or pass on the token.
