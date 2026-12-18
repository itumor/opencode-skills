# Author brief: one Archify code-backed architecture diagram for one repo

READ-ONLY for every git repo. Write only inside the OUT folder below. Never edit the trace or the repo.
Run all commands from cwd /Users/eramadan/gitwork/iac (use absolute paths everywhere else).

Inputs (from your prompt): DIR (clone under /Users/eramadan/gitwork/iac/.archify/src/DIR), SLUG, TITLE.
- Trace: /Users/eramadan/gitwork/iac/.archify/src/traces/DIR.json (facts + sources, already line-checked)
- OUT folder: /Users/eramadan/gitwork/iac/.archify/architecture-coint-21561-code-live-20261216-112600/
- Candidate file: OUT/SLUG.candidate.json ; HTML: OUT/SLUG.html
- ARCHIFY=/Users/eramadan/.claude/skills/archify/bin/archify.mjs

Read first (once, bounded): /Users/eramadan/.claude/skills/archify/references/authoring-defaults.md and
/Users/eramadan/.claude/skills/archify/examples/web-app.architecture.json (shape only, never copy facts).
Component schema: id, type (frontend|backend|database|cloud|security|messagebus|external), label, sublabel, tag, explanation (<=1200), sources (1-3: {path,line,end_line,label<=48}), brand (only: "kubernetes","helm","terraform","gitlab","argo").
Boundaries: kind "region" or "security-group", label, wraps [ids]. Connections: from, to, label, variant (default|emphasis|security|dashed).
Cards: [{dot: cyan|emerald|violet|amber|rose|orange|slate, title, items[]}].

Candidate rules
- schema_version 1, diagram_type "architecture", layout {"mode":"auto"}; NO pos/row/col/size/viewBox/animation/visual_preset.
- meta: title=TITLE, output=".archify/architecture-coint-21561-code-live-20261216-112600/SLUG.html", quality_profile "showcase", locale "en",
  parentHref "coint-21561-live-target.html",
  repository {"url": <trace.origin exactly>, "revision": <trace.revision>, "provider":"gitlab", "link_mode":"local-only"}.
- Components = trace components (merge/drop to keep 8-18; keep the ones the relationships need). Copy sources exactly from the trace.
  Type mapping: aws->cloud, k8s/argocd->backend, helm->backend (brand helm), terraform->external (brand terraform), script/ci->frontend, external->external, config->database, IAM/secrets/auth->security.
  Argo CD nodes brand "argo". Label <=28 chars, sublabel <=38 chars.
- Connections = trace relationships. If a relationship has a condition (toggle), put it in the label short form (e.g. "if sso") or variant "dashed" for optional.
- Boundaries: one "region" for what the module/repo creates; external inputs (other repos, AWS services it only reads) outside it.
- Cards (2-3): "Toggles" (top toggles, name=default -> effect), "Versions" (pins), "Unverified in code" (trace.unverified, short).
- Every claim must come from the trace. No facts from memory.

Gate loop (max 4 runs)
node $ARCHIFY finalize architecture OUT/SLUG.candidate.json OUT/SLUG.html --repo-root /Users/eramadan/gitwork/iac/.archify/src/DIR --quality showcase --json > OUT/SLUG.finalize-N.json
- exit 0 + status pass = done.
- else read diagnostics (jq '.. | objects | select(has("code") and .severity=="error") | .message'), fix only what they name
  (shorten label, wrap, drop a duplicate edge, fix a source line by re-checking with nl -ba), rerun with N+1.
  Once a run reached browser-check, add --out-dir OUT/SLUG-review-N on later runs.
- Never delete facts to pass; shorten wording instead. If a source line fails, re-check the file and fix the line numbers.

Return ONLY: SLUG, final status, gates line, node count, edge count, the visualReviewRecommendation.signals object, and any fact you dropped.
