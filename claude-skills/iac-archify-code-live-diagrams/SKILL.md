---
name: iac-archify-code-live-diagrams
description: Use when asked for Archify diagrams of the CODE of several iac GitLab repos (eis-* modules, argocd templates, project terraform) plus a "target architecture LIVE AWS" diagram of an EKS cluster/account, e.g. "go to every repo in the subtasks and make a diagram", "code diagram per component", "live architecture from AWS", "attach the diagrams to the Jira epic". Ref COINT-21561 (2026-12-16).
---

# Archify: code diagram per repo + one LIVE diagram

Ref run: COINT-21561, 7 diagrams, all gates pass, output `~/gitwork/iac/.archify/architecture-coint-21561-code-live-20261216-112600/`.
Uses skill `archify` (CLI `~/.claude/skills/archify/bin/archify.mjs`) and `aws-kubectl-readonly-access` (SSM tunnel recipe).

## Steps
1. **Preflight, one ask batch:** which live env, which repos, AWS profile/config, live depth (AWS API only vs + in-cluster), and explicit OK for an admin role if the only EKS access entry is admin.
2. **Fresh clones, never the shared checkout** (they sit dirty on MR branches): `git clone` origin/main into `.archify/src/<path_with_underscores>`, record `git log -1 --format=%H`.
3. **One Haiku tracer per repo** with `trace-brief.md` (this dir). Give the ABSOLUTE clone dir: a tracer once traced the shared checkout at another sha. Output `.archify/src/traces/<dir>.json` (components with path+line sources, relationships, toggles, versions, unverified).
4. **Review each trace** for false findings. Example: tracer flagged `admin_password.tf:14` as literal `[REDACTED:password]`; it was a shell display filter masking an ARN. Check bytes with `sed -n Np file | od -c` before believing a "secret in code".
5. **Live read** with `live-read.sh` (this dir): `AWS_CONFIG_FILE=<cfg> C=<cluster> RO=<ro profile> ADM=<admin profile> R=<region> bash live-read.sh`. Describe/list only; secrets = names; repo/helm secrets = labels only; `kubectl get` + `helm list -A` over SSM port-forward with a throwaway KUBECONFIG.
6. **Parallel Haiku authors** with `author-brief.md` (edit OUT folder + parentHref first). Manager writes the LIVE candidate itself (judgment: live vs plan gaps card, drill-down `href`s to each repo diagram).
7. Export per diagram: `bin/export-svg.mjs <html> <svg> light|dark`, then PNG via headless Chrome on the SVG (`--force-device-scale-factor=2 --window-size=<viewBox w,h>`). Read each PNG (`limit: 1`) before claiming visual quality.
8. Jira: Claude never posts (iac hard rule 1). Stage `0N-*.png` + zip of HTMLs + `comment.txt` (voice `eramadan-voice`, `!file.png|thumbnail!` embeds) and hand `jira-attach-template.sh` (`KEY=<key> bash attach.sh [--dry-run]`); user runs it.

## Archify traps hit
- **One delivery lock per output folder**: parallel `finalize` into the same folder fails `delivery/concurrent-attempt`. Drill-down hrefs must be same-folder, so keep one folder and retry in a loop (`grep -q concurrent-attempt` + `sleep 15`), never touch `.archify-delivery-lock.json`.
- Brand catalog only: kubernetes, helm, terraform, gitlab, argo. AWS/Istio/CyberArk = plain typed boxes.
- Grid layout: `cellW` does not size nodes (default 120px) -> set `size` per component, or use `layout.mode: auto` (preferred).
- Source refs must be files inside `--repo-root` at the pinned revision; a path in another repo fails ("path does not identify a file"): move that fact to a card.
- Edge schema has no `sources`; conditions go in the edge label ("if sso") or `variant: dashed`.
- Wide fan-out fails `composition/desktop-readability` (viewBox > 1550px): merge leaf nodes into their parent.
- `rsvg-convert` renders Archify SVG wrong (ignores CSS classes): use Chrome.
- One crossing-repair round max; if crossings rise, keep the first layout.
- `meta.repository` for SSH origin: `provider: gitlab`, `link_mode: local-only`, 40-char revision.

## Lucid copy of the same diagrams (verified 2026-12-16, COINT-21561)
- User wanted the Archify diagrams also in lucid.app with real AWS/k8s/Argo icons. Generator `~/.claude/skills/lucid-aws-architecture-diagram/gen_lucid_from_archify_example.py` turns each `candidate.json` + light SVG into one Lucid page (same layout). Full lessons in skill `lucid-aws-architecture-diagram`, section "Archify diagrams -> Lucid".
- Sizes: 8 pages = 178 KB -> two docs (~80 + ~98 KB), Sonnet builder per doc. Then label-fix script, export every page, read each PNG.
- Ask up front (preflight): one doc vs split, all pages or first two, Jira bundle yes/no, share link yes/no (docs stay private; Jira links only open for people with access).

## Jira bundle: user runs it, script must be re-run safe
- Hard rule: I stage `attach.sh` + `comment.txt`, user runs it, I GET the ticket after and compare sizes + comment length.
- A stale "I'll run it" button after a run nearly posted a duplicate comment. Template now skips files already attached AND the comment when one already embeds the first file name. `GLOB='lucid-*.png'` for a second bundle on the same ticket.

## Options as Archify workflows, one per approach (verified 2026-12-16, COEXT-113611)
- Ask "show the options with Archify" = one native `workflow` per option, not one big diagram. One BRIEF.md in `.archify/<slug>-<ts>/` (shared facts + per-option step list + finalize command + "max 4 repairs, then --quality standard"), then 4 parallel Haiku workers, each owns `option-<x>.workflow.json/html`. All passed showcase in 35-75 s each.
- Repairs seen: `layout/constraint` when `mainPath` runs backward (drop the tail rollback/cleanup nodes from mainPath, keep edges); label overflow (shorten, drop fixed widths); `viewer/evidence-path-conflict` on re-run -> `--out-dir review-<x>-<n>` (receipt then lives there, not next to the HTML).
- Workers merge/drop small branches to pass gates (loop-backs become tags): read each report's "dropped" line and name it in the hand-back.
- Check: `jq .status option-*.finalize-summary.json` + one browser screenshot of the pick; claim "automated checks passed" for the rest. Static share: `bin/export-svg.mjs <html> <svg> light`.
- Example brief: `~/gitwork/iac/.archify/msk-options-20261216-175047/BRIEF.md`.

## Hand to people without Claude (verified 2026-12-16, COEXT-113611 PDF)
- claude.ai artifacts need a Claude login and my tools can't share them. For a colleague: one PDF + Lucid link.
- Export each workflow: `node ~/.claude/skills/archify/bin/export-svg.mjs option-x.html option-x.svg light`.
- Brief HTML: `@page{size:A4 landscape;margin:12mm}`, page 1 = fresh summary (found / plan / options table / open questions / Lucid link), then one `<div class="pb">` per diagram with `<h2>` + `<img src="option-x.svg">`.
- Trap: heading + image overflowed to 9 pages (image pushed to the next page). Fix: `.pb{page-break-before:always;break-inside:avoid}` and `img{max-height:165mm;object-fit:contain}` -> 5 pages.
- Print: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --print-to-pdf=<abs.pdf> file://<abs.html>`; check `pdfinfo` page count + `pdftoppm -r 40 -png` + `magick montage` contact sheet, Read with `limit: 1`.
- Example: `~/gitwork/iac/.archify/msk-options-20261216-175047/brief-for-aurimas.html`.
