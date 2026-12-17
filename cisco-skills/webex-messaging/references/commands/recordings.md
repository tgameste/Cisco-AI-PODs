# `recordings`

List, search, inspect, and fetch summaries for Webex recordings.

## Subcommands

### `recordings list`

```bash
scripts/webex-teams-cli recordings list \
  [--max 20] \
  [--title <substring>] \
  [--from-time <ISO8601>] \
  [--to-time <ISO8601>] \
  [--format table|json]
```

### `recordings search`

Scores recordings by title and associated meeting AI summary against `--query`.

```bash
scripts/webex-teams-cli recordings search \
  --query <text> \
  [--max 20] \
  [--from-time <ISO8601>] \
  [--to-time <ISO8601>] \
  [--format table|json]
```

### `recordings inspect`

Fetches full recording detail including temporary direct download links for recording, audio, and transcript.

```bash
scripts/webex-teams-cli recordings inspect \
  --recording-id <id> \
  [--format table|json]
```

### `recordings summary`

Resolves the recording's `meetingId` and fetches the AI summary for that meeting.

```bash
scripts/webex-teams-cli recordings summary \
  --recording-id <id> \
  [--format table|json]
```

## Examples

```bash
# List recent recordings
scripts/webex-teams-cli recordings list --max 10 --format json

# Search recordings by keyword
scripts/webex-teams-cli recordings search --query 'security incident' --max 20 --format json

# Inspect a recording to get transcript download link and meeting ID
scripts/webex-teams-cli recordings inspect --recording-id <id> --format json

# Fetch AI summary for a recording's meeting
scripts/webex-teams-cli recordings summary --recording-id <id>
```

## JSON Output Shape (`recordings inspect`)

```json
{
  "recording_id": "<id>",
  "topic": "Security Review",
  "create_time": "2024-03-01T10:00:00Z",
  "meeting_id": "<meeting-id>",
  "transcript_download_link": "https://...",
  "recording_download_link": "https://...",
  "audio_download_link": "https://..."
}
```

## Notes

- Download links from `recordings inspect` are temporary and expire. Use them promptly.
- If `recordings summary` fails with "no associated meeting ID", the recording was not linked to a tracked meeting — use `meetings summary` directly instead.
- For bulk context collection, prefer `context collect` over scripting `recordings search` + `transcripts download` separately.
