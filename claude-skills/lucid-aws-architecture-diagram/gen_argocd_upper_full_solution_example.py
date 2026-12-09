#!/usr/bin/env python3
"""COINT-21561 ArgoCD upper: one-page full-solution diagram. python3 -I gen_argocd_upper_full.py > spec.json"""
import json, sys
sys.path.insert(0, "/Users/eramadan/.claude/skills/lucid-aws-architecture-diagram")
from lucid_base import *  # noqa

LOGO.update({
    "terraform": DI + "terraform.png", "keycloak": DI + "keycloak.png", "prometheus": DI + "prometheus.png",
    "cyberark": "https://github.com/cyberark.png?size=200",
})
AWS.update({"cc": "ArchAWSCodeCommitAWS2024", "iam": "ArchAWSIdentityandAccessManagementAWS2024"})
RED, AMBER = "#C62828", "#B26A00"
GHOST = {"fill": {"type": "color", "color": "#FAFAFA"}, "stroke": {"color": "#9CA3AF", "width": 2, "style": "dashed"}}

p = Page("p1", "ArgoCD upper - full solution")


def n(i, kind, key, x, y, title, detail, wide=220, size=80, h=80):
    p.node(i, kind, key, x, y, title, detail, wide=wide, size=size)
    p.shapes[-1]["boundingBox"]["h"] = h


def box(i, x, y, w, h, html, color=BLUE, fill="#FFFFFF", dashed=False, px=13):
    p.shapes.append({"id": p.id(i), "type": "rectangle", "boundingBox": {"x": x, "y": y, "w": w, "h": h},
                     "text": '<p style="font-size:%dpx;text-align:center">%s</p>' % (px, html),
                     "style": {"fill": {"type": "color", "color": fill},
                               "stroke": {"color": color, "width": 2, "style": "dashed" if dashed else "solid"}}})


p.heading("Argo CD for upper environments: full solution (COINT-21561)",
          "One self-hosted Argo CD per EKS cluster; every customer upper account is self-contained, nothing shared, upper never reads GitLab. "
          "Proven on test cluster aws0vndtdeveks01 (114639006057). Orange = install (Terraform + Atlantis), purple = change and promotion, "
          "blue = GitOps runtime, green = identity and credentials, dashed = planned or blocked. State 2026-12-08.", w=2900)

# ---------- zones (containers first = behind) ----------
p.zone("zl", 30, 150, 540, 990, "EIS lower: GitLab sfo-cvdevopsgit01 + Atlantis")
p.zone("zi", 30, 1210, 540, 470, "EIS identity")
p.aws_zone("cloud", "AWSCloudAWS2024", 620, 150, 2340, 1530,
           "Customer upper AWS account (one per client) - proven on test account 114639006057 (eis-pnt)")
p.aws_zone("reg", "RegionAWS2024", 650, 195, 2280, 1460, "Region (test: us-west-2)")
p.zone("eks", 690, 520, 1610, 1100, "EKS cluster <client>stageeks01 (test: aws0vndtdeveks01), private API - P1/P2 COINT-21576/21577", NS)
p.zone("nsa", 720, 600, 1180, 990, "namespace argocd", PHASE)
p.zone("nsc", 1930, 600, 340, 990, "platform components (synced)", PHASE)
p.zone("ghost", 2340, 520, 560, 1100, "Next cluster, e.g. <client>prodeks01 (same pattern)", GHOST)

# ---------- left: GitLab + Atlantis ----------
n("hub", "img", "gitlab", 100, 250, "GitLab hub iac/argocd/argocd", "components/ templates/ clusters/<br>lower keeps managed Argo CD", wide=200)
box("seed", 300, 220, 250, 140, "<b>seed-cluster-repo.sh</b><br>copy hub @ --ref, build clusters/&lt;name&gt;<br>render, open CodeCommit PR<br>P5 COINT-21582: !22 open, !24 Draft", PURPLE, px=12)
n("mod", "img", "terraform", 100, 560, "eis-self-argocd v1.3.0", "Terraform module + clusters<br>template V2.3.0 (argocd_mode)", wide=200)
box("rules", 300, 545, 250, 150, "<b>Rules (mzivarts 10-21)</b><br>upper never reads GitLab<br>no GitLab mirror into upper<br>Atlantis stays on GitLab<br>Jenkins out of scope", GREY, fill="#F9FAFB", px=12)
n("atl", "img", "atlantis", 100, 860, "Atlantis", "aws0iacdeveks01 plan/apply roles<br>project lower-dev-argocd<br>creates repo, IRSA, Helm", wide=220, size=90, h=90)

# ---------- left: identity ----------
n("cyb", "img", "cyberark", 100, 1260, "CyberArk eisgroupfr", "OIDC app per Argo CD<br>blocked: COINT-21670", wide=210)
n("usr", "img", "user", 100, 1460, "Engineer", "AD group via CyberArk<br>VPN / SSM tunnel", wide=200)
n("kc", "img", "keycloak", 370, 1510, "Keycloak stand-in", "test cluster, realm eis<br>swap = issuer + client IDs", wide=200, h=70)

# ---------- region row: regional services ----------
Y = 250
n("cc", "aws", "cc", 760, Y, "CodeCommit &lt;cluster&gt;-argocd", "one repo per cluster, main by PR only<br>2 approvals + branch deny (P7 21579)", wide=240)
n("ecr", "aws", "ecr", 1115, Y, "ECR charts/*", "Helm OCI charts + images<br>own account (POC-D 21594)", wide=220)
n("iam", "aws", "iam", 1420, Y, "IAM roles (IRSA)", "codecommit-refresher: GitPull 1 repo<br>ecr-refresher: pull charts/*", wide=230)
n("sm", "aws", "sm", 1680, Y, "Secrets Manager", "break-glass admin<br>(planned, not built)", wide=200)
n("cw", "aws", "cw", 1940, Y, "CloudWatch Logs", "EKS audit log, 90 days<br>OpenSearch audit: not built", wide=220)
n("s3", "aws", "s3", 2200, Y, "S3 Terraform state", "aws0vndttfstate<br>dev/argocd.tfstate", wide=200)
n("eksi", "aws", "eks", 2560, Y, "Amazon EKS", "private API, OIDC provider<br>access entries for Atlantis", wide=220)

# ---------- namespace argocd ----------
n("helm", "img", "helm", 780, 670, "argocd-bootstrap", "Helm releases argo-cd + bootstrap<br>owned by Terraform (P6 21578)", wide=230, size=90)
n("argo", "img", "argo", 1100, 660, "Argo CD v3.5 self-hosted", "argo-helm chart 10.12.1<br>manages only this cluster, no hub", wide=240, size=110)
box("aset", 1340, 645, 250, 140, "<b>ApplicationSet components</b><br>matrix: cluster-component-config<br>x clusters/&lt;name&gt;/*<br>autoSync per component")
box("proj", 1630, 930, 250, 200, "<b>AppProjects (P4 21581)</b><br>bootstrap: Argo CD itself<br>platform: own repo + own ECR,<br>in-cluster, namespace allow list<br>default: locked<br>guardrail test 10/10")
n("ccr", "img", "job", 780, 980, "CodeCommit refresher", "CronJob */10 min, IRSA<br>git password ~15 min (POC-A 21590)", wide=240, size=90)
n("sec", "img", "secret", 1110, 980, "Repository Secrets", "written by refreshers<br>no IAM users, no static keys", wide=220, size=90)
n("ecrr", "img", "job", 1380, 980, "ECR refresher", "CronJob every 6 h, IRSA<br>helm + OCI repo-creds", wide=200, size=90)
box("sso", 760, 1280, 330, 170, "<b>SSO + RBAC (P3 21580)</b><br>oidc.config public client + PKCE<br>groups cyberark_argocd_&lt;env&gt;_adm/rw/r<br>policy.default empty, dex off<br>admin disabled after SSO", GREEN)
box("bg", 1130, 1280, 250, 170, "<b>Break-glass</b><br>admin_enabled flag by MR<br>docs/break-glass.md<br>test C5 not run", AMBER, dashed=True)
box("win", 1420, 1280, 250, 170, "<b>Prod sync window</b><br>allow window, manual sync on<br>proposed Tue+Thu 09:00 Paris 3 h<br>not decided (architects)", AMBER, dashed=True)
n("prom", "img", "prometheus", 1740, 1290, "PrometheusRule", "refresher stale &gt; 20 min<br>optional, off in test", wide=180)

# ---------- platform components ----------
n("ist", "img", "istio", 2060, 680, "Istio", "manual sync proposed", wide=280)
n("eso", "img", "eso", 2060, 940, "External Secrets", "ESO + other operators", wide=280)
n("pod", "img", "pod", 2060, 1200, "Other components", "metrics-server, observability,<br>velero... (subset of hub)", wide=280)

# ---------- ghost next cluster ----------
n("g_argo", "img", "argo", 2575, 610, "own Argo CD", None, wide=200, size=90, h=28)
n("g_cc", "aws", "cc", 2580, 790, "own CodeCommit repo", None, wide=220, h=28)
box("g_txt", 2370, 960, 500, 300, "<b>Promotion stage to prod (P5 21582)</b><br>read last line of stage .hub-source<br>seed --ref &lt;that sha&gt; on prod repo<br>PR with hub diff only, clusters/ untouched<br>delivery path open: A S3 / B OCI / C CodeBuild / D TF<br>2-cluster test needs cost approval (~$45)", PURPLE, dashed=True, px=13)

# ---------- status strip ----------
SY = 1740
box("st1", 30, SY, 700, 200, "<b>Built and proven on aws0vndtdeveks01</b><br>eis-self-argocd v1.3.0 applied (vending-test !15)<br>CodeCommit IRSA refresher, ECR charts, self-manage handover<br>guardrails 10/10, recovery R1/R2 11/11, R3 fixed (take_ownership)<br>sync window + autoSync=false proven via CodeCommit PRs", GREEN, fill="#F0FAF2")
box("st2", 760, SY, 700, 200, "<b>Not merged</b><br>clusters !22 seed + promotion script (review: mzivarts)<br>clusters !23 template fences (Draft)<br>clusters !24 review fixes (Draft)<br>after-merge review of eis-self-argocd !8-!11", BLUE, fill="#F2F6FF")
box("st3", 1490, SY, 700, 200, "<b>Blocked</b><br>CyberArk OIDC apps + TLS bypass: COINT-21670<br>COINT-21580 / COINT-21591 On Hold<br>real UI + CLI login, prod group names<br>2nd cluster for promotion test: cost approval", RED, fill="#FFF4F4")
box("st4", 2220, SY, 700, 200, "<b>Open decisions</b><br>promotion delivery path (A / B / C / D)<br>prod window + manual-sync list (architects)<br>human write identity; Jenkins in upper (conflict)<br>audit to OpenSearch; no-NAT ECR-only test", AMBER, fill="#FFF8EC")

# ---------- lines ----------
p.line("hs", "hub", "seed", (1, 0.5), (0, 0.5), PURPLE, "--ref sha", side="top")
p.line("sc", "seed", "cc", (1, 0.5), (0, 0.5), PURPLE, "PR + .hub-source", lpos=0.45, side="top")
p.line("ma", "modt", "atl", (0.5, 1), (0.5, 0), ORANGE, "MR ?ref=v1.3.0", side="middle")
p.line("ah", "atl", "helm", (1, 0.5), (0, 0.5), ORANGE, "helm install once", lpos=0.35, side="top")
p.line("ca", "cct", "argo", (0.5, 1), (0.25, 0), BLUE, "git pull main", lpos=0.45, side="top")
p.line("ea", "ecrt", "argo", (0.5, 1), (0.5, 0), BLUE, "OCI charts", lpos=0.5, side="middle")
p.line("ha", "helm", "argo", (1, 0.5), (0, 0.5), ORANGE, "self_manage", side="top")
p.line("as", "argo", "aset", (1, 0.5), (0, 0.5), BLUE, "generates", side="top")
p.line("sy", "aset", "nsc", (1, 0.5), (0, 0.117), BLUE, "sync", side="top")
p.line("cs", "ccr", "sec", (1, 0.5), (0, 0.5), GREEN, "git creds", side="top")
p.line("es", "ecrr", "sec", (0, 0.5), (1, 0.5), GREEN, "ECR token", side="top")
p.line("sa", "sec", "argot", (0.5, 0), (0.5, 1), GREEN, "repo creds", side="middle")
p.line("os", "cyb", "sso", (1, 0.5), (0, 0.12), GREEN, "OIDC (blocked)", lpos=0.3, side="top", dashed=True)
p.line("us", "usr", "sso", (1, 0.5), (0, 0.9), GREEN, "UI / CLI login", lpos=0.3, side="top")

doc = {"version": 1, "pages": [p.out()]}
s = json.dumps(doc, separators=(",", ":"))
assert "REDACT" not in s
print(s)
