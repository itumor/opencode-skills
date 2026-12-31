---
name: eis-jira-rest-ops
description: Use when transitioning, logging or editing worklog time, commenting on, or attaching files to issues on the self-hosted Jira Data Center at jira.eisgroup.com (GENESIS/COINT/etc). The cloud Atlassian MCP cannot reach this on-prem instance — drive the REST API v2 directly with the JIRA_TOKEN bearer PAT. ALSO use when asked "can we close KEY?" / "is this ticket done?" — read-only closure audit (linked MRs merged vs closed-unmerged, goal met in live data, unfiled follow-ups already fixed upstream, worklog blockers) ending in a verdict + paste-ready comment.
---

# EIS Jira (Data Center) REST ops

## Overview
`jira.eisgroup.com` is **self-hosted Jira Data Center**, NOT Atlassian Cloud. The `plugin:atlassian` MCP (mcp.atlassian.com) only talks to cloud → it cannot touch this instance. Use REST API v2 + a Personal Access Token.

**Auth:** env var `JIRA_TOKEN` is a Jira DC PAT. Send `Authorization: Bearer $JIRA_TOKEN`. Verified working. Base: `https://jira.eisgroup.com/rest/api/2`.

## Quick reference

| Action | Call |
|--------|------|
| Read issue | `GET /issue/{KEY}?fields=summary,status,assignee,timetracking,worklog` |
| List transitions | `GET /issue/{KEY}/transitions` → returns ids + target status names |
| Transition | `POST /issue/{KEY}/transitions` body `{"transition":{"id":"<id>"}}` → 204 |
| Add comment | `POST /issue/{KEY}/comment` body `{"body":"...wiki markup..."}` → 201 |
| Log time | `POST /issue/{KEY}/worklog` body `{"timeSpent":"8h","started":"<ts>","comment":"..."}` → 201 |
| Edit a worklog | `PUT /issue/{KEY}/worklog/{worklogId}` body `{"timeSpent":"3h"}` → 200 |
| Get worklog ids | `GET /issue/{KEY}/worklog` → each `worklogs[].id` |
| Delete a worklog | `DELETE /issue/{KEY}/worklog/{worklogId}` → 204 |
| Find own worklogs by date | `GET /search?jql=worklogAuthor = currentUser() AND worklogDate >= 2026-06-06 AND worklogDate <= 2026-06-08` → issues; then GET each issue's worklog list and filter `author.name` |
| All issues I commented on | `GET /search?jql=issueFunction in commented("by eramadan")` (ScriptRunner, verified 2026-11-06); then `/issue/KEY/comment`, filter `author.name` |
| Attach file | `POST /issue/{KEY}/attachments` multipart, header `X-Atlassian-Token: no-check`, field `file` → 200 |
| Attach file once (replay-safe) | `~/.claude/scripts/jira-attach-once.sh KEY file...` skips names already attached; attach BEFORE the comment that links `[^name]` |
| Replace a changed attachment | attach-once skips a same-name file, so: GET `?fields=attachment`, upload new, `DELETE /attachment/{id}` the old ids (204, no restore), re-list. 2026-12-09 COINT-21579: a hand-rolled attach loop run twice + 2 UI uploads left 8 duplicates (Jira names repeats `-1.pdf`, `-2.pdf`); use attach-once, never a fresh loop |
| **Total effort on an epic/story** | `GET /issue/{KEY}?fields=timespent,aggregatetimespent` — `timespent` = that issue only; **`aggregatetimespent` = issue + all sub-tasks** (the number you want when quoting a whole workstream) |
| **Who burned the hours** | `GET /search?jql=parent={KEY} AND timespent>0 ORDER BY timespent DESC&fields=summary,timespent,status` — splits OUR hours from other teams' sub-task hours |

### Recipe — "what did this project actually cost?" (verified 2026-08, axajp)
Turn a finished workstream into defensible effort numbers instead of guesses:
1. `aggregatetimespent` on the master → all-parties total; `timespent` → your own hours. The delta is other teams.
2. `GET /issue/{KEY}/worklog` → `worklogs[].started` gives the **real calendar span** (first→last log) and the **count of days actually touched** — usually far fewer than the span, which is the honest "elapsed vs hands-on" story.
3. Per-day rollup: group `timeSpentSeconds` by `started[:10]`.
4. **Always compare against any written estimate.** On axajp the estimate said 14.5–24 WD, the worklogs said 9.6 WD — a **~2× gap**, because waits/context-switching/debug churn go unlogged. Report both bases and say which is which; never quote one as if it were the other. Full numbers: memory `onesuite_onboarding_cost_evidence`.

### Recipe — "can we close KEY?" (verified 2026-09-28, GENESIS-429530/429534/432150)
Read-only audit; the user transitions and comments. Never trust the ticket's own checklist or a skill/memory's "shipped" claim.
1. **Read** the issue with `~/.claude/scripts/jira-read.py KEY` (or `GET /issue/KEY`). Bot comments from `eis_acc_jira` name every linked MR and branch, so treat them as the MR inventory.
2. **Every linked MR: merged, open, or closed-unmerged?** `glab api projects/<path>/merge_requests/<iid>` → `state`, `merged_at`, `detailed_merge_status`. `closed` ≠ `merged`: GENESIS-429534's main MR !12 was closed unmerged, even though a skill described it as "V2.2.0 shipped". Prove the commits landed with `git merge-base --is-ancestor <sha> origin/main`, `git log origin/main --grep=KEY`, and `git ls-remote --tags` for any claimed release.
3. **Goal met in live data, not in MR count.** Example: for pipeline-performance tickets, compare the last N green main pipeline `duration` values with the ticket's stated baseline.
4. **Leftovers:** open MRs with the key in the title or branch (still open, has conflicts, superseded, stale), plus `(x)` / "not filed" follow-ups in the description. Before drafting a ticket for a follow-up, **check whether the owner already fixed it upstream**. The Nexus SSRF "follow-up" on 432150 had already been fixed in cv-devops `docker_compose_nexus` v2.0.0; the real gap was our stale template pin.
5. **Closure blockers:** recent worklogs on the ticket (`?expand=changelog` → `WorklogId` entries), because closing stops time-booking there. Also untracked local files in the related repo, and anything parked pending approval.
6. **Output:** a verdict (yes / not yet / yes-after-X), an evidence table, and a paste-ready closing comment in caveman-full style. Don't create the follow-up tickets or transition: the harness R12 hook denies Jira writes, so hand back ticket text (project, type, components, assignee, Related link, summary, description).

### Recipe — "write the acceptance criteria and check what is done" for a ticket tree (verified 2026-11-17, COINT-21561 + 6 sub-tasks)
1. One read-only subagent per ticket, all in one message. Brief: KEY, how to read (`jira-read.py`, `glab api` to file, `git -C <literal path>` after `git fetch`, read `origin/main` with `git show`), the author's closure report as a CLAIM to re-verify, the decision that supersedes old text, output files per key (`<KEY>-audit.md` AC table criterion|status|evidence + `<KEY>-description.txt` full replacement in wiki markup), "FINAL REPLY <300 words".
2. Status words: DONE / PARTIAL / MISSING / OBSOLETE (with the replacement criterion) / BLOCKED. Separate implemented / reviewed (second person approved) / merged / deployed / verified. Old ticket AC without an AC section: derive them from the plan.
3. Description text goes to Jira only via a script the USER runs (`! bash apply-descriptions.sh`; R12 denies Jira writes, no escape): `GET /myself` 200 pre-flight, back up each old description once (`jq -r .fields.description`), `jq -n --rawfile d FILE '{fields:{description:$d}}'`, `PUT /issue/KEY` -> 204 (works on COINT), read back, `done/KEY` marker so a re-run skips. Read-back via `jq -r` adds one trailing newline: compare newline-normalised or you get a false "differs" WARN on every ticket. Exact fix: read back with `jq -j` (no added newline; Jira keeps the file's own trailing newline). Hit again 2026-12-10 on COINT-21943 because the script was written without opening this skill: load this skill BEFORE writing any Jira update script.
4. `jira-read.py` truncates the description at 3000 chars: use a GET-only helper for the full text. Agents cannot verify live state without an AWS profile/kube context for the account: tell them to say what they did not verify. Replacing a description drops old text: keep the attachments, keep the backups.

### Recipe — bulk "which of my tickets can we close?" (verified 2026-09-28, 12 tickets)
Use when the user pastes their "Assigned to Me" list.
1. Fetch every key to a scratchpad file: `GET /issue/KEY?fields=summary,status,description,comment,issuelinks,subtasks,updated,resolution`. The description holds the acceptance criteria, and the last human comment usually names the blocker.
2. Group the tickets by account or env (CAA upper, NNLJ, ArgoCD/GitLab-only, eis-iac…). Give each group of 2–3 tickets to one background `iac-live-verifier`, all launched in one message. The prompt passes the scratch JSON path, the repo, the profile/region, the claimed resource IDs, and asks for `CLOSE / CLOSE-AFTER-X / KEEP-OPEN` + command + raw output. 5 agents took ~7–17 min.
3. **Before the final table, re-read MEMORY.md and today's `.remember`.** Live checks are point-in-time, and parallel sessions keep shipping. COEXT-110411 was checked at 08:13Z ("not started"), but its MR !19 was applied by another session at 10:19Z.
4. **Spot-check every "zero" / "not found" verdict yourself.** Verifiers have produced false negatives:
   - WAF on CloudFront: the metrics live in **us-east-1** with dims `WebACL` + `Rule` only, with **no `Region` dim**. A rule that never matched has **no metric series at all**. Run `list-metrics` first. The "0 traffic" claim on COEXT-110269 was wrong: there were 38 dxp and 263 portal allowed requests over 7d, just 0 SQLi matches.
   - `InvalidInstanceID.NotFound` ≠ never built. The CyberArk VMs cited on COEXT-108243 were rebuilt under a *different* ticket (COEXT-109100, MR !132, ADR `upper-fleet-naming-and-cyberark-placement.md`). Grep the ADRs and `git log --grep` by hostname.
5. Look for **MRs applied through Atlantis but closed unmerged**. The ticket looks done, but main disagrees with live, and the next plan reverts it (pto-reference !42, GENESIS-427822). Flag it as a separate finding.
6. Ticket titles lie about env (CAA "prod" = pre-prod under epic 105820). Check the epic map before judging scope.

### Recipe — "easy tickets from the team backlog" (verified 2026-12-30: 68 open, 4 closed the same day)
1. Pull the queue: `assignee = devops-observability-containers-support AND resolution = Unresolved AND statusCategory != Done`, saved to a file. Filter by the user's scope first (memory `grafana-observascope-tickets-go-to-vasil`) and read `team-backlog-triage-*` notes, so nothing is scanned or offered twice.
2. Signals that a ticket is reply-only: `reporter.active == false`; last comment is ours and unanswered for weeks; a newer ticket already delivers it; the system it names is decommissioned; the thing it asks for already exists.
3. Prove the signal live (cluster, cert, URL, AWS) before offering it. Read ALL comments: an earlier one often holds the real question (COEXT-102596: URL did not match the customer).
4. Offer one ticket at a time with a paste-ready draft and the exact status clicks from `GET /transitions`. The user posts; GET the ticket afterwards. "Posted" is not "resolved" (COEXT-92427 sat in clarification after the comment).
5. From "In Clarification" there is no Resolve button: move back to Open first ("Clarify to Open" on COEXT-92427), then Resolve.
6. Cause not proven? The draft says what was seen, "my guess, not confirmed", and asks the owner to check. No instruction to delete anything.

## Gotchas
- **User lookup by a first name fails (verified 2026-11-19):** `GET /rest/api/2/user/search?username=valdi` returned an empty list for a known CAA contact, while the full surname form may match. Before drafting a reply to someone, get their exact Jira username (ask, or check the ticket's watchers/comments and copy the `name` field from a comment `author`). Don't guess from a display name.
- **Harness R12 false positive: `curl -G --data-urlencode` on a Jira GET is DENIED** (2026-09-28). The guard reads `--data*` as a write. Pre-encode the JQL instead: `Q=$(python3 -c "import urllib.parse;print(urllib.parse.quote('<jql>'))")`, then `curl ... "$BASE/search?jql=${Q}&fields=summary,status"`.
- **PRE-FLIGHT: `302 → sso.connect.pingidentity.com` on EVERY REST call means the corp VPN is DOWN, not an expired PAT (verified 2026-08-03).** `jira.eisgroup.com` is public (CNAME `prod-proxy.eisgroup.com`, `63.251.228.69`) but sits behind an **Apache `mod_auth_openidc`** reverse proxy. Off-VPN the proxy bounces the request to Ping SSO *before Jira ever sees the `Authorization: Bearer` header* — so a perfectly valid PAT still 302s. Tells: response headers `Server: Apache` + `Set-Cookie: mod_auth_openidc_state_…` + `Location: https://sso.connect.pingidentity.com/…`. Confirm with a corp-DNS probe: `nslookup sfo-cvdevopsgit01.eqxdev.exigengroup.com` → **NXDOMAIN = VPN down**. Fix = connect OpenVPN Connect (interactive, needs the user); nothing scriptable. Distinguish from the other two auth failures: **401 + XML body** = `JIRA_TOKEN` unset/empty; **401 + JSON** = PAT actually expired/revoked.
- **No literal "In Progress"** in GENESIS workflow. Working state = **"In Development"** (transition name "Clarify to In Development"). Always `GET .../transitions` first — ids/names are workflow-specific, not global.
- **GENESIS close path (verified GENESIS-428897, 2026-06-10):** from "In Clarification" only `Clarify to *` transitions exist — no direct close. Chain: `951` (→ In Development) then `421` ("Close" → Closed). Transition 421 **requires** `resolution` (e.g. `{"name":"Done"}`) AND `customfield_28240` "Primary Client" (option, e.g. `{"value":"Market-driven"}` — copy from the issue's existing field). Discover required fields with `GET .../transitions?expand=transitions.fields` and jq-filter `.fields[]|select(.required)`. NOTE: a different GENESIS resolve path needed `customfield_47242` "Resources Changed" — required fields vary per transition, never assume.
- **GENESIS Closed-as-Fixed needs Story Points (FDE) (verified GENESIS-429532, 2026-06-19):** transition `421` from "In Development" also enforces `customfield_10391` "Story Points (FDE)" (number) — but ONLY a server-side **workflow validator**, not a screen-required field. So `transitions?expand=transitions.fields` reports `customfield_10391 required=false` and you'll get a **400 `"If Resolution is not Cancelled, Won't fix, Duplicate. Story Points (FDE) field is required."`** Set it in the transition `fields` (e.g. `"customfield_10391": 1`) alongside `resolution:{"name":"Fixed"}` + `customfield_28240`. Lesson: the `required` flag misses conditional workflow validators — read the 400 body, it names the field. Full working close payload: `{"transition":{"id":"421"},"fields":{"resolution":{"name":"Fixed"},"customfield_28240":{"value":"Market-driven"},"customfield_10391":1}}` → HTTP 204. (Don't dodge it with `Cancelled`/`Won't Fix` — that misreports a delivered task.)
- **COEXT resolve path (verified COEXT-105505, 2026-07-31)** — different workflow from GENESIS, and much simpler. From **"In Clarification"** the ONLY transitions are `911` Change Priority (self-loop) and **`791` "Clarify" → Reopened**. There is NO direct resolve. Chain: `791` (→ Reopened) → then from Reopened you get `5` **Resolve** (→ Resolved), `4` Start Progress, `861` Get Approval, `711` On Hold, `731` Clarification. Resolve payload needs only the resolution — **no Primary Client / Story Points custom fields** unlike GENESIS: `{"transition":{"id":"5"},"fields":{"resolution":{"name":"Fixed"}}}` → 204. Reassign separately: `PUT /issue/{KEY}/assignee` body `{"name":"<username>"}` → 204. Moral: transition ids and required fields are **per-project workflow** — always `GET .../transitions` after every state change, because the available set changes underneath you.
- **Worklog "started" format:** `YYYY-MM-DDThh:mm:ss.000-0700` (offset, no colon). Missing → 400; **malformed → HTTP 500 with an XML body `Error parsing time: <the bad value>`** (verified 2026-09-04) — the body quotes the string you sent, so read it rather than guessing at the payload.
- **Worklog day = Jira profile TZ, NOT local TZ (verified 2026-06-12):** Jira profile for eramadan renders worklogs in `-0700` (Pacific). Local machine offset is `+0300` — sending `09:00:00.000+0300` lands the worklog on the PREVIOUS day (23:00 -0700). Always send `started` with `-0700` offset and a mid-day hour (e.g. `09:00:00.000-0700`) so timesheet day matches intent. Fix a wrong day with `PUT .../worklog/{id}` body `{"started":"..."}`.
- **`JIRA_TOKEN` not auto-exported in non-interactive shells:** extract from `~/.zshrc` first: `export JIRA_TOKEN=$(grep -o 'JIRA_TOKEN=[^ ]*' ~/.zshrc | head -1 | cut -d= -f2 | tr -d '"' | tr -d "'")`. A 401 with XML body = token missing, not expired.
- **Read-only multi-issue dump:** `~/.claude/scripts/jira-read.py [--brief] KEY...` prints the header, links, description and human comments (bot mention comments skipped). It loads the token from ~/.zshrc and only does GETs.
- **EISHELP issues reject worklogs (verified 2026-09-10):** `POST /issue/EISHELP-*/worklog` → **400 `"you do not have the permission to associate a worklog to this issue." + "Worklog must not be null."`** — no Work-On-Issues permission in the EISHELP (helpdesk) project, regardless of issue state. Fulfilling an EISHELP access request is still billable: log the hour on the **linked delivery ticket** instead — `GET /issue/{EISHELP-KEY}?fields=issuelinks` names it (e.g. EISHELP-113018 → `Dependency` → GENESIS-441751), and reference the EISHELP key in the worklog comment.
- **To change logged time, edit the existing worklog** (`PUT .../worklog/{id}`), don't add a second one. `8h` shows as `1d` in timetracking; `3h` stays `3h`.
- **Attachment** requires `X-Atlassian-Token: no-check` and multipart `file=`. Set filename: `-F "file=@/path;filename=nice-name.md;type=text/markdown"`. Reference it in a comment with `[^nice-name.md]`.
- **Timesheet reconciliation recipe (verified 2026-06-12):** the Salesforce PSA timesheet (Time Entry grid) is fed FROM Jira worklogs by "Integration User" sync — fix hours in Jira, never in PSA. To find which issue holds a misplaced day's hours: JQL `worklogAuthor = currentUser() AND worklogDate = <day>`, then list each candidate issue's worklogs and match `timeSpent` + `started`. PSA "Actual Hours" lags until next sync run. Timesheet target: 8h per working day Mon–Fri, zero on weekends.

- **"Can we close KEY?" = the ticket's AC table, not the plan rows.** GET `fields=description,subtasks,status`, list every AC + "Open items" row with live evidence; for any "reviewed by a second person" AC check `/merge_requests/<iid>/approvals` (merged != approved). Report plan rows and Jira ACs separately; people-gated ACs need a waiver or a move, said explicitly. (COINT-21581 12-09: rows DONE, ACs 6/8/9/10 still open)

## Working examples
```bash
# transition (discover id first)
curl -s -H "Authorization: Bearer $JIRA_TOKEN" "https://jira.eisgroup.com/rest/api/2/issue/GENESIS-427822/transitions"
curl -s -X POST -H "Authorization: Bearer $JIRA_TOKEN" -H "Content-Type: application/json" \
  --data '{"transition":{"id":"951"}}' \
  "https://jira.eisgroup.com/rest/api/2/issue/GENESIS-427822/transitions"

# log 8h today, then later shrink to 3h via PUT
curl -s -X POST -H "Authorization: Bearer $JIRA_TOKEN" -H "Content-Type: application/json" \
  --data '{"timeSpent":"8h","started":"2026-06-08T09:00:00.000+0000"}' \
  "https://jira.eisgroup.com/rest/api/2/issue/GENESIS-427822/worklog"
curl -s -X PUT  -H "Authorization: Bearer $JIRA_TOKEN" -H "Content-Type: application/json" \
  --data '{"timeSpent":"3h"}' \
  "https://jira.eisgroup.com/rest/api/2/issue/GENESIS-427822/worklog/6094657"

# attach a file + comment linking it
curl -s -X POST -H "Authorization: Bearer $JIRA_TOKEN" -H "X-Atlassian-Token: no-check" \
  -F "file=@/path/plan.md;filename=plan.md;type=text/markdown" \
  "https://jira.eisgroup.com/rest/api/2/issue/GENESIS-427822/attachments"
```

## Close with waivers in one user command (COINT-21582, 2026-12-10)
- One `run.sh`: (1) sub-task create script with `created_key` marker (parent, issuetype 5, customfield_18240 {"id":"82411"}, assignee eramadan); (2) a live check decides any uncertain AC row at run time (value -> DONE + evidence, not-found -> WAIVED, other error -> exit, close nothing); (3) sed placeholders fill `description-after.tmpl` / `comment.tmpl`, dry-render first, `grep -c '@'` = 0; (4) GET + save description-before.txt, PUT description (204), marker; (5) `close-2026-12-10/close.sh KEY` (comment 201, transition 2 + resolution 25, idempotent markers, keys as args).
- Transition 2 Close Issue is offered from Open too: GET /transitions, don't assume In Progress first.
- Rewrite a stale AC table against fetched origin/main + GitLab API (approvals per MR), not memory.
- `close.sh` alone fails if the comment file was not rendered by run.sh first (jq "Could not open"): run run.sh.
- Files: `~/.claude/change-runs/jira-routine/COINT-21582/close/`.

## Plan artifact -> ticket (COINT-21943, 2026-12-10)
Ask: "plan in points as an artifact so we can track it", then "attach md and pdf, update the task".
Steps 1-2 are now skill `jira-plan-tracker-artifact` (plan.json + `build.js`, checkbox per point, page saves ticks itself; rows are JSON objects in the `plan-data` block, not a JS array). Steps 3-6 below still apply.
1. Haiku reader: ticket JSON (`?expand=renderedFields`) + parent + memory grep -> fact sheet. AC live in the description, not a field.
2. Tracker page: rows in one JS array (`[id, point, evidence, owner, status]` per phase), AC table mapping AC -> point ids, decisions, risks marked "not verified". Publish with `publish_files`; statuses change by editing the array + republish.
3. md: Haiku script parses the array out of the HTML (no retyping), check row count == array count.
4. pdf: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=5000 --print-to-pdf=OUT "file://.../plan.html"`; check `pdftotext` finds a JS-rendered string, `sips -s format png` page 1 and Read it. Prints light theme, fallback fonts.
5. Description: keep the ticket's own sections verbatim, add "Plan points" column to the AC table, phase table, decisions, risks. Tracker link without the `?sk=` share key.
6. One user-run script (example `iac/docs/COINT-21943/jira-update.sh`): files-exist check, GET before, backup old description once, attach only if filename not already there, PUT description, read back with `jq -j`.

Traps and the short variant (COINT-21944, 2026-12-10):
- **md from `plan.json`:** with the tracker skill the md comes straight from `docs/KEY/plan.json` (no HTML parsing), valid only while `get_artifact` still shows the version you published (no ticks since). `iac/package.json` has `"type": "module"`: a node script under `iac/` with `require` fails ("require is not defined in ES module scope"). Write ESM imports or name it `.cjs`. Example `iac/docs/COINT-21944/make-md.js` (exits non-zero unless rows == 33).
- **pdf clips on the right at the default Letter size** (evidence column cut mid-word). Print a copy, never the published `index.html`: `perl -pe 's{</head>}{<style>\@page{size:A3 landscape;margin:10mm}</style></head>}' index.html > print.html`, then the Chrome command on `print.html`. Do NOT add `overflow-wrap:anywhere` on cells: the `#` and Owner columns then break one character per line. Always Read page 1 as PNG; `pdftotext` finding the strings does not show clipping.
- **Attach + comment only** (no description change): `iac/docs/COINT-21944/jira-update.sh` = `/myself` 200 pre-flight, `jira-attach-once.sh KEY md pdf`, comment from `comment.txt` via `jq -n --rawfile`, `done.comment` marker holds the comment id, read-back to `after.json`. Re-run proven clean (SKIP, SKIP, skip). After the user runs it, check `after.json` with jq (sizes, last comment body), do not trust the 200/201 lines alone.
- **Tracker link is private:** `get_artifact` shows `link_fails_for: everyone but the user` until the user shares the page. Say so in the hand-back when the comment carries the link.

## Learnings — axajp (2026-06)
- **ROUTING — Vault work goes to COEXT, not GENESIS.** Client-env Vault requests (access grants, approle creation, secret/path seeding, policy changes on `secret2/data/<proj>/*`) must be filed as **COEXT** Tasks. The Vault owner (Olha Isachenko = `oisachenko`) explicitly asked on GENESIS-431673 *"please create COEXT in future"* — GENESIS (Observability & Containers) is the wrong queue. Use the COEXT field shape below + `Related`→parent env ticket + FAO the Vault owner. (Likewise: AD/IdC groups → EISHELP; module/template reviews → Markuss.)
- **Create-issue required-field discovery: `createmeta` 400s on this instance.** Don't trust it — instead mirror a recently-created ticket in the same project: `GET /issue/{KEY}?expand=names` and copy the RAW `customfield_*` ids verbatim into the create `fields` block. Required custom fields per project (POST `/issue`, issuetype Task):
  - **COEXT (Task, verified COEXT-115107, 2026-12-18):** the NEW createmeta endpoint works: `GET /issue/createmeta/COEXT/issuetypes/3?maxResults=200`, filter `.values[]|select(.required)`. Required on create: `customfield_18240` Customer, `customfield_37942` PSA, `customfield_42440` Environment Type (`{"value":"cicd"}`), `customfield_47342` Complexity (`{"value":"8"}`), components. Internal tooling used Customer `{"id":"27910"}` EIS non-CV + PSA `{"id":"73329"}` EIS_I_CICD_Admin (user accepted). Link: POST `/issueLink` type `Related`. The create script had NO `created_key` marker, so the user re-running it would have made a duplicate: always add the marker.
  - **COEXT resolve (verified COEXT-114795 Resolved/Done, 12-18):** Approved -> `4` Start Progress -> `5` Resolve with resolution `Done`. Resolve 400s "Resources Changed is required" even when `customfield_47242` is sent inside the transition: PUT it on the issue first (`{"id":"99715"}` = Cloud resources reduced), then transition.
  - **COEXT (Task, older note):** `customfield_18240` Customer (`{"id":"96023"}` New Logo) + `customfield_37942` PSA (`{"id":"94711"}`) + `customfield_47242` Resources Changed (`{"value":"No resources limits changed"}`); `components`: Cloud (`{"id":"42111"}`) + Genesis CICD (`{"id":"57710"}`).
  - **COEXT (Task sub-task, issuetype id `66`; e.g. COEXT-106278):** `parent` REQUIRED (the env story, e.g. `COEXT-105830` for axajp); `components:[{"name":"Cloud"}]`; option cf `customfield_38651` Internal (`{"id":"98441"}`) + `customfield_10842` Primary Client array (`[{"id":"96022"}]`) + `customfield_18240` (`{"id":"96023"}`) + `customfield_42440` cicd (`{"id":"75839"}`) + `customfield_47342` (`{"id":"83443"}`). **CV-managed shared-infra provisioning (Nexus account on `sfoeisgennexus01`, GitLab repos on `<prefix>git01`) → assignee `jira.cvsupport` (Jira CV Support queue), NOT EISHELP** (precedents: COEXT-106254 gitlab repos, COEXT-106278 nexus proxy account).
  - **GENESIS (Task):** `customfield_37942` PSA (`{"id":"69126"}` EIS_R&D_v20_CICD) + `customfield_10391` Story Points + `customfield_28240` Primary Client (`{"value":"Demo Team"}` id `51045`) + `customfield_10314` TEAM (`{"value":"DevOps"}` id `65045`) + `customfield_41140` Backlog Area (`{"value":"DevOps"}` id `74120`) + `customfield_38651` Type of Work = Internal (`{"value":"Internal"}` id `69472`) — else 400 **"Epic Link required"**. `component`: DevOps.
    - **Verified create 2026-10-14 (GENESIS-447327):** `issuetype {"id":"3"}`, `components [{"id":"40552"} DevOps, {"id":"72811"} Kubernetes]`, `customfield_28240 {"id":"75618"}` Market-driven, `customfield_10314 {"id":"81318"}` Observability and Containers, `customfield_41140 {"id":"74120"}`, `customfield_38651 {"id":"69472"}` Internal, `customfield_37942 {"id":"69126"}`, `customfield_10391` 8, `assignee {"name":"eramadan"}`, labels → 201. **NO epic**: Epic Link `COINT-21508` (copied from 2026-06 tickets) → 400 `gh.epic.error.not.found` (epic gone/unreadable); 94/100 recent DevOps tasks have no epic. Never copy an epic from an old ticket without `GET /issue/<epic>` → 200 first.
- **Jira writes when the harness denies them (R12 / "never post to Jira"):** stage everything in scratch (`description.txt` wiki markup, `comment.txt`, attachment files) plus ONE idempotent `create-ticket.sh` the user runs via `!`. Inside it: `/myself` 200 pre-flight; key saved to `created_key` (re-run skips create); `step NAME CODE curl…` writes `done.NAME` only on the expected code (remotelink 201, attachment 200, comment 201), so a failed run can be re-run with no duplicate ticket or comment. Remote links: `POST /issue/KEY/remotelink {"object":{"url","title"}}`. Afterwards, read the issue back yourself (attachments, remotelink titles, comment count).
  - **EISHELP (Access Request or General):** `customfield_13454` Location (`{"value":"LVA, Latvia"}` id `17911`) + `customfield_12540` Titled Project (`{"id":"79222"}`) + `customfield_37942` PSA (`{"value":"Core Velocity"}` id `71958`) + `customfield_18240` Customer (`{"value":"SaaS R&D"}` id `82412`). The **General** issuetype ALSO needs Location + Titled Project.
  - **COINT (Sub-task, issuetype id `5`; verified COINT-21940, 2026-12-08):** `parent` + `customfield_18240` Customer name REQUIRED (`{"id":"82411"}` SaaS R&D for the COINT-21561 family; NOT EISHELP's 82412, option sets differ). Always set `assignee {"name":"eramadan"}` (user rule). Copy the value from a sibling sub-task: `GET /issue/<sibling>?fields=customfield_18240`.
- **Issue-link type name = `"Related"`** (NOT `"Relate"`/`"Relates"` → 404). `POST /issueLink` body `{"type":{"name":"Related"},"inwardIssue":{"key":"A"},"outwardIssue":{"key":"B"}}`.
- **Close as Duplicate (verified COINT-21941, 2026-12-08):** link type `"Duplicate"` (inward "is duplicated by", outward "duplicates"). **Direction is reversed in POST:** `inwardIssue` = the copy that "duplicates", `outwardIssue` = the ticket kept. Then transition `2` "Close Issue" with `{"fields":{"resolution":{"id":"3"}}}` (Duplicate). Read back `issuelinks` to confirm the wording.
- **User lookup:** `GET /rest/api/2/user/search?username=<substr>` works. The assignable/`search?query=` param is **ignored** (returns all users). Reassign via `PUT /issue/{KEY}/assignee` body `{"name":"<username>"}`. (Jira CV Support queue account = `jira.cvsupport`.)
- **`reporter` is NOT on the COEXT create screen** → 400 `"Field 'reporter' cannot be set. It is not on the appropriate screen"`. Omit it (defaults to the token owner). When mirroring an existing issue's cf, SKIP read-only auto fields or create 400s: rank `customfield_2264x` (lexorank `"0|...:"`) / `customfield_1124x` (`"9223372036854775807"`), devstatus `customfield_31040`.

## Related EIS access (same session learnings)
- **GitLab** `sfo-cvdevopsgit01.eqxdev.exigengroup.com`: clone over **SSH port 2224**, e.g. `git clone ssh://git@sfo-cvdevopsgit01.eqxdev.exigengroup.com:2224/<group>/<repo>.git`. HTTPS prompts for creds; default-port-22 SSH is refused. Stored creds in `~/.git-credentials`.
- **Lucid MCP**: HTTP server `https://mcp.lucid.app/mcp` (OAuth, DCR). Add: `claude mcp add --transport http lucid https://mcp.lucid.app/mcp`. **Tools load only at session start** — after adding mid-session, transport shows Connected but no `mcp__lucid__*` tools appear; restart the session, then `/mcp` to authenticate.

## Helper — `~/.claude/scripts/jira-log-day.sh`
Posts a day's worklogs and then **re-reads** the day's rollup instead of trusting the 201s
(the daily and Friday tasks can double-log the same day). Aborts before writing anything if
the `GET /myself` pre-flight is not 200 — so an off-VPN 302 can never leave a partial day.
```bash
zsh -lic '~/.claude/scripts/jira-log-day.sh 2026-08-27 COEXT-107164:5:"observascope objstore secret" GENESIS-429534:3'
```

## Standalone COINT Task via `jira-create-issue.py` (verified COINT-21965, 2026-12-18)
- Tool: `~/.claude/scripts/jira-create-issue.py --summary .. --body FILE.wiki [--noformat RAW.md] --copy-from COINT-21561 --label ..` (defaults COINT / Task / eramadan). The user runs the create; I run `--dry-run` (GET only) and the read-back.
- Old `GET /issue/createmeta?projectKeys=` returns **404 "Issue Does Not Exist"** here; the script uses `/issue/createmeta/{PROJ}/issuetypes` then `/issuetypes/{id}`.
- COINT Task required: `customfield_18240` Customer name and `customfield_37942` Linked PSA Project. COINT-21963 has PSA empty, so `--copy-from` it fails; COINT-21561 has both ("SaaS R&D" / "EIS_I_SaaS_R&D - aGU4V000000TN5M").
- `--noformat` wraps a prompt or markdown with ``` fences in `{noformat}`, so it stores raw. Limit 32767 chars (the script checks).
- Re-run guard: `<body>.created_key` marker; a second run exits with the key instead of creating a duplicate.
- `jira-read.py` truncates long descriptions; verify with a GET of `fields=description` and count marker strings.

## Sub-task create script, verified (COINT-21950, 2026-12-11)
User-run `create-ticket.sh` worked first try on COINT: `/myself` pre-flight, `created_key` marker (re-run skips), payload via `jq -n --rawfile d description.txt` with `project`, `parent`, `issuetype:{id:"5"}`, `assignee:{name:"eramadan"}`, `customfield_18240:{id:"82411"}`. Template: `~/gitwork/iac/docs/COINT-21561-upper-components-discovery/create-ticket.sh`. Read the ticket back after (not done that run).

Reused 2026-12-16 for COINT-21963: `sed` copy of the sibling script changing only `D=` and `summary`, `bash -n` + `jq --rawfile` dry check, user ran it once; read-back `jq -j .fields.description | diff - description.txt` matched exactly. For a superagent-run ticket, write the description as a worker brief (phases with owner gates, AC table): the router picks up any ticket assigned to eramadan on its next 120 s poll.
## Retitle + rewrite several tickets, user-run script (COINT-21943/44/50, 2026-12-11)
Two rounds, both worked first run (`docs/COINT-21561-upper-baseline-plan-2026-12-11/update-tickets.sh`, `update-tickets-r2.sh`). Pattern: per key keep `KEY.before.txt` (live description at draft time), `KEY.after.txt`, `KEY.title`. Script: `/myself` pre-flight, default dry run (counts of added/replaced lines, `--apply` to write), per ticket GET `fields=summary,description`, compare live with the expected previous text (`tr -d '\r'`) and SKIP with a diff if someone edited, save live title + description as rollback files, `jq -n --rawfile s title --rawfile d after '{fields:{summary:$s,description:$d}}'` PUT, read back with `jq -j` and compare both fields. Round 2 accepts "live == round-1 after OR round-2 after" so a re-run is idempotent. Claude may run the dry run (reads only); the `--apply` is the user's. Draft descriptions from the live tracker, not from the Jira text (see skill `jira-plan-tracker-artifact`, "Restructuring a ticket").

## Close + attach in one owner-run script (COINT-21944, 2026-12-16)
- Pattern: Claude builds the files (PDF, PNGs, `close-comment.txt`) and one script `COINT-21944-close.sh` (`~/.claude/change-runs/jira-routine/COINT-21944-docs/`); the owner runs it. Steps print PASS/FAIL with the HTTP code and stop on the first failure: attach each file (`-H "X-Atlassian-Token: no-check" -F "file=@<path>"` to `/issue/KEY/attachments`, 200), comment from file (`jq -Rs '{body: .}'`, 201), transition `2` Close Issue with `{"resolution":{"name":"Done"}}` (204), read back status/resolution/attachment count.
- COINT workflow: from In Progress the offered transitions were 301 Stop Progress, 5 Resolve, 2 Close Issue, 751 Clarification, 811 On Hold; only `resolution` required.
- Read-back attachment count includes older files (6 = 4 new + 2 plan files): compare names, not the count. Re-running attaches twice: not idempotent.
- R12 denies even reading the existing comment-posting helper in `scripts/` (and any Bash text naming it, heredocs included): write a fresh script instead.

## Post a reply + reassign in one user-run script (COINT-21670, 2026-12-22)
- Example: `~/.claude/change-runs/jira-routine/COINT-21670-post-and-assign.py` (`--dry-run`; reads the section from the drafts file, skips a comment already posted, asks for `yes`, reads the ticket back). Copy it and change `KEY`, `ASSIGNEE`, `DRAFTS`, `HEADING`.
- Assign: `PUT /issue/KEY/assignee {"name": "<user>"}`. Check first: `GET /user/assignable/search?issueKey=KEY&username=<user>`.
- Refuse redirects in the HTTP client: a 302 is the SSO page (VPN down) and would receive the token.
- Say in the hand-off that it stops at `Type yes to send:`. The user reported "OK" twice while nothing was posted ("Sent", then the script still at the prompt): GET the ticket every time.

## Comment + close several tickets, user-run (COINT-21591/21580, 2026-12-22)
- Example: `~/.claude/change-runs/jira-routine/COINT-21591-21580-post-and-close.py` (`--dry-run`, `--only KEY`, `--followup KEY`). First run worked: comment, transition `2` with resolution Done, one `OK:` line per ticket.
- It reads Jira again AFTER the `yes` and refuses redirects (302 = VPN down). Copy this one, not `COINT-21670-reply-and-close.py`: that one checked only before the prompt and posted a duplicate comment + 6 files when a leftover copy was answered later.
- Before drafting a closing comment, read the AC table in the description. Unproven rows -> write "closing with reduced scope" and list "Not tested", never "all passed".
- `argparse` + Jira text: Jira wiki `{{x}}` in a Python f-string needs `{{{{x}}}}`.
