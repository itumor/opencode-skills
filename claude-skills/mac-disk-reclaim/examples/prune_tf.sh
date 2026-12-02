#!/usr/bin/env bash
# prune_tf.sh - remove Terraform provider/module caches.
# Dry run by default. Pass --execute as the first argument to delete.
set -u

MODE="dry"
if [ "${1-}" = "--execute" ]; then
  MODE="execute"
fi

# Hard-coded scope roots (job dirs resolved with ls -d on 2026-12-01)
WT_ROOT="/Users/eramadan/.claude/harness/iac/worktrees"
JOB826="/Users/eramadan/.claude/jobs/826f77a2"
JOBA1C="/Users/eramadan/.claude/jobs/a1c80ffe"
MANIFEST_DIR="/Users/eramadan/Documents/disk-cleanup-2026-12-01"
MANIFEST="$MANIFEST_DIR/terraform-dirs-removed.tsv"

OK_N=0
SKIP_N=0
OK_KB=0
REMOVED_N=0
FAILED_N=0
S1_N=0; S1_KB=0
S2_N=0; S2_KB=0
S3_N=0; S3_KB=0

# B. Global gate: no IaC/job process may be running (both modes)
BUSY=$( { pgrep -f "harness/iac/worktrees"; pgrep -f "\.claude/jobs"; pgrep -x terraform; } | tr '\n' ' ' )
if [ -n "$BUSY" ]; then
  echo "ABORT process running: ${BUSY% }"
  exit 1
fi

real_of() {
  (cd -P "$1" && pwd -P)
}

gb() {
  awk -v k="$1" 'BEGIN { printf "%.2f", k / 1048576 }'
}

skip() {
  SKIP_N=$((SKIP_N + 1))
  printf 'SKIP\t%s\t%s\n' "$1" "$2"
}

REAL_WT=$(real_of "$WT_ROOT")
REAL_J826=$(real_of "$JOB826")
REAL_JA1C=$(real_of "$JOBA1C")
if [ -z "$REAL_WT" ] || [ -z "$REAL_J826" ] || [ -z "$REAL_JA1C" ]; then
  echo "ABORT cannot resolve root paths"
  exit 1
fi

if [ "$MODE" = "execute" ]; then
  mkdir -p -- "$MANIFEST_DIR" || { echo "ABORT cannot create $MANIFEST_DIR"; exit 1; }
fi
echo "# mode=$MODE"

# G. Record then delete one OK item (execute mode only); always prints its OK line
finish_ok() {
  # $1 scope  $2 dir  $3 size_kb  $4 TSV line  $5 required basename
  local scope="$1" d="$2" kb="$3" line="$4" want="$5"
  local rr err rc
  OK_N=$((OK_N + 1))
  OK_KB=$((OK_KB + kb))
  case "$scope" in
    S1) S1_N=$((S1_N + 1)); S1_KB=$((S1_KB + kb)) ;;
    S2) S2_N=$((S2_N + 1)); S2_KB=$((S2_KB + kb)) ;;
    S3) S3_N=$((S3_N + 1)); S3_KB=$((S3_KB + kb)) ;;
  esac
  printf '%s\n' "$line"
  if [ "$MODE" != "execute" ]; then
    return 0
  fi
  if ! printf '%s\n' "$line" >> "$MANIFEST"; then
    FAILED_N=$((FAILED_N + 1))
    echo "FAILED $d manifest append failed, nothing deleted"
    return 0
  fi
  if [ -L "$d" ] || [ ! -d "$d" ]; then
    FAILED_N=$((FAILED_N + 1))
    echo "FAILED $d not a real directory at execute time"
    return 0
  fi
  if [ "${d##*/}" != "$want" ]; then
    FAILED_N=$((FAILED_N + 1))
    echo "FAILED $d basename is not $want"
    return 0
  fi
  rr=$(real_of "$d")
  case "$rr" in
    "$REAL_WT"/*|"$REAL_J826"/*|"$REAL_JA1C"/*) ;;
    *)
      FAILED_N=$((FAILED_N + 1))
      echo "FAILED $d real path outside hard-coded roots ($rr)"
      return 0
      ;;
  esac
  err=$(rm -rf -- "$d" 2>&1)
  rc=$?
  if [ "$rc" -eq 0 ]; then
    REMOVED_N=$((REMOVED_N + 1))
    echo "REMOVED $d"
  else
    FAILED_N=$((FAILED_N + 1))
    echo "FAILED $d $err"
  fi
  return 0
}

# PY_BACKEND: prints .backend.type of a .terraform/terraform.tfstate, "none" if absent, exit 1 if unreadable
PY_BACKEND='import json, sys
try:
    b = json.load(open(sys.argv[1])).get("backend")
    t = b.get("type") if isinstance(b, dict) else None
    print(t if isinstance(t, str) and t else "none")
except Exception:
    sys.exit(1)'

# C/D/E: gates and output for one .terraform candidate
process_tf() {
  local scope="$1" root="$2" d="$3"
  local parent rroot rreal rel top f tracked backend ws kb line

  # D1 symlink / real path under root
  if [ -L "$d" ]; then skip "$d" "symlink"; return 0; fi
  if [ ! -d "$d" ]; then skip "$d" "not a directory"; return 0; fi
  rroot=$(real_of "$root")
  rreal=$(real_of "$d")
  if [ -z "$rroot" ] || [ -z "$rreal" ]; then skip "$d" "cannot resolve real path"; return 0; fi
  case "$rreal" in
    "$rroot"/*) ;;
    *) skip "$d" "real path outside root ($rreal)"; return 0 ;;
  esac

  # D2 basename
  if [ "${d##*/}" != ".terraform" ]; then skip "$d" "basename is not .terraform"; return 0; fi
  parent="${d%/*}"

  # D3 local state next to it
  if [ -n "$(find "$parent" -maxdepth 1 -type f -name 'terraform.tfstate*' -print -quit)" ]; then
    skip "$d" "local state in parent"; return 0
  fi

  # D4 unexpected content
  f=$(find "$d" -mindepth 1 -maxdepth 1 -type f ! -name terraform.tfstate ! -name environment ! -name .terraform.lock.hcl -print | head -1)
  if [ -n "$f" ]; then skip "$d" "unexpected file at depth 1: $f"; return 0; fi
  f=$(find "$d" -mindepth 2 -name '*tfstate*' -print | head -1)
  if [ -n "$f" ]; then skip "$d" "state file inside: $f"; return 0; fi
  f=$(find "$d" \( -name '*.tfplan' -o -name '*.plan' -o -name 'tfplan*' \) -print | head -1)
  if [ -n "$f" ]; then skip "$d" "plan file: $f"; return 0; fi

  # D5 git-tracked files inside
  if git -C "$parent" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    if ! tracked=$(git -C "$parent" --no-optional-locks ls-files -- .terraform 2>&1); then
      skip "$d" "git ls-files failed: $tracked"; return 0
    fi
    tracked=$(printf '%s\n' "$tracked" | head -1)
    if [ -n "$tracked" ]; then skip "$d" "git tracks: $tracked"; return 0; fi
  else
    printf 'NOTE\t%s\tparent is not in a git work tree, git check not applicable\n' "$d"
  fi

  # D6 S1 only: recent work in the worktree
  if [ "$scope" = "S1" ]; then
    rel="${rreal#"$rroot"/}"
    top="${rel%%/*}"
    f=$(find "$rroot/$top" \( -name .git -o -name .terraform \) -prune -o -type f -newermt "2026-11-29" -print -quit)
    if [ -n "$f" ]; then skip "$d" "recent work: $f"; return 0; fi
  fi

  # E backend (from .terraform/terraform.tfstate) and gate 7
  backend="none"
  if [ -f "$d/terraform.tfstate" ]; then
    if ! backend=$(/usr/bin/python3 -I -c "$PY_BACKEND" "$d/terraform.tfstate"); then
      skip "$d" "backend file unreadable"; return 0
    fi
  fi
  if [ "$backend" = "local" ]; then skip "$d" "local backend"; return 0; fi

  ws="default"
  if [ -f "$d/environment" ]; then
    ws=$(tr -d '\r\n\t' < "$d/environment")
    [ -n "$ws" ] || ws="(empty)"
  fi

  kb=$(du -sk "$d" | awk '{print $1}')
  line=$(printf 'OK\t%s\t%s\t%s\t%s\trebuild: cd %s && terraform init' "$d" "$kb" "$backend" "$ws" "$parent")
  finish_ok "$scope" "$d" "$kb" "$line" ".terraform"
  return 0
}

# F: S3 plugin cache
process_tfcache() {
  local d="$JOBA1C/tmp/tfcache" rr f kb line
  if [ ! -e "$d" ]; then skip "$d" "missing"; return 0; fi
  if [ -L "$d" ] || [ ! -d "$d" ]; then skip "$d" "not a real directory"; return 0; fi
  if [ "${d##*/}" != "tfcache" ]; then skip "$d" "basename is not tfcache"; return 0; fi
  rr=$(real_of "$d")
  case "$rr" in
    "$REAL_JA1C"/*) ;;
    *) skip "$d" "real path outside job dir ($rr)"; return 0 ;;
  esac
  f=$(find "$d" \( -name '*.tfstate*' -o -name '*.tf' \) -print | head -1)
  if [ -n "$f" ]; then skip "$d" "terraform state or config inside: $f"; return 0; fi
  kb=$(du -sk "$d" | awk '{print $1}')
  line=$(printf 'OK\t%s\t%s\tplugin-cache\t-\trebuild: providers download again on next terraform init' "$d" "$kb")
  finish_ok "S3" "$d" "$kb" "$line" "tfcache"
  return 0
}

# C: S1 candidates
S1_CANDS=$(find "$WT_ROOT" -maxdepth 10 \( -type d -o -type l \) -name .terraform -prune -print)
while IFS= read -r d; do
  [ -n "$d" ] || continue
  process_tf "S1" "$WT_ROOT" "$d"
done <<< "$S1_CANDS"

# C: S2 candidates
S2_ROOT="$JOB826/tmp"
S2_CANDS=$(find "$S2_ROOT" -maxdepth 10 \( -type d -o -type l \) -name .terraform -prune -print)
while IFS= read -r d; do
  [ -n "$d" ] || continue
  process_tf "S2" "$S2_ROOT" "$d"
done <<< "$S2_CANDS"

# F: S3
process_tfcache

# H: totals
echo "SCOPE S1 ok=$S1_N kb=$S1_KB gb=$(gb "$S1_KB")"
echo "SCOPE S2 ok=$S2_N kb=$S2_KB gb=$(gb "$S2_KB")"
echo "SCOPE S3 ok=$S3_N kb=$S3_KB gb=$(gb "$S3_KB")"
if [ "$MODE" = "execute" ]; then
  echo "EXEC removed=$REMOVED_N failed=$FAILED_N"
fi
echo "TOTAL mode=$MODE OK=$OK_N SKIP=$SKIP_N OK_KB=$OK_KB OK_GB=$(gb "$OK_KB")"
