---
name: "anatomy-simulation-explainer"
description: "Use when building a large interactive technical explainer in the Anatomy isometric style where a model or simulation drives visuals, plus poster PNGs, GIFs, docs and verification."
---

# Simulation-driven Anatomy explainer: build, assets, verification

Learned building "The Anatomy of Enterprise AWS Networking" (Epic tier). Use it with the Anatomy skill (github.com/wheresryan22/anatomy) for drawing rules. This skill covers the architecture and the delivery pipeline around it.

## Architecture that keeps visuals honest

- **Pure engine** (ES modules, no DOM). It decides every verdict, path and readout, and the same code runs in tests, docs generation, asset rendering and the browser bundle. The UI never hard-codes an outcome.
- **Synthetic data** with documentation ranges (RFC 5737 / RFC 3849 for public IPs) and invented account IDs. Mutually exclusive patterns are separate **variants** (transforms of one base model), never forced into one diagram.
- **Three kinds of statement**, kept apart in data, UI and docs: documented behaviour (each rule carries a source id), illustrative design decisions, and simulation assumptions.
- **INDETERMINATE** is a first-class result for anything configuration can't decide.
- **Sources catalogue** `{id: {title, url, claim}}` with a checked date. A test walks every `refs` id in the engine code, the scenarios, the quiz, the comparison facts, the pricing items, *and every hop the engine emits*, resolves each one, and checks the URL domains.
- **Scenes are built at build time** with the Anatomy kit. They export a screen-space anchor per modelled resource and a waypoint graph, and the app animates along that graph between the anchors of the engine's hops.
- Expose a test hook `window.__anatomy` with `simulate`, `runScenario`, `frame(id, progress)` (deterministic render at progress 0..1) and `zoom(box)`.

## Build pipeline (`npm run all`)

`build` (esbuild IIFE + inlined kit CSS → single `dist/index.html`; fail on NaN geometry) → `test:record` (node:test, output saved for the report) → `assets` → `test:ui` (Python Playwright + system Chrome) → `verify` → `docs`.

## Posters (playwright-core + system Chrome, `deviceScaleFactor: 2`)

- **Sizes:** LinkedIn 1200×627, 1080×1350 and 1200×1200, plus 1920×1080 board and mechanism sheets, each in light and dark.
- **Compose from the generated SVGs.** After `setContent`, crop each figure's viewBox to `getBBox()` plus 2%, so the object fills its card. If you don't, the board sits small inside empty margins.
- **Callouts** go in two margin columns outside the measured board bbox. Sort each column by anchor y so leaders don't cross. Draw a dot on the anchor, a polyline elbow, and a dot at the label end.
- **Mechanism figures:** capture them from the running app in a demonstrative state (click their controls first), not the static SVG. Static instruments look empty. Add the app readout to the card.

## GIFs

- Render frame by frame, never with wall-clock timing: `__anatomy.frame(id, i/(N-1))`, screenshot the `.iso-plate` element as JPEG. 56 frames plus a 14-frame hold at 14 fps works well.
- Overlay a title, then the verdict and decision on the final frame. Use a fallback for an allowed result whose decision is null ("request delivered and reply returned"). Hide the hover hint.
- Encode with ffmpeg `palettegen=max_colors=96:stats_mode=diff` and `paletteuse=dither=sierra2_4a:diff_mode=rectangle`.
- Check mid and final frames: `ffmpeg -vf "select=eq(n\,30)+eq(n\,69),tile=2x1"`.

## Verification

- Write standalone kit pages for every figure in both themes, and run `vendor/anatomy/scripts/lines.mjs`. The target is 0 floating ends. Typical fixes: tip dots on arm ends, sills under bars, terminal dots on tray lines, rings under tick sets, lines running fully edge to edge.
- Take `capture.mjs --zoom x,y,w,h --zoom-scale 4` close-ups of junctions in both themes, and review them by eye. Name regions neutrally unless they're verified.
- **Browser checks:** every view; drill-down to the deepest level; simulator failures and invalid JSON; every scenario agreeing with the engine in the browser; dark theme; keyboard; offline (the page makes 0 network requests; Chrome's own update and sign-in pings blocked by the sandbox are not the app's); reduced motion; 390 px viewport with no horizontal scroll.
- **Common UI bugs:**
  - A late CSS rule overriding media queries.
  - `display:flex` on an element overriding `[hidden]` (use `:not([hidden])`).
  - Panels placed inside hidden sections.
  - Measuring layout while a view is hidden.

## Docs

- Generate from data so they can't drift: scenario catalogue with the actual engine verdicts, references, comparison matrices, FinOps tables, verification results.
- Write by hand: README, architecture, simulation rules (supported / simplified / out of scope), FinOps method (dated list prices, region, assumptions, exclusions, labelled as an estimate), learning guide, verification report with real numbers and limitations, requirements coverage matrix, progress and decisions log, NOTICE for vendored material.
- Before delivery, run a coverage pass against the original request. It found a gap here (Gateway Load Balancer was only compared, not simulated), which was then implemented as a variant.

## Delivery

- Zip the project (exclude node_modules and scratch), and send it plus the standalone HTML, a hero PNG and one GIF.
- Ebrahim's rule: don't publish externally or as a shared artifact without his approval. Offer it as a closing question.