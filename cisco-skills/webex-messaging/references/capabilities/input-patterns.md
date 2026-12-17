# Input Patterns

Payload templates for `scripts/webex-teams-cli api run --input-json`.

## Generic Templates

### No input required

```json
{}
```

### Path parameters only

```json
{
  "path_params": {
    "<paramName>": "<value>"
  }
}
```

### Query parameters only

```json
{
  "query": {
    "max": "10",
    "<name>": "<value>"
  }
}
```

### Body only

```json
{
  "body": {
    "<field>": "<value>"
  }
}
```

### Path params + body

```json
{
  "path_params": {
    "<paramName>": "<value>"
  },
  "body": {
    "<field>": "<value>"
  }
}
```

## Category Examples

### Messages

```bash
scripts/webex-teams-cli api run --capability create_message --input-json '{"body":{"roomId":"<room-id>","text":"hello"}}'
```

### Rooms

```bash
scripts/webex-teams-cli api run --capability get_room_details --input-json '{"path_params":{"roomId":"<room-id>"}}'
```

### Memberships

```bash
scripts/webex-teams-cli api run --capability create_membership --input-json '{"body":{"roomId":"<room-id>","personEmail":"user@example.com"}}'
```

### People

```bash
scripts/webex-teams-cli api run --capability get_person_details --input-json '{"path_params":{"personId":"<person-id>"}}'
```

### Webhooks

```bash
scripts/webex-teams-cli api run --capability create_webhook --input-json '{"body":{"name":"bot-events","targetUrl":"https://example.invalid/webhook","resource":"messages","event":"created"}}'
```

### Enterprise

```bash
scripts/webex-teams-cli api run --capability update_room_tab --input-json '{"path_params":{"id":"<tab-id>"},"body":{"displayName":"Updated Tab"}}'
```

## Validation Rules

- `path_params` and `query` must be objects with string values.
- Unknown capability ID returns `unknown_capability`.
- Missing required path parameter returns `invalid_input`.
- Use `--dry-run` to validate path/template resolution safely.
