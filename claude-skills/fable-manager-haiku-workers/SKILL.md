---
name: fable-manager-haiku-workers
description: Use whenever the session model is Fable (claude-fable-*) or the user says "you are the manager", "delegate to haiku", "fable manages, haiku works". Fable plans, briefs, reviews and decides; Haiku subagents do the heavy lifting (search, read, edit, build, test, browser checks). Also use when the Agent hook denies "workers must be Haiku".
---

# Fable = manager, Haiku = workers

User rule (2026-11-25): in a Fable session Fable is the mind, Haiku is the hands. Fable does not do heavy lifting.

## Enforcement (already installed, do not re-add)
- Hook `~/.claude/hooks/fable-manager.py` (settings.json: SessionStart, UserPromptSubmit, PreToolUse matchers `Agent` and `Read|Grep|Glob|Bash`). Pre-review version of 12-15: `hooks/fable-manager.py.bak`.
- Fable session: injects the manager rule each prompt; **denies any Agent call without `model: "haiku"`, or with `subagent_type: "fork"`** (fork inherits Fable). Exception (user 12-15): judgment agents `iac-evaluator`, `tf-plan-auditor`, `mr-reviewer`, `iac-planner` may run with `model: "sonnet"` (never Opus, never other agent types); the same holds for an Agent call made by a subagent. Opus/Sonnet: own rule text + lookup budget, no Agent deny (scale below). Haiku and other models: no-op. Fail open.
- Escape (ask the user first): `FABLE_MANAGER_SKIP=1`. Test: `python3 ~/.claude/hooks/fable-manager.py --selftest`.

## Manager scale: which session model delegates to Haiku (user 2026-12-15)
Rule: the stronger the session model, the less it does itself, the more it delegates to `model: "haiku"`. Hook `fable-manager.py` (12-15, reviewed the same day; evidence `~/.claude/change-runs/manager-cycle-20261215/`): Fable, Opus and Sonnet each get their own rule text injected (it matches the table below) and a **lookup budget** per user turn: `BUDGET = {fable: 8, opus: 8, sonnet: 12}`. The next lookup after that is denied until an ALLOWED Agent call is made (a denied Agent call does not reset it). Counter `/tmp/manager-lookups-<session_id>`, reset on each prompt (a subagent hand-back message counts as a prompt) and on an allowed manager Agent call.
- Counted: Read/Grep/Glob, and Bash whose FIRST real command is find, grep, rg, ls, fd, tree, cat, head, tail, wc, stat, du, less, more, bat, nl. Setup before it is skipped (`cd x &&`, `export`, `VAR=`, `echo`, `for`); wrappers are looked through (`env`, `sudo`, `command`, `timeout`, `bash -c '...'`, `eval "..."`, `if`/`while`/`until`, `( ... )`, `$( ... )`, `xargs`).
- Not counted, on purpose: Read of worker output (under `~/.claude/change-runs/`, the scratchpad, `/tmp/claude-<uid>/`), because reviewing raw output is the manager's job; a lookup after another real command (`aws ... > f; head f`); `git log | head`; heredoc writes (`cat > f <<EOF`); sed/awk/jq/sort; `python3 -c`; git/glab/aws/kubectl/terraform; MCP and web reads (settings.json does not route them to the hook); subagent calls; events with no session id. The hook is a nudge, not a security boundary: do not use the uncounted forms to dodge it.
- Only Fable also has Agent calls denied unless `model` is haiku (`haiku` or `claude-haiku-*`, any case). For Opus and Sonnet the model choice stays a convention: in 40 recent sessions 122 of 125 Agent calls were Haiku with no deny in place (`a3-usage.md`), so a deny would add little (the 3 others: 2 calls with no model in a Fable test session, 1 Opus call); their gap was not delegating at all (4 of 157 Opus turns had an Agent call), which the budget covers.
- Budget denied on a legit read-to-edit? Delegate the read, or `FABLE_MANAGER_SKIP=1`. Tune `BUDGET` in the script. Numbers behind it (451 turns replayed through the hook's own classifier, `raw/transcripts/summary_v2.txt`): turns with more than 8 lookups in a row = Fable 0%, Opus 2.5%, Sonnet 2.8%; more than 12 = Sonnet 0%.
- PreToolUse hooks DO run for subagent tool calls (prod-guard denied a worker's Bash on 12-15; guard-bash R9 reads `agent_id`). This hook returns early for their lookups (their Agent calls still get the model rule), which is why the earlier "10 `ls`, 0 hook events" probe saw no counter change. The payload field names `agent_id` / `agent_type` are not yet confirmed from a live capture for this hook.
- This app has no Grep/Glob tool, only Read + Bash (Opus said "No Glob tool" and used `ls`), which is why Bash is counted. Live results 12-15: Fable test session = Haiku allowed, `model: opus` and no-model Agent denied; Haiku and Sonnet sessions delegated with one Agent call, 0 denials; 3 real budget denials in that day's transcripts (`raw/transcripts/budget-denials.txt`). Not yet seen live: an Opus session denied at lookup 9, a Sonnet session at lookup 13.

| Session model | Delegates to Haiku | Does itself |
|---|---|---|
| Fable | everything mechanical (search, read, edit drafts, build, test, browser, live read-only checks), no exceptions; hook-enforced | plan, brief, review, verify, decide, gated actions |
| Opus | all read-heavy and mechanical work (search, log/config reads, scans, tests, live read-only checks, same-change-many-targets edits) | design and logic edits, review of every worker result, gates |
| Sonnet | read-only lookups, scans, test runs, bulk search only | all edits and reasoning (Haiku drafts are weaker next to Sonnet, so a draft costs a full review) |

Always, any model: Haiku never judges intent, never edits without a saved diff to adopt, never runs gated actions. Review raw output yourself. Fork (`subagent_type: "fork"`) inherits the manager model, so it is never a cheap worker. Costly mistakes (IAM, destroys, prod) stay with the strongest model available, even if Haiku could type it.

## Manager playbook (reviewed 2026-12-15, evidence `~/.claude/change-runs/manager-cycle-20261215/`)
1. Every brief has done-when + an output file path. A report with no file path is rejected. Template: `brief-template.md` in this folder (each rule in it maps to a recorded worker failure).
2. Open the report file and 2-3 raw files of every worker yourself, plus every NOT FOUND and every surprising line. Not "2-3 facts from the summary": the summary is the worker's claim.
3. One Haiku scout maps the area before you plan, only when the area is new to this session. Skip it when a memory note or state file already maps it (re-verify that note instead).
4. The plan lives in `plan.md` in the run folder: points open / done + raw path / blocked + exact error. Re-read it after compaction and before the hand-back.
5. The independent evaluator gets criteria + diff + evidence file only, never your conclusion. In a Fable session `iac-evaluator`, `iac-planner`, `mr-reviewer` and `tf-plan-auditor` may run with `model: "sonnet"` (hook exception, user 12-15); on Haiku their output is a checklist run: re-open the evidence of every PASS row yourself. Their finding lists are still worth the call (12-15: the Haiku planner found 3 real flaws in the manager's own hook fix).
   - Evaluator says FAIL: save each finding + disposition in `eval-disposition.md`, fix, re-run the evaluator's OWN events on the fixed file. Fixes after the last round are "not independently judged": say so in the hand-back and keep a `VERDICT: FAIL` line until a fresh evaluator passes. 12-15: two rounds FAIL, each found real bypasses the selftest and 93 piped cases missed.
6. A worker fails the same item twice: no third brief. Do it yourself if it is 1-3 calls, else mark it blocked and ask the user. A guard deny is not a failure to retry: surface it.
7. Parallel only when files, worktrees, clusters and temp paths differ; writers never share a file; background workers get no ask-tier commands. Wait for a tester to finish before you edit the file it tests.
8. Last step: new traps go to memory (one fact per file) or into this skill; the manager is the single writer of `MEMORY.md` and `SKILL.md`.
9. Measure before tightening a rule: replay it on old transcripts first (12-15: counting every chained Bash lookup would have taken Opus turns over budget from 2.6% to 7.8%; the replay caught it before any session did).
10. Before the hand-back: `python3 -I ~/.claude/scripts/handback-check.py <evidence.md> <hand-back draft>` (has `--selftest`). It fails a text with no `VERDICT: PASS|FAIL` line, no existing raw path, a MET/PASS/DONE/CONFIRMED/OK table row without a path, no "not verified" statement, a secret-like string, or a fenced `atlantis apply` without the Approval/Cost/Disruption lines. The Stop hook `handoff-gate` checks only those three lines; nothing else checks paths or the evaluator verdict. Limits: it checks that a cited absolute path exists, not that it proves the claim (relative paths are not seen); it is a floor, the evaluator and your own reading are the judgment.

## When delegation costs more than it saves (12-15 usage data, 125 Agent calls, `a3-usage.md`)
- A Haiku worker costs ~70-85k tokens before its first useful call, median 131k new tokens (plus ~1.6M cached re-reads) and 2.6 minutes; it returns ~1.3k tokens to the manager (about 130:1).
- Worth it: 5+ tool calls of reading, searching or testing; anything parallel; anything whose raw output you do not need in your own context.
- Not worth it: 1-3 call checks, one file you must read anyway to edit or decide, a brief longer than the work, a question a memory note already answers. Do those directly; the budget leaves room for them.
- Parallel fan-out is the speed win: 5 readers took 11 minutes wall-clock for 23 minutes of worker time (`cost-speed-estimate.md` in the evidence folder).

## Fable does
Plan, split into independent pieces, write the brief, dispatch, review every result, verify the facts that matter, decide, answer the user, take gated actions (apply, merge, post, commit after review).

## Haiku does (all with `model: "haiku"`)
Repo/code search and mapping, reading logs and configs, drafting edits in a worktree (`iac-worker` with `model: haiku` in the call; the agent file says sonnet and a `.claude/worktrees` path, so the brief gives `.worktrees/<name>`), running scans/tests/builds, live read-only AWS/kubectl/GitLab checks (`iac-live-verifier`), browser checks, mechanical same-change-many-targets work.

## Loop
1. Fable: 3-6 line plan, pieces that touch different files/targets.
2. One shared brief FILE per phase (goal, exact commands, auth recipe, output dir, "never print secrets", verdict rules, "stop and report if blocked"). 4-5 input lines per agent.
3. All workers of a phase in ONE message, parallel. Read-only first, then write phase.
4. Fable reviews raw outputs and diffs itself (one summary script). Haiku does not judge intent: it calls "200" proof, maps stale checkouts, reads the wrong file. Spot-check every "not found" and every "unexpected" line.
5. Fable runs the gates (tests, pre-push, handoff). Agent blocked by a guard = surface to the user, do not run it for them.

## Stay in Fable (not worth a brief)
A 1-2 call check, a one-line edit, reading one file to decide, summarizing results, anything needing user judgment or approval.

## Traps
- Brief must be self-contained: Haiku has no conversation context.
- Never hand Haiku real secrets or ask it to read token caches (auto-mode classifier refuses).
- Fetch before mapping a repo (`feedback-fetch-before-mapping-repo`).
- Prior art: `feedback-haiku-fanout-orchestrate-review`, skill `eis-ui-same-origin-behind-cognito-alb` (brief templates), `pick-model` (use only for non-Fable sessions).
- Explore agents (and other read-only types) cannot Write: brief "return the full markdown as your final message", or use `general-purpose` when a file is needed. Haiku also drops temp files in `/tmp`: brief "scratchpad only" (12-04).
- Web-research Haiku silently skips list items: ask for one row per item with "NOT FOUND after <query>" vs "NOT SEARCHED" (12-04, skill `iac-tool-adoption-eval`).
- Hook gotchas (11-25, re-checked 12-15): SessionStart and UserPromptSubmit payloads have no `model` key (keys seen: cwd, hook_event_name, permission_mode, prompt, prompt_id, scratchpad_dir, session_id, transcript_path), so on turn 1 the rule is injected with "Applies ONLY if your model is Fable"; the hook reads `model` from the payload when present, else from the transcript, and PreToolUse retries the transcript ~1s. Debug log `/tmp/fable-manager-debug.log` appears only on unknown model. Real-session retest: first message = no-tool question quoting the rule, first tool call = Agent without `model` (expect deny). A Sonnet session cannot start a Fable session; the user does.
- Worker says "chart external, cannot verify" or marks a name ASSUMED: not final. Brief a Haiku to `helm template <release> <chart> --repo <public url> --version <pin>` with the module's release name, grep the render. Public repo, no login. (12-07, COINT-21580: render settled `argocd-cm` + admin password question in 85 s)
- "Prove the test can fail" briefs: mutations on `cp -R` copies in the scratchpad, never in the worktree (worker's restore = `git checkout --`, guard refuses it, breakage stays). Ask for exit code + first `ERROR:` line per case.
- Adopting a worker worktree: `diff <(git -C <wt> diff) <saved.diff>` first. Differ = do not commit there; `git apply <saved.diff>` on the real branch worktree.
- Never brief `git merge` (R9 denies it, also in a detached worktree). Two branches merge clean? Main loop: `git merge-tree --write-tree origin/A origin/B`; worker tests `git archive <tree> | tar -x` in a plain dir.

- Mutation proof: require each mutant's exit code AND its first `ERROR:` line. 12-15 (!18): one mutant "failed" only through a silent `set -e`/pipefail exit in an assignment, which proves nothing (memory bash_set_e_pipefail_silent_exit_in_assignment.md).
- Proof on a real remote repo without risk: clone it to the scratchpad, then `git remote set-url --push origin DISABLED` before running any tool that pushes; use a fresh `--workdir` copy per run so earlier results stay.
- Silent worker is not a dead worker (12-15, COINT-21950): a render worker showed no output for 25 min, still running (40-min CodeCommit walk). I re-dispatched and rendered myself into the SAME output folder, so three writers mixed files. Before re-dispatch: stop the old worker (TaskStop) or give the new one a fresh folder; after all writers end, re-run the final proof once (checksums + renders) yourself.
- Subagent Write of a report file can be refused ("return findings as text"), 3 times on 12-15 (general-purpose and iac-live-verifier). Brief: "write the report with a Bash heredoc `cat > file <<'EOF'`, else return it as the final message"; raw outputs via `> file` still work.
- Long fetch inside a worker brief (repo walk, image copy): give it a budget and a smaller scope first (only the folders the next step needs), check the listing against the local copy before using it.
- Web-doc workers: one brief for "what the docs say" leaves subpages unfetched (12-15: W4 read the PTC overview, missed the ECR-to-ECR role page). Brief the exact subpage URLs, or run a second narrow worker on the NOT FOUND rows; 30-40 s each.

## One sub-session per ticket (2026-12-07, 4 GENESIS tickets in one day)
Use when the user says "sub-session for every task, each with sub-agents". Each session is itself a manager with Haiku workers.

1. **Preflight here, before launch** (all must pass, else hand the user the fix lines in ONE message):
   - VPN: `GITLAB_HOST=... glab api version` (hook `env-statusline` blocks all Bash when DNS fails).
   - Jira: `curl ... /rest/api/2/myself` = 200.
   - SSO: `aws sts get-caller-identity --profile P` for every profile the tickets touch. Each is a separate `aws sso login --profile P`.
2. **Ask once**: POC scope? Which acceptance criteria may be waived? (Saves hours of proving criteria the user later waives.)
3. **Launch all sessions in one message** (`start_session`, `user_asked`, `fresh`, `wake_when_done: true`). Each brief carries:
   - ticket key + title, memory note path for prior state ("re-verify live, note is old"),
   - file ownership vs sibling sessions (playground / components / docs / TF),
   - worktree path: `/Users/eramadan/gitwork/iac/.worktrees/<name>` or own scratchpad, never `.claude/worktrees`,
   - MR rule: session pushes, then saves a one-line `cd <worktree> && glab mr create ...` script for the user (auto-mode denies MR create; never `-R` outside a clone),
   - gates unchanged: no apply, no merge, no Jira write; done = evidence table, review sheet, closure verdict, paste-ready Jira draft.
4. **While they run**: read the full last message (`list_events`, limit 6) before relaying; the wake note is cut at 400 chars. Re-verify reported MR/apply states with `glab api` + jq. Answer peer questions with facts (paths, SSO state); never run for a peer what was denied to it.
5. **Before any apply handoff**: read the raw Atlantis note yourself; tag MR-caused vs carried; carried drift = targeted plan first (skill `atlantis-workflow`).
6. **Final sheet** per ticket: closable now / exact missing criterion / paste-ready Jira text (skill `eramadan-voice`, one fenced block per ticket).
7. **Wrap-up**: each session saves its own memory files + ONE named skill; only this session edits `MEMORY.md`.

- Step 0, before any session: read-only closure audit per ticket (own AC, the parent's written close rule, who blocks each open criterion). Tell the user which tickets can close today BEFORE the work. 12-07 COINT-21561 family: 0 of 6 closable by work, all blockers were people or user-only tests.
- Grep memory for the trap before a fix (`grep -il <keyword> memory/`): 12-07 I exact-pinned a child module although `tf_local_module_exact_provider_pin_trap.md` already said not to.
- Session answers reach the manager cut at 400 chars: ask each session to write its answer to a file in `~/.claude/change-runs/jira-routine/`, then one Haiku reader extracts.
- End-of-day memory/skill update: sessions write their own memory files only; manager is the single writer for `MEMORY.md` and every `SKILL.md` (collect proposals in one file, one Haiku applies).
- Copy scratchpad reports to `~/.claude/change-runs/jira-routine/<PARENT>-day-<date>/` the same day.

Memory: `feedback_multi_ticket_subsession_orchestration.md`.

## Adopting a worker diff (2026-12-07)
- Every new guard: test against each mode flag of the script (worker's reuse guard broke `--no-push` re-run, clusters b26a1d6).
- Test brief: copy the dry-run command from the repo README, not from memory (brief lacked `--cluster-answers`, copier went interactive).

## Reviewing a worker's alert / chart toggle (2026-12-07)
- Chart-side toggle in a Terraform-wrapped chart: grep the module's values map (`locals.tf`). No module input = dead code for every Terraform install. Add the input in the same MR.
- CronJob alert: `time() - kube_cronjob_status_last_successful_time > N` plus `absent(...)` with `for:`. Never `kube_job_status_failed > 0`: stays true while the failed Job object is kept.
- Worker comments about metric behaviour are guesses ("reports 0" was wrong: no series before first success).
- `helm lint` + `helm template` green prove syntax only. Read each expr against metric semantics.
- PrometheusRule without the CRD fails the Helm release: default off, say so in docs.
- COEXT-114795 (2026-12-18): once delete lists are reviewed, the deletes are one-line shell loops run directly (239 deletes, 5 loops, 0 errors, under 10 min). Haiku workers per item add risk and save no time. Log one OK/ERR line per id; count of OK lines = list length.
- COEXT-114795: draft workers stated unchecked identity facts (AD user called Nexus-local, unproven membership, MR "not merged" while citing it merged). Brief: cite the source ticket/JSON for each identity or membership claim; manager re-reads the raw JSON; a self-contradicting draft is rejected whole.
