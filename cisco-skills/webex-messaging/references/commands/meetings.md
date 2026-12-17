# `meetings`

List, search, and fetch AI summaries for Webex meetings.

## Subcommands

### `meetings list`

```bash
scripts/webex-teams-cli meetings list \
  [--max 20] \
  [--title <substring>] \
  [--from-time <ISO8601>] \
  [--to-time <ISO8601>] \
  [--state ended|inProgress|scheduled] \
  [--meeting-type meeting|webinar] \
  [--has-summary] \
  [--format table|json]
```

### `meetings summary`

```bash
scripts/webex-teams-cli meetings summary \
  --meeting-id <id> \
  [--format table|json]
```

### `meetings search`

Searches ended meetings with `hasSummary=true`. Scores each meeting by title and AI summary text match against `--query`.

```bash
scripts/webex-teams-cli meetings search \
  --query <text> \
  [--max 20] \
  [--from-time <ISO8601>] \
  [--to-time <ISO8601>] \
  [--format table|json]
```

## Examples

```bash
# List recent meetings
scripts/webex-teams-cli meetings list --max 10 --format json

# List only meetings with AI summaries
scripts/webex-teams-cli meetings list --has-summary --state ended --format json

# Fetch summary for a specific meeting
scripts/webex-teams-cli meetings summary --meeting-id <id>

# Search ended meetings by keyword
scripts/webex-teams-cli meetings search --query 'incident postmortem' --max 20 --format json
```

## JSON Output Shape (`meetings list`)

```json
{
  "total": 5,
  "meetings": [
    {
      "id": "<meeting-id>",
      "title": "Q3 Planning",
      "start": "2024-03-01T10:00:00Z",
      "end": "2024-03-01T11:00:00Z",
      "state": "ended",
      "meeting_type": "meeting",
      "has_summary": true
    }
  ]
}
```

## Notes

- `meetings search` only scans meetings with `state=ended` and `hasSummary=true`.
- Summary fetch is one API call per meeting — use `--max` to control scan cost.
- For recording-based search (includes transcript links), prefer `recordings search`.
