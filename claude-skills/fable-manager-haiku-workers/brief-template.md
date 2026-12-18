# Worker brief template (copy, fill every `<...>`, delete lines that do not apply)

One brief FILE per phase at `<OUT>/phase-<x>-brief.md` holds the shared part (Rules + What exists). Each Agent prompt = "Read the brief <path> first" + the task block. The worker has no conversation context: a field left empty is a guess the worker will make.

```markdown
# Brief: <ticket or topic>, phase <x> (<date>)
OUT = <absolute output dir, e.g. ~/.claude/change-runs/<run>/>

## Goal (one sentence, the question to answer or the change to make)
<...>

## Exact paths (absolute; nothing outside this list)
- Read: <repo or file paths>   Ref to read: `origin/<default>` after `git -C <repo> fetch origin` (never the working tree, it may be stale or on an MR branch)
- Stage / environment folder: <exact folder, e.g. upper/infra/core, NOT lower/>
- Write: only under OUT/ <and, for an edit task, the worktree /Users/eramadan/gitwork/iac/.worktrees/<repo>-<key>-<topic>>

## Commands (copy from the repo README or a script, not from memory; all flags present so nothing goes interactive)
- <command 1>  -> save to OUT/raw/<name>.txt with `; echo "exit=$?" >> ...`
- AWS: `AWS_CONFIG_FILE=<file> aws ... --profile <NAME> --page-size <n>`; kubectl: literal `--context <arn>`. Read-only verbs only.

## Done when (observable, checked by the manager)
- <e.g. table has one row per item of the list below, none missing>
- <e.g. OUT/<report>.md exists and every row cites file:line or a raw file>

## Output
- Report file: OUT/<name>.md. Raw output: OUT/raw/<task>/ (a unique sub-folder per worker: parallel workers never share a temp path).
- Final message: the report path + max 10 lines. The file is the deliverable, not the message.

## Handback format (the verifier reads these lines, in this order)
- Line 1 of the handback: `VERDICT: PASS` or `VERDICT: FAIL` (one VERDICT line only).
- Every claim row in a table: put the absolute path of the raw file (starting `OUT/` or the repo) in the row. A row with no absolute path is not evidence.
- Last section: `Not verified: <items not checked, with reason>` or `Not verified: none`.
- Status words per row: CONFIRMED / REFUTED / NOT FOUND / NOT CHECKED / BLOCKED. Never write PASS or MET without a path in the same row.

## Verdict rules (what counts as proof)
- HTTP 200, exit 0, green CI, `helm lint`/`helm template` green, "Synced Healthy" are NOT proof. Proof = the artifact: body content, the rendered field, `operationState.phase`, the resource shape.
- One row per requested item. Status is one of: CONFIRMED (quote + path) / REFUTED (quote + path) / NOT FOUND after `<exact command>` / NOT CHECKED: <reason>. Never drop an item silently.
- "X does not exist": only after a repo-wide grep on the exact stage path + `git ls-tree origin/<default>`; print both commands.
- Do not explain why something behaves as it does unless you quote the source line. A guess is written `ASSUMED: <what>`; ASSUMED is not final.
- You do not judge intent, risk or "is this OK". Report facts; the manager decides.

## Limits
- Time box: <n> minutes or <n> tool calls; then write what you have and stop.
- Never: git checkout/switch/merge/rebase/reset/stash/pull/push/commit, `rm -r`, terraform apply/destroy/test, kubectl/helm/aws writes, MR/Jira/Slack writes, `aws sso login`.
- Never read or print secrets: no Secret values (`kubectl get secret -o yaml|json` is forbidden; names only), no token caches, no `env`/`printenv`, no settings `env` blocks. Write `<REDACTED>`.
- Bash text that names a prod path or the kube config file is blocked by a guard for you too: do not try.
- Prove-it-can-fail tests: mutate `cp -R` copies under OUT/, never the worktree.
- Edit task: save `git -C <worktree> diff > OUT/<name>.diff` as the last step; that file is what the manager adopts.

## Stop if blocked
A guard deny, a permission prompt, an expired SSO session, a missing file or a missing flag: stop that item, write `BLOCKED: <exact error text>`, continue with the next item. Do not retry, do not work around it, do not ask the manager to run it for you.
```

## Manager checklist before sending
- Agent call has `model: "haiku"`, a write-capable `subagent_type` if a file is expected (Explore cannot Write), and no ask-tier command in a background worker (it stalls on the prompt).
- SSO / VPN preflight done in the main loop; the brief names the profile.
- One writer per file or wiki page; a worker that publishes re-fetches first. Name refs/tags that are not released yet. Scripts a worker writes must run on macOS bash 3.2 + BSD tools (no `mapfile`). A worker that leaves files it cannot remove lists them under CLEANUP.
- The brief is shorter than the work. Under ~3 tool calls of work: do it yourself (a worker costs ~70-85k tokens before its first useful call).
- After the run: open the report file and 2-3 raw files yourself; every NOT FOUND and every surprising line gets a spot check. Then `python3 -I ~/.claude/scripts/handback-check.py <report>`.

## Why each rule exists (incident -> rule; sources in `~/.claude/change-runs/manager-cycle-20261215/a4-memory-skill-audit.md` Part 2)
| Failure seen | Rule in the template |
|---|---|
| "200 = fine" on an SPA fallback page (11-23) | Verdict rules: 200 / exit 0 / green is not proof |
| Mapped a stale working tree, 19 files behind (11-24) | Ref to read = `origin/<default>` after fetch |
| "No VPC endpoints exist", read `lower/` instead of `upper/` (12-10) | Exact stage folder + absence needs grep on that path |
| Read `/dxp.json` instead of `/dxp.json/` (11-23) | Exact absolute paths, nothing else |
| Skipped list items silently (12-04) | One row per item, NOT FOUND vs NOT CHECKED |
| ASSUMED names, "chart external" (12-07) | ASSUMED is not final |
| Guess about metric behaviour written as fact (12-07) | No explanation without a quoted source line |
| Breakage left in worktree, restore denied (12-07) | Mutate copies; saved `.diff` is the deliverable |
| Two workers wrote the same temp file, identical PNGs (10-29) | Unique raw sub-folder per worker |
| Ended without a report though files were written (10-29, 11-09) | Report file is the deliverable; manager lists OUT/ |
| Background worker stalled 15 h on an approval prompt (10-28) | No ask-tier command in a background worker |
| SSO expired mid-run (10-15) | Preflight in main loop; BLOCKED, no `aws sso login` |
| Decoded Secret values / dumped workload JSON (11-23) | No Secret values at all, names only |
| Guard denied, worker asked the manager to run it (11-24) | Stop if blocked, no laundering |
| Copier went interactive, flag missing (12-07) | Commands copied from README, all flags |
| Ran 36-60 minutes unprompted (10-08) | Time box |
| Temp files in /tmp, Explore could not write (12-04) | Write only under OUT/, write-capable agent type |
| Leftover `.terraform` in a worktree, worker's `rm` denied (COEXT-113326) | Limits: no `rm -r`; worker lists what it left under "CLEANUP" in the report, the manager or user removes it |
| Worker pushed to an already-merged MR (11-05) | Limits: never push/commit; the manager checks MR state before any write |
| Parent republished a wiki page while workers edited an old snapshot (12-01) | Manager checklist: one writer per page/file, re-fetch before publish |
| Worker could not see an unreleased module tag (11-24) | Manager checklist: say which refs/tags are not released yet and how to validate without them |
| `mapfile` (bash 4) in a script for macOS (11-23) | Commands: scripts must run on macOS bash 3.2 + BSD tools |
