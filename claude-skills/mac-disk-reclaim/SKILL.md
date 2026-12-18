---
name: mac-disk-reclaim
description: Use when the Mac is low on disk or the user says "free space", "disk full", "no space left on device", "clean my disk", "manage my disk", "what is eating my disk", "use squirreldisk", or asks how local disk and Google Drive fit together. Read-only scan first, options with measured gain and risk, dry-run delete scripts with a rollback manifest, nothing unique deleted without a second copy.
---

# Mac disk reclaim

Goal: free local space with zero data loss. Delete only what can be rebuilt or downloaded again. Anything unique needs a verified second copy first.

Background and history of earlier fills: memory `macos_disk_full_docker_cache_cleanup`. Drive behaviour and limits: memory `google_drive_desktop_backs_up_documents`.

## Order of work

1. **Scan, read-only.** Workers must not delete, prune, start or stop anything.
   - `df -k /System/Volumes/Data | tail -1` (free space on the data volume; `df /` shows the sealed system volume).
   - `squirreldisk scan <dir> -d 2 -n 40 --json` (CLI at `/usr/local/bin/squirreldisk`; home scan takes about 36 s; never `squirreldisk <dir>` alone, that opens the GUI). JSON: `{name, kind, size, files, children[], more{count,size}}`, sizes in bytes.
   - Drill into `~/.claude` (jobs, harness worktrees, projects), `~/Library/Containers/com.docker.docker`, `~/Documents`, `~/.cache`, `~/Library/Caches`, repo folders.
   - Sparse files: compare `du -sk` (allocated) with `ls -l` (apparent). `Docker.raw` claims 460 GB.
   - Git repos: per repo, uncommitted count, commits on no remote, stashes. Repos with a local-path origin or no remote hold the only copy.
2. **Classify every big item** into one lane:
   - Rebuildable: caches, `node_modules`, `.terraform`, virtualenvs, re-pullable images, model downloads. Delete freely, never store in Drive.
   - Unique: code, session history, volumes, databases. Keep, or copy and verify first.
   - Cloud only: files already streamed from Drive. Nothing to do.
3. **Show options** to the user: measured size, risk, exact command, per option. Mark unmeasured numbers as estimates. The user picks by pasting option cards back (memory `feedback_cleanup_options_page_then_pasted_cards`).
4. **Delete with a dry-run script**, never ad hoc `rm`:
   - A Haiku worker writes the script (dry run by default, `--execute` to delete) and returns the dry-run list plus the script text.
   - The manager reads the script, re-runs the dry run, checks the totals match the reviewed list, then runs `--execute`.
   - Manifest line is written before each delete: path, size, rebuild command.
5. **Verify**: `df` before and after, counts of what was removed and failed, and for Docker the same container and volume counts as before.

## Gates that every delete script carries

Per repository (skip the whole repo):
- a process has the repo path in its command line (`pgrep -f`) or its working directory inside it (`lsof -a -d cwd -Fn`);
- a Docker container bind-mounts a path in it;
- for "cold" passes only: a file outside dependency folders changed in the last 60 days.

Per folder (skip the folder):
- it is a symlink, or its real path is outside the repo;
- git tracks files inside it (`git ls-files -- <dir> | head -1`);
- `node_modules` without a lockfile in the parent or repo root;
- virtualenv without `pyvenv.cfg`, or without requirements / pyproject / lock file next to it. Save `pip freeze` before deleting one;
- `.terraform` with a `terraform.tfstate*` next to it, a plan file inside, a `local` backend, or work in that worktree in the last 2 days.

Before `rm -rf -- "$dir"`: re-check it is a real directory, the basename is exactly the expected name, and the real path starts with a hard-coded root.

Before deleting `.terraform` folders: record every symlink inside them (path and target) and copy each `.terraform/terraform.tfstate` backend pointer to a local folder outside Drive. Hand-made module links to sibling worktrees are not recreated by `terraform init`.

Worked scripts from 2026-12-01 are in `examples/` (`prune_deps.sh`, `prune_deps_active.sh`, `prune_tf.sh`). They have hard-coded repo lists, roots and dates: copy and edit, do not run as they are.

## Docker

- Docker Desktop may be off. Starting it starts every container with a restart policy. Tell the user first.
- `docker system df -v`, then sort images into: used by any container, unused with a registry digest (re-pullable), unused and locally built, dangling.
- Remove only unused re-pullable images, each with `docker rmi <name>`, no `-f`. Write name, image ID, digest and pull command to the manifest first.
- No `prune` of any kind. Reasons: a container here references an image ID that no longer exists, and `docker volume prune` cannot tell a scratch volume from a database.
- Volumes are data. To see what one holds without changing it: `docker run --rm --network none -v <vol>:/v:ro alpine:3.20 sh -c 'du -sk /v; ls -A /v'` (use an image that is already local, do not pull). Report names and sizes only, then ask the user per group. Remove by exact name.
- `Docker.raw` shrinks by itself after removals when `diskTRIM` is on; measure `du -sk` before and after instead of running a reclaim tool.

## Traps met

- A name is not proof of a cache. `~/.cache/huggingface` held a model in use by a local server; `~/.npm/_npx` is not cleared by `npm cache clean --force`. Check what is inside and whether a process has it open (`lsof +D`) before calling it throwaway.
- A worker's `pgrep -f` gate matches the manager's own shell if the command line contains the watched path. Keep those path strings out of the command that launches the script.
- BusyBox `find` in alpine does not accept `-size +20M`; use `+20000k`.
- Do not read file contents under `~/Library/CloudStorage`; that downloads streamed files.
- Root-owned leftovers (for example `/Applications/Docker.app.back.orphaned-*`) need the user's own `sudo`. Never type a password; point the user at the waiting terminal tab.
- The prod-guard hook blocks bash calls that touch a `terraform.tfstate` path under the worktrees. Do not work around it; read the backend type from inside the script.
- Unpushed work blocks worktree removal. Deleting only the `.terraform` folders inside worktrees gets most of the space and loses nothing.

## Hand-back

Table: step, result, GB freed (measured). Then: what was skipped and why, the rollback path (manifest file and rebuild commands), what to check on next use, and what is still open for the user's decision.

## Run log 2026-12-15 (9.7 -> 43 GB free, Docker.raw 71 -> 62 GB)

Done, all user-approved: apps DeepSeek Harness, LibreOffice, DBeaver, Windows App, Muse, Zoom; caches `~/.cache/kimchi`, `~/.cache/codex-runtimes`, `~/Library/Caches/copilot`; Docker paperclip container+image (12 GB)+smoke_data volume, volume `single-node_wazuh_queue` (13.8 GB), untagged `alpine/k8s` x2, untagged `aws-cli`, `pre-commit-terraform:v1.103.0`. Manifest was in the session scratchpad (digests: re-pull from the registry).
Still open: `npm cache clean --force` (6.8 GB), anonymous Docker volumes (~6.5 GB, look inside first), volume `harnessrouter` (7.6 GB, unknown), Codex cache (0.6 GB, held open by ChatGPT.app), gitwork `node_modules`/`.terraform` (21 GB, use dry-run script).

Lessons:
- Root-owned apps (`Windows App.app`, `zoom.us.app`) fail halfway under plain `rm -rf` and leave a broken app. `ls -ld` the owner first; if root, hand the user `sudo rm -rf "<app>"` for their terminal tab.
- `kMDItemLastUsedDate` null means no launch record, not unused. Apps here were all added after Oct, so "long unused" is weeks, not months. Ask before deleting each.
- Stale login items (Podman Desktop with no app installed) go via `osascript -e 'tell application "System Events" to delete login item "<name>"'`.
- `lsof +D <cache>` before deleting: `~/Library/Caches/Codex` is held by ChatGPT.app. Do not delete `~/.cache/qmd` (qmd MCP index).
- `docker rmi <id>` without `-f` is a safe gate: it refused the `kindest/node` `<none>` image used by the running kind cluster.
- Docker volume groups to ask about: named data volumes (wazuh, harnessrouter) vs 64-hex anonymous ones. Never `docker prune`.
- Mac load: Claude app itself and Kandji MDM agent dominate CPU; RAM was fine (62% free). Login items matter more than apps for speed.
- User wants the report as an artifact (page with bars/tables), minimal talk, voice-call driven.
