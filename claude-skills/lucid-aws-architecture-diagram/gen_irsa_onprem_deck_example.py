#!/usr/bin/env python3
"""Standard Import JSON for COINT-21929 (self-hosted IRSA), 5 pages. python3 -I gen_coint21929.py > spec.json"""
import json

K8 = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/"
CTRL = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/control_plane_components/labeled/"
IMG = {
    "api": CTRL + "api-128.png",
    "pod": K8 + "pod-128.png",
    "sa": K8 + "sa-128.png",
    "deploy": K8 + "deploy-128.png",
    "secret": K8 + "secret-128.png",
    # hashicorp-vault.png returned 404 on jsdelivr; per brief the Kubernetes logo is the fallback
    "vault": "https://raw.githubusercontent.com/cncf/artwork/main/projects/kubernetes/icon/color/kubernetes-icon-color.png",
    "k8s": "https://raw.githubusercontent.com/cncf/artwork/main/projects/kubernetes/icon/color/kubernetes-icon-color.png",
}
AWS = {
    "iam": "ArchAWSIdentityandAccessManagementAWS2024",
    "role": "ResAWSIdentityAccessManagementRoleAWS2024",
    "sts": "ResAWSIdentityAccessManagementAWSSTSAWS2024",
    "bucket": "ResAmazonSimpleStorageServiceGeneralpurposebucketAWS2024",
    "s3": "ArchAmazonSimpleStorageServiceAWS2024",
    "sqs": "ArchAmazonSimpleQueueServiceAWS2024",
    "sm": "ArchAWSSecretsManagerAWS2024",
    "trail": "ArchAWSCloudTrailAWS2024",
    "anywhere": "ResAWSIdentityAccessManagementIAMRolesAnywhereAWS2024",
    "cloud": "AWSCloudAWS2024",
}
# role -> (stroke, fill)
ROLE = {
    "blue": ("#2D6CDF", "#EAF2FF"),
    "orange": ("#ED7100", "#FFF4EA"),
    "green": ("#1A7F37", "#E6F4EA"),
    "amber": ("#B7791F", "#FFF6DB"),
    "red": ("#C62828", "#FDECEC"),
    "grey": ("#6B7280", "#F3F4F6"),
    "white": ("#9CA3AF", "#FFFFFF"),
}
INK = "#3A414A"
NOSTROKE = {"color": "#00000000", "width": 0, "style": "solid"}


def para(inner, px, align="center"):
    return '<p style="font-size:%dpx;text-align:%s">%s</p>' % (px, align, inner)


def span(px, text, bold=False, color=None):
    inner = "<b>%s</b>" % text if bold else text
    style = "font-size:%dpx" % px + (";color:%s" % color if color else "")
    return '<span style="%s">%s</span>' % (style, inner)


def title_detail(title, detail, align="left", tpx=15, dpx=13):
    parts = []
    if title:
        parts.append(span(tpx, title, bold=True))
    if detail:
        parts.append(span(dpx, detail) if not title else "<br>" + span(dpx, detail))
    return para("".join(parts), dpx, align)


class Pg:
    def __init__(self, n, title, sub):
        self.n = n
        self.pre = "p%d" % n
        self.shapes = []
        self.lines = []
        self.geo = {}
        self.shapes.append({"id": self.i("ttl"), "type": "text", "boundingBox": {"x": 40, "y": 16, "w": 1820, "h": 40},
                            "text": para(span(24, title, bold=True), 24, "left")})
        self.shapes.append({"id": self.i("sub"), "type": "text", "boundingBox": {"x": 40, "y": 58, "w": 1820, "h": 24},
                            "text": para(span(13, sub, color="#6B7280"), 13, "left")})

    def i(self, k):
        return "%s_%s" % (self.pre, k)

    def add(self, key, shape, x, y, w, h):
        shape["id"] = self.i(key)
        shape["boundingBox"] = {"x": x, "y": y, "w": w, "h": h}
        self.shapes.append(shape)
        self.geo[key] = (x, y, w, h)

    def box(self, key, x, y, w, h, title, detail, role="blue", align="left", tpx=15, dpx=13):
        s, f = ROLE[role]
        shape = {"type": "rectangle", "text": title_detail(title, detail, align, tpx, dpx),
                 "style": {"fill": {"type": "color", "color": f}, "stroke": {"color": s, "width": 2, "style": "solid"}}}
        self.add(key, shape, x, y, w, h)

    def container(self, key, x, y, w, h, title, role="blue", fill=None):
        s, f = ROLE[role]
        self.add(key, {"type": "rectangleContainer", "containerTitle": {"text": title},
                       "style": {"fill": {"type": "color", "color": fill or f},
                                 "stroke": {"color": s, "width": 2, "style": "solid"}}}, x, y, w, h)

    def aws_container(self, key, x, y, w, h, title):
        self.add(key, {"type": "namedContainer", "className": AWS["cloud"],
                       "text": para(span(15, title, bold=True), 15, "left")}, x, y, w, h)

    def icon(self, key, kind, x, y, cap_title=None, cap_detail=None, size=76, capw=170, caph=90):
        """Icon at (x,y) plus caption shape <key>t under it. kind = AWS alias or IMG key."""
        if kind in AWS:
            shape = {"type": "namedShape", "className": AWS[kind], "text": " "}
        else:
            shape = {"type": "image", "image": {"type": "image", "url": IMG[kind]}, "stroke": NOSTROKE}
        self.add(key, shape, x, y, size, size)
        cap = ""
        if cap_title:
            cap += span(14, cap_title, bold=True)
        if cap_detail:
            cap += ("<br>" if cap_title else "") + span(12, cap_detail)
        if cap:
            cx = x + size / 2.0
            self.add(key + "t", {"type": "text", "text": para(cap, 12, "center")},
                     int(cx - capw / 2.0), y + size + 6, capw, caph)
        return key

    def text(self, key, x, y, w, h, html):
        self.add(key, {"type": "text", "text": html}, x, y, w, h)

    def table(self, key, x, y, w, h, rows, fill_fn):
        cells = []
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                cell = {"xPosition": c, "yPosition": r, "text": v}
                fill = fill_fn(r, c)
                if fill:
                    cell["style"] = {"fill": {"type": "color", "color": fill}}
                cells.append(cell)
        self.add(key, {"type": "table", "rowCount": len(rows), "colCount": len(rows[0]), "cells": cells}, x, y, w, h)

    def _ep(self, target, pos, style):
        if isinstance(target, tuple):  # absolute point
            return {"type": "positionEndpoint", "style": style, "position": {"x": target[0], "y": target[1]}}
        return {"type": "shapeEndpoint", "style": style, "shapeId": self.i(target),
                "position": {"x": pos[0], "y": pos[1]}}

    def line(self, key, a, b, pa=(1, 0.5), pb=(0, 0.5), color=INK, dashed=False, label=None, lpos=0.5, side="top", width=2):
        ln = {"id": self.i("L" + key), "lineType": "straight",
              "endpoint1": self._ep(a, pa, "none"), "endpoint2": self._ep(b, pb, "arrow"),
              "stroke": {"color": color, "width": width, "style": "dashed" if dashed else "solid"}}
        if label:
            ln["text"] = [{"text": '<span style="font-size:12px">%s</span>' % label, "position": lpos, "side": side}]
        self.lines.append(ln)

    def out(self):
        return {"id": self.pre, "title": self.title_text, "shapes": self.shapes, "lines": self.lines}


pages = []


def page(n, title, sub):
    p = Pg(n, title, sub)
    p.title_text = title
    pages.append(p)
    return p


# ============================================================ PAGE 1
p = page(1, "1 What we reuse from GENESIS-437348",
         "Same pod token mechanism, different verifier. Source: ADR GENESIS-437348 + gap analysis 2026-10-27, AWS and Kubernetes docs. Not tested live.")
p.icon("pod", "pod", 60, 130, "Pod with ServiceAccount", None, caph=40, capw=190)
p.icon("api", "api", 460, 130, None, "Kubernetes signs a short-lived JWT (projected ServiceAccount token)", capw=260, caph=70)
p.box("up", 900, 100, 560, 90, "ADR GENESIS-437348 (S2S)",
      "ms-security verifies the JWT against the cluster JWKS, maps it to a Genesis service user", "blue")
p.icon("sts", "sts", 800, 230, "AWS STS", None, capw=120, caph=30)
p.box("lo", 960, 230, 500, 100, "COINT-21929 (AWS)",
      "AWS STS verifies the JWT against the published JWKS, returns temporary credentials for one IAM role", "orange")
p.line("1", "pod", "api", (1, 0.5), (0, 0.5), color="#3A414A")
p.line("2", "api", "up", (1, 0.2), (0, 0.5), color="#2D6CDF")
p.line("3", "api", "sts", (1, 0.5), (0, 0.5), color="#ED7100")
p.line("4", "sts", "lo", (1, 0.5), (0, 0.5), color="#ED7100")

rows = [
    ["Topic", "ADR GENESIS-437348 (S2S inside OneSuite)", "COINT-21929 (pod to AWS, on-prem cluster)"],
    ["Token", "Projected ServiceAccount JWT, short-lived, auto-refreshed", "Same mechanism, second projected token"],
    ["Audience (aud)", "eis-security", "sts.amazonaws.com (one token cannot serve both)"],
    ["Issuer", "Managed EKS / AKS OIDC issuer", "Self-hosted issuer: on-prem cluster has no managed one"],
    ["Who verifies", "ms-security (Nimbus, JWKS URIs in config)", "AWS STS, via IAM OIDC identity provider"],
    ["Where JWKS lives", "Cloud provider endpoint", "We publish it: public HTTPS, standard host is S3"],
    ["Identity mapping", "(issuer, subject) to Genesis service user", "Role trust policy condition on sub = system:serviceaccount:namespace:name"],
    ["Authorization", "Genesis roles (49 service users, still System + QA All)", "IAM policy on the role, one role per service"],
    ["Signing key rotation", "Provider-managed (about 7 days EKS, about 90 days AKS)", "Cluster operator owns it: new duty"],
    ["iss / aud enforcement", "Optional in current Platform master (gap G3)", "Always enforced by STS: provider URL + client ID list + trust policy"],
]


def fill1(r, c):
    if r == 0:
        return "#CFD8DC"
    if c == 1:
        return "#EAF2FF"
    if c == 2:
        return "#FFF6DB" if r in (3, 5, 8) else "#FFF4EA"
    return None


p.table("tbl", 40, 380, 1820, 340, rows, fill1)
p.box("g1", 40, 770, 580, 110, "Reused as is",
      "Projected token volume. Per-service ServiceAccount. Subject format system:serviceaccount:namespace:name. No stored secret.", "green")
p.box("a1", 660, 770, 580, 110, "New for on-prem",
      "Self-hosted OIDC issuer. Public discovery document + JWKS. Self-managed signing key and rotation. IAM OIDC provider + roles.", "amber")
p.box("s1", 1280, 770, 580, 110, "Side effect",
      "The same published issuer + JWKS can also be the JWKS source for ms-security on on-prem clusters, where ADR Option 3 has no managed issuer today. To confirm with ADR owners.", "grey")

# ============================================================ PAGE 2
p = page(2, "2 Target architecture: OIDC federation (self-hosted IRSA)",
         "Steps 1-2 are one-time setup, 3-8 happen at runtime. Cluster distribution, AWS account and target services are not named in COINT-21929: examples only.")
p.container("onprem", 40, 150, 780, 740, "On-premise data centre", "blue")
p.container("cluster", 70, 240, 720, 610, "Kubernetes cluster (distribution to confirm)", "white")
p.icon("hook", "deploy", 130, 292, "pod-identity-webhook",
       "adds token volume + env vars to pods of annotated ServiceAccounts (needs cert-manager)", capw=170, caph=90)
p.icon("api", "api", 560, 292, "kube-apiserver",
       "issuer URL, signs ServiceAccount tokens with a private key that never leaves the cluster", capw=170, caph=90)
p.icon("sa", "sa", 130, 582, "ServiceAccount", "annotation eks.amazonaws.com/role-arn", capw=170, caph=70)
p.icon("pod", "pod", 600, 582, "Microservice pod",
       "AWS SDK reads AWS_ROLE_ARN + AWS_WEB_IDENTITY_TOKEN_FILE", capw=170, caph=90)

p.aws_container("cloud", 920, 150, 940, 740, "AWS cloud")
p.container("acct", 950, 240, 880, 620, "AWS account (to confirm)", "white")
p.icon("s3", "bucket", 1000, 292, "S3 bucket: OIDC discovery",
       "/.well-known/openid-configuration + keys.json, public read, public keys only", capw=170, caph=90)
p.icon("iam", "iam", 1240, 292, "IAM OIDC identity provider", "issuer URL, audience sts.amazonaws.com", capw=170, caph=90)
p.icon("role", "role", 1480, 292, "IAM role per service", "trust: sub + aud conditions; least-privilege policy", capw=170, caph=90)
p.icon("sts", "sts", 1000, 522, "AWS STS (regional endpoint)", "AssumeRoleWithWebIdentity", capw=170, caph=70)
p.icon("trail", "trail", 1600, 522, "CloudTrail", "logs AssumeRoleWithWebIdentity with the token subject", capw=170, caph=70)
p.icon("ss3", "s3", 1000, 722, capw=120, caph=20)
p.icon("sqs", "sqs", 1140, 722, capw=120, caph=20)
p.icon("sm", "sm", 1280, 722, capw=120, caph=20)
p.text("svccap", 1000, 808, 420, 40, para(span(12, "AWS services the microservice needs (examples)"), 12, "center"))

# lines (labels are the step number only)
p.line("1", "api", "s3", (1, 0.5), (0, 0.5), dashed=True, label="1", lpos=0.5)
p.line("2", "iam", "s3", (0, 0.5), (1, 0.5), dashed=True, label="2", lpos=0.5)
p.line("3", "apit", "pod", (0.5, 1), (0.75, 0), label="3", lpos=0.5)
p.line("4", "pod", "sts", (1, 0.25), (0, 0.3), label="4", lpos=0.3, side="top")
p.line("6", "sts", "pod", (0, 0.7), (1, 0.75), label="6", lpos=0.6, side="bottom")
p.line("5", "sts", "s3t", (0.5, 0), (0.5, 1), label="5", lpos=0.5)
p.line("5b", "sts", "rolet", (0.9, 0), (0.5, 1), color="#9CA3AF", width=1)
p.line("7", "podt", "ss3", (0.5, 1), (0, 0.5), label="7", lpos=0.6)
p.line("8", "sts", "trail", (1, 0.5), (0, 0.5), label="8", lpos=0.5)
p.line("w", "hookt", "pod", (0.5, 1), (0.25, 0), dashed=True, color="#9CA3AF")
p.line("sa", "sa", "pod", (1, 0.5), (0, 0.5), color="#9CA3AF")

p.text("legt", 60, 925, 400, 28, para(span(15, "Flow", bold=True), 15, "left"))
left = ["1 Setup: platform publishes the discovery document and public keys (JWKS) of the cluster issuer to S3.",
        "2 Setup: IAM OIDC identity provider is registered with that issuer URL and audience sts.amazonaws.com.",
        "3 Kubernetes mounts a projected ServiceAccount token in the pod (aud sts.amazonaws.com, default 24 h, auto-refreshed).",
        "4 AWS SDK calls sts:AssumeRoleWithWebIdentity with the role ARN and the token."]
right = ["5 STS fetches the JWKS from the issuer URL, checks signature, issuer, audience and the role trust policy (sub).",
         "6 STS returns temporary credentials (session 1 h default, up to 12 h).",
         "7 Pod calls AWS services with those credentials; SDK renews them before expiry.",
         "8 CloudTrail records the call with provider, audience and subject."]
p.text("legL", 60, 955, 880, 120, para("<br>".join(span(13, s) for s in left), 13, "left"))
p.text("legR", 960, 955, 900, 120, para("<br>".join(span(13, s) for s in right), 13, "left"))
p.box("trust", 40, 1105, 900, 110, "Trust anchor",
      "The cluster signing key can mint a token for ANY role that trusts this issuer. Protect it like a root credential. One issuer per cluster.", "red")
p.box("verify", 960, 1105, 900, 110, "To verify in POC",
      "Egress path from on-prem pods to sts.REGION.amazonaws.com and service endpoints (proxy, VPN or Direct Connect not verified). STS must reach the issuer URL from AWS: an internal-only URL will not work.", "amber")

# ============================================================ PAGE 3
p = page(3, "3 Who owns what",
         "PROPOSED split, to confirm with Aurimas Kerpauskas and the cluster operator. COINT-21929 names no owners.")
p.container("lp", 40, 150, 780, 660, "AWS side - Cloud Ops (assignee of COINT-21929)", "orange")
p.container("rp", 1140, 150, 780, 660, "On-prem side - cluster operator + app teams", "blue")
L_ITEMS = [
    ("bucket", "Discovery bucket", "Terraform: S3 bucket with public read for 2 objects only. Atlantis MR."),
    ("iam", "IAM OIDC identity provider", "One per cluster issuer. Audience sts.amazonaws.com. Default quota 100 per account."),
    ("role", "IAM roles + trust policies", "One role per ServiceAccount. Conditions on sub and aud. Reusable Terraform module."),
    ("trail", "Audit + alerts", "CloudTrail AssumeRoleWithWebIdentity by subject. Alert on denied or unknown subjects."),
    (None, "Cost approval", "S3 bucket is a priced resource: Jira cost approval before apply."),
]
R_ITEMS = [
    ("api", "API server issuer config - cluster operator",
     "--service-account-issuer, --service-account-jwks-uri, --service-account-signing-key-file, --service-account-key-file, --api-audiences"),
    ("secret", "Signing key lifecycle - cluster operator + Security",
     "Generate, store, rotate. Publish old + new public key during rotation. No provider does this for us."),
    ("deploy", "pod-identity-webhook + cert-manager - DevOps", "Deployed per cluster (Argo CD / Helm)."),
    ("sa", "ServiceAccount per service + role-arn annotation - app teams / DevOps",
     "Helm chart values. Same per-service accounts as the ADR."),
    ("pod", "AWS SDK version - app teams",
     "Java SDK v2 2.10.11 or newer with the sts module, or v1 1.12.782 or newer. Default credential chain, no static keys."),
]
for n, (kind, t, d) in enumerate(L_ITEMS):
    y = 215 + n * 105
    if kind:
        p.icon("L%d" % n, kind, 70, y + 10, size=72, capw=10, caph=10) if False else p.add("L%d" % n, {"type": "namedShape", "className": AWS[kind], "text": " "}, 70, y + 10, 72, 72)
    p.box("Lb%d" % n, 160, y, 630, 96, t, d, "amber" if kind is None else "orange")
for n, (kind, t, d) in enumerate(R_ITEMS):
    y = 215 + n * 105
    p.add("R%d" % n, {"type": "image", "image": {"type": "image", "url": IMG[kind]}, "stroke": NOSTROKE}, 1170, y + 10, 72, 72)
    p.box("Rb%d" % n, 1260, y, 630, 96, t, d, "blue")
p.line("h1", (820, 380), (1140, 380), pa=None, pb=None) if False else None
p.lines.append({"id": p.i("Lh1"), "lineType": "straight",
                "endpoint1": {"type": "positionEndpoint", "style": "none", "position": {"x": 820, "y": 380}},
                "endpoint2": {"type": "positionEndpoint", "style": "arrow", "position": {"x": 1140, "y": 380}},
                "stroke": {"color": INK, "width": 2, "style": "solid"},
                "text": [{"text": '<span style="font-size:12px">role ARNs</span>', "position": 0.5, "side": "top"}]})
p.lines.append({"id": p.i("Lh2"), "lineType": "straight",
                "endpoint1": {"type": "positionEndpoint", "style": "none", "position": {"x": 1140, "y": 460}},
                "endpoint2": {"type": "positionEndpoint", "style": "arrow", "position": {"x": 820, "y": 460}},
                "stroke": {"color": INK, "width": 2, "style": "solid"},
                "text": [{"text": '<span style="font-size:12px">issuer URL + public keys</span>', "position": 0.5, "side": "top"}]})
p.box("own1", 40, 850, 600, 110, "Network team",
      "Egress from on-prem pods to STS and service endpoints over HTTPS.", "grey")
p.box("own2", 660, 850, 600, 110, "Security / SOC",
      "Approve self-managed signing key lifecycle and public issuer URL. ADR item GENESIS-437518 covers the provider-managed case only.", "grey")
p.box("own3", 1280, 850, 600, 110, "Platform / ADR owners",
      "Confirm second projected token (aud sts.amazonaws.com) next to the eis-security one.", "grey")

# ============================================================ PAGE 4
p = page(4, "4 Options compared",
         "A is the target named in COINT-21929. B-D are fallbacks. Cells marked (unverified) were not confirmed from vendor docs.")
cards = [
    ("A", "iam", "A. OIDC federation / self-hosted IRSA", "Pod token to STS. Target.", "green"),
    ("B", "anywhere", "B. IAM Roles Anywhere", "X.509 certificate from a private CA + credential helper.", "grey"),
    ("C", "vault", "C. Vault AWS secrets engine", "Vault hands out STS credentials.", "grey"),
    ("D", "secret", "D. Static IAM user keys in a Secret", "Baseline to replace.", "red"),
]
for n, (k, kind, name, one, role) in enumerate(cards):
    x = 40 + n * 470
    s, f = ROLE[role]
    p.add("card" + k, {"type": "rectangle", "text": " ",
                       "style": {"fill": {"type": "color", "color": "#FFFFFF"}, "stroke": {"color": s, "width": 3, "style": "solid"}}},
          x, 130, 440, 110)
    if kind in AWS:
        p.add("ico" + k, {"type": "namedShape", "className": AWS[kind], "text": " "}, x + 20, 149, 72, 72)
    else:
        p.add("ico" + k, {"type": "image", "image": {"type": "image", "url": IMG[kind]}, "stroke": NOSTROKE}, x + 20, 149, 72, 72)
    p.text("nm" + k, x + 108, 142, 320, 90, para(span(15, name, bold=True) + "<br>" + span(13, one), 13, "left"))

crow = [
    ["Criterion", "A. Self-hosted IRSA", "B. Roles Anywhere", "C. Vault AWS engine", "D. Static keys"],
    ["Stored long-lived secret", "None in pods. Cluster signing key", "Private key + certificate per workload", "Vault holds AWS credentials", "Access key in every Secret"],
    ["Identity per microservice", "Yes: sub in trust policy", "Yes: certificate subject (role conditions needed)", "Yes: Vault role per ServiceAccount (unverified)", "Only with one IAM user per service"],
    ["New components", "Webhook, cert-manager, S3 bucket, IAM provider", "Private CA, trust anchor, helper or sidecar per pod", "Vault config + auth per cluster", "None"],
    ["Reuses ADR GENESIS-437348", "Yes: same token, second audience", "No: separate PKI", "Partly: Kubernetes auth to Vault (unverified)", "No"],
    ["Public endpoint needed", "Yes: issuer URL with public keys", "No", "No", "No"],
    ["Rotation", "Tokens auto. Signing key by cluster operator", "Certificates by CA / cert-manager (unverified)", "Vault leases", "Manual"],
    ["App change", "SDK version only", "Credential helper in pod", "Vault client or agent", "None"],
    ["Main risk", "Signing key = trust anchor for all roles", "PKI operations, trust is account-wide by default", "Vault becomes runtime dependency", "Leaked key works anywhere, no expiry"],
    ["Verdict", "Target", "Fallback if issuer cannot be public", "Fallback where Vault already used", "Remove"],
]


def fill4(r, c):
    if r == 0:
        return "#CFD8DC"
    if r == 9:
        return {1: "#E6F4EA", 2: "#FFF6DB", 3: "#FFF6DB", 4: "#FDECEC"}.get(c)
    if "(unverified)" in crow[r][c]:
        return "#FFF6DB"
    if c == 1:
        return "#E6F4EA"
    return None


p.table("tbl", 40, 270, 1820, 440, crow, fill4)
p.box("nt", 40, 740, 900, 120, "Not on the table",
      "EKS Pod Identity needs the EKS Pod Identity Agent and EKS Auth API; use outside EKS not confirmed. EKS Anywhere documents the same pattern as A (S3-hosted discovery, one provider per cluster).", "grey")
p.box("rec", 960, 740, 900, 120, "Recommendation",
      "A for clusters where we control the API server flags and a public issuer URL is accepted. Decide B per client where it is not.", "green")

# ============================================================ PAGE 5
p = page(5, "5 Rollout and open questions", "Proposal. Nothing built or tested yet.")
phases = [
    ("Phase 0 - Answers", "Clusters, distribution, operator, AWS accounts, target services, network path.", "amber"),
    ("Phase 1 - POC", "One cluster, one ServiceAccount, one role, one S3 read. Prove steps 1-8.", "blue"),
    ("Phase 2 - Terraform", "Module: discovery bucket + IAM OIDC provider + role per ServiceAccount. Atlantis MR, cost approval.", "orange"),
    ("Phase 3 - Cluster add-on", "Webhook + cert-manager via Argo CD. Chart values for the annotation.", "blue"),
    ("Phase 4 - Operate", "Key rotation runbook, CloudTrail alerts, Security sign-off, remove static keys.", "green"),
]
for n, (t, d, role) in enumerate(phases):
    p.box("ph%d" % n, 40 + n * 380, 130, 320, 150, t, d, role)
for n in range(4):
    p.line("ph%d" % n, "ph%d" % n, "ph%d" % (n + 1), (1, 0.5), (0, 0.5), color=INK)
p.container("oq", 40, 330, 1820, 300, "Open questions (COINT-21929 does not say)", "amber", fill="#FFFBEF")
qs = ["Which on-prem clusters, which Kubernetes distribution, which client?",
      "Who operates the control plane: can API server flags be changed?",
      "Which AWS account(s) and which AWS services per microservice?",
      "Is a public issuer URL (public keys only) acceptable to Security and the client?",
      "How do on-prem pods reach AWS: internet proxy, VPN or Direct Connect?",
      "Where is the signing key stored and who rotates it, how often?",
      "How do workloads get AWS credentials today: static keys?"]
for n, q in enumerate(qs):
    col, row = n % 4, n // 4
    p.box("q%d" % n, 80 + col * 440, 400 + row * 105, 390, 90, None, q, "amber", tpx=13)
p.box("carry", 40, 670, 900, 130, "Carry over from the gap analysis",
      "G1 least privilege: one narrow IAM policy per role, no shared role. G5 lifetime: STS session outlives pod or ServiceAccount deletion until it expires; set role max session short.", "red")
p.box("evid", 960, 670, 900, 130, "Evidence",
      "Sources: AWS IAM and STS docs, amazon-eks-pod-identity-webhook SELF_HOSTED_SETUP.md, kubernetes.io kube-apiserver reference, EKS Anywhere IRSA doc. Read 2026-12-01. No live test.", "grey")

doc = {"version": 1, "pages": [pg.out() for pg in pages]}
print(json.dumps(doc, separators=(",", ":")))
