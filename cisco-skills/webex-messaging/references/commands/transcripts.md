# `transcripts`

List and download Webex meeting transcripts.

## Subcommands

### `transcripts list`

Lists transcript metadata for a meeting. Does not download content.

```bash
scripts/webex-teams-cli transcripts list \
  --meeting-id <id> \
  [--max 10] \
  [--format table|json]
```

### `transcripts download`

Downloads the raw transcript text (or VTT) for a meeting. Defaults to the most recent transcript unless `--transcript-id` is specified.

```bash
scripts/webex-teams-cli transcripts download \
  --meeting-id <id> \
  [--transcript-id <id>] \
  [--format txt|vtt] \
  [--output-format text|json] \
  [--out <filepath>] \
  [--format table|json]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--meeting-id` | required | Meeting ID |
| `--transcript-id` | most recent | Specific transcript ID |
| `--format` | `txt` | Transcript file format: `txt` or `vtt` |
| `--output-format` | `text` | CLI output: `text` (raw) or `json` (with metadata) |
| `--out` | stdout | Write to this file path instead |

## Examples

```bash
# List transcripts for a meeting
scripts/webex-teams-cli transcripts list --meeting-id <id> --format json

# Download most recent transcript to stdout
scripts/webex-teams-cli transcripts download --meeting-id <id>

# Download to a file
scripts/webex-teams-cli transcripts download --meeting-id <id> --out /tmp/transcript.txt

# Download VTT format
scripts/webex-teams-cli transcripts download --meeting-id <id> --format vtt --out /tmp/transcript.vtt

# Download with JSON envelope (includes metadata)
scripts/webex-teams-cli transcripts download --meeting-id <id> --output-format json
```

## Notes

- Use `recordings inspect` to find the `meeting_id` from a recording ID, then use `transcripts list` to confirm transcripts exist before downloading.
- For assistant-oriented workflows, prefer `context collect` which handles the full search → summary → transcript pipeline.
- VTT format includes speaker timestamps; TXT format is plain text suitable for direct model input.
