---
name: keycloak-oidc-idp-simulator
description: Use when an app's SSO/OIDC login POC is blocked on the real IdP (CyberArk Identity apps not created yet, "simulate CyberArk", "test login without CyberArk", "Keycloak as stand-in IdP", "let me log in with my EIS/AD account to the POC"), or when adding/changing the pref-dev Keycloak simulator (components-playground/cyberark-sim), its realm, test users or EIS AD (LDAPS) federation. Reference build COINT-21591 POC-B (Argo CD), 2026-10-29.
---

# Keycloak as OIDC IdP stand-in (pref-dev)

Proves the APP side (login flow, PKCE, groups claim, RBAC, CLI SSO, logout, timeout) against any standards OIDC IdP. Never claim it proves CyberArk: SWS recording, MFA, real claim format (single-group STRING), real issuer stay open.

Reference: `iac/argocd/argocd` `components-playground/cyberark-sim` (+ `components-playground/argo-cd` oidc.config), MRs !578 !579 !580 !582, doc `iac/docs/COINT-21591-poc-b-keycloak-sim.md`, memory `coint21591-poc-b-cyberark-oidc`.

## Scope: apps that do their own OIDC only
Fits self-hosted apps (Argo CD, Headlamp, Grafana...). Does NOT fit AWS-managed apps that authenticate only via IAM Identity Center (EKS Argo CD capability, Q Business): there, Keycloak can only act as the IdC's external SAML IdP. That needs an ORG instance you own whose current source is the built-in directory. Check the source first (memory `aws-idc-identity-source-check-before-switch`); eis-pnt and the EIS org do not qualify. COINT-21592 option B was dropped on 2026-10-29 for this reason.

## Build (one MR, playground first)
1. Component = wrapper chart, dependency codecentric `keycloakx` (7.4.0 -> Keycloak 26.8.1; pin `image.digest`, get it from the quay registry API, not memory).
   - `command: [/opt/keycloak/bin/kc.sh, start-dev, --import-realm]`, `database.vendor: dev-file`, `cache.stack: custom` (default jdbc-ping needs a DB), `proxy.mode: xforwarded`, `http.relativePath: "/"`, `KC_HOSTNAME=https://<host>` (literal: subchart `tpl` cannot see parent values).
   - Realm JSON in `files/`, ConfigMap mounted at `/opt/keycloak/data/import`; secrets as `${ENV}` placeholders (Keycloak substitutes env vars on import), env from one ExternalSecret.
   - VirtualService on `istio-system/cluster-gw` routing ONLY `/realms/<realm>/` and `/resources/` (admin console + master realm unreachable); admin work via `kubectl exec ... kcadm.sh`.
2. Realm: shape it like the real IdP. For CyberArk: `groups` claim with plain AD names from a CLIENT protocol mapper (`oidc-group-membership-mapper`, full.path false), NO `groups` client scope (CyberArk's discovery lists none). Do not define `clientScopes` in the import: it replaces the built-in ones (profile/email/basic) and breaks `sub`/`invalid_scope`.
   - Clients: web (confidential, PKCE S256, exact redirect) + CLI (public, PKCE, `http://localhost:8085|8086/auth/callback`).
   - `bruteForceProtected` + `failureFactor: 3`, `waitIncrementSeconds: 900`; `accessTokenLifespan: 300` makes timeout tests fast.
   - Local test users per role + one in no group + one in two groups.
3. EIS AD federation (optional, real users): `components.org.keycloak.storage.UserStorageProvider` ldap provider, `vendor ad`, `editMode READ_ONLY`, `ldaps://exigengroup.com:636`, bind `CN=ldap,CN=users,DC=exigengroup,DC=com` (SM `aws0prefdeveks01/sonarqube/ldap` property `password`), `useTruststoreSpi always`, AD root CA PEM mounted in `/opt/keycloak/conf/truststores`. `customUserSearchFilter` = OR of `(memberOf=<group DN>)` so only POC members can authenticate; group-ldap-mapper with `groups.ldap.filter (cn=<prefix>*)`, `groups.dn` = the OU, `groups.path /ad` (avoids clash with same-named local groups). Define the user-attribute mappers (username sAMAccountName, email mail, givenName, sn) explicitly. Group DNs: memory `macos-ldapsearch-ignores-cacert`.
4. App side: issuer = `https://<host>/realms/<realm>` (same URL for browser and pod: internal ALB hairpin works on pref-dev), clientID/cliClientID + allowedAudiences, PKCE, `logoutURL` = end_session with `{{token}}`/`{{logoutRedirectURL}}`, RBAC `policy.default: ""`. Swap to the real IdP later = issuer/client IDs/secret only.
5. Secrets: user creates the SM secret BEFORE merge with a generator one-liner that prints only the ARN (`python3 -I -c '...secrets.choice...' | aws secretsmanager create-secret ... --secret-string file:///dev/stdin`); verify keys + `[A-Za-z0-9]` + lengths with a pipe that never prints values. Test-user passwords: `... | jq -r .<key> | pbcopy`, never echo.

## Verify before handing the MR back
- Render with the cluster values too: `helm template <c> <chart> -f clusters/<cluster>/values.yaml -f clusters/<cluster>/<c>/values.yaml` (cluster-wide keys like `secretPath` override yours: memory `argocd-cluster-values-key-collision`).
- Local boot with the pinned image, dummy env, realm + CA mounted: logs `Realm '<r>' imported`; admin API: client secret substituted (not literal `${`), group membership, mapper list (no duplicates), `testLDAPConnection action=testConnection` 204 (dummy bind -> `AuthenticationFailure` is expected). `docker rm -f` after.
- Security review first, then ready: if hardening commits are still coming, keep the MR Draft (memory `feedback-out-of-band-prereqs-before-mr-handoff`).

## Live checks after merge + hub refresh
- `curl .../realms/<r>/.well-known/openid-configuration` issuer exact; app `/auth/login` = 303 to Keycloak with `code_challenge_method=S256`; admin paths 404.
- In pod: `kcadm.sh config credentials --server http://localhost:8080 --realm master --user admin --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"` (env, never printed), then `get realms/<r>`, `get components -q type=org.keycloak.storage.UserStorageProvider`, `create testLDAPConnection -s action=testAuthentication -s bindCredential="**********" -s componentId=<id>` (stored credential), `get users` (lists AD users matching the filter, not proof they logged in).
- Groups: `grpc.request.claims` omits `groups`; read the `Web login successful` line (memory `argocd-server-log-omits-groups-claim`), UI User Info or `clients/<id>/evaluate-scopes/generate-example-id-token?userId=`.

## Gotchas
- Sim is kinder than real CyberArk (COINT-21591, 2026-12-21): Keycloak sends `groups` and one issuer for web+CLI clients; CyberArk sends no groups unless the app has a claim mapping, and each app has its own issuer (separate CLI app unusable in Argo CD). A sim PASS on RBAC/CLI says nothing about the real tenant: ask for the groups claim + single-app CLI redirect up front. See memory `reference-cyberark-identity-oidc-per-app-traps`.
- A realm ConfigMap change does not restart the pod: `kubectl --context pref-dev -n cyberark-sim delete pod <name>-keycloakx-0` (user runs; re-import from git). Follow-up: checksum annotation.
- PR-Agent claimed `--import-realm` was removed in Keycloak 25+: false (26.8.1 `--help` lists it); verify bot claims against the pinned image.
- Squash-merged branch + follow-up commits = conflict: new branch from `origin/main`, cherry-pick, new MR (no force push).
- Login with the AD username (sAMAccountName), not the email; 3 wrong passwords lock the Keycloak user for 15 min (AD account unaffected).

## Login test run sheet (user runs logins) (2026-12-07)
- Agents never log in, not even poc-* users. Hand a run sheet: row = criterion, user, steps, expected, what to record.
- Test values: point to `components-playground/cyberark-sim/files/cyberark-mock-realm.json` `.users[n].credentials[0].value`; never copy.
- One private window per user (Keycloak SSO cookie logs the previous user back in).
- Unassigned user (poc-none): simulator gives an empty Argo CD session, not `access_denied`.
- Reference: `~/.claude/change-runs/jira-routine/COINT-21591.handover-2026-12-07.md`.

## Token timeout test (2026-12-07)
- Argo CD refreshes id_token silently at exp (300 s here). Test: cookie value changes after 6 min; login page only after SSO idle 1800 s (close tab) or max 36000 s.
- Memory `argocd-oidc-silent-refresh-at-id-token-exp`.

## Real-IdP e2e battery for Argo CD (after the swap from the simulator) (2026-12-22, COINT-21591)
Order matters; each step names its proof. The user does every credential entry (ego-browser: `task.handOff()`, then `takeOverTaskSpace`).
1. Config live first: `argocd-rbac-cm` scopes + policy on the cluster show the merged values. Only then ask for a login.
2. Remove temporary email/user rules before calling group RBAC proven; an email rule hides a broken group mapping.
3. Login: `Web login successful` log line has `groups`; User Info lists only the group.
4. Rights: `argocd admin settings rbac can` for each group and for the email; `/api/v1/account/can-i/...` in the session.
5. Logout: click Log out, then check three things separately: final URL (IdP error page = post-logout URI not registered), `/api/v1/applications` = 401, new login asks for credentials (IdP session ended).
6. Re-login, then group all `level=(warning|error|fatal)` lines per component for 24 h and date each group before blaming the change.
7. Revocation: two logins give two different `jti`; after logout Redis has `revoked-token|<first jti>` with a TTL. Same `jti` twice = IdP sends a fixed value, next login would be rejected.
- `invalid state in 'argocd.token' cookie`: memory `argocd-oidc-invalid-state-double-login`.
- ego-browser refuses CDP cookie reads: skip, do not enable the flag.
- Policy evaluation is not a login test: keep rw/r marked untested until a real member logs in.
