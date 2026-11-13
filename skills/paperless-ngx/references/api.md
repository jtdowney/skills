# Paperless NGX API Reference

Full endpoint reference for direct `curl` usage when the helper script doesn't cover your needs.

## Table of Contents

1. [Authentication](#authentication)
2. [Documents](#documents)
3. [Search](#search)
4. [Upload](#upload)
5. [Tags](#tags)
6. [Correspondents](#correspondents)
7. [Document Types](#document-types)
8. [Storage Paths](#storage-paths)
9. [Custom Fields](#custom-fields)
10. [Bulk Edit](#bulk-edit)
11. [Tasks](#tasks)
12. [Permissions](#permissions)

## Authentication

Token auth header (use on every request):
```
Authorization: Token <token>
```

API version header:
```
Accept: application/json; version=9
```

To obtain a token programmatically:
```bash
curl -s -X POST "${PAPERLESS_URL}/api/token/" \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "pass"}'
```

## Documents

### List / Filter

```
GET /api/documents/
```

Query params:
- `page` (int): Page number (1-indexed)
- `page_size` (int): Results per page (default 25, max 100)
- `ordering` (str): Field to sort by. Prefix `-` for descending. Options: `id`, `title`, `correspondent__name`, `document_type__name`, `created`, `modified`, `added`, `archive_serial_number`
- `title__icontains` (str): Case-insensitive title substring
- `content__icontains` (str): Case-insensitive content substring
- `tags__id__in` (csv ints): Documents with any of these tags
- `tags__id__all` (csv ints): Documents with ALL of these tags
- `tags__id__none` (csv ints): Documents with NONE of these tags
- `correspondent__id` (int): Filter by correspondent
- `correspondent__isnull` (bool): Documents without a correspondent
- `document_type__id` (int): Filter by document type
- `document_type__isnull` (bool): Documents without a type
- `storage_path__id` (int): Filter by storage path
- `storage_path__isnull` (bool): Documents without a storage path
- `created__date__gt`, `created__date__gte`, `created__date__lt`, `created__date__lte` (YYYY-MM-DD): Date filters
- `added__date__gt`, `added__date__gte`, `added__date__lt`, `added__date__lte` (YYYY-MM-DD): Date added filters
- `archive_serial_number` (int): Exact ASN match
- `archive_serial_number__isnull` (bool): Documents without ASN
- `is_in_inbox` (bool): Documents in inbox (no tags, no correspondent, no type)

Response shape:
```json
{
  "count": 123,
  "next": "http://host/api/documents/?page=2",
  "previous": null,
  "all": [1, 2, 3, ...],
  "results": [
    {
      "id": 1,
      "title": "...",
      "content": "...",
      "correspondent": 5,
      "document_type": 2,
      "storage_path": null,
      "tags": [1, 3],
      "created": "2024-01-15",
      "modified": "2024-01-16T10:30:00Z",
      "added": "2024-01-15T08:00:00Z",
      "archive_serial_number": null,
      "original_file_name": "scan_001.pdf",
      "archived_file_name": "2024-01-15_title.pdf",
      "notes": [],
      "custom_fields": []
    }
  ]
}
```

### Get Single Document

```
GET /api/documents/{id}/
```

### Update Document

```
PATCH /api/documents/{id}/
Content-Type: application/json
```

Writable fields: `title`, `correspondent` (id or null), `document_type` (id or null), `storage_path` (id or null), `tags` (array of ids), `archive_serial_number` (int or null), `created` (date string), `custom_fields` (array of `{"field": id, "value": ...}`).

### Delete Document

```
DELETE /api/documents/{id}/
```

### Download Document

```
GET /api/documents/{id}/download/
GET /api/documents/{id}/download/?original=true
```

### Preview (inline)

```
GET /api/documents/{id}/preview/
```

### Thumbnail

```
GET /api/documents/{id}/thumb/
```

### Metadata

```
GET /api/documents/{id}/metadata/
```

Returns `original_filename`, `media_filename`, `has_archive_version`, `original_metadata[]`, `archive_metadata[]`, `original_checksum`, `archive_checksum`.

### Suggestions

```
GET /api/documents/{id}/suggestions/
```

Returns AI-suggested tags, correspondent, document type, storage path, and dates.

### Notes

```
GET /api/documents/{id}/notes/
POST /api/documents/{id}/notes/  (body: {"note": "text"})
DELETE /api/documents/{id}/notes/?id={note_id}
```

## Search

### Full-Text Search

```
GET /api/documents/?query=search+terms
```

Each result includes `__search_hit__`:
```json
{
  "score": 0.85,
  "highlights": "...matched <span class=\"match\">text</span>...",
  "rank": 0
}
```

### Similar Documents

```
GET /api/documents/?more_like_id={id}
```

### Autocomplete

```
GET /api/search/autocomplete/?term=inv&limit=10
```

Returns array of strings ordered by TF-IDF score.

### Custom Field Queries

Use the `custom_field_query` param with JSON-encoded filter arrays:

```
?custom_field_query=["field_name", "operator", value]
```

Operators by field type:
- All types: `exact`, `in`, `isnull`, `exists`
- String/URL/monetary: `icontains`, `istartswith`, `iendswith`
- Int/float/date: `gt`, `gte`, `lt`, `lte`, `range`
- Document links: `contains` (superset check)
- Boolean: use `["OR", [[...], [...]]]` for compound queries

## Upload

```
POST /api/documents/post_document/
Content-Type: multipart/form-data
```

Form fields:
- `document` (file, required): The file to upload
- `title` (str): Document title
- `created` (datetime): Creation date ("2024-01-15" or "2024-01-15 06:15:00+02:00")
- `correspondent` (int): Correspondent ID
- `document_type` (int): Document type ID
- `storage_path` (int): Storage path ID
- `tags` (int, repeatable): Tag IDs. Use multiple `-F "tags=1" -F "tags=2"` fields
- `archive_serial_number` (int): ASN
- `custom_fields` (json): Array of field IDs or object mapping field_id -> value

Returns: Task UUID string. Poll `/api/tasks/?task_id={uuid}` for status.

## Tags

```
GET    /api/tags/                  # List all
POST   /api/tags/                  # Create
GET    /api/tags/{id}/             # Get one
PATCH  /api/tags/{id}/             # Update
DELETE /api/tags/{id}/             # Delete
```

Fields: `id`, `name`, `color` (hex string like "#a6cee3"), `text_color` (read-only), `matching_algorithm` (0=none, 1=any, 2=all, 3=literal, 4=regex, 5=fuzzy), `match` (pattern string), `is_insensitive` (bool), `document_count` (read-only).

## Correspondents

```
GET    /api/correspondents/        # List all
POST   /api/correspondents/        # Create
GET    /api/correspondents/{id}/   # Get one
PATCH  /api/correspondents/{id}/   # Update
DELETE /api/correspondents/{id}/   # Delete
```

Fields: `id`, `name`, `matching_algorithm`, `match`, `is_insensitive`, `document_count` (read-only).

## Document Types

```
GET    /api/document_types/        # List all
POST   /api/document_types/        # Create
GET    /api/document_types/{id}/   # Get one
PATCH  /api/document_types/{id}/   # Update
DELETE /api/document_types/{id}/   # Delete
```

Same field pattern as correspondents.

## Storage Paths

```
GET    /api/storage_paths/         # List all
POST   /api/storage_paths/         # Create
GET    /api/storage_paths/{id}/    # Get one
PATCH  /api/storage_paths/{id}/    # Update
DELETE /api/storage_paths/{id}/    # Delete
```

Fields: `id`, `name`, `path` (template string), `matching_algorithm`, `match`, `is_insensitive`, `document_count`.

## Custom Fields

```
GET    /api/custom_fields/         # List all
POST   /api/custom_fields/         # Create
GET    /api/custom_fields/{id}/    # Get one
PATCH  /api/custom_fields/{id}/    # Update
DELETE /api/custom_fields/{id}/    # Delete
```

Fields: `id`, `name`, `data_type` (string, url, date, boolean, integer, float, monetary, document_link, select).

## Bulk Edit

```
POST /api/documents/bulk_edit/
Content-Type: application/json
```

Payload:
```json
{
  "documents": [1, 2, 3],
  "method": "method_name",
  "parameters": {}
}
```

Methods and their parameters:
- `add_tag`: `{"tag": TAG_ID}`
- `remove_tag`: `{"tag": TAG_ID}`
- `modify_tags`: `{"add_tags": [IDS], "remove_tags": [IDS]}`
- `set_correspondent`: `{"correspondent": ID}`
- `set_document_type`: `{"document_type": ID}`
- `set_storage_path`: `{"storage_path": ID}`
- `delete`: no params
- `reprocess`: no params
- `merge`: optional `{"metadata_document_id": ID, "delete_originals": true}`
- `split`: `{"pages": ["1", "2-3", "4"]}`, optional `{"delete_originals": true}`
- `rotate`: `{"degrees": 90}` (90, 180, or 270)
- `delete_pages`: `{"pages": [2, 3, 4]}`
- `modify_custom_fields`: `{"add_custom_fields": {FIELD_ID: VALUE}, "remove_custom_fields": [FIELD_ID]}`
- `set_permissions`: `{"set_permissions": {...}, "owner": ID, "merge": false}`

### Bulk Edit Objects (Tags, Correspondents, etc.)

```
POST /api/bulk_edit_objects/
Content-Type: application/json
```

```json
{
  "objects": [1, 2, 3],
  "object_type": "tags",
  "operation": "delete",
  "owner": null,
  "permissions": {}
}
```

`object_type`: "tags", "correspondents", "document_types", "storage_paths"
`operation`: "set_permissions", "delete"

## Tasks

```
GET /api/tasks/
GET /api/tasks/?task_id={uuid}
POST /api/tasks/acknowledge/
```

Task object fields: `id`, `task_id` (UUID), `task_file_name`, `date_created`, `date_done`, `type`, `status` ("SUCCESS", "FAILURE", "PENDING", "STARTED"), `result`, `related_document` (document ID on success).

## Permissions

Any object creation/update can include:
```json
{
  "owner": USER_ID,
  "set_permissions": {
    "view": {"users": [1, 2], "groups": [1]},
    "change": {"users": [1], "groups": []}
  }
}
```

Pass `?full_perms=true` to GET requests to see full permission details instead of just `user_can_change`.
