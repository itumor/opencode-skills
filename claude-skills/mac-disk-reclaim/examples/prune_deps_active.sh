#!/usr/bin/env bash
set -u

MODE="dry-run"
if [ "${1-}" = "--execute" ]; then
  MODE="execute"
fi
MANIFEST="/Users/eramadan/Documents/disk-cleanup-2026-12-01"
if [ "$MODE" = "execute" ]; then
  mkdir -p -- "$MANIFEST" || exit 1
fi

REPOS=(
  "/Users/eramadan/autumnandwool"
  "/Users/eramadan/gitwork/nod"
  "/Users/eramadan/opendot/OpenDots"
  "/Users/eramadan/gitwork/ascender"
  "/Users/eramadan/a2ui-labs"
  "/Users/eramadan/agentic-os-test/agentic-os"
  "/Users/eramadan/GitRepo/nanoclaw"
  "/Users/eramadan/account-vending-test"
  "/Users/eramadan/account-vending-test/account-vending"
  "/Users/eramadan/gitwork/claude-code-mods"
  "/Users/eramadan/commonly"
)

n_ok=0; n_skip=0; n_skip_repo=0; total_kb=0; n_removed=0; n_failed=0

skip_repo() { printf 'SKIP-REPO\t%s\t%s\n' "$1" "$2"; n_skip_repo=$((n_skip_repo + 1)); }
skip() { printf 'SKIP\t%s\t%s\n' "$1" "$2"; n_skip=$((n_skip + 1)); }

# true if $1 equals $2 or is inside $2
under() { [ "$1" = "$2" ] && return 0; [ "$2" = "/" ] && return 0; case "$1" in "$2"/*) return 0 ;; esac; return 1; }

# process working directories (computed once)
CWDS=$(lsof -a -d cwd -Fn 2>/dev/null | sed -n 's/^n//p' | sort -u)

# docker bind-mount sources, running or stopped (computed once)
BINDS=""
if docker info >/dev/null 2>&1; then
  for cid in $(docker ps -aq); do
    BINDS+=$(docker inspect --format '{{range .Mounts}}{{if eq .Type "bind"}}{{.Source}}{{"\n"}}{{end}}{{end}}' "$cid")$'\n'
  done
else
  echo "NOTE docker not reachable, bind-mount gate not applied"
fi

for repo in "${REPOS[@]}"; do
  if [ ! -d "$repo" ] || [ ! -e "$repo/.git" ]; then
    skip_repo "$repo" "not a directory or no .git"
    continue
  fi
  running=$(pgrep -f "$repo")
  if [ -n "$running" ]; then
    skip_repo "$repo" "process running (pid $(printf '%s' "$running" | tr '\n' ' '))"
    continue
  fi
  cwdhit=""
  while IFS= read -r c; do
    [ -n "$c" ] || continue
    if under "$c" "$repo"; then cwdhit="$c"; break; fi
  done <<< "$CWDS"
  if [ -n "$cwdhit" ]; then
    skip_repo "$repo" "process cwd inside repo: $cwdhit"
    continue
  fi
  bindhit=""
  while IFS= read -r b; do
    [ -n "$b" ] || continue
    if under "$b" "$repo" || under "$repo" "$b"; then bindhit="$b"; break; fi
  done <<< "$BINDS"
  if [ -n "$bindhit" ]; then
    skip_repo "$repo" "docker bind mount overlaps repo: $bindhit"
    continue
  fi

  realrepo=$(cd -- "$repo" && pwd -P)

  while IFS= read -r folder; do
    [ -n "$folder" ] || continue
    base=$(basename -- "$folder")
    parent=$(dirname -- "$folder")

    if [ -L "$folder" ]; then
      skip "$folder" "symlink"
      continue
    fi
    real=$(cd -- "$folder" && pwd -P)
    case "$real" in
      "$realrepo"/*) ;;
      *) skip "$folder" "real path $real not under repo $realrepo"; continue ;;
    esac
    tracked=$(git -C "$repo" ls-files -- "$folder" | head -1)
    if [ -n "$tracked" ]; then
      skip "$folder" "git tracks files inside: $tracked"
      continue
    fi

    evidence=""; cmd=""; kind="$base"
    case "$base" in
      node_modules)
        if [ ! -f "$parent/package.json" ]; then
          skip "$folder" "no package.json in parent"; continue
        fi
        for lf in package-lock.json npm-shrinkwrap.json yarn.lock pnpm-lock.yaml bun.lock bun.lockb; do
          if [ -f "$parent/$lf" ]; then evidence="$parent/$lf"; break; fi
          if [ -f "$repo/$lf" ]; then evidence="$repo/$lf"; break; fi
        done
        if [ -z "$evidence" ]; then
          skip "$folder" "no lockfile (parent or repo root)"; continue
        fi
        # lockfile at repo root (workspaces): rebuild from the root, not the sub-folder
        case "$evidence" in
          "$parent"/*) lfdir="$parent" ;;
          *) lfdir="$repo" ;;
        esac
        case "$(basename -- "$evidence")" in
          package-lock.json|npm-shrinkwrap.json) cmd="npm ci" ;;
          yarn.lock) cmd="yarn install --frozen-lockfile" ;;
          pnpm-lock.yaml) cmd="pnpm install --frozen-lockfile" ;;
          bun.lock|bun.lockb) cmd="bun install --frozen-lockfile" ;;
        esac
        ;;
      .terraform)
        tf=$(find "$parent" -maxdepth 1 -name '*.tf' -print -quit)
        if [ -z "$tf" ]; then
          skip "$folder" "no *.tf in parent"; continue
        fi
        evidence="$tf"; cmd="terraform init"
        ;;
      .venv|venv)
        if [ ! -f "$folder/pyvenv.cfg" ]; then
          skip "$folder" "no pyvenv.cfg (not a real virtualenv)"; continue
        fi
        req=$(find "$parent" -maxdepth 1 -name 'requirements*.txt' -print -quit)
        if [ -f "$parent/uv.lock" ]; then
          evidence="$parent/uv.lock"; cmd="uv sync"
        elif [ -f "$parent/poetry.lock" ]; then
          evidence="$parent/poetry.lock"; cmd="poetry install"
        elif [ -n "$req" ]; then
          evidence="$req"; cmd="python3 -m venv $base && $base/bin/pip install -r $(basename -- "$req")"
        elif [ -f "$parent/pyproject.toml" ]; then
          evidence="$parent/pyproject.toml"; cmd="python3 -m venv $base && $base/bin/pip install -e ."
        elif [ -f "$parent/Pipfile" ]; then
          evidence="$parent/Pipfile"; cmd="NO-RULE (Pipfile only)"
        elif [ -f "$parent/setup.py" ]; then
          evidence="$parent/setup.py"; cmd="NO-RULE (setup.py only)"
        else
          skip "$folder" "no requirements/pyproject/uv.lock/poetry.lock/Pipfile/setup.py in parent"; continue
        fi
        ;;
      *)
        skip "$folder" "unknown kind $base"; continue ;;
    esac

    rebuild="cd ${lfdir:-$parent} && $cmd"
    [ "$kind" = "node_modules" ] || rebuild="cd $parent && $cmd"
    size=$(du -sk -- "$folder" | awk '{print $1}')
    line=$(printf 'OK\t%s\t%s\t%s\t%s\t%s' "$folder" "$size" "$kind" "$evidence" "$rebuild")
    printf '%s\n' "$line"
    n_ok=$((n_ok + 1)); total_kb=$((total_kb + size))

    if [ "$MODE" = "execute" ]; then
      # 1. manifest line
      printf '%s\n' "$line" >> "$MANIFEST/manifest-active.tsv"

      # 2. pip freeze for virtualenvs
      case "$base" in
        .venv|venv)
          rel="${folder#"$repo"/}"
          san=$(printf '%s' "$rel" | sed 's/[^A-Za-z0-9._-]/_/g')
          pf="$MANIFEST/pipfreeze-$(basename -- "$repo")-$san.txt"
          "$folder/bin/python" -m pip freeze > "$pf" 2>&1 </dev/null
          prc=$?
          if [ "$prc" -ne 0 ]; then echo "pip freeze exit $prc" >> "$pf"; fi
          ;;
      esac

      # 3. re-check before deleting
      recheck=1
      case "$base" in node_modules|.terraform|.venv|venv) ;; *) recheck=0 ;; esac
      rp=""
      if [ -d "$folder" ] && [ ! -L "$folder" ]; then rp=$(cd -- "$folder" && pwd -P); fi
      case "$rp" in /Users/eramadan/*) ;; *) recheck=0 ;; esac
      case "$rp" in "$realrepo"/*) ;; *) recheck=0 ;; esac

      if [ "$recheck" -ne 1 ]; then
        echo "FAILED $folder re-check failed (real path: $rp)"
        n_failed=$((n_failed + 1))
      elif err=$(rm -rf -- "$folder" 2>&1); then
        echo "REMOVED $folder"
        n_removed=$((n_removed + 1))
      else
        echo "FAILED $folder $err"
        n_failed=$((n_failed + 1))
      fi
    fi
  done < <(find "$repo" -maxdepth 6 \( -name .git -prune \) -o -type d \( -name node_modules -o -name .terraform -o -name .venv -o -name venv \) -print -prune)
done

echo "TOTAL mode=$MODE OK=$n_ok SKIP=$n_skip SKIP-REPO=$n_skip_repo OK_KB=$total_kb OK_GB=$(awk -v k="$total_kb" 'BEGIN{printf "%.2f", k/1048576}')"
if [ "$MODE" = "execute" ]; then
  echo "TOTAL REMOVED=$n_removed FAILED=$n_failed"
fi
