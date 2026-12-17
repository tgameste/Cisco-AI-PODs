# `context collect`

Search recordings for a query and bundle the AI summary and transcript of each top-matching meeting into a single output for assistant consumption.

## Syntax

```bash
scripts/webex-teams-cli context collect \
  --query <text> \
  [--max-meetings 5] \
  [--search-limit 20] \
  [--from-time <ISO8601>] \
  [--to-time <ISO8601>] \
  [--output-dir <path>] \
  [--format table|json]
```

## Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--query` | required | Search query for title + summary matching |
| `--max-meetings` | `5` | Max top-matching meetings to bundle |
| `--search-limit` | `20` | Max recordings to scan |
| `--from-time` | — | Start time filter (ISO 8601) |
| `--to-time` | — | End time filter (ISO 8601) |
| `--output-dir` | — | Write transcript files here (omit to embed in output) |
| `--format` | `table` | `table` or `json` |

## Examples

```bash
# Bundle top 3 matches inline (transcripts embedded in output)
scripts/webex-teams-cli context collect --query 'Q3 planning' --max-meetings 3 --format json

# Write transcript files to a directory, output references the paths
scripts/webex-teams-cli context collect --query 'security incident' --output-dir /tmp/webex-context --format json

# Narrow to recent recordings only
scripts/webex-teams-cli context collect --query 'roadmap' --from-time 2024-01-01T00:00:00Z --max-meetings 5
```

## How it works

1. Calls `recordings list` (up to `--search-limit` results).
2. For each recording with an associated `meetingId`, fetches the meeting AI summary.
3. Scores each recording by: title word match + summary word match against `--query`.
4. Selects top `--max-meetings` results by score.
5. For each match, downloads the transcript (via `recordings inspect` download link or `transcripts list` fallback).
6. Emits a bundle per match containing: `meeting_id`, `title`, `start`, `summary`, `transcript`.

## JSON Output Shape

```json
{
  "query": "Q3 planning",
  "output_dir": "/tmp/webex-context",
  "total": 2,
  "bundles": [
    {
      "score": 3,
      "meeting_id": "<id>",
      "title": "Q3 Planning Kickoff",
      "start": "2024-06-01T10:00:00Z",
      "summary": "The team discussed...",
      "transcript_id": "<tx-id>",
      "transcript_file": "/tmp/webex-context/Q3-Planning-Kickoff-<id>.txt"
    }
  ]
}
```

## Notes

- Use `--output-dir` to avoid embedding large transcripts in the JSON payload.
- If a recording has no associated `meetingId` or no AI summary, it is skipped.
- Transcript download falls back to `transcripts list` if the recording's direct download link is absent.
- For single-meeting workflows, `meetings summary` + `transcripts download` gives more control.
