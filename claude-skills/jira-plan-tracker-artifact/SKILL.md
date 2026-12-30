---
name: jira-plan-tracker-artifact
description: Use when Ebrahim asks to plan a Jira task as trackable points - "we need to plan this task KEY", "plan KEY in points", "plan as an artifact so we can track it", "tracker for KEY", "work plan with checkboxes", "break KEY into points" - and when he later says "update the plan", "tick 2.3", "mark 3.1 done", "what is left on KEY", "add a point", "drop phase 4" about a plan page that already exists.
---

# Jira plan tracker artifact

One Jira ticket -> one claude.ai artifact page: numbered points grouped by phase, a checkbox on every point, owner, expected evidence, status, AC table, decisions, risks, gates.

**Core rule: the published page is the record.** The plan is data (`plan.json`), the page is built from it by `build.js`, and a tick in the browser makes the page republish itself with the new state inside. So the live page can be newer than any local file: `read_artifact` before every change.

Files in this skill: `template.html` (page: CSS + renderer + sample data), `build.js` (plan.json -> index.html, validates), `export.js` (md + pdf + Jira comment text), `jira-push.sh` (user-run: attach + comment), `selftest.js`.

## New plan

1. **Facts first** (one Haiku reader, read-only). Ticket: `GET /issue/KEY?fields=summary,status,description,comment,issuelinks,subtasks,parent,updated` to a file (skill `eis-jira-rest-ops`; AC live in the description, not in a field). Also the parent ticket, the memory note for KEY, and local folders `docs/KEY/` and `~/.claude/change-runs/jira-routine/KEY/`. Jira unreachable -> ask for the ticket text; never invent an AC.
2. **Write `docs/KEY/plan.json`** (under the session's working folder) in the schema below, following the point rules.
3. **Build:** `node ~/.claude/skills/jira-plan-tracker-artifact/build.js docs/KEY/plan.json docs/KEY/index.html`. It refuses duplicate ids, unknown statuses, AC points that do not exist, and an AC with no point and no manual status.
4. **Publish** `docs/KEY/index.html` with `publish_files`, title `KEY <short> plan`, icon `checklist`. Then `declare_capabilities` on the new slug with `capabilities: {"artifact": {}}` (deferred tool: load it with ToolSearch). Without the declaration the checkboxes move but nothing is saved; the page says so.
5. **Export + Jira files** (section below), right after the publish.
6. **Hand back:** the link, the counts, the DECIDE points that wait on the user, the point you start on, and the two push lines. The page starts private; the user shares it.

## Export md + pdf, push to Jira

Claude never writes to Jira (hard rule, guard R12). Claude makes the files; the user runs the push.

1. `node ~/.claude/skills/jira-plan-tracker-artifact/export.js docs/KEY/plan.json <artifact-url>` writes, next to `plan.json`: `KEY-plan.md`, `KEY-plan.pdf` (headless Chrome on `index.html`; it checks the rendered text is in the PDF), `jira-comment.txt` (Jira wiki: status line, tracker link, attached files, AC covered, decisions waiting, next point). It strips `?sk=...` from the URL.
2. Read `jira-comment.txt`. Reword only if the facts need it (skill `eramadan-voice`); keep it under 8 lines.
3. Hand the user these two lines, each in its own `bash` block (absolute paths, one line each, so the Run button works):
   - `bash ~/.claude/skills/jira-plan-tracker-artifact/jira-push.sh KEY /abs/path/docs/KEY --dry-run`
   - `bash ~/.claude/skills/jira-plan-tracker-artifact/jira-push.sh KEY /abs/path/docs/KEY`
4. After the user says it ran: GET `issue/KEY?fields=attachment,comment` to a file and check both filenames and the comment are there before saying "posted".

`jira-push.sh` facts: attaches the md and the pdf (skips a filename already on the ticket), posts the comment once (marker `docs/KEY/.jira-comment-posted` holds the comment id), refuses a file that contains `sk=`, stops at the first failed call. Exit text `VPN down` = 302 to SSO, not a bad token.

Later export of a changed plan: the live page may hold newer ticks, so first copy `plan-data` from `read_artifact` into `plan.json` and run `build.js`. Jira keeps the old attachment under the same name: the user deletes it on the ticket first, and deletes the marker file only if a new comment is wanted.

A Bash command that names `jira-comment.txt` can be denied by R12: read the file with the Read tool.

## Updating an existing plan

1. `read_artifact` (slug or link). The `plan-data` block there is the truth, ticks included.
2. Small change (status, evidence, one new point): `edit_version` with `base_version` from step 1. Each row is one line of JSON, so `old_text` = that whole line. Pass `shared_live` when `read` is not `owner`. Also bump `"updated"`.
3. Restructure (new phase, many rows): copy the `plan-data` block from step 1 into `docs/KEY/plan.json`, edit, build, republish with `slug` + `base_version`.
4. Conflict on publish = the user ticked meanwhile. Read again, redo the edit on the new state.
5. No local `plan.json` (page restructured in an earlier session): do not rebuild one. `edit_version` straight on the live page; `old_text` may be a unique part of a row from `"out":"` to the closing `}` (rows with the same placeholder `out` need the status and owner in the anchor). Many rows in one call is fine (40 edits, COINT-21943 12-14). Each later call takes the `version` the previous one returned.
6. User drops a whole phase: every row `DROPPED` with `out: "Dropped <date> (your decision)"` plus what stays undone; the AC keeps its `points` and gets `status: "DROPPED"` + `note`; matching decision row and `notInScope` updated in the same call.

Never edit `index.html` by hand and never rebuild from an old local `plan.json`: both erase ticks.

## Restructuring a ticket (split, rename, new scope) — verified COINT-21943, 2026-12-11

1. **Read the live tracker first, all parts** (`read_artifact` with `offset`/`limit`), before drafting anything from the Jira text or a local md. The tracker holds decided D-rows and statuses newer than both. Carry them into the new `plan.json`.
2. **Legacy pages** (published before the `plan-data` block): rows sit in a JS `const PHASES = [[id, point, out, owner, status], ...]` array, ticks are NOT saved (no `artifact` capability), statuses are whatever the array says. Copy statuses from the array; nothing else to lose.
3. Keep old point ids. A point that moved or is no longer needed stays with status `DROPPED` and `out: "Moved to 2.1"`. A new phase may insert before `Close`; renumbering `Close` is acceptable, state it.
4. Build, then republish over the same slug: `publish_files` with `slug`, `base_version` (from `get_artifact`), `shared_live` = its `read` value (`org`), then `declare_capabilities` `{"artifact": {}}` with the new `base_version` and the same `shared_live`. Old link keeps working.
5. New tickets from a split: new artifacts via `publish_files` (private), then `declare_capabilities` each. Link them in the Jira description (user shares them).
6. A restructure can pass 40 points once dropped rows and carried progress count (53 at COINT-21943). Say so, offer a split, do not trim carried history.

## Point rules

| Rule | Detail |
|---|---|
| Phases | `Phase 0. Discovery (read-only)` first, `Phase N. Close` last (evidence table, Jira drafts, user posts and closes). Middle phases name the AC they prove: `Phase 3. Hand-over on the test cluster (AC2)` |
| Ids | `<phase>.<n>`. Never renumber or reuse. A point that is no longer needed stays, status `DROPPED` |
| One point | One action with one checkable output. "and" joining two outputs = two points |
| `out` | The evidence expected (command output, MR link, file path). When done, replace it with the real evidence |
| `owner` | `Claude`, `You`, or a named person. Apply, merge, approve, post, decide, pick a window = `You` |
| Decisions | A choice the user must make = a `DECIDE` point plus a row in `decisions` with one recommendation and the points it blocks |
| AC | Every AC from the ticket is a row, text as the ticket has it. `points` = every point that must be DONE for the AC to hold (its status is computed from them). No point -> `status: "DROPPED"` with a `note` saying who decided and when (the user said it = "your decision") |
| Project rules | A rule in the repo's `CLAUDE.md` or its skill routing that adds a step (playground first, cost approval, disruption tag, local CI) becomes a point in the phase it gates |
| Risks | Each ends with the points that check it. Not checked live -> say "not verified" |
| Gates | From the repo's `CLAUDE.md` (review gate, CI, approval, cost, disruption, who applies, who posts) |
| Size | 15 to 40 points. More = split the ticket into sub-tasks first |

## Status

| Status | Meaning | Set by |
|---|---|---|
| `TODO` | not started | default; user unticks |
| `DOING` | in work now | Claude |
| `DONE` | finished | user ticks the box (date recorded in `doneOn`); Claude only with evidence written into `out` |
| `BLOCKED` | waits on something named in `out` | Claude |
| `DECIDE` | waits on the user's decision | Claude; user ticks when decided |
| `DROPPED` | out of scope, box disabled | Claude, after the user says so |

AC status is computed from its points (all done = DONE, some = DOING). Do not set it by hand except `DROPPED`.

## Schema (`plan.json`)

```json
{
  "key": "COINT-21943",
  "short": "Istio by Terraform",
  "title": "COINT-21943: Istio by Terraform, argocd namespace in the mesh",
  "jiraUrl": "https://jira.eisgroup.com/browse/COINT-21943",
  "sub": "Sub-task of COINT-21561. Status In Progress. Plan written 2026-12-10. Test cluster `aws0vndtdeveks01`.",
  "search": "Work plan and tracker for one Jira ticket. Numbered points grouped by phase, each with a checkbox, owner, expected evidence and status. Also lists acceptance criteria, open decisions, risks and gates. A checklist style project tracker.",
  "updated": "2026-12-10",
  "ac": [
    {"id": "AC1", "text": "Module home decided and reviewed", "points": ["1.1", "1.2", "1.3"], "status": "", "note": ""},
    {"id": "AC4", "text": "mTLS STRICT on `argocd`", "points": [], "status": "DROPPED", "note": "12-10, not required (your decision)"}
  ],
  "phases": [
    {"name": "Phase 0. Discovery (read-only)", "rows": [
      {"id": "0.1", "point": "Live state on `aws0vndtdeveks01`: Istio version, namespaces, owning Argo CD apps", "out": "Table with command output", "owner": "Claude", "status": "TODO", "doneOn": ""}
    ]},
    {"name": "Phase 1. Module home (AC1)", "rows": [
      {"id": "1.2", "point": "You pick the module home (D1)", "out": "Decision recorded here", "owner": "You", "status": "DECIDE", "doneOn": ""}
    ]}
  ],
  "decisions": [
    {"id": "D1", "text": "Module home", "rec": "New module `eis-istio`. Own version, no coupling to `eis-self-argocd` releases.", "blocks": "1.x, 2.x"}
  ],
  "risks": ["Jobs with sidecars never finish. Not verified. Points 0.5, 4.2."],
  "gates": ["Your review sheet answered `reviewed` before the MR is opened for others."],
  "notInScope": "ambient mode, CAA upper rollout",
  "diagrams": [{"title": "Target flow", "svg": "flow.svg", "caption": "One sentence: what the picture shows"}]
}
```

`diagrams` (optional, shown above the AC table, kept on every tick): `svg` = a file next to `plan.json`, which `build.js` inlines, or the markup itself. Hand-drawn inline SVG only: `viewBox`, `currentColor` strokes and text, labelled arrows, `role="img"` + `aria-label`; no script, style, foreignObject, image or outside links (refused). Rules: claude-artifacts `guide` topic `diagrams`. Render the page and look at it before publish. Pages published before 2026-12-29 have no slot: rebuild from the live `plan-data` with this `build.js`.

Backticks in any text render as code. `search` is public to every viewer: keep it generic, no names or account ids. `decisions`, `risks`, `gates`, `notInScope` may be empty; the section is then left out.

## Common mistakes

| Mistake | Instead |
|---|---|
| Checkbox state in `localStorage` | It stays in one browser and Claude cannot read it. Use the template: it saves through the `artifact` capability |
| Republish without `read_artifact` first | The user's ticks are lost. Always read, then edit on that version |
| Marking a point `DONE` because the command exited 0 | Evidence in `out` first (live output, MR link) |
| Renumbering after a point is dropped | Keep the id, status `DROPPED` |
| Tracker link with `?sk=...` pasted in Jira | Strip the share key |
| Writing the page from scratch | Fill `plan.json`, run `build.js` |
| Planning around an AC without checking it can work on the target (COINT-21943: "by Terraform via Atlantis" on a private cluster Atlantis cannot reach) | Fact-sheet brief also reads the consumer stack file header + greps memory for the target cluster; a broken premise becomes a decision row before the first publish |
| Republish fails 422 after the user shared the page | `read` changed to `org`: pass `shared_live: "org"` |

## Related

- Rewriting the Jira description with the plan (AC table + phases): skill `eis-jira-rest-ops`, section "Plan artifact -> ticket", steps 5-6.
- Working the points after the plan is agreed: `jira-ticket-session`, `iac-change-loop`.
- Check: `node ~/.claude/skills/jira-plan-tracker-artifact/selftest.js`.

## Plan from a meeting, no ticket yet (verified 2026-12-21, COINT-21966)
- Start with a placeholder key (`ACCVEND-1221`), `jiraUrl: ""`, point 0.4 "Create the Jira ticket" as DECIDE. Build + publish as usual; build.js accepts the empty URL.
- **export.js PDF check fails** ("PDF does not show the rendered plan") when the rendered page does not contain the key text (title without the key). The md is still written. Render the PDF directly: headless Chrome `--headless=new --no-pdf-header-footer --virtual-time-budget=5000 --print-to-pdf=<abs>.pdf file://<abs>/index.html`, then `pdftotext ... | grep -c "Phase 0"`. Or put the key in `title`.
- Ticket create = user-run `create-ticket.sh` next to the plan: `jira-create-issue.py --summary .. --body description.wiki --copy-from COINT-21561 --label ..` (marker `description.wiki.created_key`), then `jira-attach-once.sh KEY` plan pdf/md + meeting summary + transcript, then POST `/issueLink` type `Related` with a `.link-done` marker. Pass `"$@"` so `--dry-run` works; I run the dry run (GET only), user runs the real one. First run clean (COINT-21966).
- Afterwards: GET `issue/KEY?fields=summary,status,assignee,labels,attachment,issuelinks` read-back, then `edit_version` point 0.4 -> DONE with the key as evidence.
- Do not @mention people whose Jira username you have not looked up: plain name in the description.
- **New scope after the ticket exists** (verified 2026-12-21, COINT-21966 access check): (1) live tracker first: `edit_version` new phase/goal/decision + key/jiraUrl; (2) sync local `plan.json` with a small python patch, `build.js`, PDF with Chrome under a NEW name (`KEY-plan-v2.pdf`): Jira keeps same-name attachments, so new names, old ones stay; (3) diagram v2 (see Lucid skill); (4) `description-v2.wiki` + user-run `update-ticket.sh`: PUT description (expect 204, `jq -Rs '{fields:{description:.}}' | curl --data @-`), `jira-attach-once.sh` the v2 files, POST comment once (201, `.comment-*-done` marker), `--dry-run` = GET + jq payload check. Re-run proven idempotent. Read back GET `fields=description,attachment,comment`.
- R12 blocks every Bash command whose text names the comment file (append, dry-run, even notes in a heredoc): edit it with Edit/Write, user runs the dry-run.
