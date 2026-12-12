#!/usr/bin/env bash
# Attach a plan's files and post its comment to a Jira issue. Run by the USER, never by an agent.
# Usage: bash jira-push.sh <KEY> <dir> [--dry-run]
# Needs curl and jq. Token: $JIRA_TOKEN, else the JIRA_TOKEN line in ~/.zshrc.
# Test hooks: JIRA_BASE (API base), CURL_BIN (curl replacement).
set -euo pipefail

BASE="${JIRA_BASE:-https://jira.eisgroup.com/rest/api/2}"
CURL="${CURL_BIN:-curl}"

die() { echo "ERROR: $*" >&2; exit 1; }

if [ $# -lt 2 ] || [ $# -gt 3 ]; then
  die "usage: bash jira-push.sh <KEY> <dir> [--dry-run]"
fi
KEY="$1"
DIR="$2"
DRY=0
if [ $# -eq 3 ]; then
  [ "$3" = "--dry-run" ] || die "unknown option: $3"
  DRY=1
fi

KEY_RE='^[A-Z][A-Z0-9]+-[0-9]+$'
if ! [[ "$KEY" =~ $KEY_RE ]]; then
  die "bad issue key: $KEY"
fi

TOKEN="${JIRA_TOKEN:-}"
if [ -z "$TOKEN" ] && [ -f "$HOME/.zshrc" ]; then
  TOKEN="$(grep -o 'JIRA_TOKEN=[^ ]*' "$HOME/.zshrc" | head -1 | cut -d= -f2 | tr -d '"' | tr -d "'" || true)"
fi
[ -n "$TOKEN" ] || die "JIRA_TOKEN not set"

MD="$DIR/$KEY-plan.md"
CMT="$DIR/jira-comment.txt"
PDF="$DIR/$KEY-plan.pdf"
[ -s "$MD" ] || die "missing $MD: run export.js first"
[ -s "$CMT" ] || die "missing $CMT: run export.js first"
if grep -q 'sk=' "$CMT" || grep -q 'sk=' "$MD"; then
  die "plan files contain a share key (sk=): re-run export.js with the clean artifact URL"
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
HDR="$(mktemp "$TMP/hdr.XXXXXX")"
chmod 600 "$HDR"
printf 'Authorization: Bearer %s\n' "$TOKEN" > "$HDR"

# http <METHOD> <url> <outfile> [extra curl args...] -> prints the HTTP code only
http() {
  local method="$1" url="$2" out="$3"
  shift 3
  "$CURL" -sS -o "$out" -w '%{http_code}' -X "$method" -H @"$HDR" "$@" "$url" || true
}

# Step 1: the issue
RESP="$TMP/issue.json"
CODE="$(http GET "$BASE/issue/$KEY?fields=summary,attachment" "$RESP")"
case "$CODE" in
  200) ;;
  302) die "VPN down (redirect to SSO)" ;;
  000|"") die "cannot reach Jira (VPN down or DNS)" ;;
  401) die "token rejected" ;;
  404) die "issue not found: $KEY" ;;
  *) die "GET issue failed, HTTP $CODE" ;;
esac
echo "Issue: $KEY - $(jq -r '.fields.summary' "$RESP")"

# Step 2: attachments (md always, pdf when present; comment text is not attached)
FILES=("$MD")
if [ -f "$PDF" ]; then FILES+=("$PDF"); fi
for f in "${FILES[@]}"; do
  name="$(basename "$f")"
  if jq -e --arg n "$name" '[.fields.attachment[]?.filename] | any(. == $n)' "$RESP" > /dev/null; then
    echo "SKIP attach $name (already attached)"
    continue
  fi
  if [ "$DRY" -eq 1 ]; then
    echo "WOULD attach $name"
    continue
  fi
  OUT="$TMP/attach.out"
  CODE="$(http POST "$BASE/issue/$KEY/attachments" "$OUT" -H 'X-Atlassian-Token: no-check' -F "file=@$f")"
  if [ "$CODE" != "200" ]; then
    cat "$OUT" >&2
    die "attach $name failed, HTTP $CODE"
  fi
  echo "ATTACHED $name"
done

# Step 3: comment, once per plan (marker file holds the Jira comment id)
MARK="$DIR/.jira-comment-posted"
if [ -f "$MARK" ]; then
  echo "SKIP comment (already posted, id $(cat "$MARK"))"
elif [ "$DRY" -eq 1 ]; then
  echo "WOULD comment:"
  cat "$CMT"
else
  BODY="$TMP/comment.json"
  jq -Rs '{body: .}' "$CMT" > "$BODY"
  OUT="$TMP/comment.out"
  CODE="$(http POST "$BASE/issue/$KEY/comment" "$OUT" -H 'Content-Type: application/json' --data-binary @"$BODY")"
  if [ "$CODE" != "201" ]; then
    cat "$OUT" >&2
    die "comment failed, HTTP $CODE"
  fi
  ID="$(jq -r '.id // empty' "$OUT")"
  [ -n "$ID" ] || die "comment posted but no id in the response"
  printf '%s' "$ID" > "$MARK"
  echo "COMMENTED id $ID"
fi

if [ "$DRY" -eq 1 ]; then
  echo "DRY RUN: nothing was posted or changed"
fi
echo "DONE https://jira.eisgroup.com/browse/$KEY"
