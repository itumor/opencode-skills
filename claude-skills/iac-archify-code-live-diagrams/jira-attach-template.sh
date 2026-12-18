#!/usr/bin/env bash
# Attach files matching $GLOB (default "0*.png *.zip") in this dir to $KEY and post comment.txt ONCE.
# Re-run safe: skips files already attached and skips the comment if one already embeds the first file name.
# Needs VPN + JIRA_TOKEN. Usage: KEY=COINT-1 [GLOB='lucid-*.png'] bash attach.sh [--dry-run]
set -euo pipefail
cd "$(dirname "$0")"
KEY=${KEY:?set KEY=<jira key>}
API=https://jira.eisgroup.com/rest/api/2
: "${JIRA_TOKEN:?export JIRA_TOKEN first}"
read -r -a files <<<"$(echo ${GLOB:-0*.png *.zip})"
if [[ "${1:-}" == "--dry-run" ]]; then printf 'would attach %s\n' "${files[@]}"; echo "comment: $(wc -c < comment.txt) bytes"; exit 0; fi
code=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $JIRA_TOKEN" "$API/issue/$KEY?fields=key")
[[ $code == 200 ]] || { echo "GET $KEY -> $code (302 = VPN down)"; exit 1; }
tmp=$(mktemp -d)
curl -s -H "Authorization: Bearer $JIRA_TOKEN" "$API/issue/$KEY?fields=attachment,comment" > "$tmp/issue.json"
have=$(jq -r '.fields.attachment[].filename' "$tmp/issue.json")
for f in "${files[@]}"; do
  if grep -qxF "$f" <<<"$have"; then echo "skip (already attached) $f"; continue; fi
  code=$(curl -s -o /dev/null -w '%{http_code}' -X POST -H "Authorization: Bearer $JIRA_TOKEN" \
    -H 'X-Atlassian-Token: no-check' -F "file=@$f" "$API/issue/$KEY/attachments")
  echo "$code $f"; [[ $code == 200 ]] || exit 1
done
marker=${files[0]}
if jq -e --arg m "$marker" '[.fields.comment.comments[].body | contains($m)] | any' "$tmp/issue.json" >/dev/null; then
  echo "skip comment (one already embeds $marker)"; exit 0; fi
jq -n --rawfile b comment.txt '{body:$b}' > "$tmp/c.json"
code=$(curl -s -o "$tmp/c.out" -w '%{http_code}' -X POST -H "Authorization: Bearer $JIRA_TOKEN" \
  -H 'Content-Type: application/json' --data @"$tmp/c.json" "$API/issue/$KEY/comment")
echo "comment $code $(jq -r '.self // .errorMessages' "$tmp/c.out")"
