#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Paperless NGX CLI Helper
# =============================================================================
# Usage: bash paperless.sh <command> [args...]
#
# Requires PAPERLESS_URL and PAPERLESS_TOKEN in the environment.
: "${PAPERLESS_URL:?Set PAPERLESS_URL to your Paperless instance, e.g. https://paperless.example.com}"
: "${PAPERLESS_TOKEN:?Set PAPERLESS_TOKEN to your Paperless API token}"
# =============================================================================

AUTH=(-H "Authorization: Token ${PAPERLESS_TOKEN}" -H "Accept: application/json; version=9")

_curl() {
  local response http_code
  response=$(curl -s -w "\n%{http_code}" "$@" "${AUTH[@]}")
  http_code=$(echo "$response" | tail -1)
  body=$(echo "$response" | sed '$d')

  if [[ "$http_code" -ge 400 ]]; then
    echo "ERROR: HTTP ${http_code}" >&2
    echo "$body" >&2
    return 1
  fi
  echo "$body"
}

_curl_binary() {
  curl -s -f "$@" "${AUTH[@]}"
}

# Build a JSON object of strings: _json_object key value [key value...]
_json_object() {
  python3 -c 'import json, sys; a = sys.argv[1:]; print(json.dumps(dict(zip(a[::2], a[1::2]))))' "$@"
}

cmd_search() {
  local query="${1:?Usage: search <query> [page]}"
  local page="${2:-1}"
  local encoded_query
  encoded_query=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1]))' "$query")
  local result
  result=$(_curl "${PAPERLESS_URL}/api/documents/?query=${encoded_query}&page=${page}&page_size=25")
  echo "$result" | python3 -c "
import sys, json, shlex
query, page = sys.argv[1], int(sys.argv[2])
data = json.load(sys.stdin)
print(f\"Found {data['count']} results (page {page}):\n\")
for doc in data.get('results', []):
    tags = ', '.join(str(t) for t in doc.get('tags', []))
    hit = doc.get('__search_hit__', {})
    score = hit.get('score', 'N/A')
    print(f\"  [{doc['id']}] {doc['title']}\")
    print(f\"       Created: {doc.get('created', 'N/A')}  Correspondent: {doc.get('correspondent', 'N/A')}  Tags: [{tags}]  Score: {score}\")
    print()
if data.get('next'):
    print(f\"More results available. Use: search {shlex.quote(query)} {page + 1}\")
" "$query" "$page"
}

cmd_get() {
  local id="${1:?Usage: get <document_id>}"
  local result
  result=$(_curl "${PAPERLESS_URL}/api/documents/${id}/")
  echo "$result" | python3 -c "
import sys, json
doc = json.load(sys.stdin)
print(f\"Document #{doc['id']}: {doc['title']}\")
print(f\"  Created:       {doc.get('created', 'N/A')}\")
print(f\"  Added:         {doc.get('added', 'N/A')}\")
print(f\"  Correspondent: {doc.get('correspondent', 'None')}\")
print(f\"  Document Type: {doc.get('document_type', 'None')}\")
print(f\"  Storage Path:  {doc.get('storage_path', 'None')}\")
print(f\"  Tags:          {doc.get('tags', [])}\")
print(f\"  ASN:           {doc.get('archive_serial_number', 'None')}\")
print(f\"  Original File: {doc.get('original_file_name', 'N/A')}\")
cf = doc.get('custom_fields', [])
if cf:
    print(f\"  Custom Fields: {json.dumps(cf, indent=4)}\")
content = doc.get('content', '')
if content:
    preview = content[:500] + ('...' if len(content) > 500 else '')
    print(f\"\n  Content Preview:\n  {preview}\")
"
}

cmd_upload() {
  local filepath="${1:?Usage: upload <filepath> [title] [correspondent_id] [doctype_id] [tag_ids_csv]}"
  local title="${2:-}"
  local correspondent="${3:-}"
  local doctype="${4:-}"
  local tags_csv="${5:-}"

  if [[ ! -f "$filepath" ]]; then
    echo "ERROR: File not found: $filepath" >&2
    return 1
  fi

  local form_args=(-F "document=@${filepath}")
  [[ -n "$title" ]] && form_args+=(--form-string "title=${title}")
  [[ -n "$correspondent" ]] && form_args+=(--form-string "correspondent=${correspondent}")
  [[ -n "$doctype" ]] && form_args+=(--form-string "document_type=${doctype}")

  if [[ -n "$tags_csv" ]]; then
    IFS=',' read -ra tag_arr <<< "$tags_csv"
    for tag in "${tag_arr[@]}"; do
      form_args+=(--form-string "tags=${tag}")
    done
  fi

  echo "Uploading $(basename "$filepath")..."
  local task_uuid
  task_uuid=$(curl -s -X POST "${PAPERLESS_URL}/api/documents/post_document/" \
    -H "Authorization: Token ${PAPERLESS_TOKEN}" \
    "${form_args[@]}" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(data if isinstance(data, str) else data.get('task_id', data))
except:
    sys.exit(1)
")

  echo "Task UUID: ${task_uuid}"
  echo "Polling for completion..."

  local max_attempts=20
  local attempt=0
  while [[ $attempt -lt $max_attempts ]]; do
    sleep 3
    attempt=$((attempt + 1))
    local task_result
    task_result=$(_curl "${PAPERLESS_URL}/api/tasks/?task_id=${task_uuid}" 2>/dev/null || true)

    local status
    status=$(echo "$task_result" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    tasks = data if isinstance(data, list) else data.get('results', [data])
    if tasks:
        t = tasks[0]
        status = t.get('status', 'UNKNOWN')
        print(status)
        if status == 'SUCCESS':
            doc_id = t.get('related_document', 'unknown')
            print(doc_id, file=sys.stderr)
    else:
        print('PENDING')
except Exception as e:
    print('PENDING')
" 2>/tmp/paperless_docid)

    if [[ "$status" == "SUCCESS" ]]; then
      local doc_id
      doc_id=$(cat /tmp/paperless_docid 2>/dev/null || echo "unknown")
      echo "Upload complete. Document ID: ${doc_id}"
      rm -f /tmp/paperless_docid
      return 0
    elif [[ "$status" == "FAILURE" ]]; then
      echo "ERROR: Upload failed." >&2
      echo "$task_result" >&2
      rm -f /tmp/paperless_docid
      return 1
    fi
    echo "  ...status: ${status} (attempt ${attempt}/${max_attempts})"
  done

  echo "WARNING: Timed out waiting for upload. Task UUID: ${task_uuid}" >&2
  echo "Check manually: tasks ${task_uuid}"
  rm -f /tmp/paperless_docid
}

cmd_download() {
  local id="${1:?Usage: download <document_id> [output_path] [--original]}"
  local output="${2:-/mnt/user-data/outputs/document_${id}.pdf}"
  local original=""
  [[ "${3:-}" == "--original" ]] && original="?original=true"

  echo "Downloading document #${id}..."
  _curl_binary -o "$output" "${PAPERLESS_URL}/api/documents/${id}/download/${original}"
  echo "Saved to: ${output}"
}

cmd_update() {
  local id="${1:?Usage: update <document_id> <json_payload>}"
  local payload="${2:?Provide a JSON payload, e.g. '{\"title\": \"New Title\"}'}"

  _curl -X PATCH "${PAPERLESS_URL}/api/documents/${id}/" \
    -H "Content-Type: application/json" \
    -d "$payload" | python3 -c "
import sys, json
doc = json.load(sys.stdin)
print(f\"Updated document #{doc['id']}: {doc['title']}\")
"
}

cmd_delete() {
  local id="${1:?Usage: delete <document_id>}"
  echo "WARNING: This will permanently delete document #${id}."
  echo "To confirm, the calling code should verify with the user first."
  _curl -X DELETE "${PAPERLESS_URL}/api/documents/${id}/"
  echo "Document #${id} deleted."
}

cmd_tags() {
  _curl "${PAPERLESS_URL}/api/tags/?page_size=100" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for tag in data.get('results', []):
    print(f\"  [{tag['id']}] {tag['name']} (color: {tag.get('color', 'none')}, docs: {tag.get('document_count', 0)})\")"
}

cmd_tag_create() {
  local name="${1:?Usage: tag-create <name> [color]}"
  local color="${2:-#a6cee3}"
  _curl -X POST "${PAPERLESS_URL}/api/tags/" \
    -H "Content-Type: application/json" \
    -d "$(_json_object name "$name" color "$color")" | python3 -c "
import sys, json
tag = json.load(sys.stdin)
print(f\"Created tag [{tag['id']}] {tag['name']}\")"
}

cmd_correspondents() {
  _curl "${PAPERLESS_URL}/api/correspondents/?page_size=100" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for c in data.get('results', []):
    print(f\"  [{c['id']}] {c['name']} (docs: {c.get('document_count', 0)})\")"
}

cmd_correspondent_create() {
  local name="${1:?Usage: correspondent-create <name>}"
  _curl -X POST "${PAPERLESS_URL}/api/correspondents/" \
    -H "Content-Type: application/json" \
    -d "$(_json_object name "$name")" | python3 -c "
import sys, json
c = json.load(sys.stdin)
print(f\"Created correspondent [{c['id']}] {c['name']}\")"
}

cmd_doctypes() {
  _curl "${PAPERLESS_URL}/api/document_types/?page_size=100" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for dt in data.get('results', []):
    print(f\"  [{dt['id']}] {dt['name']} (docs: {dt.get('document_count', 0)})\")"
}

cmd_doctype_create() {
  local name="${1:?Usage: doctype-create <name>}"
  _curl -X POST "${PAPERLESS_URL}/api/document_types/" \
    -H "Content-Type: application/json" \
    -d "$(_json_object name "$name")" | python3 -c "
import sys, json
dt = json.load(sys.stdin)
print(f\"Created document type [{dt['id']}] {dt['name']}\")"
}

cmd_bulk() {
  local method="${1:?Usage: bulk <method> <doc_ids_csv> [params_json]}"
  local doc_ids_csv="${2:?Provide comma-separated document IDs}"
  local empty='{}'
  local params="${3:-$empty}"

  local doc_array
  doc_array=$(echo "$doc_ids_csv" | python3 -c "import sys; print('[' + sys.stdin.read().strip() + ']')")

  _curl -X POST "${PAPERLESS_URL}/api/documents/bulk_edit/" \
    -H "Content-Type: application/json" \
    -d "{\"documents\": ${doc_array}, \"method\": \"${method}\", \"parameters\": ${params}}"
  echo "Bulk operation '${method}' submitted."
}

cmd_tasks() {
  local task_id="${1:-}"
  local url="${PAPERLESS_URL}/api/tasks/"
  [[ -n "$task_id" ]] && url="${url}?task_id=${task_id}"

  _curl "$url" | python3 -c "
import sys, json
data = json.load(sys.stdin)
tasks = data if isinstance(data, list) else data.get('results', [data])
for t in tasks[:20]:
    print(f\"  [{t.get('task_id', 'N/A')}] status={t.get('status', '?')} file={t.get('task_file_name', '?')} doc={t.get('related_document', 'N/A')}\")"
}

cmd_similar() {
  local id="${1:?Usage: similar <document_id>}"
  local result
  result=$(_curl "${PAPERLESS_URL}/api/documents/?more_like_id=${id}&page_size=10")
  echo "$result" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f\"Documents similar to #{${id}}:\n\")
for doc in data.get('results', []):
    hit = doc.get('__search_hit__', {})
    print(f\"  [{doc['id']}] {doc['title']} (score: {hit.get('score', 'N/A')})\")"
}

cmd_metadata() {
  local id="${1:?Usage: metadata <document_id>}"
  _curl "${PAPERLESS_URL}/api/documents/${id}/metadata/" | python3 -m json.tool
}

# Route commands
case "${1:-help}" in
  search)           shift; cmd_search "$@" ;;
  get)              shift; cmd_get "$@" ;;
  upload)           shift; cmd_upload "$@" ;;
  download)         shift; cmd_download "$@" ;;
  update)           shift; cmd_update "$@" ;;
  delete)           shift; cmd_delete "$@" ;;
  tags)             shift; cmd_tags "$@" ;;
  tag-create)       shift; cmd_tag_create "$@" ;;
  correspondents)   shift; cmd_correspondents "$@" ;;
  correspondent-create) shift; cmd_correspondent_create "$@" ;;
  doctypes)         shift; cmd_doctypes "$@" ;;
  doctype-create)   shift; cmd_doctype_create "$@" ;;
  bulk)             shift; cmd_bulk "$@" ;;
  tasks)            shift; cmd_tasks "$@" ;;
  similar)          shift; cmd_similar "$@" ;;
  metadata)         shift; cmd_metadata "$@" ;;
  help|*)
    echo "Paperless NGX CLI Helper"
    echo ""
    echo "Commands:"
    echo "  search <query> [page]"
    echo "  get <id>"
    echo "  upload <filepath> [title] [correspondent_id] [doctype_id] [tag_ids_csv]"
    echo "  download <id> [output_path] [--original]"
    echo "  update <id> <json_payload>"
    echo "  delete <id>"
    echo "  tags"
    echo "  tag-create <name> [color]"
    echo "  correspondents"
    echo "  correspondent-create <name>"
    echo "  doctypes"
    echo "  doctype-create <name>"
    echo "  bulk <method> <doc_ids_csv> [params_json]"
    echo "  tasks [task_id]"
    echo "  similar <id>"
    echo "  metadata <id>"
    ;;
esac
