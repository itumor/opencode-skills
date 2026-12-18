#!/usr/bin/env python3
"""COINT-21944 Lucid deck: upper baseline components (3 pages). python3 -I gen_coint21944_deck.py > spec.json"""
import json, sys
sys.path.insert(0, "/Users/eramadan/.claude/skills/lucid-aws-architecture-diagram")
from lucid_base import Page, LOGO, AWS, t, R, L, T, B, BLUE, GREY, ORANGE, GREEN, PURPLE  # noqa: E402

DI = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/"
LOGO.update({"terraform": DI + "terraform.png", "logstash": DI + "logstash.png", "opensearch": DI + "opensearch.png",
             "grafana": DI + "grafana.png", "deploy": "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/deploy-128.png"})
AWS.update({"codecommit": "ArchAWSCodeCommitAWS2024"})
ZA = {"fill": {"type": "color", "color": "#FFF4E5"}, "stroke": {"color": ORANGE, "width": 2, "style": "solid"}}
ZB = {"fill": {"type": "color", "color": "#F3EEFF"}, "stroke": {"color": PURPLE, "width": 2, "style": "solid"}}
ZC = {"fill": {"type": "color", "color": "#EEF4FF"}, "stroke": {"color": BLUE, "width": 2, "style": "solid"}}
pages = []

# ---------------- page 1: install order and channels
p = Page("p1", "1 Install order on a new upper cluster")
p.heading("COINT-21944: upper cluster baseline, install order and channel per component",
          "Source: baseline-manifest.md in iac/argocd/template/self-hosted (channels decided 2026-12-14). Proven on test cluster aws0vndtdeveks01, EKS 1.35, 2026-12-15.")
p.zone("za", 40, 160, 400, 560, "1  EKS add-on (eis-eks)", ZA)
p.zone("zb", 500, 160, 700, 560, "2  Terraform: eis-baseline-components", ZB)
p.zone("zc", 1260, 160, 640, 560, "3  Argo CD components (self-hosted Argo CD)", ZC)
p.node("eks", "aws", "eks", 196, 230, "Amazon EKS", "cluster + node groups", wide=300)
p.node("ms", "img", "k8s", 196, 450, "metrics-server", "order 10", wide=300)
for i, (k, key, title, det) in enumerate([("ib", "istio", "istio-base", "order 20"), ("id", "istio", "istiod", "order 21"),
                                          ("ii", "istio", "istio-ingress-cluster", "order 22")]):
    p.node(k, "img", key, 560 + i * 220, 230, title, det, wide=200)
for i, (k, kind, key, title, det) in enumerate([("alb", "aws", "alb", "ALB controller", "order 23, UI from day one"),
                                                ("eso", "img", "eso", "External Secrets", "order 24, secrets"),
                                                ("ig", "img", "istio", "istio-gateway-cluster", "order 25")]):
    p.node(k, kind, key, 560 + i * 220, 450, title, det, wide=200)
p.node("argo", "img", "argo", 1536, 220, "self-hosted Argo CD", "eis-self-argocd", wide=260)
for i, (k, key, title, det) in enumerate([("gd", "grafana", "gen-dashboard", "order 103"),
                                          ("ca", "k8s", "cluster-autoscaler", "order 104"),
                                          ("es", "deploy", "endpoint-status-check", "order 109")]):
    p.node(k, "img", key, 1300 + i * 210, 450, title, det, wide=200)
p.line("1", "za", "zb", R, L, ORANGE, "then")
p.line("2", "zb", "zc", R, L, PURPLE, "then")
p.box("note", 40, 770, 1860, 120,
      "<b>Rule:</b> only what self-hosted Argo CD needs to be usable on day one goes before it (Istio mesh, ALB for the UI, ESO for secrets). Everything else is an Argo CD component.<br>"
      "Order numbers: add-on 10, terraform 20-25, Argo CD 100 + sync wave. Per customer, added with components_add: logstash (needs OpenSearch). Out of baseline: headlamp, oidc, velero.", GREY, "#FAFAFA", 15)
pages.append(p.out())

# ---------------- page 2: manifest = single source
p = Page("p2", "2 Manifest is the single source")
p.heading("baseline-manifest.md: one table drives both lists, CI and the seed",
          "Template repo iac/argocd/template/self-hosted (GitLab). Edit the table, run ./baseline-manifest.py --write; CI runs the same check.")
p.node("gl", "img", "gitlab", 80, 170, "Template repo", "argocd/template/self-hosted", wide=240)
p.box("man", 360, 160, 320, 130, "<b>baseline-manifest.md</b><br>one row per component:<br>channel, order, depends_on, argocd_start", BLUE, "#EEF4FF", 14)
p.box("gen", 760, 160, 300, 130, "<b>baseline-manifest.py --write</b><br>generates the lists", BLUE, "#FFFFFF", 14)
p.box("l1", 1140, 120, 360, 90, "<b>baseline-components.txt</b><br>template + argocd channel (3)", GREEN, "#EEF8EE", 14)
p.box("l2", 1140, 240, 360, 90, "<b>prod-baseline-components.txt</b><br>what CAA prod runs (8)", GREEN, "#EEF8EE", 14)
p.box("ci", 360, 380, 700, 120, "<b>CI: ci-test.sh runs ./baseline-manifest.py</b><br>fails on zero or two channels, duplicate rows, unknown or later dependency, stale list", ORANGE, "#FFF4E5", 14)
p.box("seed", 360, 600, 420, 130, "<b>seed-cluster-repo.sh</b><br>seeds Argo CD channel components;<br>stops on local edits; copies EIS image to ECR", PURPLE, "#F3EEFF", 14)
p.node("cc", "aws", "codecommit", 900, 610, "Cluster repo", "CodeCommit &lt;cluster&gt;-argocd", wide=260)
p.node("argo2", "img", "argo", 1240, 610, "Self-hosted Argo CD", "syncs the cluster repo", wide=260)
p.line("a", "gl", "man", (1, 0.3), L, GREY)
p.line("b", "man", "gen", R, L, BLUE)
p.line("c", "gen", "l1", R, L, GREEN, kind="elbow")
p.line("d", "gen", "l2", R, L, GREEN, kind="elbow")
p.line("e", "man", "ci", B, (0.25, 0), ORANGE, "checked by", side="bottom")
p.line("f", "ci", "seed", (0.3, 1), (0.5, 0), PURPLE, "then seed", side="bottom")
p.line("g", "seed", "cc", R, L, PURPLE)
p.line("h", "cc", "argo2", R, L, BLUE)
p.box("n2", 1140, 400, 760, 140, "<b>Decisions 2026-12-14</b><br>metrics-server = addon; istio x4, ALB controller, ESO = terraform;<br>gen-dashboard, cluster-autoscaler, endpoint-status-check = Argo CD;<br>logstash per customer; headlamp, oidc, velero out of baseline", GREY, "#FAFAFA", 14)
pages.append(p.out())

# ---------------- page 3: proof table
p = Page("p3", "3 Proven on test cluster")
p.heading("Proven end to end on aws0vndtdeveks01 (vending-test 114639006057, us-west-2), 2026-12-15",
          "Raw output in the ticket evidence. Kubernetes v1.35.9-eks. Every row read live, read-only, after the change.")
rows = [["Component", "Channel", "Live result", "How proven"],
        ["metrics-server", "addon", "APIService Available, kubectl top nodes returns data", "live check"],
        ["istio-base, istiod, istio-ingress-cluster, istio-gateway-cluster", "terraform", "istiod 3/3, ingress gateway 1/1, Gateway cluster-gw", "live check"],
        ["aws-load-balancer-controller", "terraform", "v2.17.1, 2/2, TargetGroupBinding to the Istio gateway", "live check"],
        ["external-secrets-operator", "terraform", "3 deployments 1/1, ClusterSecretStore Valid", "live check"],
        ["cluster-autoscaler", "argocd", "v1.35.3 on chart 9.54.0; scale-up 90 s, scale-down 728 s, 0 forbidden", "scale drill"],
        ["gen-dashboard", "argocd", "image from account ECR, registry-secret via ESO, 0 pull errors", "verify script, 0 FAIL"],
        ["endpoint-status-check", "argocd", "last 3 jobs succeeded", "live check"],
        ["logstash + OpenSearch (per customer)", "argocd", "IRSA SigV4 writes to domain aws0vndtdevos01, bulk 200 only", "E2E script, 0 FAIL"]]
fill = {"addon": "#FFF4E5", "terraform": "#F3EEFF", "argocd": "#EEF4FF"}
cells = []
for y, r in enumerate(rows):
    for x, v in enumerate(r):
        c = "#CFD8DC" if y == 0 else (fill[r[1]] if x == 1 else "#FFFFFF")
        cells.append({"xPosition": x, "yPosition": y, "text": v, "style": {"fill": {"type": "color", "color": c}}})
p.shapes.append({"id": "p3_table", "type": "table", "boundingBox": {"x": 40, "y": 140, "w": 1860, "h": 560},
                 "rowCount": len(rows), "colCount": 4, "cells": cells})
p.box("open", 40, 760, 1860, 110, "<b>Not proven:</b> CAA prod in-cluster reads (no access approved); rebuild drill on an empty cluster not run;<br>"
      "per-customer component list waits for the first named customer (E.4). Hub components/ autoscaler bump not in scope.", ORANGE, "#FFF4E5", 15)
pages.append(p.out())

json.dump({"version": 1, "pages": pages}, sys.stdout, separators=(",", ":"))
