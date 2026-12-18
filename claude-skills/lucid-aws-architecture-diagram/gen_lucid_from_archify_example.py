#!/usr/bin/env python3
"""Archify architecture (candidate.json + exported light SVG) -> one Lucid Standard Import, one page per diagram.
Layout = Archify's own checked node boxes and edge sides, scaled. Icons: AWS 2024 shapes, CNCF/k8s/product PNGs.
python3 -I gen_lucid_from_archify.py > spec.json        python3 -I gen_lucid_from_archify.py --selftest"""
import json, re, sys, html

A = "/Users/eramadan/gitwork/iac/.archify/"
D1 = A + "architecture-coint-21561-argocd-upper-20261216-105910/"
D2 = A + "architecture-coint-21561-code-live-20261216-112600/"
PAGES = [  # (candidate, svg, page title, subtitle)
    (D1 + "candidate.json", D1 + "coint-21561-argocd-upper.svg", "0 Sub-tasks overview",
     "COINT-21561: 17 sub-tasks, decisions P1-P7, POCs A-D, build + proof. Source: Jira tickets + memory, 2026-12-16"),
    (D2 + "coint-21561-live-target.candidate.json", D2 + "coint-21561-live-target.svg", "1 LIVE aws0vndtdeveks01",
     "Read live 2026-12-16 09:20Z: aws describe/list (ReadOnly) + kubectl get/helm list (SSM tunnel). Account 114639006057 us-west-2"),
    (D2 + "eis-self-argocd.candidate.json", D2 + "eis-self-argocd.svg", "2 eis-self-argocd", "Code @30fbc8d (origin/main): terraform/modules/aws/eis-self-argocd"),
    (D2 + "eis-baseline-components.candidate.json", D2 + "eis-baseline-components.svg", "3 eis-baseline-components", "Code @0390892 (origin/main): terraform/modules/aws/eis-baseline-components"),
    (D2 + "argocd-self-hosted-template.candidate.json", D2 + "argocd-self-hosted-template.svg", "4 argocd self-hosted template", "Code @3caedcf (origin/main): argocd/template/self-hosted"),
    (D2 + "eis-eks.candidate.json", D2 + "eis-eks.svg", "5 eis-eks", "Code @0ad0377 (origin/main): terraform/modules/aws/eis-eks"),
    (D2 + "eis-codecommit.candidate.json", D2 + "eis-codecommit.svg", "6 eis-codecommit", "Code @37ec943 (origin/main): terraform/modules/aws/eis-codecommit"),
    (D2 + "vending-test-terraform.candidate.json", D2 + "vending-test-terraform.svg", "7 vending-test terraform", "Code @a6d69de (origin/main): projects/aws/vending-test/terraform (core, services, argocd roots)"),
]
S, OX, OY = 1.5, 40, 130  # scale, page offsets (heading above)

DI = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/"
CN = "https://raw.githubusercontent.com/cncf/artwork/main/projects/"
K8 = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/"
IMG = {"argo": CN + "argo/icon/color/argo-icon-color.png", "helm": CN + "helm/icon/color/helm-icon-color.png",
       "istio": CN + "istio/icon/color/istio-icon-color.png", "k8s": CN + "kubernetes/icon/color/kubernetes-icon-color.png",
       "eso": "https://raw.githubusercontent.com/external-secrets/external-secrets/main/assets/eso-logo-large.png",
       "atlantis": DI + "terraform.png",  # ponytail: Atlantis has no square logo; hero.png is a landscape picture
       "terraform": DI + "terraform.png", "keycloak": DI + "keycloak.png", "docker": DI + "docker.png", "gitlab": DI + "gitlab.png",
       "opensearch": DI + "opensearch.png", "python": DI + "python.png",
       "job": K8 + "job-128.png", "ns": K8 + "ns-128.png", "cm": K8 + "cm-128.png", "svc": K8 + "svc-128.png",
       "secret": K8 + "secret-128.png", "user": K8 + "user-128.png", "crd": K8 + "crd-128.png"}
AWS = {"eks": "ArchAmazonElasticKubernetesServiceAWS2024", "ecr": "ArchAmazonElasticContainerRegistryAWS2024",
       "codecommit": "ArchAWSCodeCommitAWS2024", "sm": "ArchAWSSecretsManagerAWS2024", "role": "ResAWSIdentityAccessManagementRoleAWS2024",
       "iam": "ArchAWSIdentityandAccessManagementAWS2024", "alb": "ResElasticLoadBalancingApplicationLoadBalancerAWS2024",
       "vpc": "ArchAmazonVirtualPrivateCloudAWS2024", "nat": "ResAmazonVPCNATGatewayAWS2024", "r53": "ArchAmazonRoute53AWS2024",
       "kms": "ArchAWSKeyManagementServiceAWS2024", "cw": "ArchAmazonCloudWatchAWS2024", "s3": "ArchAmazonSimpleStorageServiceAWS2024",
       "ssm": "ArchAWSSystemsManagerAWS2024", "ec2": "ArchAmazonEC2AWS2024", "idc": "ArchAWSIAMIdentityCenterAWS2024"}
# first match wins; checked against label + sublabel + brand (lower case)
RULES = [(r"^operators?\b|\busers?\b", "user"), (r"chart|helm_release", "helm"), (r"keycloak|cyberark|oidc sso|\bsso\b", "keycloak"), (r"atlantis", "atlantis"), (r"\.sh\b", "crd"), (r"\.py\b", "python"), (r"\bssm\b", "ssm"), (r"template", "cm"),
         (r"external secrets|\beso\b|clustersecretstore|externalsecret", "eso"), (r"istio|virtualservice|gateway cluster-gw|istiod", "istio"),
         (r"opensearch", "opensearch"), (r"codecommit", "codecommit"), (r"\becr\b|registry", "ecr"),
         (r"secrets manager|break-glass|admin secret|thanos objstore", "sm"), (r"identity center|\bidc\b|permission set", "idc"),
         (r"irsa|\brole\b|roles|iam|access entr", "role"), (r"\balb\b|load balancer|lb controller|nodeport", "alb"),
         (r"targetgroupbinding", "svc"), (r"\beks\b|cluster|node group|node pool|add-on|addon", "eks"),
         (r"\bnat\b|vpc|endpoint|egress|subnet|ingress rule|security group|443 ingress", "vpc"), (r"route ?53|\bdns\b", "r53"),
         (r"\bkms\b", "kms"), (r"cloudwatch|cw logs", "cw"), (r"\bs3\b|efs", "s3"), (r"\bssm\b", "ssm"),
         (r"cronjob|refresher|\bjob\b|validator|sync job", "job"), (r"appproject|application|applicationset|argo", "argo"),
         (r"namespace|\bns\b", "ns"), (r"chart|helm", "helm"), (r"gitlab|\.gitlab-ci|\bci\b|pipeline|release", "gitlab"),
         (r"terraform|module|provider|outputs|root|tfvars", "terraform"), (r"\.py|python", "python"),
         (r"registries|docker|quay|image", "docker"), (r"secret", "secret"), (r"\.sh|script|seed|guard|render", "crd"),
         (r"template|list|input|config|toggle|pin|map|enabled|needed|prefix|policy", "cm")]
BRAND = {"argo": "argo", "helm": "helm", "kubernetes": "k8s", "terraform": "terraform", "gitlab": "gitlab"}
COL = {"backend": ("#1A7F37", "#E8F6EC"), "frontend": ("#0E7490", "#E6F6FA"), "database": ("#7C3AED", "#F1EBFE"),
       "cloud": ("#C2570C", "#FFF4E5"), "security": ("#C0263B", "#FDECEE"), "messagebus": ("#B7791F", "#FFF7E0"),
       "external": ("#4B5563", "#F3F4F6")}
DOT = {"cyan": "#0E7490", "emerald": "#1A7F37", "violet": "#7C3AED", "amber": "#B7791F", "rose": "#C0263B", "orange": "#C2570C", "slate": "#4B5563"}
NOSTROKE = {"color": "#FFFFFF00", "width": 0, "style": "solid"}

def esc(s): return html.escape(str(s), quote=False)
def icon_for(c):
    def match(txt):
        for rx, key in RULES:
            if re.search(rx, txt.lower()): return key
    # label decides first, then Archify brand, then sublabel/id
    return match(c.get("label", "")) or BRAND.get(c.get("brand")) or match(c.get("sublabel", "")) or match(c.get("id", "")) or "cm"

def parse_svg(path):
    s = open(path).read()
    nodes = {}
    for m in re.finditer(r'<g id="node-([^"]+)"[^>]*>\s*<title>[^<]*</title>\s*<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', s):
        nodes[m.group(1)] = tuple(float(v) for v in m.group(2, 3, 4, 5))
    frames = [(m.group(2), m.group(1), *map(float, m.group(3, 4, 5, 6))) for m in re.finditer(
        r'<rect data-graph-role="structural-frame" data-composition-frame-kind="([^"]+)" data-composition-frame-id="[^"]*" data-composition-frame-label="([^"]*)" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', s)]
    edges = {}
    for m in re.finditer(r'<path data-edge-from="([^"]+)" data-edge-to="([^"]+)" data-edge-label="([^"]*)" data-edge-key="(\d+)"[^>]*? data-composition-points="([^"]+)"', s):
        pts = [tuple(map(float, p.split(","))) for p in m.group(5).split(";")]
        edges[int(m.group(4))] = (m.group(1), m.group(2), pts)
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', s)
    return nodes, frames, edges, (float(vb.group(1)), float(vb.group(2)))

def rel(p, box):
    x, y, w, h = box
    return {"x": round(min(1, max(0, (p[0] - x) / w)), 3), "y": round(min(1, max(0, (p[1] - y) / h)), 3)}

def page(n, cand, svg, title, sub):
    c = json.load(open(cand)); nodes, frames, edges, (vw, vh) = parse_svg(svg)
    P = "p%d" % n; sh, ln = [], []
    T = lambda v: round(v * S)
    sh.append({"id": P + "h1", "type": "text", "boundingBox": {"x": OX, "y": 10, "w": 1700, "h": 44},
               "text": '<p style="font-size:26px;text-align:left"><b>%s</b></p>' % esc(c["meta"]["title"])})
    sh.append({"id": P + "h2", "type": "text", "boundingBox": {"x": OX, "y": 56, "w": 1700, "h": 30},
               "text": '<p style="font-size:15px;text-align:left">%s</p>' % esc(sub)})
    for i, (label, kind, x, y, w, h) in enumerate(frames):  # containers first = behind
        style = {"fill": {"type": "color", "color": "#FAFAF7" if kind == "region" else "#FFF8F8"},
                 "stroke": {"color": "#C2570C" if kind == "region" else "#C0263B", "width": 1.5, "style": "dashed"}}
        sh.append({"id": "%sf%d" % (P, i), "type": "rectangleContainer", "boundingBox": {"x": OX + T(x), "y": OY + T(y), "w": T(w), "h": T(h)},
                   "style": style})
        sh.append({"id": "%sfl%d" % (P, i), "type": "text", "boundingBox": {"x": OX + T(x) + 12, "y": OY + T(y) + 6, "w": min(T(w) - 24, 520), "h": 26},
                   "text": '<p style="font-size:13px;text-align:left"><b>%s</b></p>' % esc(label)})
    boxes = {}
    for comp in c["components"]:
        if comp["id"] not in nodes: continue
        x, y, w, h = nodes[comp["id"]]
        bx, by, bw, bh = OX + T(x), OY + T(y), T(w), T(h); boxes[comp["id"]] = (bx, by, bw, bh)
        stroke, fill = COL.get(comp.get("type"), COL["external"])
        isz = min(56, bh - 20); ix = bx + 10
        body = '<p style="font-size:12px;text-align:center"><span style="font-size:15px"><b>%s</b></span>%s</p>' % (
            esc(comp["label"]), ("<br>" + esc(comp["sublabel"])) if comp.get("sublabel") else "")
        sh.append({"id": "%sn_%s" % (P, comp["id"]), "type": "rectangle", "boundingBox": {"x": bx, "y": by, "w": bw, "h": bh},
                   "style": {"fill": {"type": "color", "color": fill}, "stroke": {"color": stroke, "width": 2, "style": "solid"}}})
        sh.append({"id": "%st_%s" % (P, comp["id"]), "type": "text", "boundingBox": {"x": ix + isz + 6, "y": by + 4, "w": bw - isz - 22, "h": bh - 8}, "text": body})
        key = icon_for(comp); ib = {"x": ix, "y": by + (bh - isz) // 2, "w": isz, "h": isz}
        if key in AWS: sh.append({"id": "%si_%s" % (P, comp["id"]), "type": "namedShape", "className": AWS[key], "boundingBox": ib, "text": " "})
        else: sh.append({"id": "%si_%s" % (P, comp["id"]), "type": "image", "boundingBox": ib, "image": {"type": "image", "url": IMG[key]}, "stroke": NOSTROKE})
    var = {}
    for e in c.get("connections", []): var.setdefault((e["from"], e["to"]), []).append(e)
    for k, (a, b, pts) in sorted(edges.items()):
        if a not in nodes or b not in nodes: continue
        e = (var.get((a, b)) or [{}]).pop(0) if var.get((a, b)) else {}
        v = e.get("variant", "default")
        color = {"security": "#C0263B", "emphasis": "#1A7F37", "dashed": "#6B7280"}.get(v, "#4B5563")
        l = {"id": "%sL%d" % (P, k), "lineType": "straight" if len(pts) == 2 else "elbow",
             "endpoint1": {"type": "shapeEndpoint", "style": "none", "shapeId": "%sn_%s" % (P, a), "position": rel(pts[0], nodes[a])},
             "endpoint2": {"type": "shapeEndpoint", "style": "arrow", "shapeId": "%sn_%s" % (P, b), "position": rel(pts[-1], nodes[b])},
             "stroke": {"color": color, "width": 3 if v == "emphasis" else 2, "style": "dashed" if v in ("dashed", "security") else "solid"}}
        if e.get("label"): l["text"] = [{"text": '<span style="font-size:12px">%s</span>' % esc(e["label"]), "position": 0.5, "side": "middle"}]
        ln.append(l)
    # cards: column right of the diagram
    cx, cy = OX + T(vw) + 60, OY + 20
    for i, card in enumerate(c.get("cards", [])):
        items = card.get("items", []); h = 50 + 20 * sum(1 + len(it) // 46 for it in items)
        body = '<p style="font-size:12px;text-align:left"><span style="font-size:15px"><b>%s</b></span><br>%s</p>' % (
            esc(card["title"]), "<br>".join("- " + esc(it) for it in items))
        sh.append({"id": "%sc%d" % (P, i), "type": "rectangle", "boundingBox": {"x": cx, "y": cy, "w": 420, "h": h}, "text": body,
                   "style": {"fill": {"type": "color", "color": "#FFFFFF"}, "stroke": {"color": DOT.get(card.get("dot"), "#4B5563"), "width": 2, "style": "solid"}}})
        cy += h + 30
    return {"id": P, "title": title, "shapes": sh, "lines": ln}

def build(sel=None):
    return {"version": 1, "pages": [page(i, *p) for i, p in enumerate(PAGES) if sel is None or i in sel]}

if __name__ == "__main__":
    sel = None
    for a in sys.argv[1:]:
        if a.startswith("--pages="): sel = [int(x) for x in a[8:].split(",")]
    spec = build(sel)
    if "--selftest" in sys.argv:
        ids = [s["id"] for p in spec["pages"] for s in p["shapes"] + p["lines"]]
        assert len(ids) == len(set(ids)), "duplicate ids"
        for p in spec["pages"]:
            sids = {s["id"] for s in p["shapes"]}
            assert all(l["endpoint1"]["shapeId"] in sids and l["endpoint2"]["shapeId"] in sids for l in p["lines"]), p["id"]
            n = sum(1 for s in p["shapes"] if s["id"].startswith(p["id"] + "n_"))
            print(p["id"], p["title"], "nodes", n, "lines", len(p["lines"]))
        print("selftest ok, bytes", len(json.dumps(spec, separators=(",", ":"))))
    else:
        print(json.dumps(spec, separators=(",", ":")))
