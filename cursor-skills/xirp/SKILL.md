---
name: xirp
description: 'Manage sessions, projects, and multi-session work through the xirp CLI. Use when the user wants to copy or resume a local Coding Agent session in the desktop app, launch background agents, manage worktrees, or orchestrate multi-session work.'
---

This CLI drives a local orchestrator for background Coding Agent sessions, each with a dedicated agent. A session started from a project runs in a new git worktree of that project by default; a session without a project gets its own folder.

## The command name

Examples below use `xirp`. A desktop app installs its own command name and ships this skill naming the command that machine has.

The public command uses a global default when several desktop editions are installed. Inspect or change it with:

```bash
xirp edition list
xirp edition current
xirp edition use <internal|external|core>
```

These commands list only usable local installations. A Chirp-created session stays pinned to the edition of the app that created it even if `edition use` changes the global default.

## Command reference

Get the command list from the CLI itself, before proposing any command:

```bash
xirp skill
```

That prints the reference for the commands this CLI was actually built with, as Markdown. Read it as part of this skill.

Do not rely on a command list memorised from elsewhere, including an older copy of this skill. Chirp ships in editions that serve different feature sets, and unsupported commands are absent from the binary rather than merely disabled. `xirp skill` is compiled from the same table the CLI dispatches on, so it cannot name a command this CLI lacks, and it needs no running daemon.

If it fails because no `xirp` is on `PATH`, say the CLI is not installed rather than guessing at commands.

The workflows below hold for every edition, and the commands they use are core ones that every edition has. They are written out because a workflow is more than a command list. Anything outside them, and the exact options for these, come from `xirp skill` and `xirp <command> --help`.

## Import this terminal's Coding Agent session

When the user asks to import, move, open, continue, or resume the Coding Agent session running in this terminal, first run the local-only, non-mutating preview:

```bash
xirp session import --preview --json
```

If a long-running terminal inherited an older command earlier on `PATH`, or the bare command does not expose `session import`, retry the preview with the absolute path of the installed command (a desktop app puts it in `~/.local/bin`). Never run `xirp update` to recover from a missing or outdated command: packaged-app updates and CLI repair are owned by the desktop app.

Claude Code, Codex, and Cursor expose native session IDs that the preview detects automatically. Gemini and pi do not, so the preview cannot tell it is running inside one; retry it naming the agent, for example `xirp session import --source-harness pi --preview --json`. Keep the successful `--source-harness` option on the final import command below. Squab resolves that agent's newest session for the current directory, so do not invent a session ID. In the internal edition, Xirp Agent sessions can be imported with `--source-harness snipe --session-id <native-session-id>`; use the id shown by the agent's `/info` command instead of guessing the newest session when several share a directory. Keep both options on the final import command. The desktop app's **Import from Coding Agents** dialog also discovers Xirp Agent projects and recent history.

Use the preview metadata and the conversation context to propose a short, descriptive session name. Prefer an existing meaningful native/tab name when the preview has one; otherwise improve its deterministic folder/harness/ID suggestion based on the task. The local project is inferred from the current directory and the real import registers it automatically when needed: do not run `xirp project add`, list local projects, or ask the user to select one.

The preview must stay local and must not inspect Portal. Ask one concise confirmation question for the proposed session name. Let the user approve it or supply another name.

After the name is confirmed, import and open the local session:

```bash
# to file the session away
xirp session import --name "<confirmed name>" --open
# to carry the conversation on in the app
xirp session import --name "<confirmed name>" --open --resume
```

Use `--resume` when the user asked to continue or resume the conversation rather than only file it away. The session then opens running under the agent it was imported from, instead of stopped behind a Resume button. Say that this terminal's own agent still holds the same transcript, so the user should end it here before continuing in the desktop app.

Codex command sandboxes may block local daemon access. If a command fails with `Could not connect to Chirp daemon` while the app is running, retry that same command with local network approval. Do not change the selected edition or daemon as a workaround.

`--open` asks the OS to launch the custom protocol because chat renderers may not make `web+chirp://` links clickable. Relay the direct desktop URI as a fallback, outside a code block.

Import registers the existing transcript as a managed session; it does not launch or attach a Coding Agent, so this terminal keeps running untouched. Without `--resume` the imported session arrives stopped and resumable — continue it in the desktop app, or from a terminal with `xirp session attach <session-id>`.

## Sessions

Create a session:

```bash
xirp session new --goal "fix auth bug" --new-branch jd/fix-auth
```

Options:

- `--goal <text>`: prompt for the agent (required)
- `--project <path-or-id>`: target project (default: `$CHIRP_PROJECT_ID` or CWD)
- `--name <text>`: custom session name
- `--new-branch <name>`: branch of the new worktree, which Studio creates before the agent starts (default: auto-generated)
- `--base-branch <name>`: base for new branch (default: project's default branch)
- `--worktree <id>`: run in an existing worktree of the project, in place
- `--no-worktree`: run in the project folder (no worktree)
- `--here`: run in the current directory and branch as-is, with or without a project
- `--prepare-worktree <repository-id>`: have Studio prepare a worktree of this repository in the session's own folder (repeatable); only for a session without a project, so not with `--project`
- `--foreground`: auto-focus the new session
- `--no-terminal`: use SDK mode instead of terminal
- `--depends-on [id]`: queue until a parent session finishes (default: `$CHIRP_SESSION_ID`); the parent may belong to another project
- `--tag <key:val>`: add tag (repeatable)
- `--harness <name>`: pick the Coding Agent
- `--model <name>`: model override (requires `--harness`)
- `--profile <name>`: Codex configuration profile (requires `--harness codex`)
- `--json`: output JSON

`--worktree`, `--no-worktree` and `--here` exclude each other, and `--new-branch` and `--base-branch` only name a new worktree. The CLI refuses a conflicting combination before it starts anything.

After every `xirp session new`, give the user a Markdown link to the new session whose text is the session name, outside a code block, for example `[fix auth bug](xirp-internal://launch?action=open-session&sessionId=<id>)`. Never give a bare URL. Take the URL from the command's `Open:` line (or `links.desktop` with `--json`) when present. Otherwise build it from the session ID with the edition's scheme: `xirp-internal://` for the internal app, `xirp://` for the external app, `chirp://` for legacy Chirp installs.

Launch with the configured default harness and the normal terminal launch mode:
do not add `--harness` or `--no-terminal` unless the user explicitly requests
that override, and do not preemptively probe a fresh session for a trust prompt.
If a session actually stalls at its harness's trust dialog while `session list`
still shows it as running, handle it then rather than switching harness: find
the edition-specific session name with `tmux list-sessions`, then read its first
output with `tmux capture-pane -pt <session-name> -S -5`. The accept key is
agent-specific: bare `Enter` answers the Claude and Codex folder-trust prompts,
`a` answers Cursor's Workspace Trust Required dialog. Accepting trust activates
the project's permission rules, so for a real project it is the user's decision:
ask the user before accepting trust for a project.

Queue work in another project from the current session:

```bash
xirp session new --project other-project --goal "continue there" --depends-on
```

Tip: use `/rename <title>` as a shortcut to rename the current session.

## Tips

- Use `--new-branch` with Linear's `gitBranchName` so Linear auto-links: `xirp session new --goal "..." --new-branch <user>/wsn-123-fix-thing`
- Sessions started from a project run in their own new worktree by default, so several can run in parallel.
- Use `--depends-on` to chain sessions so child waits for parent to finish.
- Use `--foreground` to auto-focus, otherwise sessions run in the background.
- Inside a managed session, `$CHIRP_SESSION_ID` and `$CHIRP_PROJECT_ID` are set automatically.
