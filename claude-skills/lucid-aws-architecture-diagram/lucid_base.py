#!/usr/bin/env python3
"""Lucid Standard Import for the Nexus on EKS POC (GENESIS-425582). 3 pages. python3 -I gen_nexus_lucid.py > spec.json"""
import json

DI = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/"
K8 = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/"
CN = "https://raw.githubusercontent.com/cncf/artwork/main/projects/"
LOGO = {
    "gitlab": DI + "gitlab.png", "vault": DI + "hashicorp-vault.png", "windows": DI + "microsoft-windows.png",
    "nexus": DI + "nexus.png", "postgres": DI + "postgresql.png", "docker": DI + "docker.png", "jenkins": DI + "jenkins.png",
    "argo": CN + "argo/icon/color/argo-icon-color.png", "helm": CN + "helm/icon/color/helm-icon-color.png",
    "istio": CN + "istio/icon/color/istio-icon-color.png", "k8s": CN + "kubernetes/icon/color/kubernetes-icon-color.png",
    "eso": "https://raw.githubusercontent.com/external-secrets/external-secrets/main/assets/eso-logo-large.png",
    "atlantis": "https://raw.githubusercontent.com/runatlantis/atlantis/main/runatlantis.io/public/hero.png",
    "pod": K8 + "pod-128.png", "sts": K8 + "sts-128.png", "pvc": K8 + "pvc-128.png", "secret": K8 + "secret-128.png",
    "job": K8 + "job-128.png", "sa": K8 + "sa-128.png", "svc": K8 + "svc-128.png", "ns": K8 + "ns-128.png", "cm": K8 + "cm-128.png",
}
AWS = {"eks": "ArchAmazonElasticKubernetesServiceAWS2024", "rds": "ResAmazonAuroraPostgreSQLInstanceAWS2024",
       "s3": "ArchAmazonSimpleStorageServiceAWS2024", "sm": "ArchAWSSecretsManagerAWS2024",
       "role": "ResAWSIdentityAccessManagementRoleAWS2024", "alb": "ResElasticLoadBalancingApplicationLoadBalancerAWS2024",
       "r53": "ArchAmazonRoute53AWS2024", "tgw": "ArchAWSTransitGatewayAWS2024", "codestar": "ArchAWSCodeStarAWS2024",
       "ec2": "ArchAmazonEC2AWS2024", "vpn": "ArchAWSClientVPNAWS2024"}
BLUE, GREY, ORANGE, GREEN, PURPLE = "#2D6CDF", "#6B7280", "#ED7100", "#1A7F37", "#8C4FFF"
ZONE = {"fill": {"type": "color", "color": "#F5F6F8"}, "stroke": {"color": "#9CA3AF", "width": 1.5, "style": "dashed"}}
NS = {"fill": {"type": "color", "color": "#EEF4FF"}, "stroke": {"color": "#326CE5", "width": 2, "style": "solid"}}
PHASE = {"fill": {"type": "color", "color": "#FFFFFF"}, "stroke": {"color": "#326CE5", "width": 2, "style": "dashed"}}
NOSTROKE = {"color": "#00000000", "width": 0, "style": "solid"}
ICON = 88

def t(text, px=14, bold=False, align="center"):
    inner = "<b>%s</b>" % text if bold else text
    return '<p style="font-size:%dpx;text-align:%s">%s</p>' % (px, align, inner)

class Page:
    def __init__(self, pid, title):
        self.pid, self.title, self.shapes, self.lines = pid, title, [], []
    def id(self, s): return "%s_%s" % (self.pid, s)
    def heading(self, text, sub, w=1900):
        self.shapes.append({"id": self.id("h1"), "type": "text", "boundingBox": {"x": 40, "y": 10, "w": w, "h": 44}, "text": t(text, 26, True, "left")})
        self.shapes.append({"id": self.id("h2"), "type": "text", "boundingBox": {"x": 40, "y": 54, "w": w, "h": 30}, "text": t(sub, 15, False, "left")})
    def zone(self, i, x, y, w, h, title, style=ZONE):
        self.shapes.append({"id": self.id(i), "type": "rectangleContainer", "boundingBox": {"x": x, "y": y, "w": w, "h": h},
                            "containerTitle": {"text": title}, "style": style})
    def aws_zone(self, i, cls, x, y, w, h, text):
        self.shapes.append({"id": self.id(i), "type": "namedContainer", "className": cls,
                            "boundingBox": {"x": x, "y": y, "w": w, "h": h}, "text": t(text, 15, True, "left")})
    def label(self, i, cx, y, text, w=240, h=40, px=13):
        self.shapes.append({"id": self.id(i), "type": "text", "boundingBox": {"x": cx - w // 2, "y": y, "w": w, "h": h}, "text": t(text, px)})
    def node(self, i, kind, key, x, y, title, detail=None, wide=240, size=ICON):
        """icon at (x,y) size x size, title + detail under it; returns centre"""
        if kind == "aws":
            self.shapes.append({"id": self.id(i), "type": "namedShape", "className": AWS[key],
                                "boundingBox": {"x": x, "y": y, "w": size, "h": size}, "text": " "})
        else:
            self.shapes.append({"id": self.id(i), "type": "image", "boundingBox": {"x": x, "y": y, "w": size, "h": size},
                                "image": {"type": "image", "url": LOGO[key]}, "stroke": NOSTROKE})
        cx = x + size // 2
        body = '<span style="font-size:15px"><b>%s</b></span>' % title + ("<br>" + detail if detail else "")
        self.shapes.append({"id": self.id(i + "t"), "type": "text", "boundingBox": {"x": cx - wide // 2, "y": y + size + 6, "w": wide, "h": 70 if detail else 28},
                            "text": '<p style="font-size:12px;text-align:center">%s</p>' % body})
    def box(self, i, x, y, w, h, text, color=BLUE, fill="#FFFFFF", px=13):
        self.shapes.append({"id": self.id(i), "type": "rectangle", "boundingBox": {"x": x, "y": y, "w": w, "h": h},
                            "text": t(text, px), "style": {"fill": {"type": "color", "color": fill},
                                                           "stroke": {"color": color, "width": 2, "style": "solid"}}})
    def line(self, i, a, b, pa, pb, color=BLUE, label=None, lpos=0.5, side="top", dashed=False, kind="straight", width=2):
        l = {"id": self.id("L" + i), "lineType": kind,
             "endpoint1": {"type": "shapeEndpoint", "style": "none", "shapeId": self.id(a), "position": {"x": pa[0], "y": pa[1]}},
             "endpoint2": {"type": "shapeEndpoint", "style": "arrow", "shapeId": self.id(b), "position": {"x": pb[0], "y": pb[1]}},
             "stroke": {"color": color, "width": width, "style": "dashed" if dashed else "solid"}}
        if label:
            l["text"] = [{"text": '<span style="font-size:12px">%s</span>' % label, "position": lpos, "side": side}]
        self.lines.append(l)
    def out(self):
        return {"id": self.pid, "title": self.title, "shapes": self.shapes, "lines": self.lines}

R, L, T, B = (1, 0.5), (0, 0.5), (0.5, 0), (0.5, 1)
AWS.update({"apigw": "ArchAmazonAPIGatewayAWS2024", "lambda": "ArchAWSLambdaAWS2024", "cognito": "ArchAmazonCognitoAWS2024",
            "acm": "ArchAWSCertificateManagerAWS2024", "ecr": "ArchAmazonElasticContainerRegistryAWS2024", "kms": "ArchAWSKeyManagementServiceAWS2024",
            "cw": "ArchAmazonCloudWatchAWS2024", "agentcore": "ArchAmazonBedrockAgentCoreAWS2024", "bedrock": "ArchAmazonBedrockAWS2024",
            "fargate": "ArchAWSFargateAWS2024", "nat": "ResAmazonVPCNATGatewayAWS2024", "igw": "ResAmazonVPCInternetGatewayAWS2024",
            "vpc": "ArchAmazonVirtualPrivateCloudAWS2024", "ra": "ResAWSIdentityAccessManagementIAMRolesAnywhereAWS2024",
            "trail": "ArchAWSCloudTrailAWS2024", "gd": "ArchAmazonGuardDutyAWS2024", "waf": "ArchAWSWAFAWS2024"})
LOGO["user"] = "https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/user-128.png"
