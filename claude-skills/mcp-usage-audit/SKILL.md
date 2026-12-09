---
name: mcp-usage-audit
description: Use when asked which MCP servers or connectors are used or unused, to cut MCP tool context, to deactivate or remove unused MCP servers, or to measure what a disable saves in /context - "which MCP did I use this month", "what can I turn off", "deactivate unused connectors", "MCP tools eat my context", "/context shows MCP tools big". Read-only tally first, then config edits with backups.
---

# MCP usage audit and deactivation

Goal: know which MCP servers/connectors were used in a window (default 30 days), turn off the rest, and check the context saving. Lessons from the 2026-12-03 run.

## 1. Tally usage (read-only)

```bash
python3 -I ~/.claude/scripts/mcp-usage-audit.py                 # last 30 days, today
python3 -I ~/.claude/scripts/mcp-usage-audit.py --days 14       # other window
python3 -I ~/.claude/scripts/mcp-usage-audit.py --json > <scratchpad>/mcp.json
python3 -I ~/.claude/scripts/mcp-usage-audit.py --selftest
```

- Source: `~/.claude/projects/**/*.jsonl` (about 6.6k transcripts). Counts only `tool_use` blocks named `mcp__<server>__<tool>`.
- Output has two sections: used in window (with last-used date and per-tool counts), and only-before-window (with first/last dates). A server in neither list has zero recorded calls. Those are candidates too, and the script can't see them.
- Calls made outside these transcripts (other machines, other apps, the Claude.ai web app) are not counted. Say so when you report.
- `ccd_turn` / `ccd_*` are app plumbing, not user choices. Don't propose disabling them.

## 2. Find where each server is configured

Servers come from different places. Turn off each one where it lives:

| Source | Where | How to deactivate |
|---|---|---|
| User-scope `mcpServers` | `~/.claude/settings.json` top level | delete the key (back up first) |
| Per-project `mcpServers` | `~/.claude.json` → `projects.<path>.mcpServers` | delete the key (back up first) |
| Top-level `mcpServers` in `~/.claude.json` | `ascender`, `laya`, `obsidian`, `qmd`, `superagent` | same, but check the usage tally first |
| Project `.mcp.json` | repo root | `disabledMcpjsonServers` or delete the entry |
| Plugins | `~/.claude/settings.json` → `enabledPlugins` | set `"<plugin>@<market>": false` |
| claude.ai connectors (Figma, Gmail, Slack, Google Calendar, Meetings, Lucid, Drive, Docs, Data...) | account-level | `mcp__ccd_connectors__set_session_connector_enabled` (load with ToolSearch first) |
| App-built servers (Claude_Preview, iOS simulator, Control Chrome) | not in any file found | cannot disable from here; say so |

Inspect with a script, not by eye:

```bash
python3 -I ~/.claude/scripts/mcp-usage-audit.py --json   # usage
# config summary: read ~/.claude.json and settings.json with python -I and print mcpServers per project
```

## 3. Deactivate (config files)

1. Back up both files first, to the scratchpad, with a timestamp.
2. Remove only servers with no calls in the window. Keep servers used in the window, even if they fail to connect now (e.g. `ascender` 11-24 and `obsidian` 12-01 were used, and are only failing to connect).
3. Re-run the config summary and confirm the removed keys are gone.
4. Rollback = copy the backup back.

Edit JSON with python (`json.load` / `json.dump(indent=2)`), not sed.

Note: `~/.claude.json` is large and changes during sessions. Read and write it in one short script, right after the tally.

## 4. Deactivate (claude.ai connectors)

- `session_connectors_status` lists connectors with ids. Use the id or name.
- `set_session_connector_enabled` with `enabled: false`. The tool says the switch is saved **for the user's account**, so new sessions start with it off too. Tell the user this.
- Tools are removed when the turn ends.
- Ask before turning off anything the user hasn't named. Usage counts alone don't decide it (Gmail had 9 calls in 30 days and was left on until asked).

## 5. Check the saving

- The `/context` view shows "MCP tools" (loaded) and "MCP tools (deferred)". Deferred schemas cost only their names until a tool is loaded. Loaded tools are what actually cost window space.
- Compare before and after from a **new** session. Removed config and connectors only apply to sessions started afterwards. The current session still carries them.
- Expected size on 12-03: disabling Figma, Google Calendar and Meetings dropped the loaded MCP tools by only about 0.5K and total context by about 1.8K. Deferred listed size fell by about 64K. Most of the saving shows up in new sessions.
- Listed sizes per connector (e.g. Figma ~50K, Gmail ~35K) come from the `/context` breakdown. They are the full schema, which only loads when the connector is on.

## 6. Report

- Used-in-window table, then the disabled list with where each was removed from, then what stayed and why, then the saving measured or estimated (say which).
- Name what you could not change (app-built servers, unknown sources) and what you did not count (other machines).
- Backup paths and rollback.

Related: [[feedback_list_only_answer_when_asked]] (lists as tables), memory `mcp_unused_connectors_disable_2026_12_03`.
