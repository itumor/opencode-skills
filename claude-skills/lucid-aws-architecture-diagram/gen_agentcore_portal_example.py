#!/usr/bin/env python3
"""Example (COEXT-111879, 2026-11-26): AWS account > region > VPC > 2 AZ > public/private subnets, AgentCore + ECS + ALB + serverless edge, per-item table page. Needs lucid_base.py (helpers copied from gen_nexus_eks_example.py). python3 -I gen_agentcore_portal_example.py > spec.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lucid_base import *  # noqa

S = 80
p = Page("p1", "1 Architecture")
p.heading("COEXT-111879 Portal AI agents (Broker, Employer, Member) in GenAI DEV account - target architecture",
          "Proposed, not built. Source: ticket description + squad answers 17 Nov. Blue = chat request path, orange = deploy (Jenkins), green = identity / secrets. One stack per portal, shared VPC/ALB/ECS cluster.", w=2060)
p.aws_zone("cloud", "AWSCloudAWS2024", 200, 110, 1660, 1340, "AWS account 358594315652 - EIS GenAi Development")
p.aws_zone("reg", "RegionAWS2024", 230, 160, 1600, 1260, "us-west-2")
# row A regional services
A = 220
p.node("apigw", "aws", "apigw", 280, A, "API Gateway x3", "HTTP API + JWT<br>authorizer, CORS", wide=160, size=S)
p.node("lam", "aws", "lambda", 450, A, "Lambda x3", "agent-forwarder-*<br>Python 3.13", wide=160, size=S)
p.node("cog", "aws", "cognito", 620, A, "Cognito", "user pool + M2M<br>clients (MCP)", wide=160, size=S)
p.node("r53", "aws", "r53", 790, A, "Route 53 private", "eis-coregentic-<br>test.com", wide=160, size=S)
p.node("acm", "aws", "acm", 960, A, "ACM", "*.eis-coregentic-<br>test.com", wide=160, size=S)
p.node("ecr", "aws", "ecr", 1130, A, "ECR x6", "agent + MCP repos<br>immutable tags", wide=160, size=S)
p.node("sm", "aws", "sm", 1300, A, "Secrets Manager", "DXP, Cognito,<br>X-EIS-TOKEN", wide=160, size=S)
p.node("kms", "aws", "kms", 1470, A, "KMS CMK", "secrets, logs,<br>ECR encryption", wide=160, size=S)
p.node("cw", "aws", "cw", 1640, A, "CloudWatch Logs", "/ecs/*, /aws/lambda/*<br>runtime logs", wide=160, size=S)
# VPC
p.aws_zone("vpc", "VirtualPrivateCloudVPCAWS2024", 520, 440, 1140, 760, "VPC (new, e.g. 10.x.0.0/22)")
p.aws_zone("aza", "AvailabilityZoneAWS2024", 550, 490, 540, 680, "AZ us-west-2a")
p.aws_zone("azb", "AvailabilityZoneAWS2024", 1110, 490, 520, 680, "AZ us-west-2b")
p.aws_zone("puba", "PublicSubnetAWS2024", 570, 530, 500, 190, "Public subnet")
p.aws_zone("pubb", "PublicSubnetAWS2024", 1130, 530, 480, 190, "Public subnet")
p.aws_zone("pria", "PrivateSubnetAWS2024", 570, 740, 500, 410, "Private subnet")
p.aws_zone("prib", "PrivateSubnetAWS2024", 1130, 740, 480, 410, "Private subnet")
p.node("nat", "aws", "nat", 930, 560, "NAT gateway", "single, dev", wide=150, size=S)
p.node("igw", "aws", "igw", 1400, 400, "Internet gw", None, wide=110, size=S)
p.shapes[-1]["boundingBox"].update({"x": 1270, "y": 405})
P = 790
p.node("rt", "aws", "agentcore", 590, P, "AgentCore runtime x3", "VPC mode ENIs<br>port 8080", wide=160, size=S)
p.node("alb", "aws", "alb", 760, P, "Internal ALB", "mcp-server-internal<br>HTTPS 443, host rules", wide=160, size=S)
p.node("ecs", "aws", "fargate", 930, P, "ECS Fargate", "eis-mcp-cluster, 3 MCP<br>services 8787/8080", wide=160, size=S)
p.node("rtb", "aws", "agentcore", 1150, P, "Runtime ENIs", "AZ b", wide=150, size=S)
p.node("albb", "aws", "alb", 1320, P, "ALB node", "AZ b", wide=150, size=S)
p.node("ecsb", "aws", "fargate", 1490, P, "MCP tasks", "AZ b (optional)", wide=150, size=S)
p.node("vpce", "aws", "vpc", 1320, 990, "VPC endpoints", "ECR, Logs, Secrets, STS,<br>Bedrock, AgentCore", wide=220, size=S)
p.box("sgs", 700, 990, 340, 110, "<b>Security groups</b><br>runtime-sg -&gt; alb-sg :443<br>alb-sg -&gt; mcp-sg :8787/8080<br>mcp-sg -&gt; NAT :443 only", GREEN, px=12)
# row B
B2 = 1250
p.node("ra", "aws", "ra", 250, B2, "IAM Roles Anywhere", "Jenkins X.509<br>(GENESIS-448998)", wide=160, size=S)
p.node("iam", "aws", "role", 420, B2, "IAM roles", "1 per runtime, forwarder,<br>task exec + task", wide=160, size=S)
p.node("bed", "aws", "bedrock", 590, B2, "Bedrock", "3 app inference profiles<br>Claude Sonnet 5.5", wide=160, size=S)
p.node("kb", "aws", "bedrock", 760, B2, "Knowledge bases x2", "Member general +<br>policy (S3 Vectors)", wide=160, size=S)
p.node("s3", "aws", "s3", 930, B2, "S3", "KB source docs", wide=160, size=S)
p.node("trail", "aws", "trail", 1100, B2, "CloudTrail", "account trail", wide=160, size=S)
p.node("gd", "aws", "gd", 1270, B2, "GuardDuty", "+ Security Hub", wide=160, size=S)
# outside
p.node("usr", "img", "user", 60, A, "Portal UI", "Broker, Employer,<br>Member (nightly)", wide=150, size=S)
p.node("jen", "img", "jenkins", 60, B2, "Jenkins", "pnt-genai-aws jobs", wide=150, size=S)
p.box("prox", 1900, 400, 220, 80, "<b>EIS proxy</b><br>COEXT-100994, X-EIS-TOKEN", GREY, px=12)
p.box("dxp", 1900, 560, 220, 110, "<b>DXP nightly</b><br>dxp-broker/employer/member-<br>app-nightly.dev.eisgroup.com<br>dxp-cap-app-nightly.genkub01", GREY, px=11)
# runtime path
p.line("1", "usr", "apigw", R, L, BLUE)
p.line("2", "apigw", "lam", R, L, BLUE)
p.line("3", "lamt", "rt", B, L, BLUE)
p.line("4", "rt", "alb", R, L, BLUE)
p.line("5", "alb", "ecs", R, L, BLUE)
p.line("6", "ecs", "natt", T, B, BLUE)
p.line("7", "nat", "igw", R, L, BLUE)
p.line("8", "igw", "prox", R, L, BLUE, "HTTPS, fixed EIP allow-listed", lpos=0.6)
p.line("9", "prox", "dxp", B, T, BLUE)
p.line("10", "rtt", "bed", B, T, GREEN, "InvokeModel / Retrieve", lpos=0.8, side="top")
# deploy
p.line("d1", "jen", "ra", R, L, ORANGE)
pages = [p.out()]

# page 2: per-portal table
q = Page("p2", "2 Per-portal resources")
q.heading("COEXT-111879 per-portal resources (names kept from old account 615299750085)",
          "From ticket section 2 + Yongsheng Liu 17 Nov. Q-numbers = open questions on the ticket.", w=1800)
rows = [
 ["Item", "Broker", "Employer", "Member"],
 ["API Gateway routes", "POST /api/chat, /api/simple-chat/chat, /api/extract-text, health", "same + /api/upload, /api/claims/{id}/upload (Q12)", "same as Employer (Q12)"],
 ["Lambda forwarder", "agent-forwarder-broker 512 MB 75 s", "agent-forwarder-employer-java 512 MB 180 s", "agent-forwarder-customer-java 512 MB 180 s"],
 ["AgentCore runtime (VPC)", "eis_broker_agent_runtime", "eis_employer_agent_runtime", "eis_customer_agent_runtime"],
 ["ECR agent / MCP", "eis-mcp-agent-broker / eis-mcp-server-broker", "eis-mcp-agent-employer-java / eis-mcp-server-employer", "customer-agent / eis-mcp-server-customer"],
 ["ECS service / task family", "eis-mcp-server-internal-broker-service / eis-mcp-server-internal-broker", "employer-java-mcp-service / employer-java-mcp", "customer-java-mcp-service / customer-java-mcp (recreate)"],
 ["MCP port", "8787", "8000 or 8080 (Q9)", "8000 or 8080 (Q9)"],
 ["ALB host + path -> TG", "broker.eis-coregentic-test.com /mcp* -> mcp-server-internal-broker-tgt", "employer.eis-coregentic-test.com /mcp -> employer-java-mcp-tgt", "customer.eis-coregentic-test.com /mcp -> customer-java-mcp-tgt"],
 ["Inference profile", "Broker profile (Sonnet 5.5)", "shared fallback profile", "primary/router profile + shared fallback"],
 ["Knowledge base", "none", "policy KB (runtime only)", "general KB + policy KB"],
 ["DXP backend", "dxp-broker-app-nightly.dev.eisgroup.com", "dxp-employer-app-nightly.dev.eisgroup.com", "dxp-member-app-nightly.dev.eisgroup.com + dxp-cap-app-nightly.genkub01"],
]
cells = []
for r, row in enumerate(rows):
    for c, txt in enumerate(row):
        cell = {"xPosition": c, "yPosition": r, "text": txt}
        if r == 0 or c == 0:
            cell["style"] = {"fill": {"type": "color", "color": "#E8EEFB"}}
        cells.append(cell)
q.shapes.append({"id": "p2_tbl", "type": "table", "boundingBox": {"x": 40, "y": 110, "w": 1900, "h": 11 * 64},
                 "rowCount": len(rows), "colCount": 4, "cells": cells})
pages.append(q.out())
print(json.dumps({"version": 1, "pages": pages}, separators=(",", ":")))
