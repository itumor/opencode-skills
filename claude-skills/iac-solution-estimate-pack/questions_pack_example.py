#!/usr/bin/env python3
"""COEXT-111879 discovery questionnaire (draft proposal for the requesters).

Builds questions.html (print -> PDF) and questions.csv (requesters fill the Answer column).
Each question carries what we already know or propose, so the meeting only spends time on gaps.
Run: python3 -I questions_pack.py [--selftest]
"""
import csv, html, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("v2", os.path.join(HERE, "build_v2.py"))
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)

# (id, question, what we know / our draft proposal, who answers)
SECTIONS = [
 ("1. Blockers (needed before Terraform)", [
  ("Q01", "What are the exact business use cases for the Broker, Employer and Member agents?",
   "Ticket goal: bring back the three portal chat assistants that answer from DXP nightly data. We read this as a restore, not new features.", "Product owner"),
  ("Q02", "Can you show the old solution end to end?",
   "Not live: it has been down since the old account 615299750085 was locked (Oct). A recording or the wiki pages 878874527 / 878876782 / 878876770 would help.", "Squads"),
  ("Q03", "Is this a migration of the old solution or a redesigned platform?",
   "Draft: same building blocks, with security fixes (REST API + WAF, Guardrail, private network, no long-lived keys). See section 8 for the ECS/Lambda vs EKS question.", "Product owner, DevOps"),
  ("Q04", "Which identity provider issues the portal JWT? Issuer, audience, scopes?",
   "Open (ticket Q4). Old APIs: 17 of 18 had no authorizer, so the UIs probably send no token today. Draft: Cognito user pool in the new account.", "Squads, InfoSec"),
  ("Q05", "Where are the agent, forwarder and MCP repositories, and who owns them?",
   "Jenkins jobs: GENESIS-423311 / 423312 / 423313. Forwarder code not found in GitLab; the old account blocks Lambda reads even for admin.", "Squads, James Ling"),
  ("Q06", "What sensitive customer or insurance data do the agents process?",
   "Unknown. Draft: DEV uses DXP nightly test data only, no real personal data.", "Product owner, InfoSec"),
  ("Q07", "How is customer and tenant data isolation enforced?",
   "Today: agent -> MCP uses a machine (M2M) token, MCP -> DXP uses one service token (X-EIS-TOKEN). No per-user isolation in the infrastructure.", "Squads, InfoSec"),
  ("Q08", "Can the Employer MCP security gap be fixed before deployment?",
   "Open (ticket Q13): Employer MCP has no security filter. Network keeps it private (reachable only from the agent runtimes).", "Employer squad, InfoSec"),
  ("Q09", "Required operating hours and availability?",
   "Draft for DEV: MCP services run 07:00-19:00 Mon-Fri, off at night and weekends.", "Product owner"),
  ("Q10", "Approved monthly AWS budget, and who approves it?",
   "Options A $473 / B $270 (recommended) / C $217 per month. Jira cost approval needed before the first apply.", "Budget owner"),
  ("Q11", "Which teams make the code changes the design needs?",
   "Squad items: arm64 images, prompt caching + Haiku router, token fetch from AgentCore Identity, streaming forwarders, Employer security filter, remove the default Basic-auth fallback.", "Squads"),
  ("Q12", "Read access to the old account and historical usage?",
   "We read the old account on 27 Nov (ports, task sizes, models, knowledge bases). Lambda code still denied. No token history: model invocation logging was off.", "COEXT-111523 owner"),
 ]),
 ("2. AI and AgentCore", [
  ("AI-01", "Is Claude Sonnet 5.5 mandatory, or can a cheaper model handle routing and simple requests?",
   "Draft: Sonnet 5.5 for Broker and Member, Haiku 5.5 as router and shared fallback. Both available in 358594315652.", "Squads"),
  ("AI-02", "One AgentCore runtime per portal, or shared?",
   "Draft: one per portal (as the ticket), each with its own role.", "Squads"),
  ("AI-03", "Do agents need conversation history or memory?", "Unknown. Not in the old setup as far as we could read.", "Squads"),
  ("AI-04", "Are agents read-only, or can they change data (for example submit a claim)?",
   "Unknown. Employer and Member have upload routes (/api/upload, /api/claims/{id}/upload).", "Squads"),
  ("AI-05", "Do sensitive actions need human approval?", "Depends on AI-04.", "Product owner"),
  ("AI-06", "Acceptable response time for simple and complex requests?",
   "Old forwarders had 75 s and 180 s timeouts, so some answers are slow. Draft: response streaming.", "Product owner"),
  ("AI-07", "Is streaming mandatory?", "Draft: yes (REST API response streaming). Forwarder code change.", "Squads"),
  ("AI-08", "What happens when the primary model is down?", "Draft: fallback inference profile (Haiku 5.5), as the ticket asks.", "Squads"),
  ("AI-09", "Is cross-region inference allowed?", "Draft: regional profiles in us-west-2 only. Cross-region needs your OK.", "InfoSec"),
 ]),
 ("3. Security and compliance", [
  ("SEC-01", "Data classification for agent data?", "Unknown.", "InfoSec"),
  ("SEC-02", "May personal, financial or medical data go into prompts?", "Unknown. Bedrock Guardrail can filter or mask PII.", "InfoSec"),
  ("SEC-03", "GDPR, data residency or internal rules?", "Unknown. Data stays in us-west-2 in the draft.", "InfoSec"),
  ("SEC-04", "May we store prompts and answers in S3?",
   "Draft: model invocation logging to S3, KMS-encrypted, 30 days. Needs your OK if prompts can hold personal data.", "InfoSec"),
  ("SEC-05", "Required log retention?", "Draft: 14 days app logs, 30 days invocation logs (DEV).", "InfoSec"),
  ("SEC-06", "Customer-managed KMS keys mandatory?", "Draft: yes, one CMK for secrets, logs and buckets.", "InfoSec"),
  ("SEC-07", "Separate roles, knowledge bases and credentials per portal?",
   "Draft: yes, 12 roles. Employer also reads the Member policy knowledge base (ticket).", "Squads"),
  ("SEC-08", "Is M2M auth enough, or must the user identity reach the backend?",
   "Today: M2M only (see Q07).", "InfoSec, Squads"),
  ("SEC-09", "Public API allowed, or private only?",
   "Draft: public regional API with WAF + authorizer (the portal UIs are on the internet). MCP stays private.", "InfoSec"),
  ("SEC-10", "Standards, SCPs or patterns we must follow?",
   "EIS standard: Terraform with eis-* modules via Atlantis. Draft asks org owners for a region-deny SCP and AWS Config.", "Org owners"),
 ]),
 ("4. MCP services and integration", [
  ("MCP-01", "Which MCP servers and tools per portal?", "Ticket: one MCP per portal (Broker :8787, Employer and Member :8080).", "Squads"),
  ("MCP-02", "Which backends do they call?",
   "DXP nightly via the EIS proxy: dxp-broker-app-nightly, dxp-employer-app-nightly, dxp-member-app-nightly, dxp-cap-app-nightly.", "Squads"),
  ("MCP-03", "How are those backends protected?",
   "EIS proxy (COEXT-100994): source-IP allow-list + X-Caller-Token. New NAT IP must be added (Alexei Roudnev).", "Alexei Roudnev"),
  ("MCP-04", "Can the MCP services run on ARM64?", "Draft: yes (cheaper). Squads build arm64 images.", "Squads"),
  ("MCP-05", "Stateless, or persistent storage needed?", "Old task definitions had no volumes. Draft: stateless.", "Squads"),
  ("MCP-06", "Can they tolerate Spot interruptions?", "Draft: yes in DEV only.", "Squads"),
  ("MCP-07", "Can we use AgentCore Gateway instead of our own MCP plumbing?",
   "Possible: our eis-bedrock module (v2.1.1) already builds AgentCore gateways (COEXT-113326).", "Squads, DevOps"),
  ("MCP-08", "Are the two upload routes still needed, and what is their backend?",
   "Open (ticket Q12). Draft: drop them and use /api/extract-text unless you name a backend.", "Employer and Member squads"),
  ("MCP-09", "Can uploads use presigned S3 URLs?", "Draft: yes, if uploads stay.", "Squads"),
 ]),
 ("5. Knowledge bases", [
  ("KB-01", "Which documents per agent?", "Known: s3://eis-wiki-persona-apps (496 objects) and s3://member-policies (15 objects).", "Member squad"),
  ("KB-02", "Expected document volume?", "Today 12.4 MB in total.", "Member squad"),
  ("KB-03", "How often do they change?", "Unknown. Copy is a one-off sync today.", "Member squad"),
  ("KB-04", "Shared or isolated between portals?", "Ticket: Employer reads the Member policy base.", "Squads"),
  ("KB-05", "Is OpenSearch Serverless required, or is S3 Vectors fine?", "Draft: S3 Vectors (much cheaper for 12 MB).", "Squads"),
  ("KB-06", "Hybrid search or metadata filters needed?", "Unknown. S3 Vectors has metadata filters, no hybrid search.", "Squads"),
  ("KB-07", "Acceptance criteria for answer quality?", "Unknown.", "Product owner"),
 ]),
 ("6. Usage, cost and availability", [
  ("FIN-01", "Daily active users per portal?", "Assumed for DEV: 6,000 chat turns per month in total.", "Product owner"),
  ("FIN-02", "Requests per user per day?", "See FIN-01.", "Product owner"),
  ("FIN-03", "Peak concurrent users?", "Assumed low (DEV). Forwarders capped at 20 concurrent each.", "Product owner"),
  ("FIN-04", "Historical token use and billing?", "Not available (no invocation logging in the old account).", "COEXT-111523 owner"),
  ("FIN-05", "OK for DEV to run 07:00-19:00 on weekdays? Which time zone?", "Draft: yes, time zone to confirm.", "Product owner"),
  ("FIN-06", "Automatic shutdown outside these hours OK?", "Draft: yes for MCP; API and agents stay on (pay per use).", "Product owner"),
  ("FIN-07", "Single NAT and endpoints in one AZ OK for DEV?", "Draft: yes; subnets still in 2 AZs.", "DevOps"),
  ("FIN-08", "Consumption limits per portal?", "Draft: one inference profile per portal (cost per portal) + monthly budget alert.", "Budget owner"),
  ("FIN-09", "Availability target for a future PROD?", "Out of scope for this ticket; needed before PROD.", "Product owner"),
  ("FIN-10", "Who approves extra AWS spend?", "EIS process: Jira cost approval before apply.", "Budget owner"),
 ]),
 ("7. Ownership and operations", [
  ("OPS-01", "Which environments: DEV, QA, UAT, STAGE, PROD?", "Ticket scope: DEV only.", "Product owner"),
  ("OPS-02", "One AWS account per environment?", "DEV: GenAI DEV account 358594315652. Others unknown.", "Org owners"),
  ("OPS-03", "Who owns application deployment?", "Squads, through their Jenkins jobs (ticket).", "Squads"),
  ("OPS-04", "Which CI/CD and repositories?",
   "Infra: GitLab iac/projects/aws/eis-genai-development/terraform via Atlantis. Apps: Jenkins (credential pnt-genai-aws).", "DevOps, Squads"),
  ("OPS-05", "Who owns incidents and support?", "Unknown. Builder of the old setup has left EIS.", "Product owner"),
  ("OPS-06", "Monitoring standard?", "Draft: AgentCore observability + CloudWatch dashboards and alarms.", "DevOps"),
  ("OPS-07", "DR, RTO and RPO?", "Draft for DEV: none; rebuild from Terraform and Jenkins.", "Product owner"),
  ("OPS-08", "Who owns the domain transfer and the proxy allow-list?",
   "Domain eis-coregentic-test.com (expires 2027-12-05): COEXT-111523 owner. Proxy: Alexei Roudnev.", "-"),
  ("OPS-09", "Deadline and acceptance criteria?", "Ticket 'Done when' list. Effort 24.5-39.5 DevOps days (B).", "Product owner"),
  ("OPS-10", "Is Terraform only infrastructure, or also agents and services?",
   "Ticket: Terraform = infrastructure + roles + Lambda/API. Jenkins creates runtimes, ECS services, task definitions.", "-"),
 ]),
 ("8. Platform choice: ECS + Lambda, or EKS?", [
  ("PL-01", "Why ECS Fargate for the MCP services when EKS is our standard platform (eis-eks module, ArgoCD, Istio, shared monitoring)?",
   "ECS came from the old setup and the squads' Jenkins jobs. We can run the MCP services as pods in EKS instead. See the comparison table.", "Squads, DevOps lead"),
  ("PL-02", "Can the Lambda forwarders run as EKS pods? We have no standard module or pipeline for Lambda.",
   "Yes technically: a pod has no 30 s or 15 min limit and streams natively. Then the API in front becomes the ALB + WAF + Istio JWT check, or stays API Gateway.", "Squads"),
  ("PL-03", "New EKS cluster in the GenAI account, or an existing cluster?",
   "No EKS in 358594315652 today. An existing cluster sits in another account: cross-account private network to the agent runtimes, and it mixes GenAI back into accounts we isolated after the compromise.", "DevOps lead, InfoSec"),
  ("PL-04", "With EKS, can deployment move from Jenkins to Helm + ArgoCD?",
   "The Jenkins jobs GENESIS-423311 / 423312 / 423313 create ECS services today. EKS means Helm charts + ArgoCD apps, so those jobs change.", "Squads, James Ling"),
  ("PL-05", "Keep AgentCore for the agents, or run the agents as pods too?",
   "Draft: keep AgentCore (managed, per-session isolation, the squads already deploy to it).", "Squads"),
 ]),
]

# (topic, ECS + Lambda (option B), EKS)
PLATFORM = [
 ("Fixed monthly cost (DEV)", "MCP ~$11 (Fargate Spot, business hours), forwarders ~$0 (pay per call)",
  "Control plane $73 (Price List 0.10/h) + 2 x m7g.large ~$119 on-demand (unverified), ~$43 if nodes scale to 0 off-hours"),
  ("EIS standard", "No eis module for ECS or Lambda; upstream modules", "eis-eks module, ArgoCD hub, Istio, shared monitoring and Velero"),
 ("Deploy path", "Squads' Jenkins jobs (exist today)", "Helm + ArgoCD; Jenkins jobs need rework"),
 ("Timeouts / streaming", "Lambda max 15 min; API Gateway REST streaming", "No limit; native streaming"),
 ("Ops load", "Serverless, nothing to patch", "Node and add-on upgrades, cluster on our upgrade calendar"),
 ("DevOps effort delta (rough)", "Baseline 24.5-39.5 days", "+4 to 6 days cluster + ArgoCD onboarding, -2.5 to 4 days ECS/Lambda: about 0 to +3.5 days net, plus squad pipeline rework"),
]

REFS = [
 ("AWS Well-Architected Framework", "https://aws.amazon.com/architecture/well-architected/"),
 ("AWS Security Pillar", "https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html"),
 ("Amazon Bedrock AgentCore", "https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html"),
 ("AWS Cloud Financial Management", "https://aws.amazon.com/cloud-financial-management/"),
 ("OWASP Top 10 for LLM Applications", "https://genai.owasp.org/llm-top-10/"),
]

AGENDA = [("Old solution walkthrough (recording or wiki)", 15), ("Use cases and scope (Q01-Q03)", 10),
          ("Identity, data and security (Q04-Q08, SEC)", 20), ("Platform choice ECS/Lambda vs EKS (PL)", 15),
          ("AI, MCP, knowledge bases", 15), ("Cost option and hours (Q09-Q10, FIN)", 10), ("Owners and next steps", 5)]

e = html.escape


def rows():
    for title, qs in SECTIONS:
        for qid, q, known, who in qs:
            yield title, qid, q, known, who


def build_html():
    s = ['<!doctype html><html><head><meta charset="utf-8"><title>Portal AI Agents Questions</title><style>',
         ':root{--fg:#1d1d1f;--mut:#5b5b66;--line:#d9d9e0;--bg:#fff;--hd:#f3f4f7;--hi:#fff4d6}',
         'body{font:13px/1.45 -apple-system,Segoe UI,sans-serif;color:var(--fg);background:var(--bg);margin:24px;max-width:1200px}',
         'h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:22px 0 6px}p.m{color:var(--mut);margin:2px 0 10px}',
         'table{border-collapse:collapse;width:100%;margin:6px 0 10px}th,td{border:1px solid var(--line);padding:5px 7px;vertical-align:top;text-align:left}',
         'th{background:var(--hd)}td.id{white-space:nowrap;font-weight:600}td.ans{width:18%}.sev-High{background:#fde2e1}.sev-Medium{background:var(--hi)}',
         '@page{size:A4 landscape;margin:12mm}@media print{body{margin:0}h2{break-after:avoid}tr{break-inside:avoid}}',
         '</style></head><body>',
         '<h1>Portal AI agents: questions and draft proposal (COEXT-111879)</h1>',
         '<p class="m">DRAFT for discussion, 27 Nov 2026. GenAI DEV account 358594315652, us-west-2. '
         'We do not yet fully understand the business need, so every proposal below is open to change. '
         'The column "What we know / our draft" is our current answer; please correct it or fill "Your answer". '
         'The same questions are in the attached CSV.</p>']
    for title, qs in SECTIONS:
        s.append(f'<h2>{e(title)}</h2><table><tr><th>ID</th><th>Question</th><th>What we know / our draft</th><th>Who answers</th><th>Your answer</th></tr>')
        for qid, q, known, who in qs:
            s.append(f'<tr><td class="id">{e(qid)}</td><td>{e(q)}</td><td>{e(known)}</td><td>{e(who)}</td><td class="ans"></td></tr>')
        s.append('</table>')
        if title.startswith("8."):
            s.append('<table><tr><th>Topic</th><th>ECS Fargate + Lambda (option B)</th><th>EKS pods</th></tr>')
            s += [f'<tr><td>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>' for a, b, c in PLATFORM]
            s.append('</table><p class="m">Our view: for DEV alone ECS + Lambda is cheaper. If EIS wants one platform for '
                     'all workloads, EKS is the better long-term fit. Your call; the network, security and AgentCore parts stay the same either way.</p>')
    s.append('<h2>9. Security and network issues found</h2><p class="m">From the old account and the new account (read-only, 26-27 Nov). '
             '"Before" is the risk today, "After" is the risk with the draft design.</p>'
             '<table><tr><th>Area</th><th>Issue</th><th>Before</th><th>Draft fix</th><th>Status</th><th>After</th></tr>')
    for area, issue, before, fix, status, after, _ev in v2.REASSESS:
        s.append(f'<tr><td>{e(area)}</td><td>{e(issue)}</td><td class="sev-{e(before)}">{e(before)}</td><td>{e(fix)}</td><td>{e(status)}</td><td class="sev-{e(after)}">{e(after)}</td></tr>')
    s.append('</table><h2>10. Proposed meeting agenda (90 min)</h2><table><tr><th>Topic</th><th>Minutes</th></tr>')
    s += [f'<tr><td>{e(t)}</td><td>{m}</td></tr>' for t, m in AGENDA]
    s.append(f'<tr><th>Total</th><th>{sum(m for _, m in AGENDA)}</th></tr></table>')
    s.append('<h2>References</h2><ul>' + ''.join(f'<li><a href="{u}">{e(t)}</a></li>' for t, u in REFS) + '</ul></body></html>')
    return "\n".join(s)


def write_csv(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Section", "ID", "Question", "What we know / our draft", "Who answers", "Your answer"])
        for r in rows():
            w.writerow([*r, ""])


def selftest():
    ids = [r[1] for r in rows()]
    assert len(ids) == len(set(ids)), "duplicate ids"
    assert len(ids) == 72, len(ids)            # 67 discovery + 5 platform questions
    assert all(r[3].strip() for r in rows()), "empty draft answer"
    assert sum(m for _, m in AGENDA) == 90
    h = build_html()
    assert "Basic-auth fallback" in h and "utm_source" not in h
    assert h.count('<td class="id">') == 72
    print("selftest ok", len(ids), "questions,", len(v2.REASSESS), "issues")


if __name__ == "__main__":
    selftest()
    if "--selftest" not in sys.argv:
        open(os.path.join(HERE, "questions.html"), "w", encoding="utf-8").write(build_html())
        write_csv(os.path.join(HERE, "COEXT-111879-questions.csv"))
        print("wrote questions.html, COEXT-111879-questions.csv")
