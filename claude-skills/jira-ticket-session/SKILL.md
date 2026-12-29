---
name: jira-ticket-session
description: Use when a session is started for ONE assigned Jira ticket (spawned by the scheduled task jira-ticket-dispatcher, or the user says "work ticket KEY" / "pick up KEY" / "close out KEY"). Runs the per-ticket loop - read, move status, work up to the human gates, end-to-end verify, verdict, ledger time, paste-ready Jira draft. Never posts Jira comments.
---

# One ticket, one session

Input: ticket KEY (e.g. COEXT-110747). Start in `~/gitwork/iac` so the harness is active. Hard rules in the root CLAUDE.md stay: no `atlantis apply`, no merge, no push past the guard, **no Jira comments/Slack** (drafts only).

Jira writes allowed here = transitions + local time ledger, ONLY through `~/.claude/scripts/jira-ticket-ops.py` (never raw curl POST: R12 denies it).

State dir: `~/.claude/change-runs/jira-routine/`. Files: `KEY.md` (state), `KEY.evidence.md` (raw proof), `KEY.draft.md` (Jira comment draft).

## Modes + trace
- **investigate** (default; every dispatcher chip): read-only, steps 0-1 + evidence + plan, then stop with the plan and ask "implement KEY?". **implement**: only after the user says so in this session, or the prompt says "implement KEY" / "IMPLEMENT MODE (Jira label ai-auto)" (dispatcher sets that only for tickets I labelled `ai-auto`).
- Trace chain, all in harness task state (`bash ~/gitwork/iac/.claude/hooks/task-state.sh`, alias `TS` below): `KEY -> phase lines -> kind=mr sha= -> kind=feedback/verified for that sha -> HUMAN_GATE`. `TS current KEY` is the one-line truth after any restart.

## Loop
0. **Preflight.** `python3 ~/.claude/scripts/iac-preflight.py --ticket KEY --profiles <only the profiles this ticket's repos need, per memory aws_profiles> --repo <nested repo>`. Exit 2 = skip (print why, stop). Exit 1 = act on `class=`: `sso-login` -> ask once for the printed command; `vpn`/`network` -> stop, nothing to do (with `gitlab_dns` failed, a `jira ... JIRA_TOKEN invalid` line is the same VPN problem, not a bad token: re-check after reconnect, 12-28); `use-worktree` -> work in `git worktree add` off origin/<default>; `permissions` -> do not re-login, investigate. `class=prior-work` (warn) -> read every listed commit/MR BEFORE claiming any gap (COEXT-110965: re-proposed an IRSA role shipped 6 days earlier). `TS phase KEY INVESTIGATING`.
1. **Start clock + read.** `date +%s` into `KEY.md` (`started:`). Read the ticket: `python3 ~/.claude/scripts/jira-read.py KEY`. Read `KEY.md` if it exists (resume), grep memory/qmd for the key, list linked MRs (`glab` inside the nested repo, `GITLAB_HOST` per CLAUDE.md). Name the routed skill from the root CLAUDE.md table on line 1 of your reply.
   - `jira-read.py` truncates long descriptions and lists no attachments. Need the AC table or attachment metadata: one GET `issue/KEY?fields=attachment,description,comment` to a file, then `jq`. (12-07, COINT-21580)
2. **Move to working state** if status is Open/To Do/Reopened: `jira-ticket-ops.py transitions KEY`, then `jira-ticket-ops.py transition KEY "In Development"` (GENESIS) or `"Start Progress"` (COEXT). Re-run `transitions` after every change: ids are per-project (see skill `eis-jira-rest-ops`). Already In Progress/In Development: leave it.
3. **Work** everything that needs no human gate: code, local CI (`gitlab-ci-local`), MR open, plan read. Multi-gate work follows skill `iac-change-loop` (gate sheet + watcher + state file). Stop at each gate with the exact commands for the user.
   - ai-auto tickets need a `Done when` line; run that command/check as the final self-check before HUMAN_GATE and paste its output into `KEY.evidence.md`.
   - Implement mode: `TS lock KEY` first (exit 3 = another implementation active or duplicate dispatch: stop, report). `TS phase KEY IMPLEMENTING` -> local CI green -> `TS add KEY verified "sha=<HEAD> local ci"` -> **risk gate** `python3 ~/.claude/scripts/diff-risk.py` in the repo (re-run before every push, repairs too): exit 1/2 -> `TS phase KEY HUMAN_GATE`, verdict `BLOCKED-ON-USER (risk=high: <reasons>)`, hand back diff summary + exact push/MR commands, do NOT push; exit 0 -> push, open MR (reviewer 861) -> `TS phase KEY MR_OPENED`.
   - **Policy gate** (Terraform changes, next to the risk gate, before push): local plan possible (`terraform plan -out=$TMPDIR/tfplan` read-only succeeds, SSO live) -> `terraform show -json $TMPDIR/tfplan > $TMPDIR/tfplan.json` then `checkov -f $TMPDIR/tfplan.json --framework terraform_plan --compact --quiet` (plan files outside the repo, never committed). Failed checks on resources the MR adds/changes -> fix, or list in the HUMAN_GATE sheet; failures on untouched resources = pre-existing, list once, don't fix. Never skip silently. No local plan (no SSO/init, or Atlantis-only plan) -> `checkov -d <changed module dir> --framework terraform --compact --quiet` and write "plan-JSON check not run: <reason>" in the sheet. Paste output into `KEY.evidence.md`. Never `terraform apply`.
   - **Feedback loop** (run_in_background): `python3 ~/.claude/scripts/mr-feedback.py watch --repo <nested repo> --iid N --key KEY`. It binds Atlantis + PR-Agent notes to the current head SHA, records them, and ends in phase HUMAN_GATE (all pass), TRIAGING, or TIMED_OUT. TIMED_OUT = hand off, never success.
   - TRIAGING: `atlantis=destroy` -> agent `tf-plan-auditor`, then HUMAN_GATE (no repair). `atlantis=change` (adds/changes, no destroy; only "No changes" is `pass`) -> `tf-plan-auditor` tags each change MR-caused vs environment-carried with evidence; carried-only on a no-op/lock MR -> HUMAN_GATE "merge without apply, never `atlantis apply`" + list the carried drift as a follow-up (NOJIRA-2302 !4: 4 node rolls + SSE-C regression were carried). `locked`/`fail` -> skill `atlantis-lock-troubleshooting` or fix. `pr-agent=review` -> each finding fixed or rejected with a one-line reason in `KEY.md`. A fix = `TS add KEY repair "n=<k> <what>"`, push (new SHA makes old feedback stale), re-run the watcher. **Max 2 repairs** (`TS current KEY` shows `repairs=`); then HUMAN_GATE with open findings listed.
   - HUMAN_GATE: handoff sheet with `Policy: checkov <pass|N failed|not run: reason>` line + `Disruption:` line (skill `iac-apply-disruption-check`) + `Cost:` line (skill `cloud-cost-change-approval`; cost-affecting TF needs Jira Approved first), `TS unlock KEY`, stop.
4. **End-to-end verify before ANY "done".** Live evidence, not source/MR count: use agent `iac-live-verifier` (AWS/EKS/GitLab state) and skill `eis-onesuite-e2e-verify` for OneSuite envs. Paste raw command output into `KEY.evidence.md`, one block per acceptance criterion. Then spot-check every "zero/not found" yourself.
5. **Verdict** (exactly one, in `KEY.md`):
   - `DONE`: every acceptance criterion proven live, all linked MRs merged AND applied, no gate left. Add the line `E2E: PASS` to `KEY.evidence.md`, then resolve: `jira-ticket-ops.py transition KEY Resolved --evidence ~/.claude/change-runs/jira-routine/KEY.evidence.md` (COEXT: from In Clarification chain `Clarify`->Reopened->Resolve per `eis-jira-rest-ops`; GENESIS Close can 400 for Story Points/Primary Client: do not guess values, hand the user the close payload instead). The script refuses without the evidence marker.
   - `IN-PROGRESS`: work continues, status stays In Progress/In Development.
   - `BLOCKED-ON-USER`: only a human gate remains (apply, merge, approval, VPN/SSO login). State which. Status stays.
   - `NOT-DONE`: E2E failed or criteria unproven. Never write `E2E: PASS`. Say what failed.
   Never write `E2E: PASS` to get a transition through.
6. **Time.** Elapsed minutes = `(now - started)/60`, minus obvious idle waits. `python3 ~/.claude/scripts/jira-ticket-ops.py ledger KEY <minutes> "<what was done, <=80 chars>"`. The 18:00 `log-time-to-jira` task posts the day's worklogs from this ledger, capped at 8h. Do not post worklogs yourself.
7. **Draft** `KEY.draft.md`: Jira wiki markup, caveman full (no articles/filler, status on first line, IDs/URLs exact). Sections: Status, Done (with evidence pointers), Remaining/gates, Next. Also give it as ONE fenced block in your final reply. The user posts it.
8. **State.** Update `KEY.md`: verdict, last action, `next action:` (single line, replace not append), evidence path, ledger minutes.

## Final reply shape
`KEY | verdict | Jira status now` / what changed (one line each, with evidence) / user gates with exact commands / draft block. Ticket not worth more than one session's effort? Say so in one line; do not pad.

## Resume + vague tickets
- Laptop-bound: runs need the Claude app + VPN. Laptop off = nothing runs, nothing lost. Resume = `TS current KEY`, continue from that phase (WAITING_FEEDBACK -> re-run the watcher; it dedupes processed notes).
- `KEY.md` already `BLOCKED-ON-USER`: still re-run the live checks. State moves between runs (COEXT-110378: TG 0->6 healthy, 503->404 in 2 h). Compare against the stage/sibling env as baseline so "404" is read as parity, not proof.
- AWS-backed E2E and SSO expired (`aws sts get-caller-identity --profile <p>` fails; see memory `aws_profiles`): run the real command first, then ask the user once for `aws sso login --profile <p>` and record the E2E as unproven (`NOT-DONE`/`BLOCKED-ON-USER`), never as PASS. On 10-05 three sessions burned time on this.
- Ticket body is only "Similar to <KEY2>": read KEY2 (`jira-read.py KEY2`) to learn what closure meant (usually requester tested the URLs). Put that test request in the draft's Next.
- A sibling apply or module bump on the test cluster after the recorded proof makes that AC stale: mark `UNVERIFIED, stale since <apply time>`, name the re-run command as next step 1, never carry the old PASS.

## Ticket not closable as written (12-07, GENESIS-453894)
- **Ask scope early.** When the ticket's acceptance criteria need a production change or a decision nobody has recorded (client, window, GO), ask in the first reply: "POC / deliverable scope, or real cutover?" On 12-07 the user closed three sibling tickets as POC with waivers; I only learned that at the end.
- **Verdict is against the criteria as written.** List each criterion with (/) or (x). Delivered docs or a runbook do not turn (x) into (/). Say which draft matches the criteria as written, in one line.
- **Two drafts, both paste-ready, none posted:** A = close as rescoped ("<deliverable> delivered", criteria listed as moved, sub-task list: title + 3 lines each = what, needs first, done when); B = keep open (status, criteria table, blockers, decisions needed). Save as `KEY.draft-A-close.md` / `KEY.draft-B-open.md`. The user picks; closing is their act.
- **MR create denied for the session** (`glab mr create` refused by the auto-mode classifier even when the task asked for the MR): push the branch, write the description to a file and a one-line script `KEY.open-mr.sh` in the state dir, hand `bash <script>` as one line, then verify by API. Never retry around the denial.
- **No prep MR without a GO** when the prep is cost-affecting Terraform in a client repo: a parked MR holds that project's Atlantis lock. Put the file-level spec in the runbook instead and say so.
