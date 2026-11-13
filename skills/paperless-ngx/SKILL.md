---
name: paperless-ngx
description: Interact with a Paperless NGX document management system via its REST API. Use this skill whenever the user mentions Paperless, Paperless-ngx, document archive, scanned documents, or wants to upload/download/search/tag/organize documents in their paperless instance. Also trigger when the user references correspondents, document types, archive serial numbers, or any document management workflow involving scanning, OCR, or physical document archival. Even if the user just says "find that receipt" or "upload this to my archive" and you know they have Paperless, use this skill.
---

# Paperless NGX Skill

Interact with a Paperless NGX instance via its REST API using `curl`. All operations go through authenticated HTTP requests.

## Configuration

Requires two environment variables. If either is unset, ask the user for it; never hardcode them in files.

```bash
export PAPERLESS_URL="https://paperless.example.com"
export PAPERLESS_TOKEN="<your API token>"
```

Every `curl` command must include these headers:
```bash
-H "Authorization: Token ${PAPERLESS_TOKEN}" -H "Accept: application/json; version=9"
```

Use API version 9 (latest stable).

## Helper Script

For all operations, use the helper script at `scripts/paperless.sh` in this skill directory. It wraps common API patterns and handles auth, pagination, error checking, and output formatting.

Usage:
```bash
bash /path/to/scripts/paperless.sh <command> [args...]
```

Commands:
- `search <query>` -- full-text search
- `get <id>` -- get document details
- `upload <filepath> [title] [correspondent_id] [doctype_id] [tag_ids_csv]` -- upload and wait for processing
- `download <id> [output_path] [--original]` -- download document
- `update <id> <json_payload>` -- PATCH document fields
- `delete <id>` -- delete document (prints confirmation prompt)
- `tags` -- list all tags
- `tag-create <name> [color]` -- create tag
- `correspondents` -- list all correspondents
- `correspondent-create <name>` -- create correspondent
- `doctypes` -- list all document types
- `doctype-create <name>` -- create document type
- `bulk <method> <doc_ids_csv> [params_json]` -- bulk edit
- `tasks [task_id]` -- list or check specific task
- `similar <id>` -- find similar documents
- `metadata <id>` -- get document metadata

Read `scripts/paperless.sh` source for full details.

## Direct API Reference

For complex or custom operations not covered by the helper, read `references/api.md` in this skill directory. It covers all endpoints, query parameters, filtering, custom field queries, bulk operations, and permissions.

## Key Workflow Patterns

### Upload and Wait

1. POST file to `/api/documents/post_document/`
2. Capture returned task UUID
3. Poll `/api/tasks/?task_id={uuid}` every 3s (up to 60s timeout)
4. On success, get new document ID from `related_document`

The helper script's `upload` command does this automatically.

### Search and Filter

Full-text: `?query=search+terms`
Similar docs: `?more_like_id=123`
By tag: `?tags__id__in=1,2`
By correspondent: `?correspondent__id=5`
By type: `?document_type__id=3`
Date range: `?created__date__gte=2024-01-01&created__date__lte=2024-12-31`
Ordering: `?ordering=-created` (prefix `-` for descending)
Custom fields: `?custom_field_query=["field_name", "exact", "value"]`

### Bulk Operations

POST to `/api/documents/bulk_edit/` with `documents[]`, `method`, and `parameters`.
Methods: `add_tag`, `remove_tag`, `modify_tags`, `set_correspondent`, `set_document_type`, `set_storage_path`, `delete`, `reprocess`, `merge`, `split`, `rotate`, `delete_pages`, `modify_custom_fields`.

### File Paths

- User uploads: `/mnt/user-data/uploads/`
- Output files (downloads): `/mnt/user-data/outputs/`

Always save downloaded documents to `/mnt/user-data/outputs/` so the user can access them.

## Error Handling

- **401**: Bad token. User needs to check their API token.
- **403**: Permission denied.
- **404**: Object not found.
- **400**: Validation error. Check response body for field-level details.

Use `curl -s -w "\n%{http_code}"` to capture status codes alongside response bodies.

## Formatting Output

When displaying search results, format as a readable list: ID, title, date, correspondent, tags. Don't dump raw JSON unless asked.

After uploads, report the task UUID, poll for completion, and confirm success with the new document ID.

**Always confirm with the user before deleting anything.** Deletion is permanent.
