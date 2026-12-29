---
name: eis-agentcore-gateway
description: Use when a ticket asks for an Amazon Bedrock AgentCore gateway (MCP, inbound AWS IAM / SigV4) with a built-in connector such as web-search in an EIS GenAI account - "AgentCore web-search gateway", "web-search gateway for <app>", "same setup as COEXT-110620", "bedrock-agentcore:InvokeGateway for <users>", "post the gateway URL" - or a ticket asks for Bedrock model ARNs / application inference profiles on GenAI PROD 236280551743 ("provide ARNs for <app> on PROD", "same as COEXT-111875 for prod", Haiku/Luna/Sonnet profile for prod), or when a plan fails with an unknown `connector` block on aws_bedrockagentcore_gateway_target. Reference run COEXT-113326 (Rate Assistant, EIS GenAi Development 358594315652, 2026-11-24).
---

# AgentCore gateway via eis-bedrock

One consumer MR. The module already has the feature: `eis-bedrock` >= **v2.1.1**, input `agentcore_gateways`. Do NOT use v2.1.0: it creates the gateway, then `CreateGatewayTarget` fails with `ValidationException: Connector configurations must not be empty` (apply-proven 2026-11-24). v2.1.1 sends `parameter_values = "{}"` on each connector configuration and `credential_provider_configuration { gateway_iam_role {} }`; with both, apply succeeded (which of the two the API needs was not isolated).

Unknown API shape? Read a working target first: `aws bedrock-agentcore-control get-gateway-target --gateway-identifier <id> --target-id <id> --region us-east-1 --profile EIS-GenAi` (old account 615299750085, gateway `rate-assistant-web-search-5aoe8mb3ks`, read-only). Mocked `terraform test` and `validate` cannot catch API validation.

## Facts (checked 2026-11-24)
- Module: `git::https://sfo-devopsgit01.eqxdev.exigengroup.com/iac/terraform/modules/aws/eis-bedrock.git?ref=v2.1.1`. Creates gateway (MCP, `AWS_IAM`), execution role `AgentCoreGateway-<name>-ExecutionRole` (trust `bedrock-agentcore.amazonaws.com` + `aws:SourceAccount`), one target per `connectors` entry. Output `agentcore_gateways[key] = {arn,id,url,role_arn,role_name}`.
- Provider: `hashicorp/aws` >= 6.69. 6.62.0 has the gateway resources but NO `target_configuration.mcp.connector` block (schema dumped for 6.62.0 and 6.69.1; versions between untested).
- Region: set `region = "us-east-1"` on the gateway entry. Provider v6 per-resource region; no provider alias (project CLAUDE.md forbids a new provider).
- `connector_version` is required, `major.minor.patch`; its major picks the tool ARN `arn:aws:bedrock-agentcore:<region>:aws:tool/<connector_id>.v<major>`.
- Caller access is NOT in the module. Grant `bedrock-agentcore:InvokeGateway` on the gateway ARN in the consumer.
- Cost: no fixed charge; web search $7 per 1,000 calls (figure from COEXT-110620, not from the Pricing API). Still needs Jira cost approval: Monthly 0, Variable = estimate.

## Consumer pattern (eis-genai-development/terraform, `lower/dev/services`)
```hcl
# terraform.tfvars
bedrock_agentcore_gateways = {
  rate-assistant-web-search = {
    description = "Web search for the Rate Assistant - SigV4 inbound"
    region      = "us-east-1"
    connectors  = { web-search-tool = { connector_id = "web-search", connector_version = "1.2.0", tool_name = "WebSearch" } }
    tags        = { Issue = "COEXT-N", Team = "...", Contact = "...", UseCase = "..." }
  }
}
# in an existing iam_policies entry: one more statement
{ sid = "Invoke<App>WebSearchGateway", actions = ["bedrock-agentcore:InvokeGateway"], agentcore_gateway_keys = ["rate-assistant-web-search"] }
```
`iam.tf` resolves `agentcore_gateway_keys` to `module.bedrock.agentcore_gateways[key].arn` (same way as `inference_profile_keys`). Gateway URL: output `bedrock.agentcore_gateways` after apply.

Expected plan for one gateway + one connector + one policy statement: `4 to add, 1 to change, 0 to destroy`.

## Steps
1. Read the ticket + the reference ticket; list callers (IAM users, SSO group).
2. Find the callers in `terraform.tfvars` (`iam_users`, `iam_policies`). SSO permission sets (`aws_pnt_*`) are NOT in the project repo: ask the Identity Center owner (Aurimas Kerpauskas) which permission set to extend; do not guess.
3. Edit tfvars as above. Check provider pin >= 6.69 and module ref >= v2.1.0; re-lock with the four hook platforms.
4. `pre-commit run --from-ref origin/main --to-ref HEAD`, `diff-risk.py`, push, MR. This Atlantis does not plan Draft MRs: open ready with no reviewer (skill `mr-human-review-gate`).
5. Plan read, `Disruption: NONE` (new resources + in-place policy update), cost approval (skill `cloud-cost-change-approval`), then apply handoff.
6. After apply: gateway URL from the Atlantis apply output (`bedrock.agentcore_gateways[...].url`). E2E: `python3 ~/.claude/scripts/agentcore-gateway-e2e.py --url <gateway url> --profile <profile> [--search "query"]` (SigV4 `tools/list`, optional one billed `tools/call`; `--selftest` offline). Needs a profile whose role may `InvokeGateway` (AdministratorAccess works, ReadOnlyAccess does not). An admin run proves gateway + target + execution role, NOT the service users' or the SSO group's own grant: the requester tests those.
7. SSO group access (`aws_pnt_<team>`): the permission set lives in Identity Center, edited by Markuss Zivarts from the EIS SaaS side (each admin visit there is audited, so ask once with the exact statement). The OpenL set is shared by GenAI dev + PTO tooling, so keep account generic and do not paste account-specific profile ARNs into it. Statement used (2026-11-24): action `bedrock-agentcore:InvokeGateway`, resource `arn:aws:bedrock-agentcore:*:*:gateway/rate-assistant-web-search*`. An ARN with EMPTY region/account segments (`arn:aws:bedrock-agentcore:::gateway/...`) does not match; Slack strips bare `*`, so send ARNs in a code block.

## Traps
- `main` of the consumer moves often (several GenAI tickets share `terraform.tfvars`): fetch + rebase before asking for a plan; a plan can fail with "locked by an unapplied plan from !N".
- Another MR may move users to the module's `model_access` policies; check it does not drop the policy that holds the `InvokeGateway` statement.
- Module tests: under `mock_provider "aws"`, `data.aws_iam_policy_document.*.json` is a random string and `aws_iam_role` rejects it; add `mock_data "aws_iam_policy_document"` with valid JSON.
- Old account 615299750085 is closing and is not IaC-managed. The untracked draft `terraform/modules/aws/eis-agentcore` is superseded by eis-bedrock v2.1.0; do not publish it.
- PR-Agent on project 1647 posted only on a later push (nothing on the first two heads, 2026-11-24): absence is not a pass.
- Commit in a worktree after a module ref change: the `terraform_validate` hook wipes `.terraform` and re-downloads modules while git's commit env (`GIT_INDEX_FILE`) is set; the module clones then overwrite the worktree index ("invalid ref" for every module, `fatal: unable to read <sha>`). Run `terraform init -upgrade -backend=false` in the root BEFORE `git commit`. Repair: `git read-tree HEAD` (object store is intact; `git fsck --connectivity-only` shows 0 missing afterwards).
- A partial apply (gateway created, target failed) leaves the gateway URL in the next plan's output diff; the lock stays on the MR until the fixed plan is applied.
- Reference result: gateway `rate-assistant-web-search-u7x14hw4qr`, MRs eis-bedrock !5 !6 !7, consumer !11 (merged `b16aef8`).

## GenAI request queue (added 2026-11-25)
Where the work comes from and what the team agreed. Details: memory `genai_new_account_outstanding_tickets_sheet.md` and `devops_daily_call_genai_iam_2026_11_24.md`.
- Queue = Google Sheet "Outstanding AWS tickets (GenAI new account)", fileId `1qPAfBmJhNnX1Y65ETUJtI2mzsmmvb5ndiJCxU5M1b24`. Read it live (Drive connector) and check the Jira ticket before taking an item; sheet status text lags.
- Sort the ask first: inference profile only (batch, simple) / profile + own credential / gateway (this skill) / multi-component (AgentCore runtimes, MCP servers, EC2, RDS, ECS: plan it, not a one-MR job).
- Team direction (daily call 2026-11-24, from auto-notes): one inference profile per team per model; service users `svc-<case>[-<env>]-bedrock` (e.g. `svc-rate-assistant-dev-bedrock`), inference profiles `<team>-<model>` (e.g. `openl-claude-sonnet-v4-6`), per Lucid draft a2c5d866 (memory `genai_governance_lucid_diagram_2026_11_24.md`); renaming a live IAM user = replace = new keys, check existing names first; least-privilege inline policy, generated from variables, not copied JSON; keys in Vault; a unified IAM Terraform module is planned, so keep new code easy to move onto it; service-to-service auth = OIDC/IRSA; IAM Roles Anywhere later for on-prem.

## Bedrock profile + service user request (added 2026-11-25, COEXT-112035, MR !14)
Repo `eis-genai-development/terraform`, `lower/dev/services/terraform.tfvars`. Since !12 (COEXT-111874) one block does it all:
```hcl
iam_users = {
  svc-<case>-<env>-bedrock = {
    bedrock_models = { sonnet55 = { model_id = "anthropic.claude-sonnet-5-5", tags = { ModelName = "Claude Sonnet 5.5" } } }
    tags = { Issue = "<KEY>", Team = "<Team>", Contact = "<Name>", Env = "dev", UseCase = "<...>" }
  }
}
```
- Module generates profile `<team>-<model key>-bedrock` (team = Team tag, lower-case, hyphens) and policy `<prefix>-<user>-bedrock-Policy` (get + invoke on the profile, model invoke only via profile condition, read-only list). Do not hand-write Bedrock policies in `iam_policies`; that map is for non-model access only (gateway, Cohere direct).
- Same Team + same model key on two users = one shared profile. Set `name` to keep them apart.
- **Shared-profile naming trap (2026-12-28, COEXT-114846):** a shared profile carries the union of its users' tags and the alphabetically FIRST username wins. A new user that sorts before the current first one retags the live profile (Issue, Env, Contact = cost tracking). Sort the names before choosing (`eval` after `dev` was safe, `autotest` was not); the plan must show no change on the profile.
- New user on an existing shared profile = `3 to add, 0 to change, 0 to destroy` (user, policy, attachment).
- **Real plan before the MR** (read-only, SSO profile `EIS-GenAi-Development`, from a worktree): `terraform -chdir=lower/dev/services plan -lock=false -input=false -var-file=<abs>/lower/dev/global.tfvars -var role_session_name=<name>`. Use `lower/dev/global.tfvars`, not `lower/infra/global.tfvars`. checkov on that plan always reports CKV_AWS_273 + CKV_AWS_40 for any IAM user; the repo hook does not.
- Static key or not: ask when the caller has no AWS identity. Runs longer than 1 h rule out SSO role credentials (1 h with this permission set) and role chaining (AWS caps it at 1 h).
- Separate spend on a shared profile is NOT automatic. AWS can split Bedrock cost by IAM user or role (CUR 2.0 with caller identity, tags activated as IAM principal tags: https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/iam-principal-cost-allocation.html), set up in the billing account; not confirmed for EIS. Otherwise give the user its own profile.
- Plan noise: every other identity's generated policy shows `policy -> (known after apply)` ("N to change"). Apply reported `0 changed`. Real signal = adds and destroys.
- Stale branch trap: this repo moves fast. A branch cut before a sibling merge plans DESTROYS of the sibling's resources (saw `24 to destroy`) while the pipeline is green. Before any apply: `has_conflicts`, head contains `origin/main`, plan shows 0 destroy. Fix by merging main into the branch (no force-push), redo the change in the current structure.
- One MR holds the Atlantis lock on `lower/dev/services`; a second MR's plan fails "locked by pull !N" and the pipeline goes red through the `atlantis/plan` commit status, not through a job.
- After apply (user's steps): access key -> Vault `rnd/cicd/3.0/genai-development/iam/<user>`, record rotation date, post profile ARN in the ticket. SSO permission set for local testing is not in this repo.

## Other region, eu/global routing, Fable 5.2 (added 2026-12-28, COEXT-115240, MR !18)
- `eis-bedrock` >= **v2.2.0**: each `bedrock_models` entry takes optional `region` and routing scope `eu` (besides `us`, `global`). Users sharing a profile must agree on region. Not set = provider region, no change to existing profiles.
- Several models for one team = ONE user, one key, one profile per model. Cost is still visible per model. Separate keys only when different people or tools need them.
- **Send a real call to every model in the target region BEFORE building** (`converse`, `maxTokens` 20, billed, ask first). ACTIVE/AUTHORIZED proved nothing for Fable 5.2: `data retention mode 'default' is not available for this model`. That is an account + region privacy setting (`aws_review`), not IAM and not the region. Needs the requester's AND the account owner's OK; only the user changes it. Memory `bedrock_fable_opus56_need_aws_review_retention.md`.
- In eu-north-1 GPT-6.3 Astra and GPT-6.2 Sol have only `global` routing: tell the requester that requests can leave the EU. Fable 5.2 has `eu`.
- "Does this affect others?" proof: (1) plan with the new module version and WITHOUT the new user must say "No changes"; (2) search every active iac repo for the module and its pinned version; (3) CloudWatch `AWS/Bedrock` Invocations in the target region. The "10 to change" noise applied as `0 changed`.
- Read-only plan copy: `assume_role` on the Atlantis plan role is denied for SSO users; plan from a scratch copy without that block.
- Expected plan, 1 new user + 3 new profiles: `6 to add` (user, policy, attachment, 3 profiles).
- Key E2E outside us-west-2: pass `--region eu-north-1` to `bedrock-key-e2e.py`, once per profile. Another team's profile in another region needs its own run with that region; there `--allow <their ARN>` must come back `denied`.
- `simulate-principal-policy`: one resource per call. With several ARNs the top-level result showed a false `implicitDeny`.
- `iam-key-to-vault.sh` needs `VAULT_ADDR` in front. A 403 on `secret2/metadata/...` is only the rotation label; key and secret are fine.

## Cross-account role instead of a service user (2026-11-25, GENESIS-447327, terraform !13)

Caller runs in another AWS account (EKS pod with IRSA): use a role, not an IAM user (Markuss: "no 90 day rotation").
- `lower/dev/services/terraform.tfvars`: one `iam_roles` entry = `trusted_role_arns` (exact caller role ARN, no wildcard; validation regex `^arn:aws:iam::[0-9]{12}:role/[^*?]+$`) + `bedrock_models` (same shape as `iam_users`). Code in `iam_roles_custom.tf` (raw `aws_iam_role` with `# eis-raw-ok`), `bedrock.tf` feeds `merge(var.iam_users, var.iam_roles)` into `model_access`. A key may not exist in both maps.
- Result: role `aws0aidevdev-<key>-Role`, policy `<prefix>-<key>-bedrock-Policy`, one application inference profile per model.
- Caller account: add `sts:AssumeRole` on that role ARN to the caller's IRSA policy. Atlantis autoplans only `*.tf`/`*.tfvars`: a policy `*.json` change shows `0/0 projects`, comment `atlantis plan -p <proj>`; on pto-reference always `-- -target=...` with escaped quotes (`[\"01\"]`), full plan carries a node roll.
- Plan noise: every existing identity's policy shows in-place `(known after apply)`; applies as `0 changed`.
- Test from the caller pod: boto3 `assume_role` -> `bedrock-runtime.converse(modelId=<profile ARN>)`, plus a negative check with the other role/profile.
- Marketplace `AccessDeniedException` right after first model use = account subscription propagation (~20-25 min), not IAM.

## After apply: access key, SSO, close-out (added 2026-11-30, from COEXT-112035)
1. **Read back live** (profile `EIS-GenAi-Development`, read-only): `iam get-user`, `iam list-attached-user-policies`, `bedrock get-inference-profile --inference-profile-identifier <id>` (expect `ACTIVE`; take the ARN from here, not from the apply log).
2. **Access key -> Vault: the user runs it**, never me: `bash ~/.claude/scripts/iam-key-to-vault.sh --user <svc-user> --profile EIS-GenAi-Development` (dry run), then the same with `--apply`. Writes `secret2/rnd/cicd/3.0/genai-development/iam/<svc-user>` with fields `access_key`, `secret_key` (team convention), prints key id + rotate-by date (+90 d). Refuses if a key or the Vault path exists; removes the new key again if the Vault write fails. Vault login here = `vault login -method=ldap username=<ad-user>` or a UI token at the hidden prompt, not OIDC. Add `-no-print`, otherwise `vault login` prints the token. Run the dry run first: an older Vault session may still be valid, then no login is needed (12-28: login failed on the password, old session worked; stop retrying, AD lockout). Custom metadata write is denied for the user, so the rotation date goes into the Jira comment.
3. **Check** key id in AWS = `access_key` in Vault with an in-shell compare (the harness redacts key ids in output).
   Then prove it with real calls when the user asks for an E2E: `VAULT_ADDR=... uv run --no-project --with boto3 python ~/.claude/scripts/bedrock-key-e2e.py --user <svc-user> --allow <profile ARN> --deny <other profile ARN> --deny us.<model id> [--gateway-denied <mcp url>]` (key stays in memory, few tokens billed). The plain model id must be denied: tell the team to use the profile ARN as model id.
4. **SSO for local testing** is not Terraform. One AD group per team (`aws_pnt_<team>@exigengroup.com`) mapped by Aurimas to permission set `EISBedrockModelsProfiles` on the account; members added by an EISHELP Access Request. Who has access, without Identity Center admin: memory `genai_sso_access_check_without_idc_admin.md`.
5. **Vault read access:** the requester opens their own EISHELP access request (precedent COEXT-113287); we only give path + fields.
6. **Jira comment** (user posts): profile name + ARN, service user, Vault path + field names, key date + rotate-by date, open items, ask for one test call.
7. After a squash merge the local feature branch is "not fully merged" for git forever; prove `git diff <branch> origin/main` is empty, then the user force-removes it (guard R8 stops me).

## PROD GenAI account 236280551743 is NOT in Terraform (added 2026-12-08, COEXT-114114)
- No repo in group 1711 manages it (grep genai/bedrock/dochub: only `eis-genai-development` = dev 358594315652). Profiles are hand-made, us-west-2, named `team-<team>-<model>-usw2-PROD`, tags `Type=Model, ModelName, UseCase, Team, Env=PROD, TeamID=aws_pnt_<team>@exigengroup.com, Contact`. Do not propose a TF MR; copy the tag set from an existing profile (`bedrock list-tags-for-resource`).
- Profile: `bedrock create-inference-profile --model-source copyFrom=arn:aws:bedrock:us-west-2:236280551743:inference-profile/us.<model-id>` (system profiles `us.anthropic.claude-haiku-5-5`, `us.openai.gpt-5.6-luna`, list with `--type-equals SYSTEM_DEFINED`). Prod mutation: write a one-file script (`change-runs/jira-routine/<KEY>.create-profiles.sh`), user cats then runs it; I never run it. Profiles are free, usage is billed.
- Pre-check, read-only: `bedrock get-foundation-model-availability --model-id <id>` (want `authorizationStatus AUTHORIZED`; `agreementAvailability NOT_AVAILABLE` is normal). On dev AUTHORIZED still gave a Marketplace 403 at invoke time (11-26), so ALWAYS prove with `bedrock-runtime converse --model-id <new profile ARN> --inference-config '{"maxTokens":20}'`. Prod passed first time for Haiku 5.5 and Luna 5.6.
- Credential: only Bedrock user = `aws-bedrock-eis` (group `aws-bedrock-eis-mg-group` -> `AmazonBedrockLimitedAccess` = InvokeModel on `*`), so new profile ARNs need no policy change. Prove with `iam simulate-principal-policy` (ignores SCPs); not proof the app's Vault key is this user.
- zsh trap: `P="--profile X --region Y"; aws ... $P` fails "Unknown options"; use an array `P=(--profile X --region Y)` and `"${P[@]}"`.
- Draft: say what was proven (admin-role invoke, simulate) vs assumed (app key = aws-bedrock-eis). Never "Not done: credentials" before reading the IAM user.

## GenAI PROD 236280551743: profile ARNs, no IaC (added 2026-12-08, COEXT-114114)
Prod is NOT in Terraform: no repo in group 1711 manages it (dev is `eis-genai-development`). All prod app profiles are console/CLI-made.
1. `aws sso login --profile EIS-GenAi-Production` (us-west-2). Read first: `aws bedrock list-inference-profiles --type-equals APPLICATION` -> naming `team-<team>-<app>-<model>-usw2-PROD`, tags Type/ModelName/UseCase/Team/Env/TeamID/Contact. Copy tags from the team's existing profile (DocHub old one: 8g13fb2ptgeh, Haiku 4.5).
2. Model access: `aws bedrock get-foundation-model-availability --model-id <id>` -> AUTHORIZED/AVAILABLE. Only a real invoke rules out the Marketplace 403 (dev Luna hit it 11-26; prod Luna did not, 12-08).
3. Create = user-run script (prod mutation): `prod-create-profiles-example.sh` in this dir, `copyFrom` the system profile `us.<vendor>.<model>`, add tag `Issue=<KEY>`.
4. Verify: `get-inference-profile` ACTIVE + `bedrock-runtime converse --model-id <profile ARN>` returns text.
5. Credential: prod has ONE Bedrock IAM user, `aws-bedrock-eis` (group `aws-bedrock-eis-mg-group` -> AWS `AmazonBedrockLimitedAccess`, InvokeModel on `*`; inline `BedrockRerankAccess`). New profiles need no policy change: prove with `aws iam simulate-principal-policy --policy-source-arn arn:aws:iam::236280551743:user/aws-bedrock-eis --action-names bedrock:InvokeModel --resource-arns <profile ARNs>`. SCPs not covered by simulate.
6. Draft: ARNs + ACTIVE + invoke OK + tags + creds line; close after requester confirms from the app. ~30 min end to end.
