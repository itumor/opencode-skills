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
  "/Users/eramadan/Synapse"
  "/Users/eramadan/GitRepo/nanoclaw"
  "/Users/eramadan/GitRepo/localrpot"
  "/Users/eramadan/GitRepo/LVA2"
  "/Users/eramadan/GitRepo/lvcodex"
  "/Users/eramadan/GitRepo/CAA"
  "/Users/eramadan/GitRepo/fast"
  "/Users/eramadan/agentic-os-test/agentic-os"
  "/Users/eramadan/kimchi-voice"
  "/Users/eramadan/GitRepo/workshop"
  "/Users/eramadan/GitRepo/N8n-law"
  "/Users/eramadan/GitRepo/AWS-vault"
  "/Users/eramadan/tools/cursor-agent-mcp"
  "/Users/eramadan/GitRepo/newchatlaw"
)

n_ok=0; n_skip=0; n_skip_repo=0; total_kb=0; n_removed=0; n_failed=0

skip_repo() { printf 'SKIP-REPO\t%s\t%s\n' "$1" "$2"; n_skip_repo=$((n_skip_repo + 1)); }
skip() { printf 'SKIP\t%s\t%s\n' "$1" "$2"; n_skip=$((n_skip + 1)); }

for repo in "${REPOS[@]}"; do
  if [ ! -d "$repo" ] || [ ! -e "$repo/.git" ]; then
    skip_repo "$repo" "not a directory or no .git"
    continue
  fi
  last=$(git -C "$repo" log -1 --format=%cs)
  if [ -z "$last" ]; then
    skip_repo "$repo" "no commit date"
    continue
  fi
  if [[ "$last" > "2026-10-01" ]]; then
    skip_repo "$repo" "last commit $last (on or after 2026-10-02)"
    continue
  fi
  newer=$(find "$repo" \( -name node_modules -o -name .terraform -o -name .venv -o -name venv -o -name .git \) -prune -o -type f -newermt "2026-10-02" -print -quit)
  if [ -n "$newer" ]; then
    skip_repo "$repo" "file modified on/after 2026-10-02: $newer"
    continue
  fi
  running=$(pgrep -f "$repo")
  if [ -n "$running" ]; then
    skip_repo "$repo" "process running (pid $(printf '%s' "$running" | tr '\n' ' '))"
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

    rebuild="cd $parent && $cmd"
    size=$(du -sk -- "$folder" | awk '{print $1}')
    line=$(printf 'OK\t%s\t%s\t%s\t%s\t%s' "$folder" "$size" "$kind" "$evidence" "$rebuild")
    printf '%s\n' "$line"
    n_ok=$((n_ok + 1)); total_kb=$((total_kb + size))

    if [ "$MODE" = "execute" ]; then
      # 1. manifest line
      printf '%s\n' "$line" >> "$MANIFEST/manifest.tsv"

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
