# `api run`

Execute a single capability by canonical ID.

## Syntax

```bash
scripts/webex-teams-cli api run \
  --capability <capability_id> \
  [--input-json '<json>'] \
  [--dry-run] \
  [--no-auto-paginate] \
  [--max-pages <n>] \
  [--timeout-seconds <n>] \
  [--format table|json]
```

For a named auth instance, place the global `--instance <name>` option before `api`:

```bash
scripts/webex-teams-cli --instance pat api run \
  --capability <capability_id> \
  --input-json '{}' \
  --format json
```

## Flags

| Flag | Required | Description |
|------|----------|-------------|
| `--capability`, `-c` | yes | Canonical capability ID from the catalog |
| `--input-json` | no | JSON object with optional `path_params`, `query`, `body` keys. Defaults to `{}` |
| `--dry-run` | no | Validate request and render resolved endpoint without API call |
| `--no-auto-paginate` | no | Disable automatic pagination for list-style `GET` responses |
| `--max-pages` | no | Safety cap for automatic pagination. Default: `20` |
| `--timeout-seconds` | no | Request timeout. Default: `30` |
| `--format` | no | `table` (default) or `json` |

## Pagination Behavior

- `api run` auto-paginates list-style `GET` responses by default.
- In `--format json`, inspect `.pagination` before assuming you saw the full result set.
- Ask the user to narrow scope only when `.pagination.truncated == true` or `.pagination.has_more == true`.
- Do not ask the user to choose page sizes up front for normal agent workflows.

## `input-json` Contract

```json
{
  "path_params": {"roomId": "<id>"},
  "query": {"max": "10"},
  "body": {"roomId": "<id>", "text": "hello"}
}
```

Rules:
- `path_params` values must be strings.
- `query` values must be strings.
- `body` can be any JSON value accepted by the target endpoint.

## Examples

```bash
# authenticated identity / whoami
scripts/webex-teams-cli api run --capability get_my_own_details --input-json '{}' --format json

# authenticated identity / whoami in the PAT instance
scripts/webex-teams-cli --instance pat api run --capability get_my_own_details --input-json '{}' --format json

# list rooms
scripts/webex-teams-cli api run --capability list_rooms --input-json '{}' --format json

# read room details (path param required)
scripts/webex-teams-cli api run --capability get_room_details --input-json '{"path_params":{"roomId":"<room-id>"}}'

# list recent room messages (query params)
scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<room-id>","max":"50"}}'

# create message
scripts/webex-teams-cli api run --capability create_message --input-json '{"body":{"roomId":"<room-id>","text":"hello"}}'

# dry-run a team delete endpoint
scripts/webex-teams-cli api run --capability delete_team --dry-run --input-json '{"path_params":{"teamId":"<team-id>"}}'
```

## Room Investigation Pattern

Use this sequence for read-only room analysis:

```bash
# resolve the canonical room id first
scripts/webex-teams-cli api run --capability list_rooms --input-json '{}' --format json > /tmp/webex-rooms.json
scripts/webex-room-tools -lc "jq '.pagination' /tmp/webex-rooms.json"
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .title] | @tsv' /tmp/webex-rooms.json | rg 'room-name-or-space-fragment'"

# inspect room metadata
scripts/webex-teams-cli api run --capability get_room_details --input-json '{"path_params":{"roomId":"<canonical-room-id>"}}'

# fetch recent messages
scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<canonical-room-id>","max":"100"}}' --format json > /tmp/webex-room-messages.json

# extract only analysis-relevant fields
scripts/webex-room-tools -lc "jq '.result.items[] | {created, personEmail, text}' /tmp/webex-room-messages.json"

# derive the encoded room form from a ciscospark URI without relying on python
scripts/webex-room-tools -lc "printf 'ciscospark://us/ROOM/<uuid>' | base64"
```

Notes:
- `webexteams://im?space=...` may need resolution before it can be used as `roomId`.
- Treat `.pagination.truncated` or `.pagination.has_more` as incomplete coverage and say so explicitly.
- Prefer saving large JSON payloads to `/tmp` and filtering locally with `scripts/webex-room-tools` before synthesis.
- For summarization, focus on repeated questions, blockers, and failure reports rather than all conversational traffic.

## Direct Message Lookup Pattern

Use this sequence when the user asks what a specific person said last in a 1:1 chat:

```bash
# resolve the target person first
scripts/webex-teams-cli api run --capability list_people --input-json '{"query":{"displayName":"Di Yin Lu"}}' --format json > /tmp/webex-people.json
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .displayName, (.emails[0] // \"\")] | @tsv' /tmp/webex-people.json"

# resolve the direct-message room from personEmail
scripts/webex-teams-cli api run --capability list_direct_messages --input-json '{"query":{"personEmail":"diylu@cisco.com"}}' --format json > /tmp/webex-dm.json
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .lastActivity] | @tsv' /tmp/webex-dm.json"

# fetch a small recent window from that room
scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<dm-room-id>","max":"20"}}' --format json > /tmp/webex-dm-messages.json

# return the latest message from the target sender
scripts/webex-room-tools -lc "jq -r '.result.items | map(select(.personEmail == \"diylu@cisco.com\")) | sort_by(.created) | last | {created, personEmail, text}' /tmp/webex-dm-messages.json"
```

Notes:
- Prefer `list_people` plus `list_direct_messages` before `list_rooms` for personal chat requests.
- Do not rely on direct-room titles to confirm whether the DM exists.
- If `list_people` returns multiple plausible matches, stop and disambiguate before querying messages.

## Exit Codes

| Exit | Meaning |
|------|---------|
| `0` | Success |
| `1` | Generic upstream/runtime failure |
| `2` | Validation/input error |
| `3` | Authorization error (`401`/`403`) |
| `4` | Rate limited (`429`) |
| `5` | Not implemented |

## Common Error Codes in Output

- `unknown_capability`
- `invalid_input`
- `resource_not_found`
- `authorization_error`
- `rate_limited`
- `upstream_error`
- `timeout`
