---
name: headlamp-cyberark-oidc-integration
description: End-to-end playbook for putting Headlamp behind CyberArk Identity ("Idira") OIDC on an EIS EKS cluster — CyberArk app + AD groups, headlamp-oidc secret, the mandatory patched Headlamp image (client_secret_post), the EKS identity-provider cutover with its parallel destroy/create race, name-based RBAC bindings, and full E2E verification. Use when a ticket says "headlamp should work only via CA/CyberArk", when integrating any EIS dashboard with CyberArk OIDC, when a Headlamp login loops with invalid_grant "supplied code does not match known request", when a CyberArk callback returns access_denied "user not allowed access to app", when the SWS "extension isn't installed" gate blocks login, or when a working OIDC login still gets 401 from the Kubernetes API. Reference: COEXT-108018, aws0caatesteks01, 2026-08-10.
---

# Headlamp ↔ CyberArk Identity OIDC integration

Full runbook with commands, diffs, and evidence: **GUIDE.md in this skill directory**.
This file = decision-critical facts only.

## The 6 phases (order matters)

1. **External asks first** (lead time): AD groups `headlamp_<env>_{admin,rw,r}`, CyberArk OIDC app, app access granted to those groups, a test user IN a group. Redirect URI = exact `https://headlamp-monitoring.<domain>/oidc-callback`. **Client secret MUST be alphanumeric-only** (see Trap 1). Also ask explicitly for a **`groups` claim mapping on the app**: app access for AD groups does NOT put groups in the token (Argo CD app 2026-12-21 had none). Each CyberArk app has its own issuer. Facts: memory `reference-cyberark-identity-oidc-per-app-traps`.
2. **headlamp-oidc secret** (SM → ESO → pod env): 4 keys `OIDC_CLIENT_ID/SECRET/ISSUER_URL/SCOPES`; issuer keeps its **trailing slash** (byte-match token `iss`); scopes = `openid profile email`. Then force ESO sync + rollout restart. If the secret resource is owned by old Cognito Terraform (`cognito.clients.*` in infra/services), DETACH it or a later apply reverts your value.
3. **Patched Headlamp image** — non-negotiable, no upstream flag exists (verified through v0.44.0; tracking [headlamp#7064](https://github.com/kubernetes-sigs/headlamp/issues/7064)). Patch = `Endpoint.AuthStyle = oauth2.AuthStyleInParams` at BOTH sites: `backend/cmd/headlamp.go` login flow (~L731 in v0.40.0) and `backend/pkg/auth/auth.go` GetNewToken refresh flow (~L188). Build backend-only (`CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build ./cmd`), overlay on official image, push to account ECR (nodes have `AmazonEC2ContainerRegistryReadOnly`), set `headlamp.image.{registry,repository,tag}` in argocd cluster values. Patched-build log fingerprint: source paths start `github.com/kubernetes-sigs/headlamp/...`.
4. **EKS IdP cutover** (Terraform, `lower/<stage>/services/terraform.tfvars`): replace `oidc_preset="cognito"` with `oidc = { cyberark = { client_id, issuer_url (trailing slash), groups_claim="groups", username_claim="email" } }`. **One OIDC IdP per EKS cluster — this kills Cognito-token k8s access; announce it.**
5. **RBAC bindings** (argocd `clusters/<c>/oidc/values.yaml`): subjects = plain AD group NAMES (`headlamp_caa-uat_admin`), NOT `exigengroup.com//S-1-5-21-…` SIDs (that format was Cognito SAML passthrough). CyberArk emits `groups` claim with names — as a scalar STRING for single-group users (k8s accepts it; multi-group shape unverified).
6. **E2E**: login via CyberArk (+SWS extension if Step-recording policy) → pods page of target namespace renders. Negative: old IdP path dead. For stakeholder proof record a screen video — **Incognito window** (else a cached session proves nothing) with the **URL bar visible** so the handoff to `<tenant>.id.cyberark.cloud` is on camera; `open -a "Screenshot"` or `screencapture -v -V 90 out.mov` (needs Screen Recording permission). Full shot list: GUIDE.md §12.

## The traps (each cost hours — read before starting)

1. **Special-char client secret = 100% login failure.** Go oauth2 auto-detect sends attempt #1 as HTTP Basic with `url.QueryEscape`d creds; CyberArk does NOT url-decode → rejects creds AND **burns the single-use code**; the automatic form-param retry then gets `invalid_grant "supplied code does not match known request"`. Style never caches (fresh Config per login). Fix = patch (phase 3) + alnum secret. Full mechanism: memory `cyberark-oidc-go-client-secret-trap`.
2. **The same `invalid_grant` log line has TWO meanings.** Headlamp ≤v0.44 never checks the callback's `error` param — an `access_denied` callback (no code) still triggers an exchange with an EMPTY code → identical log. Look at the browser's callback URL to tell them apart. `access_denied: user not allowed access to app` = CyberArk app-assignment/AD-membership missing, nothing else.
3. **EKS IdP swap: Terraform destroys+creates IN PARALLEL and EKS rejects the create** (`InvalidParameterException: Multiple Identity provider configs are not supported`) while the old config is still disassociating — leaving the cluster with ZERO IdPs. Recovery = re-plan + re-apply after the destroy completes (create alone succeeds). Budget ~40 min; expect the two-step.
4. **Applied-but-unmerged MR drift**: if another MR was atlantis-applied on the same dir but never merged, your branch (off main) plans to REVERT its live resources ("not in configuration") — we nearly destroyed the bld01 egress lockdown. Merge that MR first, rebase, re-plan. READ EVERY DESTROY LINE.
5. **Surgical applies work**: `atlantis plan -p <proj> -- -target='module.eks["01"].module.eks.aws_eks_identity_provider_config.this'` then plain `atlantis apply -p <proj>` applies the stored targeted plan — used to exclude unrelated drift the user refused to apply.
6. **`atlantis unlock` comment** on the lock-holding MR releases ALL its locks + discards plans (re-creatable later with one `atlantis plan`). Works when the classifier/UI path doesn't.
7. **SWS ≠ Identity extension.** "The Idira Secure Web Sessions extension isn't installed" needs the separate SWS Chrome extension (`ohfinlfcbaehgokpmkjcmkgdcbgamgln`), not the CyberArk Identity one. Both coexist.
8. **Login works but k8s 401s** = the cluster's IdP still points at the old issuer — phase 4 missing. Two trust relationships, not one.

## Debug toolkit (reusable anywhere OIDC)

- **Fresh code without the app consuming it**: handcraft the /Authorize URL with an unknown `state` — app rejects callback WITHOUT exchanging; grab code from URL bar, exchange manually within ~1 min.
- **Exchange without seeing creds**: `kubectl exec` (busybox wget) or throwaway `curlimages/curl` pod with `envFrom: secretRef` — `$OIDC_CLIENT_ID/$OIDC_CLIENT_SECRET` stay server-side.
- **CyberArk conflates errors**: garbage code + wrong creds BOTH return "code does not match known request" — only a fresh VALID code discriminates credential problems.
- **Secret charset check, value-blind**: `printf "%s" "$SECRET" | tr -d "A-Za-z0-9._~-"` — leftovers are what QueryEscape mangles.
- Discovery doc = `https://<tenant>.id.cyberark.cloud/<app_id>/.well-known/openid-configuration` (also `/OAuth2/GetMeta?serviceName=<app_id>`); redirect whitelist is NOT visible there — probe /Authorize with candidate redirect_uris (no auth needed; `invalid redirect` = not whitelisted).

## Colleague FAQ: "why the custom image / who is the build user / how do I pull it?"

Answer from repo, not memory: `argocd/argocd` `clusters/aws0caatesteks01/headlamp/values.yaml` (comment block = the why; commit `c81c41a`).
- **Why**: trap 1 above. Temporary until headlamp#7064 merges; then drop `headlamp.image.*` override.
- **Image**: `691064586749.dkr.ecr.us-west-2.amazonaws.com/eis/headlamp:v0.40.0-eis.1`, upstream v0.40.0 + AuthStyleInParams at both sites.
- **Build user: none.** Hand-built backend-only, no CI job, no service account. Cluster pull = node role `AmazonEC2ContainerRegistryReadOnly`. Cross-account pull policy on that ECR repo NOT verified: check before promising a colleague pull access.
- **Best advice to other teams**: rebuild from the two patch sites and push to their own registry; do not hand out our ECR creds.
- **Mirror**: also at `aws0caanexus01.infra.aws0.caa-eis.cloud:5002/eis/headlamp:v0.40.0-eis.1` (CAA Nexus hosted staging, same digest, amd64 only). Share that path + a Nexus read user instead of ECR creds.
- **Mirror recipe** (ECR->Nexus 5002, digest-verified): memory `nexus_hosts_docker_ports_and_image_mirror`. amd64 only; user does `docker login` in Terminal panel, check `docker-credential-desktop list`. Scan image (docker export + grep internal strings) before any public push.
- Refs: Jira COEXT-108018, https://github.com/kubernetes-sigs/headlamp/issues/7064

## Colleague FAQ: "callback after sign-in times out" (ERR_CONNECTION_TIMED_OUT)

Not an OIDC fault. A redirect-URI, secret or group problem shows a CyberArk error page (`access_denied`, `invalid_grant`), never a browser timeout. Timeout = DNS resolved, TCP hung. Triage in order: `dig +short <host>` (private 10.x = needs VPN/route), `curl -m10 -o /dev/null -w '%{http_code}' https://<host>/`, `nc -z -G4 <ip> 443`. All closed on VPN = ALB SG / spoke routing owned by whoever owns that account (e.g. BCIC, SaaS network account AWS02, not in our IaC). CyberArk app/redirect-URI questions go to Denys Zvenyhorodskyi. Memory: `bcic-headlamp-private-alb-timeout`.

## Related

Memories: `cyberark-oidc-go-client-secret-trap`, `project_coext108018_headlamp_caa_uat`, `reference_headlamp-oidc-fqdn-pattern`. Skills: `atlantis-lock-troubleshooting` (locks), repo skill `atlantis-debug` (credit-agricole). Upstream tracking: headlamp#7064 — retire the custom image when merged.

## Reverting a cluster to Cognito (CyberArk app removed/dead) - verified COEXT-111052, 2026-10-08

Symptom: Headlamp login `400 unknown app <app>`; probe `https://<tenant>.id.cyberark.cloud/<app>/.well-known/openid-configuration` (tenant root 200, app 400). Three links must flip, in this order:
1. **argocd** `clusters/<c>/oidc/values.yaml`: revert the CyberArk-names commit (bindings back to `exigengroup.com//S-1-5-21-...` SIDs).
2. **infra/services secret**: TF does not see the out-of-band version, plan says "No changes" -> `atlantis plan -p lower-infra-services -- -replace='module.cognito[0].aws_secretsmanager_secret_version.this["<client>"]'`. Atlantis refuses commands on a merged MR: use a new MR with a comment-only tfvars change. Template `OIDC_SCOPES` must be `openid profile email` (Cognito rejects `groups` -> callback `invalid_scope`).
3. **EKS IdP** (`lower/<stage>/services/terraform.tfvars`): `oidc_preset="cognito"` replaces the `oidc` block. Same trap 3 race in reverse: 409 leaves ZERO IdPs; wait for `aws eks describe-update` Successful, re-plan (1 add), re-apply.
Then ESO force-sync annotation + `rollout restart deploy/headlamp` (deploy-guard needs the user's Proceed; use an isolated KUBECONFIG, default context may be another cluster).
E2E without creds: `curl -I "https://<host>/oidc?cluster=main&dst=%2Fc%2Fmain"` -> 302 to Cognito with right client/redirect/scope; replay that URL -> 302 to `portal.sso...amazonaws.com/saml/assertion`; same URL with `groups` -> `invalid_scope` (negative control). User does the real login + pods page. Memories: `cyberark-unknown-app-headlamp-coext111052`, `cognito-client-scopes-no-groups`, `tf-secret-version-oob-drift-replace`.

## Cognito path: ONE user cannot log in (triage, verified COEXT-113433 AFA dev, 2026-11-23)

**Tool:** `bash ~/.claude/scripts/cognito-login-triage.sh --cog-profile <p> --pool <id> --idc-profile <p> --email <mail>` runs steps 4-5 and prints a VERDICT (`--selftest` available; live-verified 2026-11-24). Steps below = the manual version and the checks it does not cover.

Check which IdP first: `kubectl --context <c> -n monitoring get secret headlamp-oidc-secret -o jsonpath='{.data.OIDC_ISSUER_URL}' | base64 -d` (cognito-idp... = this section; cyberark = sections above). Read-only, no secret values printed. Order:
1. **Headlamp up?** `curl -s -m10 -o /dev/null -D - "https://<host>/oidc?cluster=main&dst=%2Fc%2Fmain" | grep -i -E '^(HTTP|location)'` -> 302 to `<domain>.auth.<region>.amazoncognito.com/oauth2/authorize` with right redirect. Duplicate `scope=openid+openid+...` is normal.
2. **Wiring:** secret `OIDC_CLIENT_ID` == `cognito-idp describe-user-pool-client` (`jq 'del(.ClientSecret)'`), callback URL = `https://<host>/oidc-callback`, secret charset check value-blind (above). Do not flag EKS `groupsClaim=cognito:groups` vs SAML `custom:groups` as a mismatch: Lambda `cognito-pre-auth-groups` bridges it.
3. **Lambda errors:** `aws logs filter-log-events --log-group-name /aws/lambda/cognito-pre-auth-groups` (3-day retention). 0 errors = failure is before token generation.
4. **Pool user present?** `cognito-idp list-users --filter 'email = "<mail>"'` and list all (federated names `SSO_<user>`). Absent = never got past the SAML step -> IdC side. Present with empty `custom:groups` = group not in the assertion. Pool facts: `email` is a REQUIRED attribute; `custom:groups` max 2048 chars (largest real value was 1371).
5. **IdC identity store** (profile `EIS-IaC-idc`, store `d-90676df1bc`, see memory eis-idc-group-names-exigengroup-suffix): groups are `headlamp_<env>_{admin,rw,r}@exigengroup.com`; find the user BY EMAIL in a saved `list-users` JSON (UserName is `first.last@exigengroup.com`, not the ticket's AD name); then `list-group-memberships-for-member`. No user, or user without the group = AD side (group member on a different AD object, or sync pending). Member accounts cannot `sso-admin list-applications`: IdC SAML app assignment needs the owner account (455655288646) / IdC admin.
   **Then read `UserStatus` and compare emails (COEXT-113433, 2026-12-30).** Expected `_pwc`-style account absent while an old user with the same email is `DISABLED` = the stale IdC record most likely blocks the sync: username and email must be unique in IdC, and a user that stops syncing is disabled after 28 days but keeps its record and old email, even when AD has a new one. Fix = IdC admin deletes the stale user in IdC only (cannot be undone; first check 0 groups, accounts, apps). Confirm with the AD sync error log if available; without it call the cause likely, not proven.
6. **Hand back:** exact error URL/text from the user (ask early, screenshots do not survive Jira pastes), AD team to add the account IdC actually syncs, retry in Incognito after sync. Draft the Jira reply with skill `eramadan-voice`; never post.

Traps hit: `aws ... $A list-...` with `A="aws --profile ..."` fails in zsh (no word split) and a flag placed before the subcommand gives `Found invalid choice`: write a `bash` script in the scratchpad with a `c(){ aws ... "$@"; }` helper. `| head -N` silently truncated the last section of a multi-part script: write to a file, head per section. Never loop several SSO profiles to find one with rights (classifier denies; memory feedback-auto-mode-denies-sso-profile-probing).
