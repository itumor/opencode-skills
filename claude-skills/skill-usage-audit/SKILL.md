---
name: skill-usage-audit
description: Use when asked which Claude Code skills are used or unused, to clean up old skills, to check the last 30 or 90 days of skill use, or whether a skill can be deleted - "which skills did I use", "what skills can I delete", "skills older than 3 months", "skill cleanup", "unused skills". Read-only audit; never deletes.
---

# Skill usage audit

Run the read-only audit, then report. Never delete or move a skill without the user's explicit yes.

1. Run the tool (about 70 s; use a background run if the shell timeout is short):

```bash
python3 -I /Users/eramadan/.claude/scripts/skill-usage-audit.py --days 30 --out /private/tmp/claude-502/s/505007234566/scratchpad/audit30
```

Use `--days 90` for a 3-month view. The report is written to `<out>/report.md`, with `usage.tsv` alongside it.

2. Report with these buckets:
   - Used in window.
   - Older, plugin-provided (no folder; uninstall the plugin to remove).
   - Older, no folder (stale name from transcripts; nothing to delete).
   - Older, local, named in `gitwork/iac/CLAUDE.md` routing: keep.
   - Older, local, named by other skills or memory: keep check, list who names it.
   - Older, local, named by nothing: candidate, confirm with the user.

3. Add the cost note: skill descriptions in `/context` (about 9.9K) are the per-session cost. Memory `MEMORY.md` is the bigger lever.

Rules:
- Unused for N days is not a delete signal.
- Archive instead of delete, and only after the user says yes.
- Before touching any skill, grep `~/.claude` and `gitwork/iac/CLAUDE.md` for its name.

Memory: [skill_usage_audit_tool_2026_12_08](../../projects/-Users-eramadan-gitwork-iac/memory/skill_usage_audit_tool_2026_12_08.md).
