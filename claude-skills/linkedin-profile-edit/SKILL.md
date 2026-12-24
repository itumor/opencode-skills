---
name: linkedin-profile-edit
description: Use when editing the user's own LinkedIn profile from Claude - headline, About, add/end a job, experience text, Featured order, delete certifications, skills - or when Claude in Chrome keeps failing with "Tab is not in Claude's tab group" on LinkedIn. Drives ego-browser (logged in, stable), backs up every field first, keeps "Notify network" off, verifies live. Also covers LinkedIn SEO/copy work via the marketing skills.
---

# LinkedIn profile edit (ego-browser)

Ref run: 2026-12-17 (memory `linkedin_profile_refresh_2026_12_17`). Backups + outputs: `~/Documents/linkedin-backup-<date>/`.

## Gates (never skip)
- Public profile change = user approves the EXACT text in chat first (AskUserQuestion with the text in the option description). Deletions (certs, items) = list them, confirm count, "cannot be undone".
- Never post, share, like, connect, message. Posts are drafts the user publishes.
- Every edit form: read `input[aria-label^="Turn on to notify"]`, must be `false` before Save; abort if true.
- Back up the field's current value to the backup folder BEFORE each edit.

## Browser
- Use `ego-browser` (skill `ego-browser`, run `ego-browser skill` first). One task space per goal, `task.finish({keep:[]})` at the end.
- Claude in Chrome flapped on 12-17 (subagent AND main session, even after reconnect). Haiku subagents lose the Chrome group. Don't spend more than one recovery on it.

## Field recipes (React/ProseMirror, ids change per load: read them each time)
| Field | URL | How |
|---|---|---|
| Headline | `/in/<slug>/edit/intro/` | `click loc=role:textbox[name='Headline']`, `Meta+a`, `keyboard.insertText`, read back, Save, wait textbox hidden |
| About | `/in/<slug>/edit/forms/summary/new/` | contenteditable `[aria-label="About"]`; one `insertText` per paragraph, single `Enter` between (double Enter = empty `<p>`); limit 2,600 |
| Edit job | `/details/experience/edit/forms/<id>/` | ids from `a[aria-label^="Edit <title> at <company>"]` on `/details/experience/`; title input `_r_5_`-style id; description `[aria-label^="Highlights"]` (2,000) |
| Add job | `/details/experience/` → button "Add a position or career break" → menuitem "Add role" (direct `/forms/new/` URL hangs) | org typeahead: type, then type one more char so options render (zero-size until then), click `role:option[name='EIS Ltd']`; location typeahead same; selects: Location type, Employment type (leave empty = "Please select"), start Month/Year; Skills: button "Add skill" → type → click exact option, repeat |
| End a job | edit form | checkbox "I am currently working in this role" is zero-size: `click text=I am currently working in this role`; then End month/year selects by `closest('[aria-label]')` = "End date month/year" |
| Featured order | `/details/featured/` → "View featured reorder screen" | focus `button[aria-label='Reorder item N of M']`, Space, ArrowUp, Space, wait 1s; ONE step per loop (multi ArrowUp drops presses); auto-saves |
| Delete cert | `/details/certifications/edit/forms/<id>/` | name check on first text input, button "Delete license or certification", then last `Delete` button; success = redirect to list |

## Traps
- **Add role form has "Update your profile headline" radio defaulting to the new job title** - it overwrites the headline on Save. Pick the "(current)" radio (click its text) unless the user wants that.
- `/details/experience/` list is cached after saves: re-open the edit form to verify, or check the main profile.
- Saving an end date can redirect to a "people you may know" next-action page = saved.
- End month: Nov was selected twice, LinkedIn stored Dec 2025 (unresolved). Read the form back; report if different, don't loop.
- Cert list lazy-loads: scroll the last `a[aria-label^="Edit license"]` into view until the count stops growing.
- Company page names: pick the exact page (EIS = "EIS Ltd", Software Development, San Francisco; "EIS" is a wholesale company). Text like "(powered by X)" in Company makes an unlinked company with no logo; put it in the description.
- LinkedIn computes tenure from dates; you cannot keep "5 yrs 11 mos" after ending a role. State it in About text instead.

## Copy + SEO workflow (optional, when the user wants it polished)
Fan out Haiku agents in ONE message, each loading one skill, all reading one BRIEF file of live-verified facts (no invented numbers, no customer names, limits): `copywriting` (headline + About), `marketing-council` (positioning), `ai-seo`/`seo-geo` (AI-search queries, entity consistency), `seo-content` (E-E-A-T, overclaims), `content-strategy` (post plan), `social` (announcement post). Merge yourself, then one agent runs `copy-editing` + `humanizer`. Diff final numbers/dates against the live profile before applying (a polish pass once "fixed" a correct date from a wrong brief).

## Verify
Reload the main profile, check headline text, About first lines, new role block, and form read-backs for dates. Report anything LinkedIn stored differently.
