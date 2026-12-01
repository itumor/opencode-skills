---
name: hex-meeting-digest
description: Use when the user says a meeting is done, "summarize today's meeting", "digest the Hex meetings", "what's new in Hex Meetings", or at session start when a Hex meeting export in ~/Documents/Hex Meetings has no summary yet. Reads new Hex/Google Meet transcript exports, writes a summary to ~/.claude/meetings/summaries, records it, and adds a memory pointer.
---

# Hex meeting digest

Hex exports each Google Meet to `/Users/eramadan/Documents/Hex Meetings/<date> <time> <title>.md`. Header lines (Date, Duration, App, Attendees), then an Apple summary block (`<!-- hex:notes -->`), then the transcript. The Apple summary is short; the transcript holds the detail.

## Steps

1. List pending files:
   `python3 ~/.claude/scripts/hex-meetings.py pending`
   Empty output = nothing to do; say so and stop.
2. For each pending file, read it. Files over ~350 lines: read in chunks with offset/limit (the PreToolUse guard blocks big reads); do not skip the tail.
3. Write the summary to `~/.claude/meetings/summaries/<YYYY-MM-DD>-<short-slug>.md` with frontmatter (`name`, `description`, `metadata.type: project`). Sections: decisions/rules stated, work items with owner as said, open questions, org/gossip (mark unverified, do not act on). Keep names as the transcript gives them, and flag mis-transcribed names. Check the file exists after writing.
4. Record it: `python3 ~/.claude/scripts/hex-meetings.py mark "<exact file name>" <absolute summary path>`
5. Add one pointer line to the memory index `~/.claude/projects/-Users-eramadan-gitwork-iac/memory/MEMORY.md` (`- [Title](../../../meetings/summaries/<file>.md) — hook`), or if the memory is about a single decision, a separate memory file. Check no duplicate pointer first.
6. Report: meetings processed, action items for the user, anything needing a decision.

## Rules

- Summaries are for later work: the user will open them to pick up items. Put owners and next steps first.
- Do not invent items the transcript does not show. Mark uncertain items "(unverified)".
- Org/people gossip: note it under its own heading with "not confirmed"; never act on it.
- The summary files are local (`~/.claude/meetings/`, not in the backup allowlist) because they hold internal meeting content. Do not copy them into a Jira/Slack/MR without the user asking.
- Skip trivial test recordings (e.g. "Recording and Collaboration Check") with a one-line summary.

## Limits

- Automatic path: launchd `com.eramadan.hex-meetings-watch` runs `~/.claude/scripts/hex-meetings-watch.py` (headless `claude -p`) on folder changes and every 10 min. It needs Full Disk Access for python3.9 (see memory `feedback-launchd-documents-needs-full-disk-access`). Until granted, every run fails; check `~/.claude/meetings/launchd.log`.
- This skill is the manual path: the user asks, or `~/.claude/CLAUDE.md` says to check at session start.
- Read transcripts in chunks of about 200 lines; the Read guard blocks single reads over 350 lines.
