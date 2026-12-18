# Code trace brief (one repo)

READ-ONLY. Do not edit, commit, fetch, checkout, or push anything. Do not run terraform/helm/kubectl/aws.
Repo dir is given in your prompt, under /Users/eramadan/gitwork/iac/.archify/src/<dir>. It is a clean clone of origin/main.
Write ONE file: /Users/eramadan/gitwork/iac/.archify/src/traces/<dir>.json  (mkdir -p traces first).

Goal: facts for an architecture diagram of WHAT THIS CODE BUILDS/DEPLOYS and HOW THE PARTS CONNECT,
in the context of the upper (self-hosted) Argo CD platform (Jira epic COINT-21561).

Steps
1. Identity: `git -C <dir> rev-parse HEAD`, `git -C <dir> remote get-url origin`, `git -C <dir> status --short` (must be empty).
2. Map the slice: README*, docs/*, *.tf (variables.tf, main.tf, outputs.tf, versions.tf), Chart.yaml/values*.yaml, templates/, scripts/, .gitlab-ci.yml, copier.yml.
   For terraform: which resources/modules/helm_release/data sources it creates, which inputs toggle them (count/for_each/enabled vars), which outputs other code consumes.
   For an Argo CD template repo: what gets seeded, which Applications/AppProjects/charts, which scripts/CI checks, how versions are pinned.
   For a consumer project (vending-test): which modules at which version/ref, which tf roots/directories (e.g. lower/dev/services, lower/dev/argocd), what each root builds.
3. Every fact needs evidence: repository-relative path + exact line range (verify with `nl -ba <file> | sed -n 'a,bp'`). Wrong line numbers fail the build, so check each one.
4. Keep it to the meaningful parts: 8-20 components, the relationships between them, and the toggles/conditions that change what is built.

Output JSON (exact keys):
{
 "repo_dir": "...", "origin": "<ssh url as printed>", "revision": "<40-char sha>", "clean": true,
 "summary": "<=40 words: what this repo is",
 "components": [ {"id":"snake_id","label":"<=28 chars","sublabel":"<=38 chars","kind":"aws|k8s|argocd|helm|terraform|script|ci|external|config",
                  "explanation":"<=300 chars","sources":[{"path":"rel/path","line":N,"end_line":M,"label":"<=40 chars"}] } ],
 "relationships": [ {"from":"id","to":"id","label":"<=14 chars","condition":"enabling var or null","sources":[...]} ],
 "toggles": [ {"name":"var","default":"value","effect":"<=60 chars","sources":[...]} ],
 "versions": [ {"what":"chart/module/image","version":"...","sources":[...]} ],
 "consumers_or_deps": [ {"repo":"iac/... or external","how":"module source / git ref / chart repo","sources":[...]} ],
 "unverified": ["things you could not prove from code"]
}
sources: 1-3 per item, max. Every component and relationship must have at least one source.
Validate: `jq . <file>` succeeds. Then return ONLY a 5-line summary (component count, relationship count, revision, file path, top unverified item).
