---
name: mr-bot-feedback-loop
description: Use after EVERY push to a GitLab MR branch, MR open, or rebase, in any repo where PR-Agent posts. Covers waiting for the "PR Reviewer Guide" and "PR Code Suggestions" notes (and Atlantis where atlantis.yaml exists), reading them in full, and then fixing each item or answering it with evidence. Also use when the user says "check the PR-Agent comments", "read the reviewer guide / code suggestions", "address bot feedback".
---

# MR bot feedback loop (PR-Agent + Atlantis)

User rule (2026-10-19, global): a push is not finished until PR-Agent's **PR Reviewer Guide** and **PR Code Suggestions** for the current head SHA have been read and every item is either **fixed** or **answered with evidence**. Atlantis plan notes are handled the same way where the repo has `atlantis.yaml`.

## 0. Automatic (iac harness, since 2026-10-19)
Hook `harness/iac/hooks/push-feedback.sh` starts the step-1 watcher by itself on every agent `git push`, every
user `!` push (UserPromptSubmit `<bash-input>`), and every MR create. It returns the log + dump paths as context.
The Stop hook blocks once per watcher result that is not all-pass until `touch <record>.ack` (do steps 2-4 first).
Records: `.claude/state/push-fb/<session8>/`. Escape: `HARNESS_SKIP_PUSHFB=1`. Manual step 1 stays the fallback
(outside the iac harness, or when the context says "no open MR yet").

## 1. Wait (background, after the push lands)
```bash
python3 ~/.claude/scripts/mr-feedback.py watch --repo <repo-or-worktree> --iid <IID> --key <TICKET> \
  --sources atlantis,pr-agent,pr-agent-improve --timeout-min 20 --dump <scratchpad>/fb-<IID>
```
- Run with `run_in_background`; do other work, then read the result.
- **Stops by itself:** no bot note within `--idle-min` (default 5) of the head SHA -> `RESULT: IDLE` (bot down / not onboarded). PR-Agent normally answers in ~1 min. Once any source answers, `--timeout-min` caps the wait (slow Atlantis plans).
- **Waiting on the hook's log:** match `^RESULT:` (ANSWERED|IDLE|TIMED_OUT|CLOSED|BLOCKED), nothing else. 2026-11-03 !586: a loop grepping `ALL_PASS|DONE` never matched the success output and hung 7 min after the bot had answered in 1.
- It binds feedback to the **current head SHA** (versions API), so notes from before the push don't count. It trusts only the bot authors `project_<pid>_bot_*`, `group_1711_bot_*` (iac group-token bot, the one posting on every repo since 2026-11-04; override ids with `$PRAGENT_GROUPS`) and `pnt_terraform_build`.
- Drop `atlantis` from `--sources` when there is no `atlantis.yaml` (the script does this itself).
- **Repo without PR-Agent:** if no recent MR in the project has a `project_<pid>_bot_*` note, the watch would only time out. Pass `--sources atlantis` (or skip) and say "PR-Agent not onboarded" in the hand-back. Onboarding is skill `pr-agent-repo-onboarding`, a separate ask.
- `TIMED_OUT` = no feedback. Say so; never report "bot happy" without notes.
- The hook-started watcher does not check onboarding. In a repo without PR-Agent it waits the full timeout, then ends `TIMED_OUT ... missing=pr-agent,pr-agent-improve` (pto-tooling 1642, 2026-11-03). That is expected. Report "PR-Agent not onboarded, 0 items", give the Atlantis result, and ack the record.

## 2. Read in full
Read every dumped file (`<src>-<note>.md`). For the Reviewer Guide, also read "Requires further human verification" and the ticket-compliance list, not just the headline.

## 3. Triage each item
| Verdict | When | Action |
|---|---|---|
| **fix** | correct and in scope | edit, re-verify (render/plan/tests), commit, push, back to step 1 (new SHA) |
| **reject** | wrong, or would break something | reply on the MR with **evidence** (render output, plan line, doc link): one short note per item |
| **verify** | a "human verification" ask the agent can check live | check it read-only, then reply with the evidence |
| **human** | needs the user's decision, out of scope, or touches security posture | list it in the hand-back; no change |

- Evidence beats opinion: a suggestion that contradicts a render or plan you produced is rejected **with that output**. Example: PR-Agent called `limits.cpu: null` invalid on argocd !506. In Helm, `null` deletes the inherited key, the render showed no CPU limit, and removing the line would re-enable the chart default `800m`, so it was rejected with the render.
- Repair cap: 2 fix rounds per MR (the script tracks it). After that, hand the open items to the user.
- Scope rule still applies: no unrelated fixes because a bot suggested them.

## 4. Replies
- Allowed (user 2026-10-19): post reply notes on **your own MR** answering bot items. Caveman-full style, one note per item, evidence quoted.
- Run the claim before you post a rejection. 2026-12-23, account-vending !14: I answered "a missing Copier value fails the render" from memory; it renders empty with exit 0, and the note had to be corrected in public.
- Never: resolve discussions, approve, merge, apply via Atlantis, or edit the bot's notes.

## 5. Hand-back table (always)
`| Source | Item | Verdict | Evidence / commit |` plus the line `PR-Agent: <n> items, <fixed> fixed, <rejected> rejected, <human> for you` and the head SHA the notes belong to.

## Gotchas seen (2026-10-19/20)
- PR-Agent ticket compliance overclaims: on argocd !527 it said "Fully compliant" incl. "components/ MR second" + "cutover plan" that were NOT done. Never forward its verdict as sign-off; post a correction note naming what is not done and where the doc says so.
- PR-Agent bash false positive (pto-reference/ansible !13, 2026-11-24, importance 8): it claimed unquoted `${3:+-d "$3"}` word-splits a JSON body. Wrong: quotes inside `${var:+word}` are honored. Reject with a 1-line test (`f(){ printf 'argc=%s\n' "$#"; }; g(){ f -X "$1" ${3:+-d "$3"} url; }; g POST /p '{"a":"x y"}'` -> argc=5), run on `/bin/bash` 3.2 and brew bash. The script then ran fine live.
- No pipeline is not a failure in repos whose `workflow:` rules use `changes:` (argocd/argocd skips docs-only MRs): check `merge_requests/<iid>/pipelines` = [] + `detailed_merge_status: mergeable`, say so on the MR, and do not wait for one (a poll loop will just time out).

## Gotchas seen (2026-12-07)
- No `PUSH DETECTED` line after a push = no watcher: run step 1 by hand; wait on the printed log path, match its `sha=`.
- PR-Agent bash claim wrong (clusters !24): `echo "$(failing_cmd)"` does NOT abort under `set -e`; `x="$(failing_cmd)"` does. Test in one line before fixing.
- eis-self-argocd (2026-12-07): PR-Agent ran twice per MR open (two Reviewer Guides, two Code Suggestions, two cost Ask notes) and rewrapped the description. The watcher dumps one run only. The other run can hold the only finding: list all bot notes via `merge_requests/<iid>/notes` and read each.
- Two `glab mr create` in one Bash call: the hook starts a watcher for the last MR only. Start the other by hand (`mr-feedback.py watch --iid <N>`).
- Watcher line `pr-agent=stale` right after MR create can still mean notes on the current head: compare note `created_at` with the push time before calling it stale.
- COEXT-114795 (2026-12-18): `glab mr create -R <repo>` run from a non-repo cwd: the hook tied the push to the cwd repo, so no watcher started for 4 MRs. After `-R` creates, start `mr-feedback.py watch --repo <worktree> --iid N` yourself.
