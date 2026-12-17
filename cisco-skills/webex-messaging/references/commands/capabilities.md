# `api capabilities`

List canonical capability IDs and parity status.

## Syntax

```bash
scripts/webex-teams-cli api capabilities [--category <name>] [--status <status>] [--format table|json]
```

## Flags

| Flag | Required | Description |
|------|----------|-------------|
| `--category` | no | Category filter: `messages`, `rooms`, `teams`, `memberships`, `people`, `webhooks`, `enterprise` |
| `--status` | no | Parity filter: `covered`, `partial`, `missing`, `blocked` |
| `--format` | no | `table` (default) or `json` |

## Examples

```bash
# full list
scripts/webex-teams-cli api capabilities --format table

# only enterprise capabilities
scripts/webex-teams-cli api capabilities --category enterprise --format json

# show uncovered capabilities
scripts/webex-teams-cli api capabilities --status missing --format table
```

## JSON Output Shape

```json
{
  "baseline_version": "2026-02-24",
  "total_capabilities": 52,
  "capabilities": [
    {
      "capability_id": "list_rooms",
      "category": "rooms",
      "parity_status": "covered",
      "implementation_mode": "rest",
      "required_permissions_hint": ""
    }
  ]
}
```

## Notes

- `total_capabilities` is baseline total, not filtered count.
- `capabilities[]` contains filtered rows.
- Unsupported format returns `invalid_input` error.
- For room investigations, start with `list_rooms`, `get_room_details`, and `list_messages`.
