---
name: iac-solution-estimate-pack
description: Use when a manager or ticket asks for the "first deliverables" of a new AWS build before any Terraform is written - architecture diagram, security and networking assessment, estimated monthly AWS cost, Terraform implementation effort - or says "estimate this", "what will it cost and how long", "assessment + cost + effort", "package it as artifact/PDF/Google Doc", "run it autonomously while I'm away". Produces one Lucid diagram, one Artifact page, one PDF on Drive and a Jira draft from a single builder script.
---

# Solution estimate pack (built 2026-11-26, COEXT-111879)

Reference run: COEXT-111879 portal AI agents (AgentCore + ECS MCP + API GW/Lambda) in GenAI DEV 358594315652. Memory `coext-111879-portal-agents-first-pass-2026-11-26`. Everything lands in `~/.claude/change-runs/jira-routine/<KEY>/`.

## Flow (about 30-40 min of wall clock)
1. `jira-ticket-session` investigate mode. Dump the FULL ticket: `jira-read.py` truncates description at 3000 and comments at 2000 chars; copy it to the scratchpad with the `[:3000]`/`[:2000]` slices widened and write `ticket.txt`. Squad answers in comments often carry the real names, ports and paths.
2. One message, four parallel Haiku agents (`run_in_background`), each writing a `research-*.md`:
   - repo: `git fetch`, read `origin/main` only, module blocks + versions, what exists, atlantis.yaml, checkov on a detached worktree; eis-* module catalogue with latest tags; consumer examples. The agent cannot `git worktree remove` (R9): remove it yourself afterwards.
   - aws: read-only inventory with the ONE profile matching the account id (`grep -B2 -A6 <acct> ~/.aws/config`), `sts get-caller-identity` first, no profile looping, no `sso login`.
   - pricing: target region; Price List public offer files work WITHOUT credentials: `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<svc>/current/<region>/index.json`. Mark every non-machine-read price UNVERIFIED.
   - upstream: terraform-aws-modules versions, provider version per resource type, maturity.
3. While they run: build the Lucid diagram (skill `lucid-aws-architecture-diagram`, example `gen_agentcore_portal_example.py`). Search Lucid first; export PNG per page; share link `role=view` (account-restricted).
4. Copy `build_pack_example.py` here to the run folder as `build.py`, replace the COST / FIND / EFFORT / ASSUME / OPEN lists and the selftest numbers, run `--selftest`, then `python3 -I build.py` -> `index.html`.
   - Cost rows: (component, service, config, unit price, qty, USD, verified). Model tokens as a separate row (usage-driven, assumed); alternatives in OPTIONS, not in the total.
   - Findings: area, finding, evidence (file:line or quoted CLI/ticket text), severity High/Medium/Low/Info, recommendation. First row says what was NOT checked live.
   - Effort: step, component, module (ours eis-* vX / upstream name vX / raw), low-high days, dependencies, risk. State the critical-path sum and calendar weeks.
5. Artifact: `quickstart` intent other -> plain page; publish `index.html` with `files` for the PNGs (relative `<img src>`), icon one word.
6. PDF: wrap `index.html` in a doctype skeleton (`print.html`), `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --virtual-time-budget=8000 --print-to-pdf=<abs> file://<abs>/print.html`. Print CSS `@page{size:A4 landscape}` keeps wide tables readable. Check page 1 with `sips -s format png x.pdf --out p1.png` (Read on the PDF is blocked by the 350-line hook).
7. Drive: `create_file` with `base64Content` = `sha256:<hash>:<path>` reference works only for files under the scratchpad/working dirs: copy the PDF to the scratchpad first. `contentMimeType application/pdf`, `disableConversionToGoogleType true`.
8. Slack/Jira: hook M1 denies `slack_send_message` even for a self-DM the user approved through another session. Do not work around it: hand back paste-ready Slack text and the Jira wiki draft (`<KEY>.draft.md`), write `<KEY>.md` state, ledger minutes, memory note.

## Traps
- AWS WAF cannot attach to API Gateway HTTP APIs: list it as a finding when the design has public HTTP APIs.
- Claude Sonnet 5.5 Bedrock token price was not in the Price List on 2026-11-26: show the assumed price in the row and in Assumptions.
- AgentCore Runtime has v1 and v2 consumption rates in the Price List; price v1, show v2 delta as an option.
- Facts tiles count findings from the FIND list (computed), never typed by hand: a hand-typed "7 high" was wrong in the first Slack draft.
- SSO expired = live checks become an open item and the verdict BLOCKED-ON-USER; never fill AWS facts from memory.
- Never copy default or test credentials from ticket comments into a deliverable (the first page quoted a shared Basic-auth test login; the review had to scrub it and the published PDF had to be replaced). Say "default Basic-auth fallback".
- Drive `update_file` changes metadata only, and `trash_file` is denied by hook M2: a corrected PDF is a NEW file; tell the user which old file id to trash.
- eis-apigw v1.1.2 = HTTP_PROXY over VPC Link only (no Lambda integration); for Lambda backends use terraform-aws-modules/apigateway-v2. HTTP API integration timeout is 30 s: flag it when the backend is a slow agent.
- Add an AI-specific finding row when Bedrock is in the design: guardrails, model invocation logging, prompt injection into tools that hold backend credentials.
- Second pass ("improvements"): keep the first-pass artifact/PDF/Lucid untouched, new files under `<KEY>/improve/` with `build_v2.py` importing the v1 builder; options A (secure) / B (secure + FinOps) / C (lean); re-assess each finding (before, design change, status, after); prove the design with a raw-resource TF skeleton in the scratch folder + `terraform validate` + checkov, then review every remaining failed check yourself (Haiku got MCP egress wrong). Ref COEXT-111879 artifact 75o87mTDr4kU93yAHoPzgg.
- FinOps levers that moved the number most (COEXT-111879): Fargate arm64 + Spot + business-hour schedule (-90% MCP compute), prompt caching + Haiku router (-35% tokens), endpoints 1 AZ in dev, Lambda 256 MB arm64.

## Discovery questionnaire for the requester (step 9, COEXT-111879, 2026-11-27)
When the requester's need is not fully understood, or the user pastes a generic (ChatGPT-style) question list: do NOT forward the raw list. Pre-fill it.
- Builder `questions_pack_example.py` (copy to `<KEY>/improve/`, imports `build_v2.py` for the REASSESS security rows): rows `(id, question, what we know / our draft, who answers)`, empty "Your answer" column. Outputs `questions.html` -> PDF (same headless Chrome step) and `<KEY>-questions.csv` the requesters fill in. `--selftest` counts ids (computed, never trust a count printed in the pasted list: it said 57, real 67) and fails on empty draft answers or `utm_source` in links.
- Every row gets a draft answer from the run's own evidence (ticket, live reads, research notes); "Unknown." only when nothing exists. Owners named per row.
- Always add a **platform question section** when the design uses non-standard compute: EIS standard is EKS (eis-eks, ArgoCD, Istio, shared monitoring); there is no eis module or pipeline for ECS or Lambda. Ask "why ECS / Lambda, can these run as EKS pods?" with a comparison table: fixed cost (EKS control plane $0.10/h = $73/mo, Price List AmazonEKS us-west-2), deploy path (Jenkins jobs vs Helm + ArgoCD), timeouts/streaming, ops load, effort delta. Check first whether the target account has any EKS (GenAI 358594315652 had none: new cluster, or cross-account to an existing one which un-isolates the account).
- Mark the whole pack DRAFT ("we do not yet fully understand the business need"), include the security/network issues table (before -> fix -> after) and a 90-min meeting agenda.
- Jira comment: ask for the session on line 1, 4-5 blockers, platform question, attachments as `[^file]` (attach PDF + CSV + improvements PDF + arch PNGs; the artifact is private and Lucid view links are account-restricted, so attachments beat links).
- **Never gate the build on the pack** (COEXT-111879: session never happened, >1 month blocked, requester left, Sales escalated). In the same comment name only the 2-3 answers that block any build, offer a minimum-safe phase 1 (no long-lived keys, authorizer/WAF, secrets in SM, own VPC, CloudTrail + budget) with the rest deferred, and set a date after which our defaults apply. Raise the cost approval in parallel.
- PNG/PDF checks: Read on images can be blocked by the 350-line hook; use `pdfinfo` + `pdftotext -layout`.

## Options comparison add-on: gap vs eis modules, cost per option, outside research (COEXT-111879, 2026-12-10)
Use when the ask becomes "compare current vs target vs EKS variant", "gap vs our modules", "cost for all options".
1. Component list first (one shared brief file, numbered). Three Haiku workers in parallel: A = eis module per component on `origin/main` (latest tag + file:line; "none" only after a grep across all `eis-*` remotes), B = public Terraform (registry version or provider resource + minimum provider version), C = cost script with `--selftest`, same usage for every option.
2. Include current-only and variant-only parts (Lambda, ECS, Route 53, ACM, ALB, M2M client, LB controller), else the gap table covers one option only. Add a used-in column per option (Y / - / ? / "if ...") and a "no eis module per option" count.
3. Cost table: one column per option, plus with / without NAT when the private path is unproven; say which column is today's real state. List weak prices by name.
4. An EKS variant follows the standard EIS cluster flow (memory `feedback-eks-option-standard-eis-cluster-flow`).
5. A "not in AWS docs" risk: hand the user a self-contained research prompt (numbered questions, primary sources only, status per answer CONFIRMED / SHOWN IN SAMPLE / NOT FOUND, POC plan). When results come back, one Haiku fetches the load-bearing and the conflicting claims at source (one row per claim, proof sentence, URL) before anything goes into the tables. 12-10: two reports disagreed on a provider version; one was wrong.
6. Live facts beat the source picture: check the account (VPCs, EKS, peering, DNS of the backend) before drawing "same account / no NAT".
Lucid mechanics: skill `lucid-aws-architecture-diagram`, section "Options deck grown tab by tab".

## Ticket knowledge pack + as-is Terraform readiness gap list (COEXT-111879, 2026-12-10)
Use when the ask is "I need to know everything about this ticket" or "what is missing for us to build it as is".

Before anything: read the ticket's memory note (latest section) and `ls ~/.claude/change-runs/jira-routine/<KEY>/`. Earlier dumps (`aws-old/`, `research-*.md`) may already answer "open" questions, and a recorded decision may contradict the ask (say so, ask once).

Knowledge pack (3 Haiku workers in one message, read-only, output `<KEY>/knowledge/`):
1. Wiki: `confluence-section-publish.py fetch`, each page -> `.md` + `.storage.html`, child pages one level, attachment list. Redact secret values in both files.
2. Jira: `GET /rest/api/2/issue/<KEY>?expand=renderedFields,names` to a file, all comments + worklogs, download every attachment (`pdftotext` for PDFs), linked tickets to `linked/<KEY>.json`. Attachments named in a comment (flow docs) outrank the comment's own summary.
3. Local inventory: every file in the ticket folder + matching memory notes -> `local-inventory.md` with a "discrepancies between files" block.
Then the manager writes one `<KEY>-everything.md`: summary, architecture old vs target, "where the sources disagree" table, per-item table, flows, Q&A status, people, timeline, blockers in order. Mark `[fact]` vs `[my reading]`.

Traps:
- A worker reported `.md` files that were not on disk afterwards (parallel workers, same folder). `ls` the folder before relying on a report; rebuild from the saved JSON with `jq`. Give each worker its own subfolder or filename prefix.
- Read hook blocks text over 350 lines: `offset` + `limit: 340`.
- Old dumps may have values stripped (env names only): good for ports, roles, sizes, not for settings.
- Wiki pages written by someone who left are intent, not state; code-traced docs and live dumps win.

As-is Terraform gap list (own session when the user asks for one; fresh context, brief = scope line "as-is, Terraform only, rest NOT OURS"):
- One row per Terraform-managed thing, plus what Terraform must NOT own (things the squads' CI creates) and the outputs it hands over.
- Per row check: consumer repo on fetched `origin/main`, `eis-*` module on its default branch (input shape, not just "exists"), guard map in `eis-module-guard.sh`, earlier skeleton, live account read-only.
- Exactly one status per row: READY / MISSING INPUT / MISSING DECISION / MISSING MODULE-CAPABILITY / MISSING ACCESS / NOT OURS (separate table). Each MISSING row: what, who, source file + section, placeholder yes/no.
- Close with: verdict, counts, "can start now", ordered asks (one line per person), "what was not checked".
- Manager spot-checks 3-4 module claims with `git -C <module> grep ... origin/HEAD` before repeating them.
- Expect the largest bucket to be our own module gaps, not requester answers: the first ask goes to the module approver.
- Name the guard map (`~/.claude/harness/iac/hooks/eis-module-guard.sh`) in the gap brief: "module exists" is not the question, "may this type be written raw / is the module's input shape enough" is. On COEXT-111879 this was the headline (16 of 39 rows). Facts: memory `reference_eis_module_gaps_agentcore_stack.md`.
- Gap run split that worked (5 Haiku workers, one brief file, about 6 min): A consumer repo on `origin/main`, B module coverage, C old skeleton vs row list, D live account read-only, E ticket source facts. Give workers the fixed row list ("one row per item, NOT CHECKED differs from NO MODULE"), exact commands, one output file each, "record the exact error and continue".
- One Python generator with rows as data writes both the MD and the artifact HTML, with an assert on row count: counts cannot drift.
- `publish_files` refuses a file under `~/.claude/change-runs/` ("only files this session is allowed to read can be attached"): copy `index.html` to the scratchpad and publish from there.
- Worker shell traps: R7 blocks a loop over `$d` repos (use a script with literal `git -C <abs path>`); `git grep -E '\s'` matches nothing (use `[[:space:]]` or `-F`). Check file paths in the brief with `ls` first (I sent `tf-skeleton/`, real path `improve/tf-skeleton/`).
