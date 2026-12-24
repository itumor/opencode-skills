---
name: confluence-user-guide-from-code
description: Use when asked to review, rewrite or "make customer-ready" a Confluence page (wiki.eisgroup.com) that documents a tool, and the text must match a code version - "review the docs and update them", "make sure it matches tag vX", "improve the wiki for users", "update only the automated/new section, keep the manual part", "add diagrams from Lucid to the page", "use Confluence macros". Covers the fact-check against a tagged export, rewriting one section while proving the rest is untouched, safe publish + read-back, Lucid diagrams as attachments, and what reviewers always find in documented destructive steps. Reference run COINT-21712 (4 drafts, account-vending v3.0.0, 2026-11-17).
---

# Confluence user guide checked against code

Reference run: COINT-21712, drafts 932185107/109/066/067, account-vending `v3.0.0` + client template `v3.1.0`, 2026-11-17. 58 wrong or missing items found in text that already "looked done". Memory: `coint21712_automated_way_wiki_review_2026_11_17`, `feedback_wiki_drafts_additive_keep_manual`, `confluence_wiki_token_and_search`.

## Order of work
1. **Snapshot.** `confluence-section-publish.py fetch <id> --out <dir>` per page. Keep the JSON: it is the backup and the equality baseline.
2. **Export the tag, never the checkout.** `git -C <repo> fetch --tags`, then `git archive <tag> | tar -x -C <scratch>/<name>`. The local checkout is often dirty or on another branch.
3. **Fact-check before writing.** One read-only agent per page (parallel): every claim in the page vs the export, with `file:line`. Ask for three lists: wrong, in code but missing, in the old text and still valid. Also ask what in the old text is wrong so it is not copied. Spot-check the surprising findings yourself (2-3 greps).
4. **Rewrite with a generator**, not by hand-editing storage XML: a small Python file with a mini-markup (backticks -> `<code>`, `**bold**`, `[[key|text]]` page link, `{{Colour:TITLE}}` status) and helpers for table / code / info / tip / note / warning / expand. Every later fix is then a one-line edit + rebuild.
5. **Publish** with `~/.claude/scripts/confluence-section-publish.py publish <id> --snapshot <dir>/<id>.json --new-head <file> --marker '<h1>Manual way' [--attach x.png]` (refuses when the page changed since the snapshot; asserts the kept part is identical; parses the XML first; uploads attachments). Then `verify` (exit 1 on a changed kept part, render error or link to a missing page). `fetch`, `publish` and `verify` are all live-proven (publish: 12 real publishes on 2026-12-01, pages 932185107/109/066/067). Publish needs a snapshot of the CURRENT live version (re-fetch into a new folder before every pass); verify against the ORIGINAL backup so the kept part is compared to the true baseline. Moving a section between two pages: one small build script with `assert count==1` per anchor (model `docs/COINT-21710/work-leftovers/build.py`). Browser render check after publish: `render-check.js` in this folder (TOC = h2, expands collapsed, macro errors, unresolved links, `A<n>.` headings), run from the MAIN session in one `browser_batch`, see memory `chrome-tab-group-lost-in-haiku-subagent`. Plain splice with no attachments on a "Manual way" draft: `wiki-draft-swap-auto.sh <id> <version> <file>` also works.
6. **Look at every page in a browser**, not only `body.view`. Image at `ac:width="820"` fits the content column; 1000 overflows.
7. **Diagrams:** skill `lucid-aws-architecture-diagram`. Export each page PNG, attach, link the Lucid document under the image as the editable source.

## Page pattern that worked
- `toc` macro with `include` = explicit list `^(Title one|Title two)$` so the kept (old) section stays out of the TOC. Do NOT number headings `A1. ...` (reviewer 2026-12-01: "what does the A stand for?"). A new h2 with the same title as an old manual h2 (`Prerequisites`) shows twice in the TOC: make it unique (`Prerequisites (all steps)`). Action sections: `Step N: Run it`, N = the page's step.
- Top: one-row navigation table across the pages with a `status` lozenge on the current one; "At a glance" side-header table.
- Tables for questions, results, errors ("You see" / "Do"); `expand` for reference detail; `code` macro with a title for command groups; `warning` for anything that deletes or costs money.
- Neutral example customer, never a real one.

## What the fact-check and the reviewers found every time
Check these before the first publish; they cost 9 review rounds on the reference run.
- **Destructive recipe** (cleanup, delete, rename): which credentials does the script really use (follow the session code to the client constructor)? Derive ids from the tool's own file, never "type the account id". Add a check that proves WHICH account, say when the script deletes without asking, say when it exits 0 after a failed delete, add a check after it.
- **Flags that widen scope**: a per-run flag (`--allow-destroy`) applies to every later layer; recommend the narrow form (`--only`). `--yes` variants: say exactly which question they skip.
- **The tool's own messages** can suggest the unsafe flag: quote the message and tell the user what to do instead.
- **Exit codes and last lines** of the wrapper differ from the inner tool (wrapper exits 0 on "paused").
- **Re-run and recovery order**: what does a re-run ask again; what state is lost by "change an answer" (ids emptied), and how to get it back.
- **Exact strings**: prompts, error texts, default values, group names (full name with domain), stage order as executed, not as numbered.
- **Carried-over claims** (timings, "verified live"): label as owner statements or re-prove.

## Traps
- `jq -r '.body.storage.value' > file` adds a newline: equality with the live body then fails. Read the JSON.
- Stripping tags to read a page deletes `<placeholders>` inside CDATA: grep the raw storage before calling a placeholder missing.
- `body.view` always contains `data-unresolved-comment-count`: do not count "unresolved" as broken links; count `createlink`.
- iac harness hook R3 denies a Bash command whose TEXT contains `atlantis apply` / `atlantis unlock` (even inside a heredoc that edits a doc generator). Make that edit with the Edit tool.
- Blast Radius holds `rm -f <glob>` in the scratchpad: write to a new folder instead of clearing one.
- The scratchpad is cleared between sessions: generator, backups and evidence are gone. Copy what must survive into `~/.claude/scripts` or the ticket's docs folder before the session ends.
- Sharing drafts from the personal space `~eramadan` with a reviewer: page `Share` is only a notification (Miks 12-01 could not open). Hand the user this recipe BEFORE the share message: `https://wiki.eisgroup.com/spaces/spacepermissions.action?key=~eramadan` -> Edit Permissions (password re-confirm, user types it) -> Individual Users -> type the SURNAME, pick the person-icon row (email = invite row, wrong) -> tick View -> Add -> Save all -> Drop access. Then the share draft, then the reviewer confirms that it opens. Worked first try for Aurimas Kerpauskas 12-21. Still blocked: check Space tools > Permissions > Restricted Pages.

## Applying a reviewer's comments to published drafts (COINT-21710, 2026-12-01)
Reference: Miks's 31-item review, 4 pages, 4 passes. Memory `coint21710_miks_review_applied_2026_12_01`, `feedback_doc_must_match_tool_not_reviewer_wish`. Working files: `~/gitwork/iac/docs/COINT-21710/` (`work/BRIEF*.md`, `work/prep.py`, `audit-v23/COVERAGE.md`).

1. **Backup to a durable folder**, not the scratchpad: `fetch <id> --out ~/gitwork/iac/docs/<KEY>/wiki-backup-<date>/`. Say the versions.
2. **Split the comment into atomic items** C1..Cn with the exact quote and target page, general ones too ("too much information", "applies to all pages"). Classify each BEFORE editing: page edit / tool change / needs a person. Tell the user which cannot be closed by a page edit; "100%" may not be reachable.
3. **Local head files.** Split each body at the marker into `<id>.head.orig.xml` + editable `<id>.head.xml`; a small checker (`prep.py check <id>`: well-formed via the publish tool's `well_formed`, headings, TOC regex vs h2 and vs manual headings, ssh hits, leftover numbering).
4. **One brief file per pass, one Haiku worker per page**, parallel. Brief = exact old -> new strings or exact section names, "assert match count, never rewrite from memory", "save every removed section to `removed/`", "skip and report raw XML if not found". Remove = h2 to next h2. Collapse = wrap the body in `expand`, title `Show: <section>`, never nest. Page text never on a Bash command line (guard R3).
5. **Review the stripped-text diff yourself** (before/after per pass), publish, verify.
6. **Independent audit in a fresh session** after publishing: comment text from Jira + live pages, verdict per item COVERED / PARTLY / NOT COVERED / DEFERRED / UNCLEAR with evidence, a "to fix" list, side checks (kept part, TOC, dangling pointers, lost requirements, contradictions with the tool at the tag). Do not let it read your brief until the end. Start it in the user's turn (memory `start_session_refused_on_agent_started_turn`). Expect 2-3 rounds.

What the audits found that the first pass missed:
- Pointers to removed sections in OTHER sections and on other pages ("the Clean up scripts of Step 1").
- A requirement that lived only in a removed section (Jira cost approval in "Before you start").
- Facts that travel with a moved section and are wrong or odd in the new place (SSH key row, a self-link).
- "Agreed X instead of Y" comments apply to every page, not only the anchor the reviewer linked.
- Rewording a procedure to the reviewer's wish while the tool does something else (`./vend` starts `rollout.py` itself): check new claims with `git show <tag>:<file>`, and the same story in intro / At a glance / What comes next.
- Other sessions may publish the same pages (a child session the user talks to): re-fetch before each pass, announce publishes by cross-session message.

Hand-back per pass: versions before -> after, table comment -> status, what still needs a tool change or a person, rollback = page history + backup folder.

## Council on a docs task
Skill `council-review-evidence-pack`. Extra for docs: pack = verdict table + checks + fact-check table + the new sections read back from the live page + copies of every code file the text cites. 20 files or fewer, each under 250 lines, no images (text description of diagrams instead). Bigger packs returned "INVALID: no JSON object". Reviewers cannot run anything: scores stall around 8-9 while "not run live" stays true; say so to the user early instead of spending rounds.

## Reviewer comment coverage audit ("did we cover 100% of the review?")
Proven on COINT-21710 (2026-12-01, 31 comments, 20 -> 26 covered over two fix passes; three audit sessions wrote this, merged 12-08). Read-only, separate from the session that edits.
1. Comment verbatim from Jira to a file (`/issue/<KEY>?fields=comment` + `jq`; a `/comment/<id>` URL trips guard R12). Split it yourself into atomic rows C1..Cn: one per bullet or sentence that asks or doubts something, general ones too ("too much information", "goes for all pages", "needs X's opinion"). Keep quote + target page. A bullet often holds two asks (rename + "what is this paragraph for"). Re-check the split sentence by sentence: a question inside a long bullet was missed twice (30 -> 31 items). List newer comments.
2. Fetch live into a NEW folder; record versions. Scope = text before the kept-part marker. One Haiku worker writes an evidence script: text render per page with headings and `[[EXPAND]]` marks (`<id>.live.txt`, `<id>.before.txt`), sizes (chars, chars outside expand), heading order with expand membership, regex hits, TOC `include` test against automated AND kept-part h2, links, tail sha256, `verify` output. Model: `docs/COINT-21710/audit-v23/extract.py`. I read the `.live.txt` files myself; Haiku does not judge.
3. Verdict rules: remove = heading and content absent; collapse = inside `expand`; move to top = heading position; "https not ssh" = grep `ssh://`, `git@`, `SSH` on ALL pages; numbering = no `^A[0-9]+\.` heading and no leftover pointer; "too much" = chars/words/h2 before vs after and vs a page the reviewer did not complain about, PARTLY unless clearly met; a doubt with an unchanged section body (same hash) = NOT COVERED; "needs someone's opinion" = DEFERRED with the name. Opinion comments: COVERED only with a measured cut plus what a sceptic still objects to.
4. Side checks that found real defects: pointers to a removed section (search the removed section's nouns, with space and hyphen variants: "Clean up", "clean-up", "cleanup"); TOC regex also matching a same-named h2 in the kept part (duplicate TOC entry: rename the new h2); a requirement that lived only in a removed section (cost approval); headings renamed literally ("Step 1: Run it" on the Step 2 page).
5. After any section is rewritten to a new story (here: tool-driven -> plain Atlantis comments), search every OTHER section and sibling page for the old story: page intro, At a glance, How it works, What comes next, Overview table (15 leftovers found). Then check the new text against the tool at the release tag (`git show <tag>:<file>`, never the checkout, the local clone may be old): a word like "Optional" was false because the wrapper starts the tool unasked.
6. A comment the tool makes untrue (SSH clone) is PARTLY until tool release + page publish; give two verdict lines (live today / after release). When a staged page describes unreleased behaviour, the "matches release vX" line must change in the same publish.
7. `confluence-section-publish.py verify` for the kept part. Browser check from the MAIN session, most important page first; else write "not seen in a browser".
8. Open the editing session's brief last, only to list what it missed or read narrower.
9. Output: line 1 `covered X of N, partly P, not covered M, deferred D`, table, to-fix with page + section + change, needs-a-person with who decides. "100%" may be out of reach by doc edits: say which rows wait on whom and put the questions in an unposted reply draft.
10. Before fixing anything yourself after the audit, see memory `feedback_shared_wiki_single_writer_fetch_before_publish.md`. An audit's verdict goes stale the moment another session publishes: state the versions it judged.

## Closing the review: decisions, tool MR, re-review ask (COINT-21710, 2026-12-03)
- **Who closes a DEFERRED row.** The page owner (the user) may decide it himself ("keep the tool-driven rollout for the first run"). Then the row moves to "Kept as is" in the reply with the reason; do not keep waiting for the third person, do not change the page.
- **Row that needs a tool change:** fix in a worktree off the fetched default branch, offline tests, review sheet (skill `mr-human-review-gate`), wait for `reviewed`, push, MR, bot feedback. "Do the fix and open the MR" is not `reviewed`: commit locally, show the sheet, stop. The page row changes only after merge + release tag, and it usually becomes a different prerequisite, not nothing (SSH key -> HTTPS git credentials).
- **Re-review reply (Jira, user posts):** line 1 = the ask ("review one more time: 4 drafts + MR"); `To review` links first (MR, then pages); `Done` per page; `Left` = only what waits on a release or a test; `Kept as is` = decided rows with one reason each. Never quote a tool prompt from memory in it: `vend:80` says `Create/update account '<name>' now? [y/N]`, the pages said `Create it now?`.

## One-shot prompt for AI agents on a tool's doc page (2026-12-03)
User idea: one copy-paste prompt so people with Claude Code / Codex run all automated steps. Model: `docs/COINT-21710/work/oneshot/PROMPT.txt`, Overview 932185107 v24.
1. Value list = the tool's real question names, limits and defaults, read from the questionnaire source (`copier.yml`), never from memory (my first draft had 4 of 6 names wrong). Advanced questions on one line.
2. Confirmation prompts verbatim from code with `file:line` (`vend:80`, `rollout.py:88`, the provision plan confirm). Rule in the prompt: the agent stops at each one and waits for typed input; no `--yes`, no `--skip-approval`, never approves or merges the MR.
3. "The repo guides win over this prompt if they differ" + clone "at the latest release tag", so the prompt does not rot with each release.
4. Say which rules are yours and not the tool's (cost approval before apply, show `account.env` first) when handing it over.
5. On the page: own h2 after "How it runs", added to the TOC `include` list; short intro; `note` macro "Draft: not run end to end with an agent yet" until one real run on a test account; prompt in a `code` macro with `collapse` = true, `language` text, CDATA body (assert no `]]>` in the prompt).
6. Insert with a script file: asserts marker once, anchor h2 once, new h2 absent (idempotent), kept part identical. Check `rest == before` after removing the inserted slice. The publish tool has no dry run; `fetch --out X.json` makes a FOLDER `X.json/<id>.json`.

## Hand-back
Page links + versions before/after, what is proven (kept part identical, render, gitleaks on the bodies), what was not run live, tool-side risks found (for the tool owner), rollback = page history versions.
