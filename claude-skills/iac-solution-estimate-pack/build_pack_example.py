#!/usr/bin/env python3
"""COEXT-111879 deliverable builder: cost math + HTML page (artifact + PDF source).
python3 -I build.py            -> writes index.html, prints totals
python3 -I build.py --selftest -> checks the cost math
"""
import html, sys, os

H = 730  # hours/month

# ---------- 3. cost (us-west-2, on-demand) ----------
# (component, service, config, unit price text, qty text, monthly USD, verified?)
def fargate(vcpu, gb):
    return vcpu * 0.04048 * H + gb * 0.004445 * H

def agentcore(hours, vcpu, gb):
    return hours * (vcpu * 0.0895 + gb * 0.00945)

COST = [
    ("Internal ALB mcp-server-internal", "Elastic Load Balancing", "1 ALB, ~0.5 LCU avg", "$0.0225/h + $0.008/LCU-h", "730 h", 0.0225 * H + 0.5 * 0.008 * H, True),
    ("NAT gateway (egress to EIS proxy)", "VPC", "1 NAT, single AZ, 20 GB", "$0.045/h + $0.045/GB", "730 h + 20 GB", 0.045 * H + 20 * 0.045, True),
    ("Elastic IP on NAT (allow-listed by EIS proxy)", "VPC public IPv4", "1 address", "$0.005/h", "730 h", 0.005 * H, True),
    ("MCP Broker (ECS Fargate)", "ECS Fargate x86", "1 task, 1 vCPU / 3 GB (old task def rev50)", "$0.04048/vCPU-h, $0.004445/GB-h", "730 h", fargate(1, 3), True),
    ("MCP Employer + Member (Java, ECS Fargate)", "ECS Fargate x86", "2 tasks, 1 vCPU / 2 GB each (old task defs)", "same", "2 x 730 h", 2 * fargate(1, 2), True),
    ("AgentCore runtimes x3", "Bedrock AgentCore Runtime", "1 vCPU / 2 GB, 100 active h each", "$0.0895/vCPU-h, $0.00945/GB-h", "300 active h", agentcore(300, 1, 2), True),
    ("API Gateway HTTP APIs x3", "API Gateway", "100k requests total", "$1.00/M", "0.1 M", 0.10, True),
    ("Lambda forwarders x3", "Lambda x86", "100k calls, 512 MB, 20 s avg (waits on agent)", "$0.0000166667/GB-s + $0.20/M", "1 M GB-s", 1_000_000 * 0.0000166667 + 0.1 * 0.20, True),
    ("Cognito (M2M tokens, cached 1 h)", "Cognito", "~2,200 tokens + 50 MAU (Lite)", "$0.00225/token, $0.0055/MAU", "2,200 + 50", 2200 * 0.00225 + 50 * 0.0055, True),
    ("Hosted zones eis-coregentic-test.com (public for ACM validation + private)", "Route 53", "2 zones", "$0.50/zone", "2", 2 * 0.50, True),
    ("Domain eis-coregentic-test.com renewal", "Route 53 Domains", ".com, yearly / 12", "~$15/yr", "1", 15 / 12, False),
    ("ACM certificate *.eis-coregentic-test.com", "ACM", "public cert, DNS validated", "free", "1", 0.0, True),
    ("ECR repos x6", "ECR", "~12 GB with lifecycle policy", "$0.10/GB-mo", "12 GB", 1.20, True),
    ("Secrets x8 (DXP, Cognito, MCP, X-EIS-TOKEN)", "Secrets Manager", "8 secrets, ~50k API calls", "$0.40/secret + $0.05/10k", "8", 8 * 0.40 + 0.25, True),
    ("KMS CMK", "KMS", "1 key, ~100k requests", "$1/key + $0.03/10k", "1", 1.0 + 0.30, True),
    ("CloudWatch Logs", "CloudWatch", "10 GB ingest, 10 GB stored", "$0.50/GB + $0.03/GB-mo", "10 GB", 10 * 0.50 + 10 * 0.03, True),
    ("Knowledge bases x2 (S3 Vectors store)", "Bedrock KB + S3 Vectors", "~1 GB vectors, 20k queries, 10 M embedding tokens (Titan v2), 1 GB put", "$0.06/GB-mo, $0.0025/1k queries, $0.20/GB put, $0.02/M tok", "-", 0.06 + 20 * 0.0025 + 0.20 + 10 * 0.02, True),
    ("S3 bucket, KB source documents", "S3 Standard", "5 GB", "$0.023/GB-mo", "5 GB", 5 * 0.023, True),
]
MODEL = ("Bedrock model tokens, Claude Sonnet 5.5 (3 profiles)", "Bedrock", "6,000 chat turns/mo, 6k in + 0.8k out tokens each",
         "$3/M in, $15/M out (assumed, = Claude Sonnet 4 list rate)", "36 M in, 4.8 M out", 36 * 3 + 4.8 * 15, False)
OPTIONS = [
    ("Interface VPC endpoints (8 services x 2 AZ) instead of NAT for AWS APIs", 8 * 2 * 0.01 * H),
    ("Second NAT gateway + public IPv4 (AZ-redundant egress)", 0.045 * H + 0.005 * H),
    ("OpenSearch Serverless KB store instead of S3 Vectors (1 OCU dev min)", 1 * 0.24 * H),
    ("AWS Private CA short-lived mode for Roles Anywhere (instead of own CA bundle)", 50.0),
    ("AgentCore runtime if the Price List '-v2' consumption rate applies ($0.1276/vCPU-h, $0.0169/GB-h)", 300 * (0.1276 + 2 * 0.0169) - agentcore(300, 1, 2)),
]

def totals():
    infra = sum(r[5] for r in COST)
    return infra, infra + MODEL[5]

# ---------- 2. assessment ----------
# (area, finding, evidence, severity, recommendation)
FIND = [
    ("Account guardrails", "Old account ran up $31.6k of EC2 in Oct 2026 in 7 regions the workload never used (ap-northeast-2 $9.3k, eu-west-2 $8.7k, ap-northeast-3, eu-central-1, sa-east-1, ca-central-1); the new account has no region guardrail evidence", "ce get-cost-and-usage EIS-GenAi, SERVICE=EC2-Compute by REGION, Oct 2026 (Nov: 0)", "High", "Ask the org owners for an SCP that denies all regions except us-west-2 and us-east-1 in 358594315652, plus a budget alarm; no long-lived keys on the deploy path"),
    ("Account guardrails", "AWS Config off, IAM Access Analyzer none, S3 account Block Public Access not set, EBS default encryption off", "configservice describe-configuration-recorders: []; accessanalyzer list-analyzers: []; s3control get-public-access-block: NoSuchPublicAccessBlockConfiguration; ec2 get-ebs-encryption-by-default: false", "Medium", "Enable account-level S3 Block Public Access and EBS default encryption in bootstrap; Config + Access Analyzer via the org baseline (not owned by DevOps, raise to its owner)"),
    ("Identity", "Jenkins deploys with a long-lived IAM user key (devops-ai behind pnt-genai-aws); the old account was compromised through long-lived keys", "terraform.tfvars:37-38 (iam_users.devops-ai); live: 7 IAM users, each with 1 ACTIVE access key (2-9 days old), 0 MFA devices; COEXT-111523", "High", "IAM Roles Anywhere role for the Jenkins host (GENESIS-448998); no access key for the portal deploy path"),
    ("Identity", "Proposed deploy policy allows bedrock-agentcore Create/Update on Resource \"*\": Jenkins can change any runtime, including the out-of-scope REN Employer runtime", "Ticket comment Tristan Pilcher 26 Oct (BedrockAgentCoreRuntimes); squad note 17 Nov section 2", "High", "Scope runtime actions to the 3 runtime ARNs (name prefix); keep List/Get on *; verify resource-level support before apply"),
    ("Identity", "PassRole covers 3 shared roles; ecsTaskExecutionRole used as both execution and task role; Employer and Member share CustomerAgentCoreRole", "Ticket comment 26 Oct; live old account: employer-java-mcp rev26 and eis-mcp-server-internal-broker rev50 use ecsTaskExecutionRole as task role", "Medium", "One runtime role per portal, one exec + one task role per ECS service; PassRole only on those ARNs with iam:PassedToService condition"),
    ("Identity", "Deploy identity can ecr:CreateRepository and ecs:CreateService", "Ticket comment 26 Oct (ECRPortalRepos, ECSServiceManagement)", "Low", "Create repos in Terraform; drop CreateRepository. Keep CreateService only until Member service exists"),
    ("Edge auth", "Old account: 17 of 18 HTTP APIs had no authorizer; the UIs send no token today (Q4)", "Ticket 'Known problems'; live old account: all 3 runtimes have no inbound authorizer", "High", "JWT authorizer on every route except health; agree issuer/audience with InfoSec before the API is created; test 401 without token"),
    ("Edge", "API Gateway HTTP APIs cannot attach AWS WAF; endpoints are internet-facing", "AWS WAF supports REST APIs, not HTTP APIs (service limitation)", "Medium", "Route throttling + access logs on each stage; if a WAF is required, use REST API or put CloudFront + WAF in front"),
    ("Edge", "CORS default is * on all forwarders and agents", "Squad note 17 Nov section 3", "Medium", "ALLOWED_ORIGIN per portal (Broker: ui-persona-broker-app-nightly.dev.eisgroup.com; others from squads, Q5)"),
    ("MCP", "Employer MCP has no security filter; Broker MCP runs with MCP_SECURITY_ENABLED off; old task defs had no health check and no secrets block", "Squad note 17 Nov section 7; Q13; live old task defs rev26/rev10/rev50", "High", "Network-only isolation (SG from runtime SG only) as the interim control; Employer code change tracked as accepted exception with date"),
    ("AI", "Design has no Bedrock Guardrails and no model invocation logging; portal user text reaches MCP tools that hold DXP access (prompt injection path)", "live: bedrock list-guardrails = 0; get-model-invocation-logging-configuration returns no config; ticket: 0 mentions", "Medium", "Turn on Bedrock model invocation logging (CloudWatch/S3, KMS); evaluate one Guardrail per inference profile; MCP tools must authorize with the caller's identity, never trust model output"),
    ("Network", "Broker ECS create-service ran with AssignPublicIp=ENABLED; a runtime update without the network block reverts the runtime to PUBLIC mode", "Squad note 17 Nov section 1 (AssignPublicIp, Deploy rule)", "Medium", "Private subnets only (no IGW route), job default DISABLED; Jenkins step asserts networkMode=VPC after every runtime update"),
    ("Network", "Account has only the default VPC 172.31.0.0/16: 4 subnets, all public (MapPublicIp, 0.0.0.0/0 to IGW), no NAT, endpoints or flow logs; no Route 53, ACM, ALB, ECS, ECR in repo or live", "ec2 describe-vpcs/subnets/route-tables 27 Nov; origin/main 80782b4", "Medium", "Do not deploy into the default VPC; new root lower/dev/portal-agents with eis-vpc v2.3.0, /22 from IPAM, flow logs on"),
    ("Network", "Egress needed to the EIS proxy, which allow-lists source IPs (Q8)", "Ticket Q8, COEXT-100994", "Medium", "Single NAT with fixed EIP; mcp-sg egress 443 only; S3 gateway endpoint; add interface endpoints if data must stay off NAT"),
    ("Network", "SG chain not defined yet", "Ticket section 3", "Info", "runtime-sg -> alb-sg 443; alb-sg -> mcp-sg 8787/8080 (health check on the same port); no 0.0.0.0/0 ingress anywhere"),
    ("DNS / TLS", "Domain eis-coregentic-test.com sits in the locked old account; ACM DNS validation needs its public zone", "Ticket Q2", "Medium", "Transfer the domain (owner of COEXT-111523), or use a subdomain of aidev-eis.cloud (global.tfvars:11) and change MCP_URL"),
    ("Secrets", "Plaintext secrets in deploy config: X_EIS_TOKEN in Broker task-def template, Cognito client secret, DXP Basic auth with a shared default test login", "Squad note 17 Nov section 1 (Secrets to reissue) and section 7", "High", "Reissue all; Secrets Manager with KMS CMK; ECS 'secrets' and runtime reads only; remove the default Basic fallback"),
    ("Logging", "Org CloudTrail on (aws-controltower-BaselineCloudTrail, multi-region, delivering 27 Nov), Security Hub on since 4 Nov, GuardDuty detector present; no workload logs yet", "cloudtrail describe-trails/get-trail-status; securityhub describe-hub; guardduty list-detectors", "Low", "Enable VPC flow logs (eis-vpc flow_log), ALB, API Gateway and Lambda logs with 30-90 d retention and KMS"),
    ("Images", "Tags must be immutable; no scanning stated", "Ticket section 3 (Images)", "Low", "eis-ecr v1.3.0: image_tag_mutability = IMMUTABLE per repo (default is MUTABLE); scan on push is hard-coded on; enhanced_scanning (Inspector) optional"),
    ("IaC", "Checkov on the repo (origin/main): 53 passed, 0 failed, 1 parse error; modules not scanned", "checkov 3.4.0 -d worktree --framework terraform", "Info", "Run checkov on the plan JSON of each new MR"),
    ("IaC", "Provider aws 6.69.1 already covers AgentCore runtime (6.17+), S3 Vectors KB (6.27+), inference profiles", "lower/dev/services/versions.tf; registry changelog", "Info", "No provider bump needed"),
]

# ---------- 4. effort ----------
# (step, component, module, low, high, deps, risk)
EFFORT = [
    ("0", "Old-account reads (Q9): done 27 Nov except /api/upload routing (old ALB deleted); copy KB source buckets", "none (CLI read, s3 sync)", 0.5, 1, "owner of COEXT-111523 for the bucket copy", "Low"),
    ("1", "New Terraform root lower/dev/portal-agents + atlantis.yaml + CI", "repo pattern (eis-env-common-utility v3.0.0)", 0.5, 1, "-", "Low"),
    ("2", "VPC, 2 AZ public/private subnets, 1 NAT, flow logs", "ours: eis-vpc v2.3.0", 1, 1.5, "1, CIDR from network team", "Low"),
    ("3", "S3 gateway endpoint (+ optional interface endpoints)", "ours: eis-vpc-endpoints v2.1.1", 0.5, 0.5, "2", "Low"),
    ("4", "Security groups runtime / alb / mcp", "upstream: terraform-aws-modules/security-group 6.0.0 (or raw, eis-raw-ok)", 0.5, 1, "2", "Low"),
    ("5", "Route 53 private zone + ACM wildcard", "raw aws_route53_zone + ours: eis-acm v2.1.0", 1, 2, "Q2 domain move", "High: blocked by domain"),
    ("6", "Internal ALB, 3 target groups, host/path rules (/mcp* for Broker)", "ours: eis-alb v2.6.0 if host rules fit, else terraform-aws-modules/alb 10.5.1", 1, 2, "4, 5, Q9 ports", "Medium: eis-alb is EKS/Istio shaped"),
    ("7", "ECS cluster eis-mcp-cluster, exec + task roles, log groups", "upstream: terraform-aws-modules/ecs 7.7.0 (cluster submodule)", 1, 1.5, "2", "Low"),
    ("8", "ECR 6 repos, immutable, lifecycle, KMS", "ours: eis-ecr v1.3.0", 0.5, 0.5, "10", "Low"),
    ("9", "Cognito user pool, domain, resource server, M2M clients", "ours: eis-cognito v1.3.0", 1, 1.5, "-", "Medium: Q4 issuer for UI tokens"),
    ("10", "KMS CMK + Secrets Manager entries (values set out of band)", "upstream: terraform-aws-modules/kms 4.2.2, secrets-manager 2.2.0", 1, 1, "-", "Low"),
    ("11", "3 application inference profiles, Claude Sonnet 5.5", "ours: eis-bedrock v2.1.1 inference_profiles", 0.5, 0.5, "Q10 model access", "Low"),
    ("12", "2 knowledge bases (S3 Vectors), data sources, S3 bucket, KB role, document copy", "raw aws_bedrockagent_knowledge_base + ours: eis-s3 v2.2.0 (aws-ia/bedrock 0.0.33 reference only)", 2, 3, "Q9, Q11 documents", "Medium: no eis module, docs owner unknown"),
    ("13", "IAM roles: 3 runtime, 3 forwarder, 3 exec + 3 task, least privilege", "upstream: terraform-aws-modules/iam iam-role 6.4.0 (already in bootstrap)", 2, 3, "8-12", "Medium"),
    ("14", "Lambda forwarders x3 (Python 3.13 zip)", "upstream: terraform-aws-modules/lambda 8.13.3 (eis-lambda v1.0.0 is image-only)", 1, 2, "13, Q5 code source", "Medium: nobody owns forwarder code"),
    ("15", "API Gateway HTTP API x3, JWT authorizer, routes, CORS, throttling, access logs", "upstream: terraform-aws-modules/apigateway-v2 6.1.1 (eis-apigw v1.1.2 has the JWT authorizer but only HTTP_PROXY over VPC Link, no Lambda integration)", 1.5, 2.5, "9, 14, Q4, Q12", "High: UI token undefined; HTTP API 30 s integration timeout vs agent latency"),
    ("16", "Jenkins identity: Roles Anywhere trust anchor (own CA bundle), profile, scoped deploy role", "raw aws_rolesanywhere_* + iam-role 6.4.0", 1.5, 2.5, "13, Jenkins host cert (GENESIS-448998)", "Medium"),
    ("17", "Local CI, MR reviews, Atlantis plan/apply for ~4 MRs, cost approval in Jira", "-", 2, 3, "all", "Medium: approval wait"),
    ("18", "E2E portal 1: 401 without token, MCP not reachable from outside, chat returns DXP data; hand-over values posted", "-", 2, 3, "squad deploys runtime + MCP", "High: Q8 proxy allow-list"),
    ("19", "Portals 2 and 3 (tfvars entries, rules, roles) + E2E", "same modules", 1, 2, "18", "Medium: Employer Q13"),
]

def effort_tot():
    return sum(r[3] for r in EFFORT), sum(r[4] for r in EFFORT)

ASSUME = [
    "Region us-west-2, account 358594315652 (EIS GenAi Development, Terraform repo iac/projects/aws/eis-genai-development/terraform, project 1647).",
    "730 hours/month; on-demand prices from the AWS Price List offer files for us-west-2 (pulled 26 Nov 2026); no free tier, no savings plans.",
    "DEV sizing: one NAT gateway, MCP tasks in AZ a only (AZ b optional), ALB in both AZs.",
    "Traffic: 6,000 chat turns/month across 3 portals, 100 active runtime hours per portal, 100k API calls, 20 GB NAT egress, 10 GB logs.",
    "Claude Sonnet 5.5 is not in the public Price List files; $3/M input and $15/M output assumed (the Claude Sonnet 4 list rate). Re-price before cost approval. Model cost scales linearly with usage.",
    "AgentCore runtime priced at the unsuffixed consumption rate; the Price List also has a '-v2' rate with no description of when it applies (unverified, shown as an option).",
    "Knowledge bases on S3 Vectors (cheapest dev store): the old ones held 1.5 MB (496 objects) and 10.9 MB (15 objects) on OpenSearch Serverless; OpenSearch shown as an option.",
    "MCP task sizes and ports read from the old task definitions on 27 Nov: Broker 1 vCPU / 3 GB port 8787, Employer and Member 1 vCPU / 2 GB port 8080.",
    "Model tokens are the least certain line: the old account spent $2.4k-16k/month on Claude across all teams sharing it, not attributable to the portals.",
    "AgentCore runtimes, ECS services and task definitions are created by the squads' Jenkins jobs, as the ticket says. DevOps effort covers infra, roles, API Gateway and Lambda.",
    "Effort = one DevOps engineer, days of hands-on work; waits for answers (Q2, Q4, Q8, Q9) are not counted.",
    "Rows marked * are assumptions: domain renewal (public list price) and the model token price. All other unit prices match the us-west-2 Price List (publication 25 Nov 2026).",
]
OPEN = [
    "Q2 domain eis-coregentic-test.com transfer from 615299750085. Owner: COEXT-111523 owner / Girts Baltaisbrencis.",
    "Q4 token issuer/audience the portal UIs can send. Owner: squads + InfoSec.",
    "Q8 new X-EIS-TOKEN and proxy allow-list for the NAT EIP. Owner: Alexei Roudnev (COEXT-100994).",
    "Q9 answered 27 Nov: Employer/Member MCP port 8080; old profiles = Sonnet 4.5 (Broker), Sonnet 4 (Member), Haiku 4.5 (shared fallback); KBs on OpenSearch Serverless, Titan v2, sources s3://eis-wiki-persona-apps and s3://member-policies. Still open: where /api/upload went (the old ALB no longer exists).",
    "Old account leftovers for COEXT-111523: KB KNNH2AN9UK in DELETE_UNSUCCESSFUL; 8 ECS services at 0 tasks; 21 AgentCore runtimes.",
    "Q10 Sonnet 5.5 model access in the account; Q11 KB documents owner; Q12 upload routes; Q13 Employer MCP security exception.",
    "Cost approval in Jira before the first apply (skill cloud-cost-change-approval).",
    "Lambda forwarder code owner and repo (Q5).",
]

def esc(s):
    return html.escape(str(s))

def table(head, rows, cls=""):
    th = "".join("<th>%s</th>" % esc(h) for h in head)
    body = "".join("<tr>%s</tr>" % "".join(c if isinstance(c, Markup) else "<td>%s</td>" % esc(c) for c in r) for r in rows)
    return '<div class="tw"><table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (cls, th, body)

class Markup(str):
    pass

def td(s, cls=""):
    return Markup('<td class="%s">%s</td>' % (cls, s))

def build(lucid_url, lucid_edit):
    infra, total = totals()
    elo, ehi = effort_tot()
    sev_order = {"High": 0, "Medium": 1, "Low": 2, "Info": 3}
    f_rows = []
    for a, f, e, s, r in sorted(FIND, key=lambda x: sev_order[x[3]]):
        f_rows.append([a, f, td('<span class="ev">%s</span>' % esc(e)), td('<span class="sev %s">%s</span>' % (s.lower(), s)), r])
    c_rows = [[c, s, cfg, u, q, td("%s%.2f" % ("" if v else "*", m), "num")] for c, s, cfg, u, q, m, v in COST]
    c_rows.append([td("<b>Infrastructure subtotal</b>"), "", "", "", "", td("<b>%.2f</b>" % infra, "num")])
    c, s, cfg, u, q, m, v = MODEL
    c_rows.append([c, s, cfg, u, q, td("*%.2f" % m, "num")])
    c_rows.append([td("<b>Total per month</b>"), "", "", "", "", td("<b>%.2f</b>" % total, "num")])
    o_rows = [[o, td("+%.2f" % v, "num")] for o, v in OPTIONS]
    e_rows = [[n, comp, mod, td("%g - %g" % (lo, hi), "num"), dep, risk] for n, comp, mod, lo, hi, dep, risk in EFFORT]
    e_rows.append([td(""), td("<b>Total</b>"), "", td("<b>%g - %g</b>" % (elo, ehi), "num"), "", ""])
    hi_n = sum(1 for x in FIND if x[3] == "High")
    med_n = sum(1 for x in FIND if x[3] == "Medium")
    return TEMPLATE.format(
        css=CSS, lucid=esc(lucid_url), lucid_edit=esc(lucid_edit),
        total="%.0f" % total, infra="%.0f" % infra, model="%.0f" % MODEL[5],
        elo="%g" % elo, ehi="%g" % ehi, hi=hi_n, med=med_n,
        findings=table(["Area", "Finding", "Evidence", "Severity", "Recommendation"], f_rows, "find"),
        cost=table(["Component", "AWS service", "Size / config", "Unit price (us-west-2)", "Qty", "USD / month"], c_rows, "cost"),
        options=table(["Option (not in total)", "USD / month"], o_rows, "opt"),
        effort=table(["#", "Step / component", "Module (ours / upstream / new)", "Days", "Depends on", "Risk"], e_rows, "eff"),
        assume="".join("<li>%s</li>" % esc(a) for a in ASSUME),
        open="".join("<li>%s</li>" % esc(a) for a in OPEN),
    )

CSS = """
:root{--bg:#f6f7f9;--panel:#ffffff;--fg:#1b2330;--muted:#5b6678;--line:#dde2ea;--accent:#0b6e8a;--accent-soft:#e3f1f5;
--high:#b42318;--high-bg:#fde8e6;--med:#9a5b00;--med-bg:#fff2d6;--low:#2f6b33;--low-bg:#e5f3e5;--info:#46536b;--info-bg:#eaedf3;
--display:'Space Grotesk',system-ui,sans-serif;--body:'Inter',system-ui,sans-serif;--mono:'JetBrains Mono',ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#11151c;--panel:#181e27;--fg:#e4e8ef;--muted:#9aa5b8;--line:#2a3340;--accent:#5cc3dd;--accent-soft:#16313a;
--high:#ff8a80;--high-bg:#3a1a18;--med:#f3c26b;--med-bg:#3a2c12;--low:#8fd694;--low-bg:#173018;--info:#b4bfd2;--info-bg:#222a36;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#11151c;--panel:#181e27;--fg:#e4e8ef;--muted:#9aa5b8;--line:#2a3340;--accent:#5cc3dd;--accent-soft:#16313a;
--high:#ff8a80;--high-bg:#3a1a18;--med:#f3c26b;--med-bg:#3a2c12;--low:#8fd694;--low-bg:#173018;--info:#b4bfd2;--info-bg:#222a36;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--body);font-size:15px;line-height:1.55}
.wrap{max-width:1180px;margin:0 auto;padding-block:32px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1,h2,h3{font-family:var(--display);text-wrap:balance;line-height:1.2}
h1{font-size:30px;margin:6px 0 8px}h2{font-size:22px;margin:44px 0 10px;padding-top:14px;border-top:1px solid var(--line)}h3{font-size:16px;margin:22px 0 8px}
.eyebrow{font-family:var(--mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
.lede{color:var(--muted);max-width:72ch;margin:0}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:22px 0 6px}
.fact{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:14px 16px;min-width:0}
.fact b{display:block;font-family:var(--display);font-size:24px;font-variant-numeric:tabular-nums}
.fact span{color:var(--muted);font-size:13px}
a{color:var(--accent)}
.links{display:flex;flex-wrap:wrap;gap:8px 18px;margin:14px 0 0;font-size:14px}
figure{margin:14px 0;background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px;overflow-x:auto}
figure img{display:block;width:100%;height:auto;min-width:0}
figcaption{color:#5b6678;font-size:13px;padding:6px 4px 2px}
.tw{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--panel);margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}
th{font-family:var(--mono);font-size:11.5px;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);background:var(--accent-soft);white-space:nowrap}
tbody tr:last-child td{border-bottom:0}
td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;font-family:var(--mono);font-size:13px}
.find td:nth-child(2){min-width:240px}.find td:nth-child(5){min-width:240px}
.ev{font-family:var(--mono);font-size:12px;color:var(--muted);word-break:break-word}
.sev{display:inline-block;font-size:11.5px;font-weight:600;padding:2px 8px;border-radius:999px;white-space:nowrap}
.sev.high{color:var(--high);background:var(--high-bg)}.sev.medium{color:var(--med);background:var(--med-bg)}
.sev.low{color:var(--low);background:var(--low-bg)}.sev.info{color:var(--info);background:var(--info-bg)}
ul{padding-left:20px}li{margin:4px 0;max-width:90ch}
.note{color:var(--muted);font-size:13px}
@page{size:A4 landscape;margin:12mm}
@media print{.facts{grid-template-columns:repeat(4,1fr)}body{background:#fff;color:#000;font-size:11px}.wrap{max-width:none;padding:0}h2{break-before:page;border:0}h2.first{break-before:auto}.tw{overflow:visible;border-color:#ccc}table{font-size:10px}figure{break-inside:avoid}tr{break-inside:avoid}}
"""

TEMPLATE = """<title>Portal AI Agents Platform</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@500;700&display=swap">
<style>{css}</style>
<div class="wrap">
<div class="eyebrow">COEXT-111879 &middot; GenAI DEV &middot; 358594315652 &middot; us-west-2 &middot; 27 Nov 2026</div>
<h1>Portal AI agents platform: architecture, security, cost, effort</h1>
<p class="lede">Rebuild of the Broker, Employer and Member chat assistants (Bedrock AgentCore + MCP on ECS) in the new GenAI DEV account. Planning pass: design and code review, plus read-only checks of the new and old AWS accounts on 27 Nov.</p>
<div class="facts">
<div class="fact"><b>${total}/mo</b><span>estimated total: ${infra} infra + ~${model} model tokens</span></div>
<div class="fact"><b>{elo}-{ehi} days</b><span>DevOps Terraform effort, one engineer</span></div>
<div class="fact"><b>{hi} high / {med} medium</b><span>security and networking findings</span></div>
<div class="fact"><b>4 blockers</b><span>Q2 domain, Q4 UI token, Q8 proxy, Q12 upload route</span></div>
</div>
<div class="links"><a href="{lucid}">Lucid diagram (view)</a><a href="{lucid_edit}">Lucid diagram (edit)</a><span class="note">Jira: COEXT-111879, GENESIS-448998, COINT-21706</span></div>

<h2 class="first">1. Architecture</h2>
<p class="lede">One stack per portal on a shared VPC, internal ALB and ECS cluster. Chat path: Portal UI &rarr; API Gateway (JWT) &rarr; Lambda forwarder &rarr; AgentCore runtime (VPC mode) &rarr; private DNS &rarr; internal ALB &rarr; ECS Fargate MCP &rarr; NAT &rarr; EIS proxy &rarr; DXP nightly.</p>
<figure><img src="arch-p1.png" alt="AWS architecture: account 358594315652, us-west-2, VPC with two AZs, public subnets with NAT, private subnets with AgentCore runtime ENIs, internal ALB and ECS Fargate MCP services, regional services API Gateway, Lambda, Cognito, Route 53, ACM, ECR, Secrets Manager, KMS, CloudWatch, Bedrock, knowledge bases, IAM Roles Anywhere"><figcaption>Page 1 of the Lucid document. Proposed design, not built.</figcaption></figure>
<figure><img src="arch-p2.png" alt="Table of per-portal resource names for Broker, Employer and Member"><figcaption>Page 2: per-portal resources, names kept from the old account.</figcaption></figure>
<h3>Design decisions</h3>
<ul>
<li>New Terraform root <code>lower/dev/portal-agents</code> in the GenAI repo, separate from the busy <code>lower/dev/services</code> tfvars (smaller blast radius, own Atlantis project).</li>
<li>Private subnets have no route to the internet gateway; only the NAT in the public subnet does. The NAT EIP is the one address the EIS proxy allow-lists.</li>
<li>AgentCore runtimes in VPC mode reach MCP over HTTPS 443 on the internal ALB; Broker uses a <code>/mcp*</code> prefix rule, Employer and Member <code>/mcp</code>.</li>
<li>Knowledge bases on S3 Vectors for DEV; OpenSearch Serverless only if retrieval quality or features need it.</li>
<li>Jenkins gets a role through IAM Roles Anywhere; the devops-ai key leaves the portal deploy path.</li>
</ul>

<h2>2. Security and networking assessment</h2>
<p class="lede">Scope: ticket design, squad answers (17 Nov), repo <code>iac/projects/aws/eis-genai-development/terraform</code> at origin/main 80782b4, checkov. Live read-only AWS checks of 358594315652 and 615299750085 on 27 Nov.</p>
{findings}

<h2>3. Estimated monthly AWS cost (us-west-2)</h2>
<p class="lede">On-demand, 730 h/month. Rows marked * use an assumed price.</p>
{cost}
<h3>Options</h3>
{options}

<h2>4. Implementation effort (Terraform)</h2>
<p class="lede">Prefer our <code>eis-*</code> modules; upstream terraform-aws-modules where we have none. Critical path: 0 &rarr; 1 &rarr; 2 &rarr; 4 &rarr; 5 &rarr; 6 &rarr; 13 &rarr; 14 &rarr; 15 &rarr; 17 &rarr; 18 (13-22 days of the total); steps 7-12 and 16 run in parallel. Calendar: 5-7 weeks for one engineer, 3-4 weeks for two, plus waits on Q2/Q4/Q8/Q9.</p>
{effort}

<h2>5. Assumptions</h2>
<ul>{assume}</ul>
<h2>6. Open items</h2>
<ul>{open}</ul>
<p class="note">Prepared 26 Nov 2026. Read-only: no Jira comments, no applies, no pushes. Sources saved under ~/.claude/change-runs/jira-routine/COEXT-111879/. Live AWS facts added 27 Nov 2026. Reviewed and corrected 26 Nov 2026 (independent review).</p>
</div>
"""

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        infra, total = totals()
        assert abs(fargate(1, 3) - 39.28) < 0.01, fargate(1, 3)
        assert abs(agentcore(300, 1, 2) - 32.52) < 0.01
        assert 200 < infra < 240 and abs(total - infra - 180) < 0.01
        assert effort_tot() == (22.0, 35.0)
        print("selftest ok", round(infra, 2), round(total, 2), effort_tot())
        sys.exit(0)
    view = "https://lucid.app/lucidchart/0c4a3571-26d8-40ca-bce8-a8b44796a362/edit?invitationId=inv_4ac1c7ff-e779-4f31-b69d-5e3b84af354e&referringApp=claude"
    edit = "https://lucid.app/lucidchart/0c4a3571-26d8-40ca-bce8-a8b44796a362/edit"
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    open(out, "w").write(build(view, edit))
    infra, total = totals()
    print("infra %.2f total %.2f effort %s" % (infra, total, effort_tot()))
    for c in COST:
        print("  %-55s %8.2f" % (c[0][:55], c[5]))
