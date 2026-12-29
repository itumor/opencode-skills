---
name: "aws-architecture-icons"
description: "Use when an AWS architecture diagram, explainer, poster or app needs official AWS Architecture Icons, especially in a sandbox that cannot reach aws.amazon.com."
---

# Official AWS Architecture Icons in generated visuals

AWS diagrams are recognised by their icons. Ebrahim expects them on any AWS architecture visual, so plan for them from the start rather than adding them afterwards.

## Rules

- **Never redraw or imitate AWS icons.** Use only the official files, copied unmodified (byte for byte). Scale them, but never recolour, crop or edit them.
- AWS allows customers and partners to use the icons to create architecture diagrams, and in whitepapers, presentations, data sheets and posters (https://aws.amazon.com/architecture/icons/). Cite that page in a NOTICE, and say the icons aren't covered by the project's own licence.
- Record provenance (source, version, checksum) in `vendor/aws-icons/PROVENANCE.md`.

## Getting the files when aws.amazon.com is blocked (npm and GitHub usually work)

1. **AWS-published npm package `@aws/pdk`** (0.26.15 was the latest checked, 2026-12): `npm pack @aws/pdk@<ver>`, then extract `package/assets/aws-arch/`.
   - SVGs are grouped by category, e.g. `networking_content_delivery/vpc/nat_gateway.svg`. Resource icons have a `.dark.svg` variant; service icons (`*/service_icon.svg`) don't need one.
   - Group icons (vpc, region, corporate_data_center, subnet_public/private, aws_cloud) are PNGs in `groups/`. The light PNG works on both themes; the dark PNGs are large.
   - The set predates some services: it has **no VPC Lattice icon**.
2. **`awslabs/aws-icons-for-plantuml`** (GitHub, AWS-owned, current): `dist/<Category>/<Name>.png` are 64×64 PNGs generated from the official package (e.g. `NetworkingContentDelivery/VPCLattice.png`). Licence CC BY-ND 2.0: redistribute unmodified, with attribution and the LICENSE file.
3. If you need the newest asset package itself, ask the user to download it from the AWS icons page and attach it.

## Mapping resources to icons

Prefer resource icons for resources and service icons for services:

| Resource | Icon |
|---|---|
| Transit Gateway | `transit_gateway/service_icon`; attachments `transit_gateway/attachment` |
| IGW / egress-only IGW | `vpc/internet_gateway` |
| NAT gateway | `vpc/nat_gateway` |
| VPC endpoints | `vpc/endpoints` |
| ENI | `vpc/elastic_network_interface` |
| Peering | `vpc/peering_connection` |
| Customer gateway | `vpc/customer_gateway` |
| VPN tunnel | `vpc/vpn_connection` |
| Route table | `vpc/router` |
| NACL | `vpc/network_access_control_list` |
| Network Firewall | endpoint `network_firewall/endpoints`, service `network_firewall/service_icon` |
| Load balancers | `elastic_load_balancing/{application,network,gateway}_load_balancer` |
| Route 53 | `route_53/{resolver,resolver_dns_firewall,hosted_zone}` |
| Edge and hybrid | CloudFront, Global Accelerator, WAF, Shield, Direct Connect, Site-to-Site VPN and PrivateLink service icons; `direct_connect/gateway` |
| Compute and data | `containers/eks/service_icon`, `containers/ecs/task`, `compute/ec2/instance`, `compute/lambda/lambda_function`, `database/rds/instance` |
| Organizations | `organizations/{service_icon,organizational_unit,account}` |
| General | `internet_alt1`, `users`, `client`, `traditional_server`, `firewall` |

There's no official icon for security groups, prefix lists or Kubernetes pods. Show none, or the nearest official icon (EKS for pods), and name the exact resource in the tooltip. Unit-test that every file in the catalogue exists, and that every drawn resource resolves to an icon.

## Embedding

- Embed each file as a data URI inside `<symbol id="awsi-<key>-l" viewBox="0 0 64 64"><image href="data:..." width="64" height="64"/></symbol>`, plus `-d` for the dark variant.
- Keep one hidden page-level sprite and reference it everywhere with `<use>`, in the SVG diagram and in HTML chips (`<svg class="awsi" viewBox="0 0 64 64"><use .../></svg>`). Data URIs inside `<image>` keep the bytes unmodified and avoid ID collisions inside the icons' SVG.
- Theme switching: render two `<use>` elements (`.awsi-l`, `.awsi-d`) and hide one with CSS keyed on `body[data-theme]` / `.iso[data-theme]`.
- Standalone SVG exports embed only that theme's symbols.
- Cost: about 60 icons with dark variants and group PNGs add roughly 450 KB to a single-file app.

## Placing icons on an existing (e.g. isometric) model without clutter

- Keep the model. Put each icon on a small plate that stands on a thin stem above the device. The stem runs from a dot on the device to the plate, so it ends on something at both ends and passes Anatomy's `lines.mjs` check (give stems the `iso-line` class on the verification page).
- **Labels:** one per drawn device. When an ENI and its owner share an anchor, use the logical resource. Second-AZ copies of the same resource get a lower priority.
- **Group badges:** icon + name for VPC, Region and data centre, anchored at the tray's or plinth's screen-topmost or leftmost inner corner, like AWS group labels.
- **Constant on-screen size:** scale each label by board-units-per-pixel (`vb.width / svg.clientWidth`) on every viewBox change. Then run a greedy screen-space declutter by priority, inside the viewport. More labels appear as you zoom in, and highlighted or path items are always shown.
- Schedule updates with a coalescing requestAnimationFrame (`if (!raf) raf = rAF(...)`). **Don't use cancel-then-request**: a zoom animation that mutates the viewBox every frame starves it, and labels freeze at the wrong size. Skip updates while the view is hidden (`clientWidth === 0`), and recompute from a ResizeObserver.
- Posters: run the same placement at a fixed scale (×1.35 reads well at 2× resolution). Drop board labels that sit within about 6 units of a callout anchor. Lead each callout's text with its service icons, and add matching icons to figure-card titles. Scope poster CSS to `.card > svg`, so the small icon SVGs aren't stretched or cropped.

## Verify

- Browser test: every label's `<use>` resolves to a symbol.
- Pixel test: one icon paints in its official colour (Transit Gateway purple).
- Zooming in reveals more labels, the toggle works, and icons appear in the tree, details and hops.
- Inspect 4× close-ups of icon regions in both themes.