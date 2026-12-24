---
name: lucid-aws-architecture-diagram
description: Use when asked to draw an architecture diagram in Lucid (lucid.app / Lucidchart), especially an AWS-style one with real AWS icons (EKS, ECR, IAM, Secrets Manager) plus Argo CD, Helm or GitLab logos, or when a Lucid diagram "overlaps", "looks messy" or must be reorganized. Covers the Lucid MCP create-from-specification flow, the generator script, label rules that stop overlaps, and the checks to run.
---

# Lucid AWS-style architecture diagram (built 2026-10-13, ECR access diagram)

Memory: `lucid-mcp-setup`, `feedback-architecture-diagram-zone-layout`. Example output: ECR Helm charts access (GENESIS-429536).

## Flow
0. **Search before you build.** "Give me the Lucid diagram" usually means one already exists (2026-10-20: started a new ECR diagram, user said "we have one somewhere", it was 5be91c12). Run the Lucid `search` tool with topic keywords (it lists `OLD DRAFT n (delete)` copies too, skip those) and grep memory for `lucid.app/` + the ticket key. Hand back the existing link; build only if none fits or the user asks for new.
1. Load the Lucid tools with ToolSearch (`get_mcp_resource`, `lucid_create_diagram_from_specification`, `lucid_validate_diagram_specification`, `lucid_export_document_as_PNG`, `lucid_update_document`).
2. Read `lucid://skills/readme` and `lucid://skills/diagram-specification` BEFORE the first create (the create tool requires it). AWS class names: `lucid://shape-libraries/aws-2024/common` and per category (`containers`, `security-identity-and-compliance`, ...). Do not guess class names.
3. Generate the Standard Import JSON with `gen_lucid_aws_diagram.py` (this folder; edit the rows, boxes, lines, then `python3 -I gen_lucid_aws_diagram.py > spec.json`). Computing coordinates in a script keeps arrows level and the ECR attach points (fractions of the target box height) correct.
4. Create with `use_assisted_layout: false` when you place everything yourself (zones, nested containers). The create call returns `input_preflight` (errors block nothing but report containment).
5. ALWAYS `lucid_export_document_as_PNG` and look. Fix and recreate until nothing overlaps.

## Rules that stopped overlaps
- **AWS `namedShape` draws its own default label** (for example "Role", "AWS Identity and Access Management (IAM)"). Set `text` on the shape to REPLACE it, and keep it to a short title. Put long names (role names, user names) in a separate `text` shape under it (about 34 px below the icon).
- **Give every text an explicit `font-size`** (`<p style="font-size:16px;text-align:center">`). Without it Lucid autoscales each box differently and the diagram looks uneven. Titles 16, details 14, big list 18.
- Icons and boxes of one row share the same centre y so straight arrows are horizontal. Pin BOTH line endpoints (`position`) or neither.
- Containers: leave the top 40 px for the title (`containerTitle`, or `text` on `namedContainer`). Keep icons and their labels out of the title band and out of the region title ("us-west-2" sits top-left). Text boxes must be narrower than the container interior (containment errors).
- Distinct connector labels ("pull via role", "pull via key"); duplicate labels on neighbouring lines are flagged.
- AWS containers: `namedContainer` with `className` `AWSCloudAWS2024` and `RegionAWS2024`.

## Logos (non-AWS)
Image shapes need `image.url` (https) and a top-level `stroke`. Verify each URL first with `curl -sI` (200 + `image/png`). Working: Argo `https://raw.githubusercontent.com/cncf/artwork/main/projects/argo/icon/color/argo-icon-color.png`, Helm `.../projects/helm/icon/color/helm-icon-color.png`, GitLab `https://commons.wikimedia.org/wiki/Special:FilePath/GitLab_icon.svg?width=240` (CNCF artwork has no GitLab; SVG URLs such as simpleicons are not safe). Images carry no text: add a separate label shape.

## Limits of the Lucid MCP (2026-10-13)
- **Edit in place (verified 2026-10-15):** `lucid_load_script_documentation(document_id, name='basecanvasediting')`, then `lucid_run_script` with `skills.basecanvasediting.navigateToPage('p1')`, `moveBlock`, `resizeBlock`, `deleteItem`, `editLineEndpoint({lineId, endpoint:'from', value:{kind:'block', blockId, connection:{x,y}}})`, end with `validateCanvas(...)`. Import ids are kept, so fix overlaps by script; recreate only for big layout changes. Label `position` on a line cannot be edited: move the endpoint instead.
- Still no tool deletes a document. If you recreate, rename the old one `OLD DRAFT n (delete)` and tell the user.
- Ids must be unique across ALL pages (a `title` id on every page fails with `duplicate-id`).
- Don't put secret-looking text in labels (`token = X`): Bash output masks it and you must type the JSON into the call; grep the spec for `REDACT` before copying.
- The share link is a separate call (`lucid_create_document_share_link`); documents are private until the user asks.
- Posting the link to Jira is the user's job (hard rule); hand back a paste-ready comment.

## Kubernetes + product icons (verified 2026-10-19, Nexus diagram 8821c7fa)
- Lucid has NO Kubernetes or product library. Use image shapes (all checked 200 image/png):
  - k8s resources: `https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/<pod|sts|pvc|secret|job|sa|svc|ns|cm|pv>-128.png`
  - CNCF: `https://raw.githubusercontent.com/cncf/artwork/main/projects/<kubernetes|argo|helm|istio>/icon/color/<name>-icon-color.png`
  - products: `https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/<nexus|postgresql|hashicorp-vault|gitlab|docker|jenkins|microsoft-windows>.png` (check names in `.../metadata.json`; `nexus` alias nexus3 = Sonatype Nexus)
  - External Secrets `https://raw.githubusercontent.com/external-secrets/external-secrets/main/assets/eso-logo-large.png`, Atlantis `https://raw.githubusercontent.com/runatlantis/atlantis/main/runatlantis.io/public/hero.png`
- AWS: CodeConnections has no shape; use `ArchAWSCodeStarAWS2024` (CodeConnections = renamed CodeStar Connections). RDS PostgreSQL = `ResAmazonAuroraPostgreSQLInstanceAWS2024`, TGW `ArchAWSTransitGatewayAWS2024`.
- One caption text shape per icon (title 15 px bold + detail 12 px) halves the shape count; attach DOWNWARD lines to the caption's bottom (`<id>t`), not the icon, or the arrow runs through its own caption.
- `containerTitle` draws a tab ~50 px ABOVE the container (footprint y = box y - 50): keep headings above that or they get covered.
- Line ids share the namespace with shapes (`p1_s3` line vs `p1_s3` shape = duplicate-id 400): prefix lines (`p1_L...`).
- ~45 KB spec is fine to pass inline; fix small things after creation with basecanvasediting (moveBlock, resizeBlock, editLineEndpoint) instead of recreating.
- Example generator: `gen_nexus_eks_example.py` (3 pages: architecture, sync order, identity/secrets).

## Method comparison deck (verified 2026-10-27, COINT-21594 doc aa6b9666)
- Example generator `gen_methods_comparison_example.py`: page 1 = Standard Import `table` (rowCount/colCount/flat `cells` with per-cell fill) + recommendation boxes; one page per method via a `method_page()` helper (icons row + Result/Pros/Cons/Verdict boxes); last page = side path (image pulls).
- Rectangle text is vertically centred: size note boxes to the text (~170 px for 3-4 lines at 13 px), or they look empty.
- Keep a flow's actor next to its IAM role; a line that runs past another icon on the same row crosses it. Put the Secret/actor/consumer in an L, not one row.
- A `containerTitle` tab (~50 px above) covers captions of icons placed just above the container: leave 60 px or move the container down.
- Bash output also redacts `SecretSynced=False`-style text (word + `=`), and the redaction leaks into JSON you copy from it. Reword before generating; grep `REDACT` after.
- Export each page PNG into the repo docs folder for Jira; build the doc as HTML with relative `<img>` and print to PDF with headless Chrome (`--print-to-pdf`, `--no-pdf-header-footer`).

## Identity / SSO diagram (verified 2026-10-29, COINT-21591 doc 3e6180a4)
- Icons (200 image/png): Keycloak `https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/keycloak.png`, Active Directory stand-in `.../png/windows-11.png` (`microsoft-windows.png` is 403; no AD icon), Entra `.../png/entra-id.png`, user `https://raw.githubusercontent.com/kubernetes/community/master/icons/png/resources/labeled/user-128.png` (no AWS "user" class in aws-2024/common).
- Remove a colliding line label in place: `basecanvasediting.setText({itemId: '<line id>', text: ''})` (2026-12-16: did NOT clear the label on imported lines; use `skills.lines.removeText(id, textAreaName)`, see Archify section). Add a missing arrow: `createLine({from:{kind:'block',blockId,connection:{x,y}}, to:{kind:'block',blockId:'<container id>',...}, label, shape:'diagonal'})` (containers are valid endpoints).
- `resizeBlock` on a `table` widens all columns evenly (ColumnWidths not settable via basecanvasediting): keep evidence text short or accept clipping and put the full table in the PDF.

## Two-method side-by-side page (verified 2026-11-01, COEXT-111852 doc dd1467bc)
- One page, two `rectangleContainer` panels (A orange, B green), each with user icon + AWS cloud `namedContainer` + note box, comparison `table` below, recommendation box last.
- AWS classes: WorkSpaces `ArchAmazonWorkSpacesAWS2024`, Managed AD `ResAWSDirectoryServiceAWSManagedMicrosoftADAWS2024`, AD Connector `ResAWSDirectoryServiceADConnectorAWS2024`, Simple AD `ResAWSDirectoryServiceSimpleADAWS2024`, S2S VPN `ArchAWSSitetoSiteVPNAWS2024`, Directory Service `ArchAWSDirectoryServiceAWS2024`.
- A line label at 0.5 on a line that crosses a container border lands ON the border: leave that hop unlabeled (`setText` '' on the line) or move the label.
- Rectangle text renders centered even with `text-align:left` in the HTML; accept it or use a `text` shape inside.
- Preflight warns icon-vs-own-caption (<60 px) and container-padding <80 px on every icon: expected with this layout, judge by the PNG export.

## Plain flowchart of a script or code path (verified 2026-11-12, doc 2176067a, clusters !22)
- Example generator `gen_flowchart_example.py`: three columns (inputs left x=40, flow centre x=440, exits/results right x=900), one row per step, row pitch 180. Shapes: `terminator` start/end/stop, `process` step, `decision`, `database`/`document` inputs and results, `note` for a side remark.
- Came out clean on the first create with `use_assisted_layout: false`: every box has explicit font sizes (title 15 bold, detail 13), all straight lines pin both endpoints (bottom->top, right->left), only the two "rejoin" arrows are `elbow`.
- Colour by role and say so in the subtitle (blue step, yellow decision, grey input, green result, red stop): the reader gets the legend without a legend box.
- Decision exits: label the side exit `side: top`, the downward exit `side: bottom`; keep side-exit labels to 1-2 words (120 px gap fits about 10 characters; longer ones raise `line-label-span`).
- Text: no `<` `>` raw, use `&lt;` `&gt;`; keep box detail to two short lines.
- The connector named `lucid` in the MCP list may show "needs authentication" while the claude.ai Lucid connector tools (`mcp__<uuid>__lucid_*`) work: try those first.
- The spec (~17 KB) must be typed into the tool call: generate to a file, Read it, paste.

## Tool evaluation deck: as-is, landscape, capability matrix, score bars, target, fit table (verified 2026-11-24, doc af66871b)
- Example generator `gen_tool_eval_deck_example.py` (`--selftest`): 6 pages. Landscape = 4 columns of coloured verdict boxes with a 44 px logo in the box corner; matrix = one `table` whose cell fill comes from the WORDING (`cell_fill()`: free = green, add-on/plugin/workaround = amber, paid/none = red); score page = one rectangle per tool with `w = score * 10`; fit table + recommendation / do-now / POC boxes + open-question boxes.
- Clean on the first create at 67 KB via a general-purpose subagent (2 min). If the session restarts mid-create, `search` by title before relaunching: the first agent may or may not have created the doc.
- Keyword colouring trap: "Yes (credential plugin)" turned amber because of the word "plugin". Check the legend words against every cell before generating.
- **Table cells cannot be edited by script** (`inspect` shows only Text/ColumnWidths/RowHeights/FillColor for the whole table): a wrong cell colour means regenerate or fix by hand.
- Line labels sit on container borders when the line crosses one: clear them with `skills.lines.removeText` (`setText ''` failed on 2026-12-16) and let the icon caption carry the meaning.
- A text label inside a container top-left gets crossed by any arrow entering from above: keep it under about 250 px wide (`resizeBlock`) or enter from the side.
- Logos (200 image/png): dashboard-icons `awx`, `ansible`, `semaphore`, `rundeck`, `kestra`, `apache-airflow`, `jenkins`, `gitlab`, `argo-cd`, `keycloak`, `hashicorp-vault`, `oracle`, `docker`; org avatar `https://github.com/<org>.png?size=200` (used for CIQ). 404/403: `windmill`, `foreman`, `stackstorm`, `cyberark`, `argo-workflows`.
- AWS classes used: `ArchAWSSystemsManagerAWS2024`, `ArchAWSSecretsManagerAWS2024`, `ArchAWSIAMIdentityCenterAWS2024`, `ArchAmazonRDSAWS2024`, `ResElasticLoadBalancingApplicationLoadBalancerAWS2024`.
- Put the data source and "not re-verified" in each page subtitle when the facts come from someone's research document.
- Share link: `lucid_create_document_share_link(role='view')`, default `restrict_to_account: true`; only when the user asks.

## Multi-page options deck: problem, one diagram per option, comparison table (verified 2026-11-16, doc f3668e5a)
- Example generator `gen_options_deck_example.py`: 7 pages from one `Page` class (`icon`, `arrow`, `up`, `box`, `pros_cons`, `zone`). Per option page: LOWER and UPPER `rectangleContainer` zones, a row of icons with captions, arrows across the border, then three boxes below (Advantages, Disadvantages, First POC). Comparison page = `table` + a 3-phase flow of boxes.
- Shapes used (all rendered): AWS `ArchAmazonSimpleStorageServiceAWS2024`, `ArchAmazonElasticContainerRegistryAWS2024`, `ArchAWSCodeCommitAWS2024`, `ArchAWSCodeBuildAWS2024`, `ArchAmazonEventBridgeAWS2024`, `ArchAmazonElasticKubernetesServiceAWS2024`; images (200 image/png) GitLab, Jenkins, Argo, Helm, Atlantis, Terraform, user (URLs in the generator).
- **A spec over ~40 KB cannot be pasted from the main session** (the 52 KB spec took a subagent): spawn a general-purpose agent, tell it to load `lucid_create_diagram_from_specification` + `get_mcp_resource` with ToolSearch, read `lucid://skills/diagram-specification`, `Read` the spec file with `allow_large`, and pass its content verbatim; it returns documentId + preflight rule names. First call succeeded.
- Compact the JSON first (`separators=(",", ":")`) and drop optional `stroke`/`assistedLayout: false` keys that equal the defaults.
- Arrow labels land on a container border when the arrow crosses it: cosmetic, mention it in the hand-back.
- Page-by-page `lucid_export_document_as_PNG` in one batch (4 calls) is enough to check; save the PNGs next to the ticket docs.

## Extending an existing Lucid document (script API, learned 2026-11-24)

Use when the ask is "add a page / option to this Lucid doc" or "update the comparison table". Tools: `lucid_load_script_documentation` (`basecanvasediting`, then `pages`, `tables`, `text`, `images` as needed) + `lucid_run_script`. The `lucid` server may be listed as "needs authentication" while the UUID-named Lucid connector tools work - try `lucid_get_document_metadata` before reporting it unavailable.

1. Read first: `getPages()` in its own script, then `read({})` per page; note the document `version` from metadata (rollback point for the user).
2. New page in the same style: `skills.pages.addPage({title})`, `setPageOrder([...])`, then from the closest sibling page `copyPasteItems({itemIds, destinationPageId})` and use the returned `idMap`. Never start with plain `createBlock` boxes when sibling pages have icons and containers. Renumber later page titles with `setTitle`; page ids do not change.
3. Rewrite text with `setText`. Trap: `setText` drops rich text (bold first line, per-line font sizes) and the text renders large. Re-apply: `skills.text.setItemTextStyle` (small size, bold false) then `setPartialTextStyle` on the first line (bold + bigger). Read the sibling's real sizes with `skills.text.getItemTextStyle(id)` first (this doc: captions 6/5, boxes 7/6, title 12/7). Line labels: `setText` on the line id works and keeps its size.
4. Table needs a column: `createBlock` with `DefaultTableBlock` always gives 3x3. Use `skills.tables.create({rows, columns, columnWidths, cells, style:'headerRow'})` at the old table's x/y/size, then delete the old table (or `addColumn` + `setCells` on the existing one). Read old cell text from `inspect()` `properties.TextAreas` (`Cell_r,c`).
5. Swap an image icon: `skills.images.setSource(id, url, 'fit')` validates the URL through Lucid's proxy and throws on failure. A throw rolls back the WHOLE script, so try URLs in a separate script with try/catch per URL. Known good: `https://raw.githubusercontent.com/opencontainers/artwork/main/oci/icon/color/oci-icon-color.png` (OCI). Known bad: the cncf/artwork ORAS icon PNG path.
6. Lines: let Lucid route. A new line from a side note to an icon can cut through a neighbour icon (`lineThroughBlock`); for a note box prefer no line and say the relation in the text.
7. Verify: `validateCanvas` in the same script as the edits, then `lucid_export_document_as_PNG` for each edited page and LOOK at it. `blockOverlap` between an icon and its caption text block is normal on copied pages.
8. Script traps: `inspect()` results have no `labels` field for blocks (mapping it throws); process big reads inside the script and return compact data.

## Wiki diagrams, 4 pages, one document (verified 2026-11-17, doc 98ea9ca3, COINT-21712)
- `text: ""` on an AWS `namedShape` in the import spec does NOT remove the default label ("AWS Identity and Access Management (IAM)" drew over the caption). Fix after import: `basecanvasediting.setText({itemId, text: ''})` per icon (`getPages()` first, `navigateToPage(id)`; import ids are kept).
- `lucid_export_document_as_PNG` saves the PNG on disk (path in the tool result under the session `tool-results/`): copy it and attach to Confluence, no screenshot needed.
- A 30 KB spec: created through a general-purpose subagent that reads `spec.json` with `allow_large` and passes it verbatim; first call succeeded. Preflight `shape-clearance` / `container-padding` warnings for icon + caption layouts are expected: judge by the PNG.
- Flow page that came out clean: snake of 8 boxes in 2 rows (row 2 right to left), inputs above, outputs below, straight lines with both endpoints pinned.
- No AWS class needed for Organizations / Identity Center in `aws-2024/common`: plain rectangle or the IAM icon with a caption was enough.

## AWS account / region / VPC / AZ / subnet layout, serverless + AgentCore (verified 2026-11-26, doc 0c4a3571, COEXT-111879)
- Example generator `gen_agentcore_portal_example.py` (+ `lucid_base.py` = Page/node/line helpers): page 1 = account > region > VPC > 2 AZ > public + private subnet containers, regional services in a row above the VPC, data/identity services in a row below, external systems (EIS proxy, DXP) outside the cloud box; page 2 = per-item `table`. Clean on first create (21 KB, pasted inline, `use_assisted_layout: false`); only fix was the IGW position.
- AWS 2024 classes (all rendered): containers `VirtualPrivateCloudVPCAWS2024`, `AvailabilityZoneAWS2024`, `PublicSubnetAWS2024`, `PrivateSubnetAWS2024`; icons `ArchAmazonBedrockAgentCoreAWS2024`, `ArchAmazonBedrockAWS2024`, `ArchAmazonAPIGatewayAWS2024`, `ArchAWSLambdaAWS2024`, `ArchAmazonCognitoAWS2024`, `ArchAWSCertificateManagerAWS2024`, `ArchAWSKeyManagementServiceAWS2024`, `ArchAmazonCloudWatchAWS2024`, `ArchAWSFargateAWS2024`, `ResAmazonVPCNATGatewayAWS2024`, `ResAmazonVPCInternetGatewayAWS2024`, `ResAWSIdentityAccessManagementIAMRolesAnywhereAWS2024`, `ArchAWSCloudTrailAWS2024`, `ArchAmazonGuardDutyAWS2024`. No VPC-endpoint icon in `common`: `ArchAmazonVirtualPrivateCloudAWS2024` + caption works. Libraries `common`, `artificial-intelligence`, `containers`, `security-identity-and-compliance` cover all of these; read only those, not all categories.
- Internet gateway: put it straddling the VPC TOP border directly above the NAT (vertical NAT -> IGW arrow), then a horizontal arrow out to the external box just above the VPC border. Placing it beside the NAT at the right made the NAT -> IGW arrow cross the second AZ's title.
- Preflight `containment` errors for an IGW on the VPC border and for captions overhanging a subnet edge are expected; dozens of `shape-clearance` (icon vs own caption) and `text-fit` warnings are noise at 80 px icons with 160 px captions. Judge by the PNG.
- A line from a regional-row caption down into a private-subnet icon passes near the VPC title icon: acceptable; route it to the icon's LEFT side, never its top (it would cross the AZ title).
- Exported PNG lands in the session `tool-results/`; copy it next to the ticket files for the artifact/PDF.

## On-prem cluster <-> AWS identity deck, Fable manager + Haiku builder (verified 2026-12-01, doc 63162aa2, COINT-21929)
- Example generator `gen_irsa_onprem_deck_example.py` (stdlib only): 5 pages = reuse table vs an ADR, target architecture (on-prem `rectangleContainer` left, `AWSCloudAWS2024` right, numbered arrows + "Flow" legend text below), who-owns-what (two panels with icon + box rows, two hand-off arrows between), options (4 cards + `table`), rollout phases + open-question grid.
- Step 0 paid off: `search` "COINT-21929" found four docs made minutes earlier by another session (off-topic, one empty). Export + read their text BEFORE deciding extend vs new; say in the hand-back that they exist and were left alone.
- Split that worked: Fable writes ONE brief file with every label verbatim, class names, layout rows and hard rules ("exactly ONE new document; if create succeeded never create a second"); one Haiku builder (48 KB spec, about 9 min); Fable looks at every PNG; one small Haiku fix worker.
- **Read hook blocks PNGs** ("File is N lines, threshold 350"): `Read` the PNG with `limit: 1` and the image still renders.
- Exports are saved under `~/.claude/projects/<project>/<session>/tool-results/`, not the `/private/tmp/.../tool-results` path.
- Arrow labels = step numbers only, text in a legend below: no label collisions except a number landing on a container border.
- Centred multi-line text: fix in place with `skills.text.setTextAlignment({itemId, textAlign:'left'})` (keeps wording and size; no `setText`).
- Table rows clip wrapped cell text at import: after create run the tables script `setAutoResize` (height) on each table, then move the boxes below it down.
- AWS classes (rendered): STS `ResAWSIdentityAccessManagementAWSSTSAWS2024`, IAM role `ResAWSIdentityAccessManagementRoleAWS2024`, IAM `ArchAWSIdentityandAccessManagementAWS2024`, S3 bucket `ResAmazonSimpleStorageServiceGeneralpurposebucketAWS2024`, SQS `ArchAmazonSimpleQueueServiceAWS2024`, EKS Anywhere `ArchAmazonEKSAnywhereAWS2024`, Direct Connect `ArchAWSDirectConnectAWS2024`, VPC endpoint `ResAmazonVPCEndpointsAWS2024`. No shape for IAM OIDC provider, AWS account or on-prem data centre: IAM icon + caption, plain containers. `text: " "` on a namedShape at import removed the default label.
- Icons: dashboard-icons `hashicorp-vault.png` is now 404, use `.../png/vault.png`; kube-apiserver `https://raw.githubusercontent.com/kubernetes/community/master/icons/png/control_plane_components/labeled/api-128.png`; `deploy-128.png` / `secret-128.png` in the `resources/labeled` path (all 200 image/png).
- Haiku retyped the spec for `validate` and truncated it: tell the builder to pass the file content verbatim, or skip validate and rely on the create preflight.

### Big spec (10 pages, ~100 KB) lesson, 2026-12-03, doc a29b2286

- Generator writes spec as ONE line. Read tool cannot page it (25k token cap). Builder reads it with `cut -c1-20000 spec.json`, `cut -c20001-40000 ...` via Bash, then one create call.
- Use a FRESH Haiku agent for the create. An agent that already read briefs has no room left to re-emit 99 KB.
- 99 KB / 10 pages in one `lucid_create_diagram_from_specification` call works. No split needed.
- Lucid MCP cannot delete or add pages to an existing doc from a spec: rebuild as new doc, rename old "OLD DRAFT (delete)".
- 10-page generator example: `gen_irsa_onprem_deck_v2_example.py` (`--new-only` flag emits only added pages).

## Script how-it-works page added to an existing doc (verified 2026-12-09, doc 499dc27d page 5, COINT-21579)
- Clean on first try: `pages.addPage`, then `copyPasteItems` of the sibling flow page's snake (8 boxes + 7 lines + 2 headings), `setText` per box with title + detail, re-style (`setItemTextStyle` size 6, then `setPartialTextStyle` bold on the title, `occurrences:[1]`).
- Event table below the snake: `skills.tables.create({columnWidths:[...], style:'headerRow', headerFillColor, textVAlign:'middle', cells})`, then `setItemTextStyle` font 6 and `setAutoResize(id,{height:true})`. No clipping, no manual row heights.
- Keep the PDF in step: add a `<h2 class="pb">` section with the page PNG + steps + table to the guide HTML and re-print with headless Chrome; check new pages with `pdftoppm -f N -l N -r 50 -png` (Read of the PDF is blocked by a line-count hook).


## Options deck grown tab by tab with Haiku workers (verified 2026-12-10, doc 4a5cd75c, COEXT-111879)
- One brief FILE + one rows JSON per table, one Haiku worker per change (3-4 min each). Manager reads the exported PNG, never the worker's "looks clean".
- **Current page is NOT kept between scripts**: `navigateToPage` at the top of every editing script, then check the new item's page. A heading + table landed on page 1 once.
- **User renames / reorders tabs between turns**: brief "list pages, find the page BY TITLE text", never by number or remembered order. Page ids can carry a trailing dot (`L7kUJI0kTjZ.`). Notes that say "page 5" go stale: write the tab name.
- **Table cells CAN be edited in place** (supersedes "cannot be edited by script" above): `skills.tables.setCellText` / `getCellText`, per-cell fill, add a row at the end. Font and fills are kept. Brief: confirm row label first (read back col 0), then set, then read back.
- Bigger change (new columns): `tables.create` at the old x/y, confirm rows x cols on the right page, only then delete the old table id.
- Option variant of a diagram: `addPage`, `copyPasteItems` of ALL items of the base page (idMap), then edit only the copy. Icon from another tab: `copyPasteItems` of that one icon (leave its tag behind), `moveBlock`, re-point existing lines with `editLineEndpoint` instead of new lines.
- A line that starts at an icon runs through that icon's caption: start it at the caption bottom. Label between two icons: separate small text block above the line, not a line label.
- "Page unchanged" proof = look at the PNG. Two exports of the same page differ in bytes; same file size is not identity (a worker reported "identical", `cmp` said differ).
- `lucid_export_document_as_PNG` has no target path: copy from the tool-results dir.
- Colour words reused across tables: REMOVE / OPEN #f8d7d2, REPLACE / REBUILD #fbe9c6, KEEP / NEW / COVERED #ddf0da, header #232f3e white bold 9pt.

## Install-order + manifest + proof deck, 3 pages (verified 2026-12-16, doc 21dba23a, COINT-21944)
- Example generator `gen_baseline_install_order_example.py` (imports `lucid_base.py`): page 1 = three coloured `rectangleContainer` zones left to right (EKS add-on / Terraform / Argo CD) with icon + caption nodes and one "then" arrow between zones, rule box below; page 2 = box flow (manifest -> generator -> two list boxes via elbow lines, CI box, seed box -> CodeCommit icon -> Argo icon); page 3 = proof `table` with the channel column filled per channel colour + "Not proven" box. 20 KB, clean on the first create.
- Icons used (all 200 image/png): istio, argo, kubernetes (CNCF artwork), ESO logo, dashboard-icons `grafana`, `logstash`, `opensearch`, `terraform`, `gitlab`, k8s `deploy-128`; AWS `ArchAWSCodeCommitAWS2024`, ALB, EKS.
- The Haiku builder retyped the spec instead of passing it verbatim (1 byte of whitespace differed) despite the brief: harmless here, but always judge by the PNG export, never by the builder's report.
- Preflight `containment` error on a caption wider than its zone and `duplicate-label` ("then" x2) were cosmetic in the PNG.
- PDF: HTML with A4 landscape `@page`, summary + AC table on page 1, one PNG per page (`.pb` page break), headless Chrome `--print-to-pdf --no-pdf-header-footer`; check with `pdftoppm -r 40` + Read `limit: 1`.

## Archify diagrams -> Lucid, 8 pages (verified 2026-12-16, docs 0826bb3b + 60b8a169, COINT-21561)
- Generator `gen_lucid_from_archify_example.py` (`--selftest`, `--pages=0,1,2`): reads each Archify `candidate.json` + its exported light SVG (node `<g id="node-ID"><rect x y w h>`, frames `data-graph-role="structural-frame"`, edges `data-edge-key ... data-composition-points`). Keeps the Archify layout x1.5; node = rect + text + icon (AWS namedShape or image), edge = line with pinned endpoints. Edge regex must allow extra attrs (`data-edge-id`) between key and points, or repo pages get 0 lines.
- Icon pick order: LABEL regex first, then Archify `brand`, then sublabel/id. Sublabel-first turned "AWS LB Controller (helm ...)" into Helm and "Helm over SSM tunnel" into SSM. Atlantis hero.png is a wide picture: use terraform logo.
- 178 KB / 8 pages does NOT go in one create: split by page size into two docs (~80 + ~98 KB). Haiku refused 80 KB verbatim ("risk of corruption"); a Haiku that tried 98 KB hit a JSON syntax error then succeeded on retry. Use a Sonnet builder for >60 KB specs (1 call each, ~4-5 min). Brief file: `.archify/lucid/builder-brief.md` pattern (chunks of 15000 with `cut -c`).
- Preflight `shape-clearance` x50 (icon/text on own box) is noise for this layout.
- Line labels on boxes / on other labels: `fix_line_labels_example.js` per doc: `validateCanvas(lineTextOverlapsBlock)` -> for each line `skills.lines.setTextStyle(bg white)` + try `setTextPosition` locations 0.5/0.3/0.7/0.2/0.8/0.12/0.88, keep first clean. Fixed 18 of 23. `basecanvasediting.setText(line,'')` did NOT clear a line label here; `skills.lines.removeText(id, textAreaName)` did.
- Docker dashboard-icon renders as a black square on white: pick another icon for "public registries".

## MSK options deck, 6 pages (verified 2026-12-16, doc 2ae1d5e4, COEXT-113611)
- Generator `gen_msk_options_deck_example.py`: situation page (3 env zones + fact boxes), one page per option (zone + icon row + three boxes: impact / risk / first step), comparison `table` + step flow + question boxes. 35 KB, one Haiku create (3 `cut -c` chunks), clean after small fixes.
- MSK class: `ArchAmazonManagedStreamingforApacheKafkaAWS2024` (library `aws-2024/analytics`). MirrorMaker / app workloads: k8s `pod-128` / `deploy-128` images.
- Fixes needed: zone width 1100 put the col-4 icon on the border (use 1360); zone height must clear the row-2 caption (y + 560); vertical arrows from an icon run through its caption: `editLineEndpoint` from = `<id>t` (0.5, 1). Import ids (p1..p6, p1_L1) are kept, so fix by script.

## Account vending target solution, 2 pages (verified 2026-12-21, doc 55eab8cc, COINT-21966)
- Generator `~/gitwork/iac/docs/ACCVEND-1221/gen_lucid.py` (imports `lucid_base.py` via `sys.path`): page 1 = actor + GitLab outside, three `rectangleContainer` account zones (IaC grey, management pink, new account green), numbered arrows (labels = numbers only) + step list text + Today/Target box; page 2 = 8 phase boxes in a 2-row snake + 4 decision boxes. 20 KB pasted inline, clean on the first create.
- AWS 2024 classes (rendered, library `management-and-governance`): Organizations `ArchAWSOrganizationsAWS2024`, CloudFormation/StackSet `ArchAWSCloudFormationAWS2024`, stack `ResAWSCloudFormationStackAWS2024`; also `ResAWSOrganizationsAccountAWS2024`, `ResAWSOrganizationsOrganizationalUnitAWS2024`, `ResAWSOrganizationsManagementAccountAWS2024` exist. Runner pod = k8s `pod-128`, Atlantis = dashboard-icons `terraform.png`.
- Only fix: a `text` shape and a rectangle rendered centred despite `text-align:left`; `skills.text.setTextAlignment({itemId, textAlign:'left', textVAlign:'top'})` fixed both in one script (load `text` docs first). Preflight containment errors for captions 5-10 px over a zone edge were invisible in the PNG.
- Re-export after a script fix before copying the PNG for Jira (the first export is the pre-fix image).
- **v2 for new scope** (2026-12-21, doc 44a7de0e): patch the generator (new box + step-0 arrow from the actor caption bottom, rebuilt roadmap as a 3x3 snake with `divmod` + reversed middle row), recreate (22 KB inline, clean), `setTextAlignment` left again (import resets it), rename v1 `OLD v1 (superseded by v2 <id>, delete)` via `lucid_update_document_metadata`. PNG names get `-v2` so Jira attaches them beside the old ones.
