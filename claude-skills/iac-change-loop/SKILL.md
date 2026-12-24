---
name: iac-change-loop
description: >-
  Use for ANY multi-step infra change that crosses human gates (push, atlantis apply, merge, Jira post, Slack
  approval): the agent runs a closed loop around the gates instead of waiting for the user to type "applied, verify,
  next step". Protocol = state file + gate sheet + watcher + auto-verify + failure table + defaults. Use at the
  start of a ticket with more than one apply, when the user says "loop", "do the next step", "stop asking me", or
  when you are about to write "tell me when it's applied". Reference: COEXT-108169 (6 apply/verify cycles, ~10
  gate inputs the user had to type that a loop removes).
---

# Closed loop around human gates

Hard rules stay: the agent never applies, pushes (guard) or posts to Jira/Slack. Merge is allowed only via `python3 -I ~/.claude/scripts/mr-merge-gate.py merge <project> <iid>` after the user reports the apply done (approved + plan + `Apply complete!` + green pipeline + mergeable, else it merges nothing). An apply handoff needs an `Approval: APPROVED by <who> — !N — <evidence>` line (handoff-gate) and is proposed only once the MR is Approved on the current head. The loop automates everything BETWEEN gates and makes each gate one cheap action for the user.

## The loop (per step)
1. **Do** all non-gated work (code, local CI, MR open, plan read). Cite evidence.
2. **Hand off one gate sheet** (not prose): ordered steps for the user with exact commands, expected result, `Disruption:` line + `Cost:` line (`APPROVED <KEY>` re-checked in Jira / `NONE — evidence` / `INCIDENT <KEY>`, skill cloud-cost-change-approval; hook `handoff-gate.sh` blocks an apply handoff without them). For several gates write `~/.claude/change-runs/<ticket>.gates.sh` sourcing `~/.claude/scripts/gates-lib.sh` (`gate`, `gate_mr_merge`, `gate_atlantis`; y/N per gate, user runs it in their own terminal; the agent never runs it).
3. **Arm the watcher in the same turn**, `run_in_background`:
   `~/.claude/scripts/gate-watch.sh mr-note <repo> <iid> 'Ran Apply' <since-utc>` | `mr-merged <repo> <iid>...` | `domain <d> <profile> <region> <OpenSearch_X.Y>`.
   Waiting for plan/review on a fresh push (not apply)? Use `~/.claude/scripts/mr-feedback.py watch --repo <repo> --iid N --key KEY` instead: SHA-bound, trusted-author, dedupes edited PR-Agent notes, ends HUMAN_GATE/TRIAGING/TIMED_OUT in task state.
4. **On the watcher result, verify and continue without being asked**: run the verify commands for that service, diff against the before-state, write evidence to the state file, prepare the next step (branch, CI-local, MR), hand off the next sheet. Stop only at the next gate.
5. **Update `~/.claude/change-runs/<ticket>.md`** after each step (template below) so a new session resumes from it. Tick the step `[x]` and REPLACE the single `next action:` line (never append a second one): `/next` (next-pane mod) reads exactly these; unticked steps showed COEXT-110747 as 0/7 after T1-T3 were done.
   `change-runs/` is backed up to GitLab. Save raw command output (ansible, SSM, aws dumps) as `*.log`, `*.out` or `*.json`, which are gitignored there. Put only distilled evidence in the `.md`, and never paste an env block: an ansible role log carrying `NEXUS_DATASTORE_NEXUS_PASSWORD` stalled the backup on 2026-10-06.

## State file template
```
# <TICKET> change run
goal: ...            approvals: <who/when/what>
steps: [ ] id | what | gate(user/none) | evidence | status
next action: ...
before-state: <path to snapshot>
failures seen: <error> -> <what fixed it>
```

## Failure table (retry once, then escalate with exact text)
| Signal | Action |
|---|---|
| Atlantis `Plan Failed: locked by ... !N` | holder MR open+applied -> ask user to merge it; merged/closed -> skill `atlantis-lock-troubleshooting`. The lock can pass to the NEXT open MR planned on the same dir (CAA stage services went !174 -> !183 -> !186 in one day): re-read the holder from the fresh note each time, then rebase + replan once it merges |
| Apply `unexpected state 'FAILED'` on OpenSearch upgrade, domain unchanged | `check-only` again; fresh `atlantis plan` then apply once at a quiet time; if it repeats, console "View details" code (skill `eis-opensearch-engine-upgrade`) |
| pre-push `exceeded 100s` | run `ci-local-scratch.sh`, give the user the exact `git -C <wt> push` |
| Atlantis plan has extra changes/destroys | stop, tag MR-caused vs carried (CLAUDE.md rule 4), do not hand off apply. After a rebase, a `for_each`-wide attribute also hits entries other MRs added (COEXT-110321: expected 2 distributions, plan showed 4 incl. the `.pt` portals; fixed with `contains([...], each.key) ? x : null`) |
| MR `pre-commit` CI job red with `early EOF` / `SSL_read: unexpected eof` on a module `git clone` | transient runner network: `glab api -X POST projects/<id>/jobs/<job>/retry`, watch the NEW job id; only dig in if it fails twice |
| own Monitor/`glab api` poll loop times out silent while the event already happened | do not hand-roll it: use `gate-watch.sh mr-note <repo> <iid> 'Ran Plan' <since-utc>`. The hand-rolled loop piped `echo "$body"` into python under zsh (echo expands `\\n` in JSON strings -> invalid JSON) with errors swallowed by `2>/dev/null`, so a 2-minute plan was missed twice (10-min timeouts). Check the MR notes directly before re-arming |
| SSO expired | ask user for `aws sso login --profile <p>` (only thing the loop cannot do) |
| watcher timeout | report state with one command, do not poll in a tight loop; a 4h `gate-watch.sh` cap expires overnight: re-arm with `GATE_MAX=2160` and chain the verifier (`gate-watch.sh ... && verify.sh`) so it only fires after the gate |
| user marks the MR Draft / says "risky" | stop: comment the gate out of the gate sheet, set state-file `next action: WAIT for user decision`, offer minimal-scope / staged / skip options; never undraft or merge |

## Defaults instead of questions
If a sensible default exists, take it and write `Assumed: X` in the reply and state file. Ask only if the answer changes cost, customer impact, scope or is irreversible. Questions this removes: scope/order, window (use `iac-apply-disruption-check` + owner approval pattern), branch/MR naming, which profile.

## Autonomous run in its own session (ref COINT-21963, 2026-12-16)
User asks "run it end to end, ask only at the start": write `~/.claude/change-runs/<KEY>.prompt.md` (read-first list, **Pre-answered** block with every upfront answer, fixed human gates G1 `reviewed` / G2 apply / G3 merge gate / G4 cost, phases, delegation, done = RESULT.md + VERDICT + evaluator), then `start_session` "user_asked" with a one-line brief pointing at the file. Parent relays session notes in 1-2 lines and forwards user answers with SendMessage.
Lessons from the first run:
- Preflight per write profile with a real call on the real target (`eks describe-cluster`, kube context), not `sts`: `vndt-write` had no EKS access, so a mid-run question followed. Check every SSO profile the run touches (pref-dev / hub expired mid-run) and the cost ticket key live.
- Scope can change mid-run (owner parked lower-impact MRs): forward the decision as a numbered list (verify X, park Y untouched, cancel Z, mark AC NOT MET with links, stop anything touching W).
- Human gates are where it stalls: after two watcher timeouts the run writes `next action: WAIT <gate>` and ends. Tell the user the exact resume order in one list.
- Parent can unblock with facts it finds (01's per-cluster chart override pattern, cost ticket key) — send them as hints, never as approvals.

## Answers
User asks yes/no -> first word is Yes or No, then one line why, with evidence.
