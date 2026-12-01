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
- PNG/PDF checks: Read on images can be blocked by the 350-line hook; use `pdfinfo` + `pdftotext -layout`.
