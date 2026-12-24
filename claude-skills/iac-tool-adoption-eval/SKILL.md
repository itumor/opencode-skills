---
name: iac-tool-adoption-eval
description: Use when asked to evaluate adopting a platform tool for the EIS iac estate and deliver a go/no-go plan - "find a use case for <tool>", "should we go with <tool>", "evaluate Backstage/Port/Crossplane/Kratix/AWX for us", "plan + use cases + implementation plan in an artifact", "how would we install it our way (EKS + ArgoCD)", "what do we get from it", "alternatives to <tool>". Reference run - Backstage, 2026-12-04.
---

# Tool adoption evaluation for the iac estate

Output = one artifact page: verdict first, use cases, what it will not do, install "our way", phased plan with a gate, cost + break-even, alternatives, risks, open questions, unverified list. Reference: `~/gitwork/iac/docs/backstage-eval/index.html` (artifact slug 97741a9c-f634-406f-a9d9-79f418c9e735). Copy its structure and CSS for the next tool.

## 1. Before any research (2 calls, do them yourself)
- `grep -rn -i "<tool>" ~/gitwork/iac/solutions/onesuite-provisioning/docs/AUTOMATION-ROADMAP.md` - the roadmap already scored Backstage, Port/Cortex/OpsLevel, Temporal, Crossplane, AWX, Airflow, Kratix, Spacelift/env0/HCP, Proton. Its triage rule: build + yearly upkeep over ~10 engineer-days must win on correctness, bus factor or teachability, not time saved. A prior rejection goes in the page with "what changed"; never hide it.
- Memory search for a prior eval (`backstage_eval_plan_2026_12_04.md`, `ansible_controller_eval_lucid_2026_11_24.md`).
- Grep memory for every mechanism you may recommend, not only the tool name (12-21: recommended GitLab OIDC -> AWS although `gitlab_oidc_aws_invalid_identity_token.md` had it as a known fail; use runner IRSA).
- Re-check live any version a prior rejection rests on. `glab api version` 12-21 = 19.5.4 CE while the roadmap says 17.6.2, so its "no typed run form" reason was outdated. CE still has no required MR approvals and no protected-environment approvals.

## 2. Fan-out: one brief file, 4 Haiku workers, one message
Brief rules: read-only, evidence per fact (`path:line` or URL), tag UNVERIFIED, "not found" must say what was grepped, no secrets, no git state changes, VPN may be down.
| Worker | Type | Task |
|---|---|---|
| A install pattern | Explore | how a web app with DB + SSO + secrets lands on EKS via argocd/argocd: wrapper chart, cluster values, ESO, Istio, playground appset, CI stages |
| B estate inventory | Explore | repo counts by area, eis-* modules + release model, clients/stages, Copier templates + input counts, docs/ownership/CI counts, manual runbooks with step counts |
| C tool facts | general-purpose | version, chart, DB, auth providers, self-hosted GitLab support, plugin per tool in our stack |
| D alternatives | general-purpose | table incl. "do nothing new" + self-host vs SaaS vs VPN-only GitLab/Jira DC, list prices |

Traps seen 12-04:
- **Explore agents cannot Write.** Say "return the full markdown as your final message". general-purpose agents can write to the scratchpad.
- **Main argocd checkout is stale and sits on a feature branch.** sonarqube / pr-agent / nexus exist only in worktrees (`~/.claude/harness/iac/worktrees/argocd-feat-*`). Tell worker A to look there; best DB+SSO+secrets example = `components-playground/sonarqube`.
- Web worker silently skips rows. Name every plugin as a must-search row and ask for "NOT FOUND after searching <query>" vs "NOT SEARCHED".
- Third-party cost/adoption numbers come back as search snippets. Keep them as "direction only" or drop them.
- Workers contradict memory and each other on versions (12-21: Backstage 1.49 vs 1.57). Do not pick one: list both under "Not verified".
- Workers leave stray files in `/tmp`; brief: scratchpad only.
- `docs/repo-map.md` counts are stale (62 vs 76 on disk 12-04). Use worker B's disk counts and say "local clones, not fetched".

## 3. Install "our way" (design section of the page)
New GitLab repo for app/image if the tool needs a custom build -> ECR -> `components-playground/<tool>/` wrapper chart (`deployment-template-playground` + pinned upstream chart) -> pref-dev `aws0prefdeveks01` only -> ExternalSecrets from SM `aws0prefdeveks01/<tool>/...` -> Istio VirtualService on `istio-system/cluster-gw` -> SSO via existing `oidc` oauth2-proxy (Ping) or app-native OIDC -> promote to `components/` in a second MR (skill `argocd-playground-first`).
- Pilot DB inside the release when state is rebuildable = no priced resource, no cost approval. Production RDS via `eis-rds` = cost approval (skill `cloud-cost-change-approval`).
- Local phase: kind + Helm, then local Argo CD pointing at the feature branch (precedent: skill `ascender-local-demo`).

## 4. Verdict rules
- Lead with go / gated pilot / no. State the ONE unknown the decision hangs on (12-04: users outside the platform team).
- Break-even in plain numbers: run days/yr x 8 h vs users x minutes/week x 46 weeks.
- Always include a lean option built from what we already have (script + CI page + MkDocs + Copier) and say what of the pilot it reuses.
- Gate table: measure, go threshold, stop threshold. Effort per phase tagged as estimate.
- "What it will not do": MR gate, Atlantis, cost approval, mgmt-account steps stay.
- Pills on every fact: DISK / WEB / EST / UNVERIFIED. End with a "Not verified in this evaluation" list incl. "nothing installed or run".

## 5. Publish + close
- `guide(intent: other)`, `guide(pages)`, `guide(design)` once, write `docs/<tool>-eval/index.html`, `publish_files`. No account IDs, no GitLab hostname in the page (use `<gitlab-host>`).
- Memory file `<tool>_eval_plan_<date>.md`: artifact URL, verdict, "user has not decided", unverified list. Pointer in MEMORY.md.
- Hand-back: verdict, key numbers, unverified, the one question to the user.

## Portal / UI on top of an existing flow (verified 2026-12-21, account vending, artifact CqaudVHT)
- Split backend from UI first: every portal only opens an MR or starts a pipeline. If the pipeline does not exist, it is phase 1 whatever UI wins.
- Lean option = GitLab Run-pipeline form (`spec:inputs`), not tried on our instance yet.
- Filter SaaS portals by one question: documented way to reach a VPN-only GitLab? On 12-21 only Port had an in-cluster agent.
- Add an "Access chain" section: sign-in, who may request, portal -> GitLab token, checks, approval, runner -> AWS role, audit. The portal holds no AWS credentials.
- Page build: write only `body.html`, take `<head>` through `</style>` from the reference page with a small Python stitch, then grep the result for 12-digit ids and internal hostnames before publishing.
- After publishing: update the ticket's tracker row and fix any earlier page the new evidence contradicts.
