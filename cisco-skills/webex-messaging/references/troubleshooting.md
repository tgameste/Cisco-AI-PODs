# Webex Messaging Parity Troubleshooting

## Command Not Found

### `webex-teams-cli: command not found`

Use the project flake directly:

```bash
scripts/webex-teams-cli api capabilities --format table
```

## Authentication Issues

### Authorization failures (`401`/`403`)

Symptoms:
- `status=authorization_error`
- CLI exits with code `3`

Checks:

```bash
scripts/webex-teams-cli oauth status
```

Fixes:
1. Re-run OAuth login and ensure token persistence is configured.
2. Ensure token has scopes required by the target capability.
3. For admin endpoints, use an account with org/team admin permissions.

## Input Validation Errors

### `unknown_capability`

The capability ID is not in the baseline catalog.

```bash
# Save the capability list, then search locally — do not nest scripts/webex-teams-cli inside webex-room-tools
scripts/webex-teams-cli api capabilities --format table > /tmp/webex-caps.txt
rg '<capability-fragment>' /tmp/webex-caps.txt
```

### `invalid_input`

Common causes:
- malformed JSON in `--input-json`
- missing required `path_params`
- non-string values in `path_params` or `query`

Use dry-run first:

```bash
scripts/webex-teams-cli api run --capability get_room_details --dry-run --input-json '{"path_params":{"roomId":"<room-id>"}}'
```

### Paginated results are incomplete

Symptoms:
- `api run --format json` includes `.pagination.truncated = true`
- `.pagination.has_more = true` after a broad list query

Interpretation:
- the CLI followed pages automatically but hit its safety cap
- the result is not complete enough to make definitive claims about missing rooms or direct messages

Next step:
1. Tell the user coverage was truncated.
2. Narrow the query if possible instead of asking the user to choose a page size.
3. Only use `--max-pages` or `--no-auto-paginate` when debugging transport behavior.

## Deep Link Resolution

### `webexteams://im?space=...` does not work as `roomId`

Symptoms:
- `get_room_details` returns `404`
- `list_messages` returns `404`
- a deep-link UUID appears valid-looking but is not accepted by the REST endpoint

Common causes:
- raw deep-link `space=` value used instead of canonical REST `roomId`
- inaccessible room for the current user
- malformed identifier interpreted upstream as a different lookup target

Resolution workflow:

```bash
# start broad and save the room catalog
scripts/webex-teams-cli api run --capability list_rooms --input-json '{}' --format json > /tmp/webex-rooms.json
scripts/webex-room-tools -lc "jq '.pagination' /tmp/webex-rooms.json"

# search locally by title or identifier fragment
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .title] | @tsv' /tmp/webex-rooms.json | rg 'room-name-or-space-fragment'"

# verify the canonical room id before message reads
scripts/webex-teams-cli api run --capability get_room_details --input-json '{"path_params":{"roomId":"<canonical-room-id>"}}'

# then fetch room-scoped messages
scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<canonical-room-id>","max":"50"}}'

# if you only have a ciscospark room URI, encode it without relying on python
scripts/webex-room-tools -lc "printf 'ciscospark://us/ROOM/<uuid>' | base64"
```

## Direct Message Retrieval

### A personal-chat lookup falls back to broad room scans

Symptoms:
- the agent starts with `list_rooms` instead of resolving the person
- progress updates mention missing DM room titles
- large room catalogs are fetched before a direct-message lookup is attempted

Preferred workflow:

```bash
# resolve the person first
scripts/webex-teams-cli api run --capability list_people --input-json '{"query":{"displayName":"Di Yin Lu"}}' --format json > /tmp/webex-people.json
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.displayName, (.emails[0] // \"\")] | @tsv' /tmp/webex-people.json"

# then resolve the direct room by personEmail
scripts/webex-teams-cli api run --capability list_direct_messages --input-json '{"query":{"personEmail":"diylu@cisco.com"}}' --format json > /tmp/webex-dm.json
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .lastActivity] | @tsv' /tmp/webex-dm.json"

# then read a small message window from the resolved room
scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<dm-room-id>","max":"20"}}' --format json > /tmp/webex-dm-messages.json
scripts/webex-room-tools -lc "jq -r '.result.items | map(select(.personEmail == \"diylu@cisco.com\")) | sort_by(.created) | last | {created, personEmail, text}' /tmp/webex-dm-messages.json"
```

Notes:
- Prefer `list_people` plus `list_direct_messages` before `list_rooms` for 1:1 chat questions.
- Do not conclude that a DM is missing just because its title is absent or unclear in `list_rooms`.
- If `.pagination.truncated` is true, say the room scan was incomplete instead of inferring absence.
- If person lookup is ambiguous, stop and disambiguate before reading messages.

## Upstream/API Errors

### Rate limited (`429`)

Symptoms:
- `status=rate_limited`
- exit code `4`

Fixes:
1. Retry with backoff.
2. Reduce call concurrency.

### Other HTTP errors (`4xx/5xx`)

Symptoms:
- `status=upstream_error`
- error code `http_error` or `upstream_error`

Fixes:
1. Verify request payload matches endpoint expectations.
2. Validate target resource IDs exist.
3. Re-check API availability and auth context.

### Large room or message payloads are hard to inspect

Use local filtering instead of scrolling raw JSON:

```bash
scripts/webex-teams-cli api run --capability list_rooms --input-json '{}' --format json > /tmp/webex-rooms.json
scripts/webex-room-tools -lc "jq '.pagination' /tmp/webex-rooms.json"
scripts/webex-room-tools -lc "jq -r '.result.items[] | [.id, .title] | @tsv' /tmp/webex-rooms.json | rg 'keyword'"

scripts/webex-teams-cli api run --capability list_messages --input-json '{"query":{"roomId":"<room-id>","max":"100"}}' --format json > /tmp/webex-room-messages.json
scripts/webex-room-tools -lc "jq '.result.items[] | {created, personEmail, text}' /tmp/webex-room-messages.json"
```

## Verify Command Returns Gaps

### Exit code `3` from `api verify`

Run JSON output and inspect gaps:

```bash
scripts/webex-teams-cli api verify --mode manifest --format json --output /tmp/parity-report.json
scripts/webex-room-tools -lc "jq '.totals, .gaps[] | {capability_id, category, parity_status, failure_reason}' /tmp/parity-report.json"
```

If `mode=live-smoke`, failures can be auth or missing input context rather than missing registry mappings.
